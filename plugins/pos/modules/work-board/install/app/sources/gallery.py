"""Every artifact the person has published, for the work board's project assets.

Two sources, both read only:

1. The gallery itself, read once an hour by a `claude -p` call that may use only the Artifact tool,
   in safe mode, saving no session, so the app's session list doesn't grow. It reads the whole gallery, the
   same list the app's own artifact list shows. It lists the person's gallery, then the artifacts made from each type, which is how a design, a deck and a
   document are told apart from a page. Calls are refused for anything but reading: the tool's other
   actions need an approval nobody can give in this mode, and the comment and data tools are off.

2. Publish results in session transcripts and their subagents' transcripts, read incrementally: which
   session published or updated which artifact, and when. Each artifact goes to the work of the
   session that published it; the model places the rest by title.

What `get()` returns, always, instantly (never raises, never blocks the board's watcher):

    {"ok": bool, "at": ms, "tried": ms, "error": str or None, "items": [...]}

`ok` is False when the last read failed; `items` is then the last good list and `at` the time it was
read. Each item: {"url", "title", "updated" (ms, the day it last changed), "type" (Design, Slides,
Docs, ... or None for a plain page)}. Only the person's own artifacts are kept, not ones shared with them.

`publishes(transcripts)` takes [(path, session id)] and returns
    {"pubs": [{"url", "sid", "ts", "title", "type"}], "slugs": {long id: url}, "types": {url: type},
     "typeUrls": [urls of artifact types, which are never assets], "listed": the newest gallery list a
     session read itself, as items like get()'s, or None}

Everything stored is under $POS_DATA/projects/work-board/live/.
From the shell: `python3 sources/gallery.py` prints the stored gallery; `--now` reads it again.
"""
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time
import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

HOME = config.HOME
LIVE = config.LIVE
CACHE = os.path.join(LIVE, "gallery.json")
PUB_CACHE = os.path.join(LIVE, "gallery-publishes.json")
LOCK = os.path.join(LIVE, "gallery.lock")
WORKDIR = os.path.join(LIVE, "gallery")
INTERVAL = 3600          # seconds between gallery reads (hourly)
LOCK_STALE = 600         # a lock older than this was left by a call that died
CALL_TIMEOUT = 180
MODEL = os.environ.get("WORK_BOARD_GALLERY_MODEL", "haiku")
TYPES = ("Design", "Slides", "Docs", "Data", "Whiteboard", "Motion")
SYSTEM = ("You read the user's list of published artifacts with the Artifact tool's list action and nothing else. "
          "Never publish, delete, open, pin, comment on or change anything.")
PROMPT = ("Call the Artifact tool with action list, scope mine, limit 200; if its result gives a next_page_token, "
          "call it again with that token until there is none. Then call it with action list and limit 200 once for "
          "each of these types, passing the type's name as type: %s. Then reply with the single word done."
          % ", ".join(TYPES))
URL_RE = re.compile(r"https://claude\.ai/(?:code/)?artifact/[A-Za-z0-9_-]+")
LINE_RE = re.compile(r"^- \((mine|shared[^)]*)\) (.*)$")
PUBLISH_TOOLS = re.compile(r"^mcp__[\w-]*artifacts?__(publish_version|publish_files|create_from_type|edit_version)$")
LIST_TOOLS = re.compile(r"^mcp__[\w-]*artifacts?__(list_artifacts|get_artifact|publish_version|publish_files|create_from_type|edit_version|read_artifact|list_files)$")

# a one-off build only reads what's stored (model.py's __main__ turns this off), and a test board beside
# the live one makes no call with WORK_BOARD_GALLERY=0
calls_allowed = os.environ.get("WORK_BOARD_GALLERY", "1") != "0"
_lock = threading.Lock()
_started = False
_state = None


def now_ms():
    return int(time.time() * 1000)


