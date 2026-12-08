"""Open pull requests from GitHub for the work board.

Read only: it runs `gh pr list`, `gh pr view`, `gh search prs` and `gh api` GET calls, and never
comments on, merges or changes anything on GitHub.

What it returns, always (never raises, never blocks the board's 1-second watcher):

    {"ok": bool, "at": ms, "tried": ms, "error": str or None, "items": [...]}

`ok` is False when the last ask failed; `items` is then the last good list and `at` the time it was
read, so the page can say the list is out of date instead of showing none. Each item:

    key "<owner>/<name>#<number>", repo "<owner>/<name>", repoShort "<name>", number, title,
    mine (bool: opened by the person's own account), reviewRequested (bool: asks for their review),
    draft, checks {state: pass|fail|pending|none, failed: [names], total}, additions, deletions,
    files, opened (ms), session (token or None), unit (key or None), link (url)

The author's name or login is never kept or returned: only `mine` true or false. A teammate's pull
request is listed only when it asks for the person's review. Everything stored is under
$POS_DATA/projects/work-board/live/. The gh command is looked for on the system path, then in
Homebrew's usual places (config.find_tool).

Use from the model:

    from sources import github
    github.start(records_fn=load_records, unit_of=lambda rec: ...)   # once; polls every 2 minutes
    github.get()            # the last result, instantly
    github.watch_paths()    # files whose change should rebuild the model
    github.replay(ms)       # the list as it stood at a past time (as-of replay)

From the shell: `python3 sources/github.py` (now) and `python3 sources/github.py --as-of "2026-03-02 07:38"`.
"""
import datetime
import glob
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

HOME = config.HOME
RECORDS = os.path.join(HOME, "Library", "Application Support", "Claude", "claude-code-sessions")
LIVE = config.LIVE
CACHE = os.path.join(LIVE, "github-pulls.json")
INTERVAL = 120          # seconds between asks, on this reader's own timer
CALL_TIMEOUT = 30       # seconds one gh call may take
PR_FIELDS = ("number,title,isDraft,createdAt,author,reviewRequests,statusCheckRollup,"
             "additions,deletions,changedFiles,url")
FAIL_CONCLUSIONS = {"FAILURE", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "STARTUP_FAILURE", "ERROR"}


class GhError(Exception):
    """A gh call failed; the message is already in plain words."""


# ---------------------------------------------------------------- small helpers
def now_ms():
    return int(time.time() * 1000)


