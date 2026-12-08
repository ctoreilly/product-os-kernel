"""Serve the work board on this Mac only (127.0.0.1:8795).

A watcher thread rebuilds the model whenever a session record or transcript
changes, so the page is at most a few seconds behind the Claude app. The only
files it writes are under $POS_DATA/projects/work-board/live/ (config.py).

Test mode: WORK_BOARD_MODEL=<saved model.json> WORK_BOARD_PORT=<port> serves that
saved model and reads nothing else, keeping Done for now in memory, so a page can
be built and checked without touching the live board.

/api/summary is what the menu bar shows: the count the rail
and Needs you show, each counted ask in the page's words with its session's link,
the sessions working now and any failed run, with when the board last read.
"""
from urllib.parse import quote
import copy
import glob
import hashlib
import json
import os
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

HOST, PORT = "127.0.0.1", int(os.environ.get("WORK_BOARD_PORT", "8795"))
HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")
SHELL_FILES = ("shared.js", "shell.js")   # loaded by index.html itself; every other pages/*.js is a page
TEST_MODEL = os.environ.get("WORK_BOARD_MODEL")
INDEX = os.environ.get("WORK_BOARD_INDEX", "index.html") if TEST_MODEL else "index.html"   # a test port may try a staged shell
if TEST_MODEL and os.environ.get("WORK_BOARD_PAGES"):   # and staged page files, so a change is tried before the live board serves it
    PAGES = os.path.join(HERE, os.environ["WORK_BOARD_PAGES"])
CLEARED = os.path.join(model.LIVE, "cleared.json")
SAMPLE = os.path.join(model.LIVE, "sample-review.json")   # the person's saved review marks
POLL_S, MIN_GAP_S, FORCE_S = 1.0, 1.5, 30.0

state = {"version": 0, "body": b"{}", "asOf": 0, "error": None}
lock = threading.Lock()
builder = None if TEST_MODEL else model.Builder()
test_cleared = {"waits": {}, "entries": {}, "log": []}


def log(msg):
    sys.stdout.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    sys.stdout.flush()


def signature():
    parts = []
    for p in glob.glob(os.path.join(model.RECORDS, "*", "*", "local_*.json")):
        try:
            parts.append((p, os.stat(p).st_mtime_ns))
        except OSError:
            pass
    for hit in list(builder.cache.where.values()):
        if hit and hit[0]:
            try:
                parts.append((hit[0], os.path.getsize(hit[0])))
            except OSError:
                pass
    extra = []
    if hasattr(model, "watch_paths"):   # the readers' logs, status files and caches (Signals exposes this)
        try:
            extra = list(model.watch_paths())
        except Exception:
            log("watch_paths failed:\n" + traceback.format_exc())
    for p in [CLEARED, model.rewrite.CACHE, os.path.join(model.REPO, "Projects"), os.path.join(model.REPO, "Operations"),
              os.path.join(model.REPO, "Deliverables")] + extra:
        try:
            parts.append((p, os.stat(p).st_mtime_ns))
        except OSError:
            pass
    return hash(tuple(sorted(parts)))


def folded_past(w):
    """Moved past and settled by later work in its project (pages/shared.js, WB.foldedPast)."""
    if isinstance(w.get("folded"), bool):
        return w["folded"]
    mp = w.get("movedPast")
    return bool(mp and (mp.get("settled") or w.get("held")))


def counts(w):
    """An ask that counts on Needs you, the rail and the tab title (pages/shared.js, WB.counts)."""
    return bool(w) and not w.get("cleared") and not w.get("stale") and not w.get("held") and not folded_past(w)


# ------------------------------------------------------------ the menu bar's summary
KIND = {"decide": "Decide", "review": "Review", "step": "Your step", "stalled": "Stalled"}   # WB.KIND


def plural(n, one, many=None):   # WB.plural; "waiting" and "working" stay as they are
    return "%d %s" % (n, one if n == 1 or one in ("waiting", "working") else (many or one + "s"))


def board_url(frag=""):
    return "http://%s:%d/%s" % (HOST, PORT, frag)


def card_url(key):   # WB.unitHref: the card a run or a piece of work opens on
    return board_url("#/card/" + quote(key, safe=""))


def subject_of(w, sessions):
    """The ask's one line as Needs you words it (WB.subject; a stall with no words reads its reason)."""
    t = (w.get("rewritten") and (w.get("subject") or w.get("decision"))) or w.get("decision") or w.get("q") or ""
    if w.get("kind") == "stalled" and not t and w.get("session") in sessions:
        t = (sessions[w["session"]].get("stalled") or {}).get("reason") or "Stopped before its turn finished"
    return t