def iso_ms(s):
    if not s:
        return None
    try:
        return int(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return None


def day_ms(s):
    """'2026-03-04' as noon that day, local time: the list gives the day an artifact last changed."""
    try:
        d = datetime.datetime.strptime(s.strip(), "%Y-%m-%d").replace(hour=12)
        return int(d.timestamp() * 1000)
    except ValueError:
        return None


def _load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w") as fh:
        json.dump(data, fh)
    os.replace(tmp, path)


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    return ""


# ---------------------------------------------------------------- the gallery, from its own list
def parse_list(text):
    """The Artifact tool's list result: '- (mine) Title, an em dash, URL, an em dash, updated 2026-03-04' per artifact, with
    the count in its first line. Returns (items, the count it states or None)."""
    items = []
    m = re.search(r"\b(\d+) (?:published )?artifacts?\b", text or "", re.I)
    stated = int(m.group(1)) if m else None
    for line in (text or "").split("\n"):
        lm = LINE_RE.match(line.strip())
        um = URL_RE.search(line)
        if not lm or not um:
            continue
        # A type's listing puts a description between the title and the link; only the gallery's own
        # list is read for titles, so the title is everything before the link's separator.
        title = line.strip()[len(lm.group(0)) - len(lm.group(2)):]
        title = title[:title.find(um.group(0))].rstrip(" \u2014-").strip()
        dm = re.search(r"\bupdated (\d{4}-\d\d-\d\d)\b", line[um.end():])
        items.append({"url": um.group(0), "title": title, "updated": day_ms(dm.group(1)) if dm else None,
                      "mine": lm.group(1) == "mine"})
    return items, stated


def _call():
    """One gallery read. Returns (items, error, cost)."""
    os.makedirs(WORKDIR, exist_ok=True)
    cmd = ["claude", "-p", "--safe-mode", "--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands",
           "--tools", "Artifact", "--disallowedTools", "ArtifactComments", "ArtifactData",
           "--permission-mode", "dontAsk", "--permission-prompts", "none",
           "--model", MODEL, "--max-turns", "12", "--max-budget-usd", "0.10",
           "--system-prompt", SYSTEM, "--output-format", "stream-json", "--verbose", PROMPT]
    claude = config.find_tool("claude")
    if not claude:
        return None, "the claude command isn't on this Mac", 0
    cmd[0] = claude
    try:
        r = subprocess.run(cmd, cwd=WORKDIR, capture_output=True, text=True, timeout=CALL_TIMEOUT, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "the gallery read took over %d seconds" % CALL_TIMEOUT, 0
    except OSError as e:
        return None, "the gallery read couldn't start: %s" % e, 0
    return parse_stream(r.stdout, r.stderr)


def parse_stream(stdout, stderr=""):
    """The call's stream of rows: each list result, matched to the call that asked for it."""
    uses, mine, typed, cost, done, errors = {}, {}, {}, 0, False, []
    for line in (stdout or "").split("\n"):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("type") == "result":
            cost = row.get("total_cost_usd") or 0
            done = not row.get("is_error")
            continue
        for c in (row.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                uses[c.get("id")] = c.get("input") or {}
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in uses:
                inp = uses[c["tool_use_id"]]
                if inp.get("action") != "list":
                    continue
                if c.get("is_error"):
                    errors.append(_text(c.get("content"))[:200])
                    continue
                items, stated = parse_list(_text(c.get("content")))
                if inp.get("type"):
                    for it in items:
                        typed[it["url"]] = inp["type"]
                    continue
                if stated is not None and stated <= int(inp.get("limit") or 200) and stated != len(items):
                    errors.append("the list said %d artifacts and gave %d" % (stated, len(items)))
                for it in items:
                    if it["mine"]:
                        mine[it["url"]] = it
    if not mine:
        why = errors[0] if errors else (stderr or "").strip()[-200:] or "no list came back"
        return None, "the gallery read failed: %s" % why, cost
    if errors and not done:
        return None, "the gallery read stopped early: %s" % errors[0], cost
    out = []
    for url, it in mine.items():
        out.append({"url": url, "title": it["title"], "updated": it["updated"], "type": typed.get(url)})
    return out, None, cost


def _take_lock():
    os.makedirs(LIVE, exist_ok=True)
    try:
        if time.time() - os.path.getmtime(LOCK) > LOCK_STALE:
            os.unlink(LOCK)
    except OSError:
        pass
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except OSError:
        return False


def read_now(force=False):
    """Read the gallery if an hour has passed since the last try (or force), across every process that
    builds the board: the stored file's `tried` and a lock file keep it to one call an hour."""
    global _state
    st = _load(CACHE, {})
    if not force and st.get("tried") and now_ms() - st["tried"] < INTERVAL * 1000:
        return st
    if not _take_lock():
        return st
    try:
        st = _load(CACHE, {})   # another process may have read it while this one waited
        if not force and st.get("tried") and now_ms() - st["tried"] < INTERVAL * 1000:
            return st
        t0 = now_ms()
        st["tried"] = t0
        _save(CACHE, st)
        items, err, cost = _call()
        log = (st.get("log") or [])[-71:]
        log.append({"at": t0, "ok": err is None, "n": len(items or []), "cost": round(cost, 5), "secs": round((now_ms() - t0) / 1000.0, 1)})
        st["log"] = log
        st["error"] = err
        st["ok"] = err is None
        if items is not None:
            st["items"], st["at"] = items, t0
        _save(CACHE, st)
        with _lock:
            _state = st
        return st
    finally:
        try:
            os.unlink(LOCK)
        except OSError:
            pass


def _loop():
    while True:
        try:
            if calls_allowed:
                read_now()
        except Exception:   # noqa: BLE001  (the board must keep running whatever the call does)
            pass
        time.sleep(60)


def start():
    """Once per process: an hourly gallery read on this reader's own thread."""
    global _started
    with _lock:
        if _started:
            return
        _started = True
    threading.Thread(target=_loop, name="gallery", daemon=True).start()


def get():
    st = _load(CACHE, {})
    return {"ok": bool(st.get("ok")), "at": st.get("at"), "tried": st.get("tried"), "error": st.get("error"),
            "items": st.get("items") or []}


def watch_paths():
    return [CACHE]


# ---------------------------------------------------------------- publish results in transcripts
def _new_file_state():
    return {"offset": 0, "size": 0, "pubs": [], "pending": {}, "slugs": {}, "types": {}, "typeUrls": [], "listed": None}


def _first_artifact_url(text, skip):
    for u in URL_RE.findall(text or ""):
        if u not in skip:
            return u
    return None


def _scan(st, lines, sid):
    for line in lines:
        if "rtifact" not in line or ('"tool_use"' not in line and '"tool_result"' not in line):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        ts = iso_ms(row.get("timestamp"))
        for c in (row.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                name, inp = c.get("name") or "", c.get("input") or {}
                if name == "Artifact" or LIST_TOOLS.match(name):
                    keep = {k: inp.get(k) for k in ("action", "url", "title", "type_url", "slug", "type") if isinstance(inp.get(k), str)}
                    if name == "Artifact" and inp.get("type_url"):
                        st["typeUrls"] = sorted(set(st["typeUrls"]) | {inp["type_url"]})
                    st["pending"][c.get("id")] = {"name": name, "inp": keep, "ts": ts}
                continue
            if c.get("type") != "tool_result":
                continue
            use = st["pending"].pop(c.get("tool_use_id"), None)
            if not use or c.get("is_error"):
                continue
            body = _text(c.get("content"))
            name, inp = use["name"], use["inp"]
            types_here = set(re.findall(r"Artifact type (https://claude\.ai/(?:code/)?artifact/[A-Za-z0-9_-]+)", body))
            if inp.get("type_url"):
                types_here.add(inp["type_url"])
            if name.endswith("create_from_type") and inp.get("slug"):
                types_here.add("https://claude.ai/code/artifact/%s" % inp["slug"])
            if types_here:
                st["typeUrls"] = sorted(set(st["typeUrls"]) | types_here)
            # the long id and short link of any artifact a result names both of (list, get, publish)
            for obj in re.finditer(r'\{[^{}]*?"slug":\s*"([0-9a-f-]{36})"[^{}]*?\}', body):
                o = obj.group(0)
                um = URL_RE.search(o)
                if um:
                    st["slugs"][obj.group(1)] = um.group(0)
                    tm = re.search(r'"type_title":\s*"([^"]+)"', o)
                    if tm:
                        st["types"][um.group(0)] = tm.group(1)
            if name == "Artifact" and (inp.get("action") or "publish") == "list" and not inp.get("type"):
                items, _ = parse_list(body)
                mine = [dict(it, type=None) for it in items if it["mine"]]
                if mine and (not st["listed"] or (ts or 0) >= st["listed"]["ts"]):
                    st["listed"] = {"ts": ts or 0, "items": mine}
                continue
            if name == "Artifact" and (inp.get("action") or "publish") == "list" and inp.get("type"):
                for it in parse_list(body)[0]:
                    st["types"][it["url"]] = inp["type"]
                continue
            publishing = (name == "Artifact" and (inp.get("action") or "publish") == "publish") or PUBLISH_TOOLS.match(name)
            if not publishing:
                continue
            if name == "Artifact":
                if not re.match(r"\s*(Published |Updated the Artifact at |Created a new Artifact at )", body):
                    continue
                url = _first_artifact_url(body, types_here)
            else:
                m = re.search(r'"url":\s*"(https://claude\.ai/(?:code/)?artifact/[A-Za-z0-9_-]+)"', body)
                url = m.group(1) if m else None
                if not url and inp.get("slug"):
                    url = st["slugs"].get(inp["slug"])
            if not url or url in types_here:
                continue
            typ = None
            if name == "Artifact" and inp.get("type_url"):
                tm = re.search(r'Artifact of type "([^"]+)"', body)
                typ = tm.group(1) if tm else None
            tm = re.search(r'"type_title":\s*"([^"]+)"', body)
            typ = typ or (tm.group(1) if tm else None)
            st["pubs"].append({"url": url, "sid": sid, "ts": use["ts"] or ts, "title": inp.get("title"), "type": typ})
    if len(st["pending"]) > 40:
        st["pending"] = dict(list(st["pending"].items())[-40:])
    if len(st["pubs"]) > 400:
        st["pubs"] = st["pubs"][-400:]


class Publishes:
    """Publish results, read from where each transcript was last read up to, and kept between builds."""

    def __init__(self, path=PUB_CACHE):
        self.path = path
        data = _load(path, {})
        self.files = data.get("files", {}) if data.get("version") == 1 else {}
        self.dirs = {}
        self.dirty = False

    def _read(self, path, sid):
        try:
            size = os.path.getsize(path)
        except OSError:
            return None
        st = self.files.get(path)
        if st is None or size < st["size"] or st.get("sid") != sid:
            st = _new_file_state()
            st["sid"] = sid
        if size > st["offset"]:
            with open(path, "rb") as fh:
                fh.seek(st["offset"])
                chunk = fh.read(size - st["offset"])
            cut = chunk.rfind(b"\n")
            if cut >= 0:
                _scan(st, chunk[:cut].decode("utf-8", "replace").split("\n"), sid)
                st["offset"] += cut + 1
            self.dirty = True
        st["size"] = size
        self.files[path] = st
        return st

    def _subagents(self, path):
        d = os.path.join(path[:-len(".jsonl")], "subagents")
        try:
            mt = os.path.getmtime(d)
        except OSError:
            return []
        hit = self.dirs.get(d)
        if hit and hit[0] == mt:
            return hit[1]
        fs = sorted(glob.glob(os.path.join(d, "*.jsonl")))
        self.dirs[d] = (mt, fs)
        return fs

    def read(self, transcripts):
        out = {"pubs": [], "slugs": {}, "types": {}, "typeUrls": set(), "listed": None}
        for path, sid in transcripts:
            for p in [path] + self._subagents(path):
                st = self._read(p, sid)
                if not st:
                    continue
                out["pubs"] += st["pubs"]
                out["slugs"].update(st["slugs"])
                out["types"].update(st["types"])
                out["typeUrls"] |= set(st["typeUrls"])
                if st["listed"] and (not out["listed"] or st["listed"]["ts"] >= out["listed"]["ts"]):
                    out["listed"] = st["listed"]
        out["typeUrls"] = sorted(out["typeUrls"])
        return out

    def save(self):
        if not self.dirty:
            return
        try:
            _save(self.path, {"version": 1, "files": self.files})
            self.dirty = False
        except OSError:
            pass


def type_kind(t):
    """The board's word for an artifact made from a type (step2-fields.md): Design, Deck, Document,
    Spreadsheet, else Page."""
    t = (t or "").lower()
    if t in ("design", "whiteboard", "motion", "design system"):
        return "Design"
    if t in ("slides", "deck", "presentation"):
        return "Deck"
    if t in ("docs", "doc", "document", "documents"):
        return "Document"
    if t in ("spreadsheet", "sheet", "sheets"):
        return "Spreadsheet"
    return "Page"


if __name__ == "__main__":
    import sys
    if "--now" in sys.argv:
        st = read_now(force=True)
        print("ok" if st.get("ok") else "failed: %s" % st.get("error"), "|", len(st.get("items") or []), "artifacts |",
              (st.get("log") or [{}])[-1])
    g = get()
    for it in sorted(g["items"], key=lambda x: -(x["updated"] or 0)):
        print(datetime.datetime.fromtimestamp((it["updated"] or 0) / 1000).strftime("%Y-%m-%d"), "|", it["type"] or "page", "|", it["title"])
    print(len(g["items"]), "artifacts, read", g["at"], "ok" if g["ok"] else g["error"])