def iso_ms(s):
    if not s:
        return None
    try:
        return int(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return None


def token(sid):
    """The board's short session token (model.token): first 10 hex digits of the id's sha1."""
    return hashlib.sha1(sid.encode()).hexdigest()[:10]


def parse_when(value):
    """An as-of time given as ms, seconds, an ISO string, or 'YYYY-MM-DD HH:MM' in local time."""
    if isinstance(value, (int, float)):
        return int(value if value > 1e11 else value * 1000)
    s = str(value).strip()
    if s.isdigit():
        return parse_when(int(s))
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return int(datetime.datetime.strptime(s, fmt).timestamp() * 1000)
        except ValueError:
            pass
    ms = iso_ms(s)
    if ms is None:
        raise ValueError("can't read %r as a time" % (value,))
    return ms


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


# ---------------------------------------------------------------- gh
def _gh(args, timeout=CALL_TIMEOUT):
    """Run gh read-only and return its stdout. Raises GhError in words a person reads."""
    gh = config.find_tool("gh")
    if not gh:
        raise GhError("The GitHub command, gh, isn't on this Mac")
    try:
        p = subprocess.run([gh] + list(args), capture_output=True, text=True, timeout=timeout,
                           env=dict(os.environ, GH_PROMPT_DISABLED="1", NO_COLOR="1"))
    except subprocess.TimeoutExpired:
        raise GhError("GitHub didn't answer in time")
    except OSError:
        raise GhError("The GitHub tool couldn't run")
    if p.returncode != 0:
        err = (p.stderr or "").lower()
        if "auth" in err or "login" in err or "401" in err or "token" in err:
            raise GhError("GitHub's sign-in needs renewing")
        if "rate limit" in err:
            raise GhError("GitHub is limiting requests for now")
        if "could not resolve" in err or "dial tcp" in err or "network" in err or "timeout" in err:
            raise GhError("The Mac couldn't reach GitHub")
        raise GhError("GitHub returned an error")
    return p.stdout


def _gh_json(args, timeout=CALL_TIMEOUT):
    out = _gh(args, timeout)
    try:
        return json.loads(out) if out.strip() else []
    except ValueError:
        raise GhError("GitHub returned something the board couldn't read")


_ME = {"login": None, "at": 0}


def _me():
    """The signed-in account's login, used only to mark `mine`; never returned or stored."""
    if _ME["login"] and time.time() - _ME["at"] < 6 * 3600:
        return _ME["login"]
    login = _gh(["api", "user", "--jq", ".login"]).strip()
    if not login:
        raise GhError("GitHub's sign-in needs renewing")
    _ME["login"], _ME["at"] = login, time.time()
    return login


# ---------------------------------------------------------------- session records
_REC_CACHE = {}


def load_records():
    """Just what the join needs from the app's session records (read only)."""
    recs = []
    for p in glob.glob(os.path.join(RECORDS, "*", "*", "local_*.json")):
        try:
            mt = os.stat(p).st_mtime_ns
            hit = _REC_CACHE.get(p)
            if not hit or hit[0] != mt:
                with open(p) as f:
                    d = json.load(f)
                hit = (mt, {k: d.get(k) for k in ("sessionId", "createdAt", "isArchived", "prs", "cwd", "title")})
                _REC_CACHE[p] = hit
            recs.append(hit[1])
        except (OSError, ValueError):
            continue
    return [r for r in recs if (r.get("sessionId") or "").startswith("local_")]


def repos_named(records):
    """Every repository a session record names a pull request on."""
    out = set()
    for r in records:
        for p in r.get("prs") or []:
            if isinstance(p, dict) and p.get("repo"):
                out.add(p["repo"])
    return sorted(out)


def session_index(records):
    """URL -> the record of the session that opened that pull request, or None when no session did.

    The opener is a record that opened it rather than only saw it (`onlySeen` falsy), the earliest
    one if several name it. A pull request that only appears as seen has no opener here.
    """
    by_url = {}
    for r in records:
        for p in r.get("prs") or []:
            if isinstance(p, dict) and p.get("url") and not p.get("onlySeen"):
                by_url.setdefault(p["url"], []).append(r)
    return {u: sorted(rs, key=lambda r: (r.get("createdAt") or 0, r.get("sessionId") or ""))[0]
            for u, rs in by_url.items()}


# ---------------------------------------------------------------- one pull request, in the board's terms
def _check_name(c):
    return (c.get("workflowName") or c.get("name") or c.get("context") or "A check").strip()


def summarise_checks(rollup, as_of=None):
    """{state, failed, total} from statusCheckRollup. With as_of, a check that finished after it was
    still pending then, and one that hadn't started is left out."""
    failed, pending, total = [], 0, 0
    for c in rollup or []:
        if c.get("__typename") == "StatusContext" or "state" in c and "status" not in c:
            state = (c.get("state") or "").upper()
            done, bad = state in ("SUCCESS", "FAILURE", "ERROR"), state in ("FAILURE", "ERROR")
            started = finished = None
        else:
            status = (c.get("status") or "").upper()
            concl = (c.get("conclusion") or "").upper()
            done = status == "COMPLETED"
            bad = done and concl in FAIL_CONCLUSIONS
            started, finished = iso_ms(c.get("startedAt")), iso_ms(c.get("completedAt"))
        if as_of is not None:
            if started is not None and started > as_of:
                continue
            if finished is not None and finished > as_of:
                done, bad = False, False
        total += 1
        if bad:
            failed.append(_check_name(c))
        elif not done:
            pending += 1
    names = []
    for n in failed:
        if n not in names:
            names.append(n)
    state = "fail" if names else "pending" if pending else "pass" if total else "none"
    return {"state": state, "failed": names, "total": total}


def _item(raw, repo, me, requested, sessions, unit_of, as_of=None):
    """Build one item. `raw` is a gh pr JSON object; the author is reduced to `mine` and dropped."""
    author = (raw.get("author") or {}).get("login") or ""
    url = raw.get("url") or ""
    rec = sessions.get(url)
    unit = None
    if rec is not None and unit_of is not None:
        try:
            unit = unit_of(rec)
        except Exception:
            unit = None
    return {
        "key": "%s#%s" % (repo, raw.get("number")),
        "repo": repo,
        "repoShort": repo.split("/")[-1],
        "number": raw.get("number"),
        "title": (raw.get("title") or "").strip(),
        "mine": bool(me) and author == me,
        "reviewRequested": bool(requested),
        "draft": bool(raw.get("isDraft")),
        "checks": summarise_checks(raw.get("statusCheckRollup"), as_of),
        "additions": raw.get("additions") or 0,
        "deletions": raw.get("deletions") or 0,
        "files": raw.get("changedFiles") or 0,
        "opened": iso_ms(raw.get("createdAt")),
        "session": token(rec["sessionId"]) if rec is not None else None,
        "unit": unit,
        "link": url,
    }


def _requested_directly(raw, me):
    return any((r.get("login") or "") == me for r in raw.get("reviewRequests") or [] if r.get("__typename") != "Team")


def _order(items):
    """The person's own first, then reviews requested of them; longest open first within each."""
    items.sort(key=lambda i: (0 if i["mine"] else 1, i["opened"] or 0, i["number"] or 0))
    return items


# ---------------------------------------------------------------- now
def fetch(records=None, unit_of=None):
    """Ask GitHub once. Returns the item list; raises GhError on any failure (nothing half-read)."""
    records = load_records() if records is None else records
    me = _me()
    sessions = session_index(records)
    repos = repos_named(records)
    open_by_url = {}
    for repo in repos:
        rows = _gh_json(["pr", "list", "--repo", repo, "--state", "open", "--limit", "100", "--json", PR_FIELDS])
        for raw in rows:
            open_by_url[raw.get("url")] = (repo, raw)
    searched = _gh_json(["search", "prs", "--review-requested=@me", "--state", "open", "--limit", "100",
                         "--json", "number,repository,title,createdAt,url"])
    requested = {s.get("url") for s in searched}
    for s in searched:                      # a request on a repository no session has named: ask for its details
        if s.get("url") not in open_by_url:
            repo = (s.get("repository") or {}).get("nameWithOwner")
            if not repo:
                continue
            raw = _gh_json(["pr", "view", s["url"], "--json", PR_FIELDS])
            if isinstance(raw, dict):
                open_by_url[s["url"]] = (repo, raw)
    items = []
    for url, (repo, raw) in open_by_url.items():
        asks = url in requested or _requested_directly(raw, me)
        item = _item(raw, repo, me, asks, sessions, unit_of)
        if item["mine"] or item["reviewRequested"]:     # a teammate's is listed only when it asks for the person
            items.append(item)
    return _order(items)


# ---------------------------------------------------------------- the as-of replay
def _timeline(repo, number):
    """Review request and removal events, one JSON object per line (the jq filter works page by page)."""
    out = _gh(["api", "repos/%s/issues/%s/timeline" % (repo, number), "--paginate",
               "--jq", '.[] | select(.event=="review_requested" or .event=="review_request_removed")'
                       ' | {event, at: .created_at, who: .requested_reviewer.login}'], timeout=60)
    events = []
    for line in out.splitlines():
        line = line.strip()
        if line:
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
    return events


def _was_requested(repo, number, raw, me, as_of):
    try:
        events = _timeline(repo, number)
    except GhError:
        return _requested_directly(raw, me)
    state = False
    for e in sorted(events, key=lambda e: e.get("at") or ""):
        at = iso_ms(e.get("at"))
        if at is None or at > as_of or e.get("who") != me:
            continue
        state = e.get("event") == "review_requested"
    return state


def replay(as_of, records=None, unit_of=None):
    """The list as it stood at `as_of`: open then when created at or before it and merged or closed
    after it, or never. Needs the repositories sessions have named; a teammate's pull request on
    a repository no session has touched can't be replayed. Checks count a check that finished
    after as_of as pending; size is as GitHub holds it now."""
    as_of = parse_when(as_of)
    stamp = {"asOf": as_of, "tried": now_ms()}
    try:
        records = load_records() if records is None else records
        me = _me()
        sessions = session_index(records)
        items = []
        for repo in repos_named(records):
            rows = _gh_json(["pr", "list", "--repo", repo, "--state", "all", "--limit", "200", "--json",
                             PR_FIELDS + ",mergedAt,closedAt"])
            for raw in rows:
                created = iso_ms(raw.get("createdAt"))
                ended = iso_ms(raw.get("mergedAt")) or iso_ms(raw.get("closedAt"))
                if created is None or created > as_of or (ended is not None and ended <= as_of):
                    continue
                mine = (raw.get("author") or {}).get("login") == me
                asks = False if mine else _was_requested(repo, raw.get("number"), raw, me, as_of)
                if mine or asks:
                    items.append(_item(raw, repo, me, asks, sessions, unit_of, as_of))
        stamp.update({"ok": True, "at": as_of, "error": None, "items": _order(items)})
    except GhError as e:
        stamp.update({"ok": False, "at": as_of, "error": str(e), "items": []})
    return stamp


# ---------------------------------------------------------------- the timer
class Reader:
    """Polls on its own thread every INTERVAL seconds and keeps the last good list."""

    def __init__(self, records_fn=None, unit_of=None, cache_path=CACHE, interval=INTERVAL):
        self.records_fn, self.unit_of, self.cache_path, self.interval = records_fn, unit_of, cache_path, interval
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.stop_flag = threading.Event()
        self.thread = None
        self.state = {"ok": False, "at": 0, "tried": 0, "error": "Waiting for GitHub's first answer", "items": []}
        try:
            with open(cache_path) as f:
                c = json.load(f)
            if isinstance(c.get("items"), list):
                self.state.update(at=c.get("at") or 0, items=c["items"])
        except (OSError, ValueError):
            pass

    def poll(self):
        """Ask once, now, and update the result and the cache file."""
        tried = now_ms()
        try:
            records = self.records_fn() if self.records_fn else None
            items = fetch(records, self.unit_of)
            new = {"ok": True, "at": now_ms(), "tried": tried, "error": None, "items": items}
        except GhError as e:
            with self.lock:
                new = {"ok": False, "at": self.state["at"], "tried": tried, "error": str(e),
                       "items": self.state["items"]}
        except Exception:
            with self.lock:
                new = {"ok": False, "at": self.state["at"], "tried": tried, "error": "The pull request reader hit a fault",
                       "items": self.state["items"]}
        with self.lock:
            self.state = new
        try:
            _write_json(self.cache_path, new)
        except OSError:
            pass
        return new

    def run(self):
        while not self.stop_flag.is_set():
            self.poll()
            self.wake.wait(self.interval)
            self.wake.clear()

    def start(self):
        if self.thread is None or not self.thread.is_alive():
            self.stop_flag.clear()
            self.thread = threading.Thread(target=self.run, name="github-reader", daemon=True)
            self.thread.start()
        return self

    def stop(self):
        self.stop_flag.set()
        self.wake.set()

    def refresh(self):
        """Ask for an early poll (the timer still runs)."""
        self.wake.set()

    def get(self):
        with self.lock:
            return dict(self.state)


_READER = None


def start(records_fn=None, unit_of=None):
    """Start the shared reader once (idempotent) and return it."""
    global _READER
    if _READER is None:
        _READER = Reader(records_fn=records_fn, unit_of=unit_of)
    return _READER.start()


def get():
    """The last result: {ok, at, tried, error, items}. Instant; never calls gh."""
    if _READER is None:
        return {"ok": False, "at": 0, "tried": 0, "error": "Waiting for GitHub's first answer", "items": []}
    return _READER.get()


def refresh():
    if _READER is not None:
        _READER.refresh()


def watch_paths():
    """Files whose change matters to the board: the cache this reader writes."""
    return [CACHE]


# ---------------------------------------------------------------- shell
def _main(argv):
    as_of = None
    if "--as-of" in argv:
        as_of = argv[argv.index("--as-of") + 1]
    if as_of:
        res = replay(as_of)
    else:
        try:
            items = fetch()
            res = {"ok": True, "at": now_ms(), "error": None, "items": items}
        except GhError as e:
            res = {"ok": False, "at": 0, "error": str(e), "items": []}
    items = res["items"]
    print("ok=%s error=%s" % (res["ok"], res["error"]))
    print("%d listed: %d your own, %d review requests (as of %s)" % (
        len(items), sum(1 for i in items if i["mine"]), sum(1 for i in items if i["reviewRequested"]),
        datetime.datetime.fromtimestamp(res["at"] / 1000).strftime("%Y-%m-%d %H:%M") if res["at"] else "never"))
    for i in items:
        print("  #%s %s | %s | %s | checks %s %s | +%s -%s in %s files | session %s" % (
            i["number"], "mine" if i["mine"] else "a teammate's", "asks for your review" if i["reviewRequested"] else "no review ask",
            i["title"][:60], i["checks"]["state"], i["checks"]["failed"], i["additions"], i["deletions"], i["files"],
            i["session"] or "none"))
    if "--json" in argv:
        print(json.dumps(res, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