def where_of(unit_key, units):
    u = units.get(unit_key) if unit_key else None
    return "Outside a project" if not u or u.get("kind") == "session" else (u.get("name") or "")


UNIT_WORD = {"project": "Project", "operation": "Process", "deliverable": "Deliverable"}   # WB.UNIT_WORD
BUCKETS = ("outside", "teammates")   # listed after every piece of work, as on Needs you


def group_of(unit_key, units, teammate=False):
    """The header an item sits under, as Needs you groups it (needs.js, unitGroup): its project, process or
    deliverable, with sessions in none of them under Outside a project and teammates' pull requests apart."""
    if teammate:
        return {"key": "teammates", "name": "Teammates’ pull requests", "kind": "", "link": board_url("#/pulls")}
    u = units.get(unit_key) if unit_key else None
    if not u or u.get("kind") == "session":
        return {"key": "outside", "name": "Outside a project", "kind": "", "link": board_url("#/outside")}
    return {"key": unit_key, "name": u.get("name") or "", "kind": UNIT_WORD.get(u.get("kind"), ""), "link": card_url(unit_key)}


def grouped(rows, groups, order, meta):
    """Rows under their headers. Rows keep their order inside a group; order(group) sorts the groups."""
    out = {}
    for r in rows:
        g = out.get(r["group"])
        if g is None:
            g = out[r["group"]] = dict(groups[r["group"]], items=[])
        g["items"].append(r)
    for g in out.values():
        g["meta"] = meta(g["items"])
    return sorted(out.values(), key=order)


def run_state(r):
    """A run's last run as Processes reads it (pages/processes.js, stateOf), for the failed ones."""
    l = r.get("last") or None
    if not l:
        return "none"
    o = l.get("outcome")
    if r.get("gate") and o == "waiting":
        return "gate"
    if o == "running":
        return "stalled" if r.get("stalled") else "running"
    if o in ("stopped", "failed"):
        return o
    if o == "partial":
        return "failed" if l.get("failedStage") or any(s.get("outcome") == "failed" for s in l.get("stages") or []) else "partial"
    return {"waiting": "held", "skipped": "skipped"}.get(o, "ok")


def summary_of(m):
    """What the menu bar lists: each ask that counts, Stops work first and then newest
    first, in the page's words and with the link the page's own button carries; the sessions working
    now; and each run whose last run failed. The count is the model's own counts.waiting, which the rail
    and Needs you show."""
    sessions, units, waits = m.get("sessions") or {}, m.get("units") or {}, m.get("waits") or []
    pulls = {p.get("key"): p for p in ((m.get("pulls") or {}).get("items") or []) if isinstance(p, dict)}
    runs = {r.get("key"): r for r in m.get("runs") or []}
    groups = {}

    def tag(unit_key, teammate=False):
        g = group_of(unit_key, units, teammate)
        groups.setdefault(g["key"], g)
        return g["key"]
    items = []
    for w in waits:
        if not counts(w):
            continue
        s = sessions.get(w.get("session"))
        if w.get("teammate"):
            p = pulls.get(w.get("pull")) or {}
            title = "Pull request %s, a teammate’s" % (p.get("number") or "")
        elif s:
            title = s.get("title") or ""
        else:
            run, u = runs.get(w.get("run")), units.get(w.get("unit")) or {}
            title = (run or {}).get("name") or u.get("name") or "A scheduled run"
        # The page's own button: Open session (or Open where it was asked), else the item's page on the web, else the run.
        if s and s.get("link"):
            link, opens = s["link"], "session"
        elif (w.get("output") or {}).get("url"):
            link, opens = w["output"]["url"], "web"
        elif w.get("unit"):
            link, opens = card_url(w["unit"]), "board"
        else:
            link, opens = board_url(), "board"
        items.append({"id": w.get("id"), "kind": w.get("kind"), "kindLabel": KIND.get(w.get("kind"), "Waiting"),
                      "stops": bool(w.get("stops")), "quick": bool(w.get("quick")), "subject": subject_of(w, sessions),
                      "title": title, "where": "" if w.get("teammate") else where_of(w.get("unit") or (s or {}).get("unit"), units),
                      "since": w.get("since") or 0, "link": link, "opens": opens,
                      "group": tag(w.get("unit") or (s or {}).get("unit"), bool(w.get("teammate")))})
    items.sort(key=lambda x: -(x["since"] or 0))
    items.sort(key=lambda x: not x["stops"])   # stable: Stops work first, newest first within each
    working = []
    for s in sessions.values():
        if s.get("state") != "working":
            continue
        plan = s.get("plan")
        note = "Step %s of %s: %s" % (plan.get("n"), plan.get("of"), plan.get("step")) if isinstance(plan, dict) and plan.get("step") else (s.get("note") or "")
        if s.get("onSubagent") and note.startswith("Running in the background"):
            note = ""
        since = s.get("turnStart") or s.get("lastTurn") or 0
        jobs = s.get("jobs") or []
        if s.get("onJob") and jobs:   # waiting on a background job it started: name it, and time the row from it
            note = "Waiting on %s: %s" % ("a background job" if len(jobs) == 1 else "%d background jobs" % len(jobs),
                                          "; ".join(j.get("task") or "A background job" for j in jobs))
            since = min(j.get("startedAt") or since for j in jobs)
        working.append({"title": s.get("title") or "", "note": note, "onSubagent": bool(s.get("onSubagent")),
                        "onJob": bool(s.get("onJob")),
                        "since": since, "where": where_of(s.get("unit"), units),
                        "link": s.get("link") or "", "opens": "session", "group": tag(s.get("unit"))})
    working.sort(key=lambda x: -(x["since"] or 0))
    failed = []
    for r in m.get("runs") or []:
        st = run_state(r)
        if st not in ("failed", "stopped", "stalled"):
            continue
        l = r.get("last") or {}
        fs = l.get("failedStage") or {}
        if st == "stalled":
            stage = "Running well past its usual length"
        elif fs.get("label"):
            stage = ("Stage %s failed: %s" % (fs.get("id"), fs["label"])) if str(fs.get("id") or "").rstrip("abcdefgh").isdigit() else "Failed: " + fs["label"]
        else:
            stage = "Stopped" if st == "stopped" else "Failed"
        item = next((w for w in waits if w.get("id") == "run:%s@%s" % (r.get("key"), l.get("started"))), None)
        failed.append({"name": r.get("name") or "", "state": st, "stage": stage, "started": l.get("started") or 0,
                       "step": l.get("step") or "", "dealtWith": bool(item and item.get("cleared")),
                       "link": card_url(r["unit"]) if r.get("unit") else board_url("#/processes"), "opens": "board",
                       "group": tag(r.get("unit"))})
    failed.sort(key=lambda x: -(x["started"] or 0))
    c = m.get("counts") or {}
    return {"waiting": c.get("waiting", 0), "working": c.get("working", 0), "stops": c.get("stops", 0), "quick": c.get("quick", 0),
            "listed": len(items), "items": items, "workingNow": working, "failedRuns": failed, "board": board_url(),
            # The same three lists under project, process and deliverable headers, as Needs you groups them. A group
            # holding an ask that stops work comes first, then the newest; Outside and teammates' come last.
            "waitingGroups": grouped(items, groups,
                                     lambda g: (not g["items"][0]["stops"], g["key"] in BUCKETS, -g["items"][0]["since"]),   # its first row leads
                                     lambda xs: plural(len(xs), "waiting") + (", stops work" if any(x["stops"] for x in xs) else "")),
            "workingGroups": grouped(working, groups, lambda g: (g["key"] in BUCKETS, -max(x["since"] for x in g["items"])),
                                     lambda xs: plural(len(xs), "working")),
            "failedGroups": grouped(failed, groups, lambda g: -max(x["started"] for x in g["items"]),
                                    lambda xs: plural(len(xs), "failed run"))}


def test_model():
    """The saved model with Done for now applied in memory, counted as the live model counts."""
    m = json.load(open(TEST_MODEL))
    m["asOf"] = model.now_ms()   # a saved model reads as fresh, so the page doesn't warn it's behind
    if isinstance(m.get("board"), dict):
        m["board"]["readAt"] = m["asOf"]
    for w in m.get("waits", []):
        if w.get("id") in test_cleared["waits"]:
            w["cleared"] = True
    live = [w for w in m.get("waits", []) if counts(w)]
    c = m.setdefault("counts", {})
    c["waiting"] = len(live)
    for k in ("decide", "review", "step", "stalled"):
        c[k] = sum(1 for w in live if w.get("kind") == k)
    c["stops"] = sum(1 for w in live if w.get("stops"))
    c["quick"] = sum(1 for w in live if w.get("quick"))
    m["clearedLog"] = copy.deepcopy(test_cleared["log"])
    return m


def rebuild():
    try:
        m = test_model() if TEST_MODEL else builder.build()
        # The version moves only when what the board shows changes, so the page
        # isn't told to reload every 30 seconds for a new timestamp alone.
        # The readers' read times are left out too: the page takes them from /api/version.
        shown = {k: v for k, v in m.items() if k not in ("asOf", "buildMs", "board")}
        board = m.get("board") if isinstance(m.get("board"), dict) else {}
        shown["board"] = {k: (v.get("ok"), v.get("error")) for k, v in (board.get("readers") or {}).items() if isinstance(v, dict)}
        if isinstance(shown.get("pulls"), dict):
            shown["pulls"] = {k: v for k, v in shown["pulls"].items() if k != "at"}
        digest = hashlib.sha1(json.dumps(shown, sort_keys=True).encode()).hexdigest()
        try:
            summary = summary_of(m)
        except Exception:   # the page keeps working; the menu bar reads the board as stopped until this mends
            summary = None
            log("summary failed:\n" + traceback.format_exc())
        with lock:
            state["summary"] = summary
            if digest != state.get("digest"):
                state["version"] += 1
                state["digest"] = digest
            m["version"] = state["version"]
            state["body"] = json.dumps(m).encode()
            state["asOf"] = m["asOf"]
            state["readAt"] = board.get("readAt") or m["asOf"]
            state["error"] = None
    except Exception:  # keep serving the last good model
        state["error"] = traceback.format_exc()
        log("build failed:\n" + state["error"])


def watcher():
    last_sig, last_build, last_save = None, 0.0, time.time()
    while True:
        try:
            sig = signature()
            now = time.time()
            if (sig != last_sig and now - last_build >= MIN_GAP_S) or now - last_build >= FORCE_S:
                rebuild()
                last_sig, last_build = signature(), time.time()
            if now - last_save > 60:
                builder.cache.save()
                last_save = now
        except Exception:
            log("watcher error:\n" + traceback.format_exc())
        time.sleep(POLL_S)


def read_cleared():
    try:
        return json.load(open(CLEARED))
    except (OSError, ValueError):
        return {"waits": {}, "entries": {}, "log": []}


def write_cleared(c):
    os.makedirs(model.LIVE, exist_ok=True)
    tmp = CLEARED + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(c, fh, indent=1)
    os.replace(tmp, CLEARED)


MANIFEST = {"name": "Work board", "short_name": "Work board", "start_url": "/", "display": "standalone",
            "background_color": "#111827", "theme_color": "#111827",
            "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"}]}
ICON = b'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 26 26"><rect x="1" y="1" width="24" height="24" rx="7" fill="#2563EB"/><path d="M8 9h10M8 13h10M8 17h6" stroke="#F9FAFB" stroke-width="1.8" stroke-linecap="round"/><circle cx="19" cy="17" r="2.2" fill="#FB923C"/></svg>'''


def page_files():
    """The page files the shell loads after shared.js and shell.js, in name order."""
    try:
        return sorted(f for f in os.listdir(PAGES) if f.endswith(".js") and f not in SHELL_FILES and not f.startswith("."))
    except OSError:
        return []


def page_version():
    """When the page's own code last changed, so an open tab can pick up a new version."""
    paths = [os.path.join(HERE, INDEX)] + [os.path.join(PAGES, f) for f in SHELL_FILES + tuple(page_files())]
    newest = 0
    for p in paths:
        try:
            newest = max(newest, int(os.path.getmtime(p)))
        except OSError:
            pass
    return newest


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send(self, code, body, ctype="application/json", cache=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, INDEX), "rb") as fh:
                return self.send(200, fh.read(), "text/html; charset=utf-8")
        if path == "/api/version":
            if TEST_MODEL:
                try:   # an edit to the saved model shows on the test page as a live update would
                    mt = os.stat(TEST_MODEL).st_mtime_ns
                    if mt != state.get("testMtime"):
                        state["testMtime"] = mt
                        rebuild()
                except OSError:
                    pass
            with lock:
                if TEST_MODEL:
                    state["asOf"] = state["readAt"] = model.now_ms()
                body = json.dumps({"version": state["version"], "asOf": state["asOf"], "readAt": state.get("readAt"), "now": model.now_ms(),
                                   "error": bool(state["error"]), "page": page_version()}).encode()
            return self.send(200, body)
        if path == "/api/model":
            with lock:
                body = state["body"]
            return self.send(200, body)
        if path == "/api/summary":
            with lock:
                if TEST_MODEL:   # a saved model reads as fresh, as /api/version has it
                    state["asOf"] = state["readAt"] = model.now_ms()
                s = state.get("summary")
                if s is None:
                    return self.send(503, b'{"error": "no summary yet"}')
                body = dict(s, version=state["version"], asOf=state["asOf"], readAt=state.get("readAt") or state["asOf"],
                            now=model.now_ms(), error=bool(state["error"]))
            return self.send(200, json.dumps(body).encode())
        if path == "/api/sample":
            try:
                body = open(SAMPLE, "rb").read()
            except OSError:
                body = b"{}"
            return self.send(200, body)
        if path == "/api/pages":
            return self.send(200, json.dumps(page_files()).encode())
        if path.startswith("/pages/"):
            name = path[len("/pages/"):]
            # Only a plain file name in pages/: no folders, no dots before the extension, no way out.
            if not (name.endswith(".js") or name.endswith(".css")) or "/" in name or "\\" in name or name.count(".") != 1 \
                    or not all(ch.isalnum() or ch in "-_." for ch in name):
                return self.send(404, b'{"error": "not found"}')
            try:
                with open(os.path.join(PAGES, name), "rb") as fh:
                    body = fh.read()
            except OSError:
                return self.send(404, b'{"error": "not found"}')
            return self.send(200, body, "text/javascript; charset=utf-8" if name.endswith(".js") else "text/css; charset=utf-8")
        if path == "/health":
            return self.send(200, b'{"ok": true}')
        if path == "/manifest.webmanifest":
            return self.send(200, json.dumps(MANIFEST).encode(), "application/manifest+json", True)
        if path == "/icon.svg":
            return self.send(200, ICON, "image/svg+xml", True)
        return self.send(404, b'{"error": "not found"}')

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        n = int(self.headers.get("Content-Length") or 0)
        try:
            req = json.loads(self.rfile.read(min(n, 65536)) or b"{}")
        except ValueError:
            return self.send(400, b'{"error": "bad json"}')
        if path == "/api/sample":
            if TEST_MODEL:
                return self.send(200, b"{}")
            return self.sample(req)
        c = test_cleared if TEST_MODEL else read_cleared()
        c.setdefault("waits", {}), c.setdefault("entries", {}), c.setdefault("log", [])
        if path == "/api/clear":
            kind, ident = req.get("type"), str(req.get("id") or "")[:200]
            if kind == "wait" and ident:
                c["waits"][ident] = model.now_ms()
            elif kind == "entry" and ident:
                c["entries"][ident] = int(req.get("mark") or 0)
            else:
                return self.send(400, b'{"error": "type and id needed"}')
            c["log"].append({"type": kind, "id": ident, "at": model.now_ms(), "label": str(req.get("label") or "")[:200]})
            c["log"] = c["log"][-200:]
        elif path == "/api/undo":
            if not c["log"]:
                return self.send(200, b'{"ok": true}')
            last = c["log"].pop()
            (c["waits"] if last["type"] == "wait" else c["entries"]).pop(last["id"], None)
        else:
            return self.send(404, b'{"error": "not found"}')
        if not TEST_MODEL:
            write_cleared(c)
        rebuild()
        return self.send(200, b'{"ok": true}')


def _sample_post(req):
    try:
        cur = json.load(open(SAMPLE))
    except (OSError, ValueError):
        cur = {}
    if req.get("freeze") and not cur.get("items"):
        f = req["freeze"]
        cur = {"frozenAt": model.now_ms(), "items": f.get("items", [])[:10], "dropped": f.get("dropped", [])[:30], "verdicts": {}}
    elif req.get("id"):
        v = cur.setdefault("verdicts", {}).setdefault(str(req["id"])[:200], {})
        if "verdict" in req:
            v["verdict"] = str(req.get("verdict") or "")[:20]
        if "note" in req:
            v["note"] = str(req.get("note") or "")[:1000]
        v["at"] = model.now_ms()
    os.makedirs(model.LIVE, exist_ok=True)
    tmp = SAMPLE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(cur, fh, indent=1)
    os.replace(tmp, SAMPLE)
    return cur


Handler.sample = lambda self, req: self.send(200, json.dumps(_sample_post(req)).encode())


def main():
    if TEST_MODEL:
        if PORT == 8795:
            sys.exit("Test mode never runs on 8795, the live board's port. Set WORK_BOARD_PORT.")
        rebuild()
        srv = ThreadingHTTPServer((HOST, PORT), Handler)
        log("work board TEST on http://%s:%d serving %s" % (HOST, PORT, TEST_MODEL))
        srv.serve_forever()
        return
    os.makedirs(model.LIVE, exist_ok=True)
    rebuild()
    builder.cache.save()
    threading.Thread(target=watcher, daemon=True).start()
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    log("work board on http://%s:%d" % (HOST, PORT))
    srv.serve_forever()


if __name__ == "__main__":
    main()
