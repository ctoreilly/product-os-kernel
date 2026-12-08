"""Build the work board's model from the Claude desktop app's own records.

Reads, never writes: the app's per-session records, the session transcripts, the
repo's Projects/Operations/Deliverables folders, and what each scheduled run's reader reads.
Writes only under $POS_DATA/projects/work-board/live/ (transcript cache, clears).
Where the repo and the data are, and the person's own names, come from config.py.
"""
import collections
import datetime
import glob
import hashlib
import html as htmllib
import json
import os
import re
import subprocess
import time
import zipfile

import config
import rewrite

# The readers for GitHub, runs and the gallery. The board still builds without them.
try:
    from sources import github as gh_reader
except Exception:   # noqa: BLE001
    gh_reader = None
try:
    from sources import runs as runs_reader
except Exception:   # noqa: BLE001
    runs_reader = None
try:
    from sources import gallery as gallery_reader
except Exception:   # noqa: BLE001
    gallery_reader = None

HOME = config.HOME
REPO = config.REPO
RECORDS = os.path.join(HOME, "Library", "Application Support", "Claude", "claude-code-sessions")
TRANSCRIPTS = os.path.join(HOME, ".claude", "projects")
PERSONAL_FOLDERS = config.PERSONAL_FOLDERS   # folders outside the repo whose subfolders are the person's own projects
POS_DATA = config.POS_DATA
LIVE = config.LIVE

# The app's own unread marks and stopped scheduled runs, in its local storage (read only).
APP_STORAGE = os.path.join(HOME, "Library", "Application Support", "Claude", "Local Storage", "leveldb")

CACHE_VERSION = 5   # bumping it makes every transcript be read again
DAY = 86400 * 1000
WEEK = 7 * DAY
QUICK_MERGE_LINES = 100   # a merge of up to this many lines added plus removed is a Quick yes
STALE_TURN_MS = 30 * 60 * 1000      # a turn with no transcript write for 30 min has stopped
UNASKED_STALE_MS = 2 * WEEK          # a report that only says something waits is held a week, then counts a week
SITTING_MS = 2 * 3600 * 1000         # no longer used for Right now, which is today's work since 04:00
WORKING_ON_MS = 48 * 3600 * 1000

# The names a person gives their own work, the folders under POS_DATA that belong to a unit, and the
# extra words they capitalise all live in their config.json (config.example.json shows the layout).
NAME_OVERRIDES = config.NAMES
POS_DATA_ALIASES = config.DATA_FOLDERS
WORDS = {"ai": "AI", "mcp": "MCP", "it": "IT", "pdf": "PDF", "pos": "POS", "ost": "OST", "ux": "UX",
         "nda": "NDA", "pr": "PR", "ui": "UI", "api": "API", "claude": "Claude", "figma": "Figma", "fathom": "Fathom"}
WORDS.update(config.WORDS)
GENERIC = {"review", "system", "design", "data", "board", "analysis", "product", "session",
           "work", "update", "build", "guide", "report", "research", "project", "pipeline", "weekly"}
GENERIC |= config.GENERIC_WORDS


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
    return hashlib.sha1(sid.encode()).hexdigest()[:10]


def humanize(slug):
    s = re.sub(r"\.(md|html|pdf|pptx|docx|zip)$", "", slug)
    s = re.sub(r"\bfy(\d{2})\b", r"FY\1", s, flags=re.I)   # a fiscal year reads as one word: FY26
    s = re.sub(r"\b(?!FY\d)([A-Za-z]{2})(\d+)\b", r"\1 \2", s)
    words = re.split(r"[-_ ]+", s)
    out = []
    for i, w in enumerate(words):
        if not w:
            continue
        lw = w.lower()
        if lw in WORDS:
            out.append(WORDS[lw])
        elif i == 0:
            out.append(w[:1].upper() + w[1:])
        else:
            out.append(w if w[:1].isupper() and not w.isupper() else w.lower() if w.isalpha() else w)
    return " ".join(out)


# ---------------------------------------------------------------- text cleaning
URL_RE = re.compile(r"https?://[^\s)>\]]+")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)\s]+\)")
PATH_RE = re.compile(r"(?:~|/Users/[^/\s]+|/private/tmp|/tmp)(?:/[^\s`'\"),;]+)+")
UUID_RE = re.compile(r"\b(?:local_)?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
REL_PATH_RE = re.compile(r"(?<![\w/.])(?:[\w.-]+/)+([\w.-]+\.[A-Za-z]{1,5})\b")
HEX_RE = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")
# a long numeric id, such as a version stamp "1796420096-1695": its parenthetical goes whole
NUM_ID_RE = re.compile(r"\s*\([^()]*?\b\d{9,}(?:-\d+)?\b[^()]*\)|\b\d{9,}(?:-\d+)?\b")


def clean(text):
    """Plain text for the board: no links, paths, ids or markdown markers."""
    if not text:
        return ""
    t = text.replace("\u23ce", " ").replace("\n", " ")
    t = MD_LINK_RE.sub(lambda m: m.group(1), t)   # [label](target) reads as its label
    t = URL_RE.sub("the link", t)
    t = PATH_RE.sub(lambda m: os.path.basename(m.group(0).rstrip("/.")) or "a file", t)
    t = REL_PATH_RE.sub(lambda m: m.group(1), t)
    t = UUID_RE.sub("", t)
    t = HEX_RE.sub("", t)
    t = NUM_ID_RE.sub("", t)
    t = re.sub(r"\*\*|__|`", "", t)
    t = re.sub(r"\s+([.,;:])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip()
    return t


def clean_body(text):
    """A rewritten item keeps its paragraphs and bullets; each line is cleaned like any board text."""
    paras = []
    for block in re.split(r"\n\s*\n", (text or "").strip()):
        lines = []
        for line in block.split("\n"):
            m = re.match(r"\s*[-*•]\s+(.*)", line)
            if m and clean(m.group(1)):
                lines.append("- " + clean(m.group(1)))
            elif line.strip() and clean(line):
                lines.append(clean(line))
        if lines:
            paras.append("\n".join(lines))
    return "\n\n".join(paras)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip()]


def first_sentences(text, n=2, limit=420):
    out = " ".join(sentences(text)[:n])
    return out if len(out) <= limit else out[:limit].rsplit(" ", 1)[0] + "…"


# ---------------------------------------------------------------- transcripts
HUMAN_SKIP = re.compile(r"^\s*(\[Request interrupted|<side-sessions-event|<task-notification|Another Claude session)")
SR_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
CTX_RE = re.compile(r"<artifact-view-context.*?</artifact-view-context>", re.S)
BG_START = [re.compile(r"running in background with ID: ([A-Za-z0-9_-]+)"),
            re.compile(r"Monitor started \(task ([A-Za-z0-9_-]+)"),
            re.compile(r"agentId: ([A-Za-z0-9_-]+)")]
TASK_DONE = re.compile(r"<task-id>([A-Za-z0-9_-]+)</task-id>.*?<status>(completed|failed|killed|stopped)</status>", re.S)
LOCAL_OUT_RE = re.compile(r"<(local-command-stdout|local-command-stderr|local-command-caveat|bash-stdout|bash-stderr)>")
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}


def new_tx_state():
    return {"offset": 0, "size": 0, "humans": [], "wraps": [], "decisions": [], "plan": [],
            "files": {}, "pending_q": None, "last": "end", "last_ts": None, "turn_start": None,
            "turn_trigger": None, "bg": {}, "children_started": [], "last_text": "", "own_ts": None, "calls": []}


def _own(st, ts):
    """The last moment of a turn the owner or the session itself started (own_ts). A turn another
    session's notice started (<side-sessions-event>) doesn't move it."""
    if ts and st.get("turn_trigger") != "event":
        st["own_ts"] = ts


def _text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")
    return ""


def _apply_plan(plan, inp):
    if inp.get("items"):
        return [{"content": i.get("content", ""), "status": i.get("status", "pending")} for i in inp["items"]]
    plan = [dict(p) for p in plan]
    if inp.get("advance"):
        cur = next((i for i, p in enumerate(plan) if p["status"] == "in_progress"), None)
        if cur is not None:
            plan[cur]["status"] = "completed"
        nxt = next((i for i, p in enumerate(plan) if p["status"] == "pending"), None)
        if nxt is not None:
            plan[nxt]["status"] = "in_progress"
    for n in inp.get("done") or []:
        if 0 < n <= len(plan):
            plan[n - 1]["status"] = "completed"
    if inp.get("start"):
        n = inp["start"]
        for p in plan:
            if p["status"] == "in_progress":
                p["status"] = "pending"
        if 0 < n <= len(plan):
            plan[n - 1]["status"] = "in_progress"
    return plan


def parse_rows(st, lines):
    for line in lines:
        if line and "<task-notification>" in line and "</task-id>" in line and not line.startswith('{"type":"api-request'):
            # A background job's end. One that lands mid-turn arrives as a queued row, not a user row.
            m_ts = re.search(r'"timestamp":\s*"([^"]+)"', line)
            end_ts = iso_ms(m_ts.group(1)) if m_ts else None
            for m in TASK_DONE.finditer(line):
                job = st["bg"].get(m.group(1))
                if job and not job.get("end"):
                    job["end"] = end_ts or job.get("start")
        if not line or line.startswith('{"type":"api-request') or line.startswith('{"type":"attachment"'):
            continue
        if '"type":"user"' not in line and '"type":"assistant"' not in line and "stop_hook_summary" not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        typ = row.get("type")
        if row.get("isSidechain"):
            continue
        ts = iso_ms(row.get("timestamp"))
        msg = row.get("message") or {}
        content = msg.get("content")
        if typ == "system":
            if row.get("subtype") == "stop_hook_summary":
                st["last"], st["last_ts"] = "end", ts or st["last_ts"]
                _own(st, ts)
            continue
        if typ == "assistant":
            st["last_ts"] = ts or st["last_ts"]
            _own(st, ts)
            st["last"] = "end" if msg.get("stop_reason") == "end_turn" else "busy"
            txt = _text_of(content)
            if txt.strip():
                st["last_text"] = txt[-1500:]
            for c in content if isinstance(content, list) else []:
                if not isinstance(c, dict) or c.get("type") != "tool_use":
                    continue
                name, inp = c.get("name"), c.get("input") or {}
                if name == "mcp__ccd_turn__wrap_up":
                    st["wraps"].append({"ts": ts, "recap": inp.get("recap") or "", "ask": inp.get("ask") or "",
                                        "labels": [a.get("label") or a.get("action") or "" for a in inp.get("actions") or []],
                                        "blocked": bool(inp.get("blocked"))})
                    st["wraps"] = st["wraps"][-12:]
                elif name == "mcp__ccd_turn__update_plan":
                    st["plan"] = _apply_plan(st["plan"], inp)
                elif name == "AskUserQuestion":
                    qs = inp.get("questions") or []
                    if qs:
                        st["pending_q"] = {"id": c.get("id"), "ts": ts, "q": qs[0].get("question", ""),
                                           "labels": [o.get("label", "") for o in qs[0].get("options") or []],
                                           "more": len(qs) - 1}
                elif name in WRITE_TOOLS:
                    p = inp.get("file_path") or inp.get("notebook_path")
                    if p:
                        st["files"][p] = ts or 0
                elif name in ("TaskStop", "KillShell", "KillBash"):
                    job = st["bg"].get(inp.get("task_id") or inp.get("shell_id") or "")
                    if job and not job.get("end"):
                        job["end"] = ts
                elif name == "mcp__ccd_session__start_session":
                    st["children_started"].append({"ts": ts, "title": inp.get("title") or ""})
                    st["children_started"] = st["children_started"][-20:]
                if name in ("Bash", "Monitor"):
                    # what a background job is called on the board: the description the session gave its command
                    st.setdefault("calls", []).append({"id": c.get("id"), "ts": ts, "desc": (inp.get("description") or "")[:200]})
                    st["calls"] = st["calls"][-40:]
            continue
        if typ != "user":
            continue
        st["last_ts"] = ts or st["last_ts"]
        if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
            st["last"] = "busy"
            _own(st, ts)
            for c in content:
                if st["pending_q"] and c.get("tool_use_id") == st["pending_q"]["id"]:
                    st["pending_q"] = None
                body = json.dumps(c.get("content"))[:4000] if not isinstance(c.get("content"), str) else c["content"][:4000]
                call = next((x for x in reversed(st.get("calls") or []) if x["id"] == c.get("tool_use_id")), None)
                for i, rx in enumerate(BG_START):
                    for m in rx.finditer(body):
                        job = st["bg"].setdefault(m.group(1), {"start": ts, "end": None})
                        if i == 2:
                            job["agent"] = True
                        elif call and call["desc"]:
                            job["desc"] = call["desc"]
                        out = re.search(r"(/[^\s\"]*/tasks/%s\.output)" % re.escape(m.group(1)), body)
                        if out:
                            job["out"] = out.group(1)
            continue
        text = _text_of(content)
        if "<task-notification>" in text:
            for m in TASK_DONE.finditer(text):
                st["bg"].setdefault(m.group(1), {"start": ts, "end": None})["end"] = ts
        if len(st["bg"]) > 60:
            st["bg"] = dict(sorted(st["bg"].items(), key=lambda kv: kv[1]["start"] or 0)[-60:])
        if row.get("isMeta") or row.get("isCompactSummary"):
            continue
        plain = CTX_RE.sub("", SR_RE.sub("", text)).strip()
        if plain.startswith("[Request interrupted"):
            st["last"] = "end"
            continue
        if LOCAL_OUT_RE.match(plain):
            continue   # a local command's output: no turn
        origin = (row.get("origin") or {}).get("kind")
        if not plain.startswith("<command-name>"):
            # A slash command run in the app (/autocompact, /context) opens no turn and ends with no
            # stop row; one that does reach the model opens its turn with the reply that follows.
            st["last"] = "busy"
        st["turn_start"] = ts
        if origin == "human":
            st["turn_trigger"] = "human"
            st["humans"].append({"ts": ts, "text": plain[:200]})
            st["humans"] = st["humans"][-40:]
            prev = next((w for w in reversed(st["wraps"]) if w["ask"]), None)
            if prev and plain:
                chosen = next((l for l in prev["labels"] if l and plain.lower().strip(" .!") == l.lower().strip(" .!")), None)
                if chosen:
                    st["decisions"].append({"ts": ts, "ask": prev["ask"], "chose": chosen})
                    st["decisions"] = st["decisions"][-20:]
        elif origin in ("task-notification",) or plain.startswith("<task-notification"):
            st["turn_trigger"] = "task"
        elif plain.startswith("<side-sessions-event"):
            st["turn_trigger"] = "event"
        elif origin == "peer":
            st["turn_trigger"] = "peer"
        else:
            st["turn_trigger"] = "brief" if plain.startswith("Background (from") else (origin or "other")
        _own(st, ts)


class TranscriptCache:
    def __init__(self, path):
        self.path = path
        self.states = {}
        self.where = {}
        try:
            data = json.load(open(path))
            if data.get("version") == CACHE_VERSION:
                self.states = data.get("states", {})
        except (OSError, ValueError):
            pass

    def locate(self, cli_id):
        if not cli_id:
            return None
        hit = self.where.get(cli_id)
        if hit and time.time() - hit[1] < 60 and (not hit[0] or os.path.exists(hit[0])):
            return hit[0]
        # A session that moved folders has a transcript under each; the newest is the live one.
        hits = glob.glob(os.path.join(TRANSCRIPTS, "*", cli_id + ".jsonl"))
        best = max(hits, key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0) if hits else None
        self.where[cli_id] = (best, time.time())
        return best

    def read(self, path):
        try:
            size = os.path.getsize(path)
        except OSError:
            return None
        st = self.states.get(path)
        if st is None or size < st["size"]:
            st = new_tx_state()
        if size > st["offset"]:
            with open(path, "rb") as fh:
                fh.seek(st["offset"])
                chunk = fh.read(size - st["offset"])
            cut = chunk.rfind(b"\n")
            if cut >= 0:
                parse_rows(st, chunk[:cut].decode("utf-8", "replace").split("\n"))
                st["offset"] += cut + 1
        st["size"] = size
        st["mtime"] = int(os.path.getmtime(path) * 1000)
        self.states[path] = st
        return st

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump({"version": CACHE_VERSION, "states": self.states}, fh)
        os.replace(tmp, self.path)


# ---------------------------------------------------------------- the system's units
norm_path = config.norm_path   # any route to the repo, such as a symlink in ~/Documents, read as REPO


def personal_unit(p):
    """A path in one of the person's own folders outside the repo (config personalFolders) as its unit."""
    for d in PERSONAL_FOLDERS:
        if p.startswith(d + "/"):
            e = p[len(d) + 1:].split("/")[0]
            return ("p:dev/" + e) if e else None
    return None


def unit_of_path(p):
    p = norm_path(p or "")
    if p.startswith(REPO + "/Projects/"):
        parts = p[len(REPO) + 10:].split("/")
        if not parts[0] or parts[0].endswith(".zip") or parts[0] == "CLAUDE.md":
            return None
        if len(parts) >= 3 and parts[1] == "initiatives" and parts[2]:
            return "p:%s/%s" % (parts[0], parts[2])
        return "p:" + parts[0]
    if p.startswith(REPO + "/Operations/"):
        parts = p[len(REPO) + 12:].split("/")
        if not parts[0] or parts[0] == "CLAUDE.md":
            return None
        if parts[0] == "design-pipeline" and len(parts) >= 3 and parts[1] == "runs" and parts[2]:
            return "o:design-pipeline/" + parts[2]
        if parts[0] == "design-pipeline" and len(parts) >= 4 and parts[1] == "pipeline" and parts[2] == "runs" and parts[3]:
            return "o:design-pipeline/" + parts[3]
        return "o:" + parts[0]
    if p.startswith(REPO + "/Deliverables/"):
        e = p[len(REPO) + 14:].split("/")[0]
        return ("de:" + e) if e and e != "CLAUDE.md" else None
    mine = personal_unit(p)
    if mine:
        return mine
    if p.startswith(POS_DATA + "/"):
        rest = p[len(POS_DATA) + 1:]
        for k, v in POS_DATA_ALIASES.items():
            if rest == k or rest.startswith(k + "/"):
                return v
        m = re.match(r"projects/([^/]+)", rest)
        if m and os.path.isdir(os.path.join(REPO, "Projects", m.group(1))):
            return "p:" + m.group(1)
    return None


def first_para(path, limit=260):
    try:
        text = open(path, encoding="utf-8", errors="replace").read(6000)
    except OSError:
        return ""
    for block in re.split(r"\n\s*\n", text):
        b = block.strip()
        if not b or b.startswith(("#", ">", "|", "```", "-", "*", "<", "---")):
            continue
        return clean(first_sentences(b, 1, limit))
    return ""


def project_table():
    rows = {}
    try:
        for line in open(os.path.join(REPO, "Projects", "CLAUDE.md"), encoding="utf-8"):
            m = re.match(r"\|\s*`([^`]+)`\s*\|\s*([^|]+)\|\s*([^|]+)\|", line)
            if m:
                rows[m.group(1)] = {"stage": m.group(2).strip(), "purpose": clean(first_sentences(m.group(3).strip(), 1))}
    except OSError:
        pass
    return rows


def deliverable_notes():
    notes = {}
    try:
        for line in open(os.path.join(REPO, "Deliverables", "CLAUDE.md"), encoding="utf-8"):
            m = re.match(r"-\s*`([^`/]+)`\s*-\s*(.+)", line.strip())
            if m:
                notes[m.group(1)] = clean(first_sentences(m.group(2), 1))
    except OSError:
        pass
    return notes


def newest_mtime(path, depth=2):
    """The newest change under path, in milliseconds. The walk stays in seconds and converts once:
    converting at every level made a folder two deep read in nanoseconds."""
    def walk(p, d):
        best = 0
        try:
            best = os.path.getmtime(p)
            if os.path.isdir(p) and d > 0:
                for e in os.scandir(p):
                    if e.name.startswith("."):
                        continue
                    best = max(best, walk(e.path, d - 1))
        except OSError:
            pass
        return best
    return int(walk(path, depth) * 1000)


def scan_units():
    units = {}
    table = project_table()
    pdir = os.path.join(REPO, "Projects")
    for e in sorted(os.scandir(pdir), key=lambda e: e.name.lower()) if os.path.isdir(pdir) else []:
        if not e.is_dir() or e.name.startswith("."):
            continue
        key = "p:" + e.name
        row = table.get(e.name, {})
        units[key] = {"key": key, "kind": "project", "name": NAME_OVERRIDES.get(key, humanize(e.name)),
                      "purpose": row.get("purpose") or first_para(os.path.join(e.path, "CLAUDE.md")),
                      "stage": row.get("stage", ""), "mtime": newest_mtime(os.path.join(e.path, "STATE.md"), 0) or newest_mtime(e.path, 1)}
        init = os.path.join(e.path, "initiatives")
        if os.path.isdir(init):
            for c in sorted(os.scandir(init), key=lambda c: c.name):
                if c.is_dir():
                    ck = "p:%s/%s" % (e.name, c.name)
                    units[ck] = {"key": ck, "kind": "project", "parent": key, "name": humanize(c.name),
                                 "purpose": first_para(os.path.join(c.path, "CLAUDE.md")) or first_para(os.path.join(c.path, "STATE.md")),
                                 "stage": "", "mtime": newest_mtime(os.path.join(c.path, "STATE.md"), 0) or newest_mtime(c.path, 1)}
    odir = os.path.join(REPO, "Operations")
    for e in sorted(os.scandir(odir), key=lambda e: e.name) if os.path.isdir(odir) else []:
        if not e.is_dir() or e.name.startswith("."):
            continue
        key = "o:" + e.name
        units[key] = {"key": key, "kind": "operation", "name": NAME_OVERRIDES.get(key, humanize(e.name)),
                      "purpose": first_para(os.path.join(e.path, "RUNBOOK.md")), "stage": "", "mtime": newest_mtime(e.path, 1)}
        if e.name != "design-pipeline":
            continue
        # Each design pipeline run is a unit of its own, from runs/ or pipeline/runs/, the two folders
        # unit_of_path and sources/runs.py (PIPE_RUNS) read.
        for runs in (os.path.join(e.path, "runs"), os.path.join(e.path, "pipeline", "runs")):
            for r in sorted(os.scandir(runs), key=lambda r: r.name) if os.path.isdir(runs) else []:
                if r.is_dir():
                    rk = "o:%s/%s" % (e.name, r.name)
                    units[rk] = {"key": rk, "kind": "operation", "parent": key,
                                 "name": humanize(re.sub(r"^\d{4}-\d{2}-\d{2}-", "", r.name)) + " run",
                                 "purpose": "", "stage": "", "mtime": newest_mtime(r.path, 2)}
    for d in PERSONAL_FOLDERS:
        if not os.path.isdir(d):
            continue
        for e in os.scandir(d):
            if e.is_dir() and not e.name.startswith("."):
                key = "p:dev/" + e.name
                units[key] = {"key": key, "kind": "project", "name": humanize(e.name), "personal": True,
                              "purpose": first_para(os.path.join(e.path, "CLAUDE.md")) or first_para(os.path.join(e.path, "README.md")),
                              "stage": "", "mtime": newest_mtime(e.path, 1), "needsSessions": True}
    return units


def deliverable_entries():
    ddir = os.path.join(REPO, "Deliverables")
    out = {}
    for e in os.scandir(ddir) if os.path.isdir(ddir) else []:
        if e.name.startswith(".") or e.name == "CLAUDE.md":
            continue
        out[e.name] = {"name": e.name, "dir": e.is_dir(), "mtime": newest_mtime(e.path, 2)}
    return out


GENERIC_TITLES = {"powerpoint presentation", "presentation", "document", "untitled", "index", "slide 1", "title"}
DOC_RANK = {".md": 0, ".html": 1, ".htm": 1, ".pptx": 2, ".docx": 3, ".pdf": 4}


def _xml_texts(z, name, limit=12):
    try:
        x = z.read(name).decode("utf-8", "replace")
    except KeyError:
        return []
    out = []
    for para in re.findall(r"<a:p>.*?</a:p>|<w:p[ >].*?</w:p>", x, re.S):
        t = "".join(re.findall(r"<(?:a|w):t[^>]*>([^<]*)</(?:a|w):t>", para)).strip()
        if t:
            out.append(htmllib.unescape(t))
        if len(out) >= limit:
            break
    return out


BYLINE = re.compile(r"^(prepared|written|drafted|created|updated|last updated|date|version|draft|author|owner|status|by)\b|^\W*\d{4}-\d\d-\d\d", re.I)


def good_line(texts):
    """The first sentence that says what a thing is: at least eight words, not a byline or a date."""
    for t in texts:
        for snt in sentences(re.sub(r"\s+", " ", t or "")):
            if len(snt.split()) >= 8 and not BYLINE.search(snt) and sum(c.isdigit() for c in snt) < len(snt) / 3:
                return snt
    return ""


def _md_paras(path):
    try:
        text = open(path, encoding="utf-8", errors="replace").read(12000)
    except OSError:
        return []
    return [b.strip() for b in re.split(r"\n\s*\n", text)
            if b.strip() and not b.strip().startswith(("#", ">", "|", "```", "<", "---", "!["))]


def _pptx_title(z):
    """A deck's first slide: the text in its title box, and its subtitle or body."""
    try:
        x = z.read("ppt/slides/slide1.xml").decode("utf-8", "replace")
    except KeyError:
        return "", []
    title, rest = "", []
    for shape in re.findall(r"<p:sp>.*?</p:sp>", x, re.S):
        texts = ["".join(re.findall(r"<a:t>([^<]*)</a:t>", para)).strip() for para in re.findall(r"<a:p>.*?</a:p>", shape, re.S)]
        texts = [htmllib.unescape(t) for t in texts if t]
        if not texts:
            continue
        if re.search(r'<p:ph[^>]*type="(title|ctrTitle)"', shape) and not title:
            title = " ".join(texts)
        else:
            rest.extend(texts)
    if not title:   # a deck built without a title box: its first short line that isn't a kicker or byline
        for t in rest:
            if 2 <= len(t.split()) <= 14 and not BYLINE.search(t) and not t.isupper():
                title = t
                break
    return title, [t for t in rest if t != title]


def doc_identity(path):
    """(title, what it is) from a document's own content: its heading and first paragraph, a page's
    title and description, a deck's first slide, or a Word file's opening lines. Empty when unreadable."""
    ext = os.path.splitext(path)[1].lower()
    title, what = "", ""
    try:
        if ext == ".md":
            title = doc_title(path) or ""
            what = good_line(_md_paras(path))
        elif ext in (".html", ".htm"):
            title = doc_title(path) or ""
            head = open(path, encoding="utf-8", errors="replace").read(60000)
            m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)', head, re.I)
            paras = [m.group(1)] if m else []
            paras += [htmllib.unescape(re.sub(r"<[^>]+>", "", x)) for x in re.findall(r"<p[^>]*>(.*?)</p>", head, re.S | re.I)]
            what = good_line(paras)
        elif ext in (".pptx", ".docx"):
            with zipfile.ZipFile(path) as z:
                if ext == ".pptx":
                    first, texts = _pptx_title(z)
                else:
                    texts = _xml_texts(z, "word/document.xml", 30)
                    first = texts[0] if texts else ""
                core = z.read("docProps/core.xml").decode("utf-8", "replace") if "docProps/core.xml" in z.namelist() else ""
            m = re.search(r"<dc:title>([^<]*)</dc:title>", core)
            meta = htmllib.unescape(m.group(1)).strip() if m else ""
            title = meta if meta and meta.lower() not in GENERIC_TITLES else first
            what = good_line([t for t in texts if t != title])
        elif ext == ".pdf":
            head = open(path, "rb").read(400000).decode("latin-1", "replace")
            m = re.search(r"/Title\s*\(([^)]{3,200})\)", head)
            title = m.group(1) if m else ""
    except (OSError, zipfile.BadZipFile, ValueError):
        return "", ""
    title = clean(title).strip(" -")
    if title.lower() in GENERIC_TITLES:
        title = ""
    return title, clean(what[:260]) if what else ""


def deliverable_identity(entries):
    """The best (title, what) across a deliverable's entries: its main document first."""
    cands = []
    for e in entries:
        p = os.path.join(REPO, "Deliverables", e)
        files = [p] if os.path.isfile(p) else []
        if os.path.isdir(p):
            try:
                files = [os.path.join(p, f) for f in os.listdir(p) if not f.startswith(".")]
            except OSError:
                files = []
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            base = os.path.basename(f).lower()
            if ext not in DOC_RANK or base in RECORD_NAMES or re.search(r"(^|[-_ ])(notes?|edit|draft|build)([-_ .]|$)", base):
                continue
            try:
                size = os.path.getsize(f)
            except OSError:
                continue
            cands.append((DOC_RANK[ext] + (0.5 if base.startswith("readme") else 0), os.path.basename(f) != "index.html", -size, f))
    title, what = "", ""
    for *_, f in sorted(cands):
        t, w = doc_identity(f)
        title = title or t
        what = what or w
        if title and what:
            break
    return title, what


NOT_DONE = re.compile(r"\b(not (yet )?(done|built|verified|checked|tested|committed|pushed|sent|published|started|reviewed|merged|run)|"
                      r"isn't|aren't|hasn't|haven't|still (needs?|waits?|to|open)|nothing (is |was )?(committed|pushed|sent|published|built)|"
                      r"remain(s|ing)?|left to|pending|unverified|untested)\b", re.I)


def not_done(recaps, limit=3):
    """What a deliverable's sessions said they left undone, newest first."""
    out = []
    for r in recaps:
        for snt in sentences(r):
            if NOT_DONE.search(snt) and snt not in out:
                out.append(snt)
            if len(out) >= limit:
                return out
    return out


def stem_of(name):
    s = name.lower()
    s = re.sub(r"\.(zip|pdf|md|pptx|html|docx|json|csv)$", "", s)
    s = re.sub(r"\.(zip|pdf|md|pptx|html|docx)$", "", s)
    s = re.sub(r"( \d+|-fr|-en|-branded)$", "", s)
    return s


# ---------------------------------------------------------------- outputs
OUT_TYPES = {".md": "Document", ".docx": "Document", ".doc": "Document", ".rtf": "Document",
             ".html": "Page", ".htm": "Page", ".pptx": "Deck", ".key": "Deck", ".pdf": "PDF",
             ".xlsx": "Spreadsheet", ".xls": "Spreadsheet", ".csv": "Spreadsheet", ".numbers": "Spreadsheet",
             ".png": "Image", ".jpg": "Image", ".jpeg": "Image", ".gif": "Image", ".svg": "Image", ".webp": "Image"}
RECORD_NAMES = {"state.md", "claude.md", "runbook.md", "memory.md", "agents.md"}
SKIP_PARTS = {".claude", ".git", ".githooks", "node_modules", "__pycache__", "app", "src", "scripts", "lib", "hooks",
              "tests", "test", "dist", "build", "state", "data", "cache", "logs", "live"}
SKIP_PREFIXES = ("/tmp/", "/private/", "/var/", os.path.join(HOME, "Library") + "/", os.path.join(HOME, ".claude") + "/",
                 os.path.join(HOME, ".local") + "/")
_TITLES = {}


def output_kind(path):
    """The kind of output a written file is, or None for records, code, settings and scratch files."""
    p = norm_path(path or "")
    if not p.startswith("/") or p.startswith(SKIP_PREFIXES):
        return None
    base = os.path.basename(p)
    low = base.lower()
    kind = OUT_TYPES.get(os.path.splitext(low)[1])
    if not kind or low in RECORD_NAMES or base.startswith(".") or ".template." in low:
        return None
    folders = {x.lower() for x in p.split("/")[:-1]}
    if folders & SKIP_PARTS or any(x.startswith("backup") for x in folders):
        return None
    return kind


def doc_title(path):
    """A readable title from the file itself: its first heading, or its page title."""
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return None
    hit = _TITLES.get(path)
    if hit and hit[0] == mt:
        return hit[1]
    ext = os.path.splitext(path)[1].lower()
    title = ""
    try:
        if ext == ".md":
            head = open(path, encoding="utf-8", errors="replace").read(5000)
            m = re.search(r"^#{1,2}\s+(.+)$", head, re.M)
            title = m.group(1) if m else ""
        elif ext in (".html", ".htm"):
            head = open(path, encoding="utf-8", errors="replace").read(30000)
            m = re.search(r"<title[^>]*>(.*?)</title>", head, re.S | re.I)
            title = re.sub(r"<[^>]+>", "", m.group(1)) if m else ""
            if not title.strip() or title.strip().lower() in ("document", "untitled", "index"):
                m = re.search(r"<h1[^>]*>(.*?)</h1>", head, re.S | re.I)
                title = re.sub(r"<[^>]+>", "", m.group(1)) if m else ""
    except OSError:
        title = ""
    title = clean(htmllib.unescape(title or "")).strip(" #:")[:110]
    if not title:
        title = humanize(os.path.splitext(os.path.basename(path))[0])
    _TITLES[path] = (mt, title)
    return title


# ---------------------------------------------------------------- assets
# An asset is something a session produced for the work: artifacts or other materials it has produced.
# A working file is what it wrote on the way: briefs, prompts, notes, check results, logs, data files,
# pictures for a deck, and older versions of the same file. A deliverable is always an asset.
WORKING_PARTS = {"_notes", "notes", "_brief", "_briefs", "briefs", "prompts", "checks", "probes", "evals", "runs",
                 "logs", "scratch", "sandbox", "tmp", "temp", "_feedback", "grades", "backup",
                 "backups", "old", "archive", "fixtures", "debug"}
IMAGE_PARTS = {"img", "images", "image", "screenshots", "figures", "static", "assets", "media", "png"}
WORKING_NAME_RE = re.compile(r"(?:^|[-_ .])(brief|briefs|prompt|prompts|next-session|handover|hand-over|notes?|checks?|probes?|"
                             r"run-log|log|results?|recheck|re-check|acceptance|questions|build-status|status|scratch|todo|"
                             r"trace|for-step(?:-\d+)?|verdicts?|grades|reasons|fixtures?|debug)(?=$|[-_ .])")
VERSION_RE = re.compile(r"\d{4}-?\d\d-?\d\d|(?:^|[-_ ])(?:v|ver|version|rev|r)[-_ ]?\d+(?=$|[-_ ])|(?:^|[-_ ])(?:final|draft|copy|old|new|latest)(?=$|[-_ ])"
                        r"|\s\(?\d+\)?$")


def asset_label(text):
    """An asset's name for the board: file names said as what they are, no paths, ids or codes."""
    t = _scrub(clean(text or ""))
    t = CODE_RE.sub("", REPO_RE.sub("the repository", t))
    return _tidy_line(t, 140) or "Untitled"


def version_key(path):
    """Files that are versions of one another share this: same folder, same name once dates, version
    numbers and copy marks are taken out ("acceptance-2026-03-01-v8" and "acceptance-2026-02-28")."""
    base = os.path.basename(path).lower()
    stem, ext = os.path.splitext(base)
    stem = stem.split(".")[0] or stem               # "showcase en.pre close" is a version of "showcase en"
    stem = VERSION_RE.sub(" ", stem)
    stem = re.sub(r"[-_ ]+", " ", stem).strip()
    return (os.path.dirname(path), stem, OUT_TYPES.get(ext, ext))


_ONLY_IMAGES = {}


def _only_images(folder):
    """Whether a folder's outputs are all pictures (kept by the folder's change time)."""
    try:
        mt = os.path.getmtime(folder)
    except OSError:
        return False
    hit = _ONLY_IMAGES.get(folder)
    if hit and hit[0] == mt:
        return hit[1]
    kinds = {OUT_TYPES.get(os.path.splitext(n)[1].lower()) for n in os.listdir(folder) if not n.startswith(".")} - {None}
    val = kinds == {"Image"}
    _ONLY_IMAGES[folder] = (mt, val)
    return val


def file_is_asset(path, kind):
    """Whether a written file is an asset (True) or a working file (False), before versions are folded."""
    p = norm_path(path)
    parts = [x.lower() for x in p.split("/")[:-1]]
    in_deliverables = p.startswith(REPO + "/Deliverables/")
    if kind == "Image":   # the deliverable is the pictures themselves, not slides beside a deck
        return in_deliverables and not set(parts) & IMAGE_PARTS and _only_images(os.path.dirname(p))
    if os.path.splitext(p)[1].lower() == ".csv":
        return in_deliverables
    if in_deliverables:
        return True
    if set(parts) & WORKING_PARTS or any(x.endswith("-grades") for x in parts):
        return False
    stem = os.path.splitext(os.path.basename(p))[0].lower()
    if "release-notes" in stem or "release notes" in stem:
        return True
    return not WORKING_NAME_RE.search(stem)


_PR_TITLES = {"at": 0, "repo": None, "titles": {}}


def pr_titles():
    """This repository's GitHub name and its pull request titles, from its own history, where each merge
    ends "(#N)"; read at most every ten minutes. Records hold a pull request's number but not its title."""
    if time.time() - _PR_TITLES["at"] < 600:
        return _PR_TITLES["repo"], _PR_TITLES["titles"]
    repo, titles = None, {}
    try:
        r = subprocess.run(["git", "-C", REPO, "remote", "get-url", "origin"], capture_output=True, text=True, timeout=5)
        m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?\s*$", r.stdout)
        repo = m.group(1) if m else None
        r = subprocess.run(["git", "-C", REPO, "log", "--format=%s", "-n", "600", "main"], capture_output=True, text=True, timeout=5)
        for line in r.stdout.split("\n"):
            m = re.match(r"(.*?)\s*\(#(\d+)\)\s*$", line)
            if m and int(m.group(2)) not in titles:
                titles[int(m.group(2))] = m.group(1)
    except (OSError, subprocess.SubprocessError):
        pass
    _PR_TITLES.update(at=time.time(), repo=repo, titles=titles)
    return repo, titles


TITLE_STOP = {"the", "and", "for", "with", "from", "des", "les", "untitled", "three", "two", "new", "your", "our", "its",
              "what", "how", "draft", "v2"}


def title_tokens(t):
    """A title's words, for placing an artifact no session record names ("else by title")."""
    t = re.sub(r"['’]", "", (t or "").lower())
    return {w for w in re.findall(r"[a-z0-9à-ÿ]+", t) if len(w) >= 3 and w not in TITLE_STOP and not re.fullmatch(r"(19|20)\d\d", w)}


def title_match(title, texts):
    """How well an artifact's title matches a unit, from the unit's name and its sessions' titles: the
    share of the title's words found in the best of them, or of that name's words found in the title
    ("Pricing Page" in "Pricing Page Test Results"), counted only when at least two words match
    and one of them is not a generic word like "board" or "review". A generic word weighs half."""
    a = title_tokens(title)
    if not a:
        return 0.0

    def weight(ws):
        return sum(0.5 if w in GENERIC else 1.0 for w in ws)
    best = 0.0
    for t in texts:
        b = title_tokens(t)
        both = a & b
        if len(both) < min(2, len(a)) or not (both - GENERIC):
            continue
        best = max(best, weight(both) / weight(a), weight(both) / weight(b) if len(b) >= 2 else 0.0)
    return best


_CTX = {}


def turn_context(path, limit=7000):
    """What the session said in its last turn: the context a question like "the list above" points at."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return ""
    hit = _CTX.get(path)
    if hit and hit[0] == size:
        return hit[1]
    try:
        with open(path, "rb") as fh:
            fh.seek(max(0, size - 800000))
            chunk = fh.read().decode("utf-8", "replace")
    except OSError:
        return ""
    texts = []
    for line in chunk.split("\n"):
        if '"type":"assistant"' not in line and '"type":"user"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("isSidechain"):
            continue
        content = (row.get("message") or {}).get("content")
        if row.get("type") == "user":
            if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
                continue
            if row.get("isMeta"):
                continue
            texts = []
            continue
        t = _text_of(content)
        if t.strip():
            texts.append(t.strip())
    out = "\n\n".join(texts)
    out = out[-limit:]
    _CTX[path] = (size, out)
    return out


def similar(a, b):
    stop = {"the", "and", "for", "you", "your", "this", "that", "with", "now", "should", "want", "would", "what",
            "whether", "from", "into", "are", "was", "has", "have", "say", "its", "it's", "them", "then"}
    wa = {w for w in re.findall(r"[a-z0-9']{3,}", (a or "").lower()) if w not in stop}
    wb = {w for w in re.findall(r"[a-z0-9']{3,}", (b or "").lower()) if w not in stop}
    if not wa or not wb:
        return 0.0
    return max(len(wa & wb) / len(wa | wb), len(wa & wb) / min(len(wa), len(wb)) - 0.25)


# ---------------------------------------------------------------- waiting items
STEP_RE = re.compile(r"\b(sign in|log in|login|re-?auth\w*|merge|install|in a terminal|paste (it|this|them)? ?into|upload|"
                     r"publish it yourself|forward it|share it with|run it yourself)\b", re.I)
REVIEW_RE = re.compile(r"(^\s*(review|grade|read|look (at|over|through)|check|mark|go through|walk through|try)\b)|"
                       r"\b(your review|your grades|pass(es)? your review|for your review|grade the|mark the|review the|"
                       r"check the result|read the|look at the)\b", re.I)
OFFER_RE = re.compile(r"^\s*(should i|shall i|want me to|do you want me|can i|may i)\b", re.I)


def kind_of(text, labels, status):
    t = text or ""
    if OFFER_RE.search(t):
        return "decide"
    if STEP_RE.search(t):
        return "step"
    if REVIEW_RE.search(t):
        return "review"
    if not labels and status == "review_ready":
        return "review"
    return "decide"


POINTER_RE = re.compile(r"\bthe ([^.,;]{2,70}?) session\b", re.I)
START_ASK_RE = re.compile(r"\b(start|open|kick off|launch|spin up)\b.*\bsession\b", re.I)
URL_TAIL_RE = re.compile(r"\s*\b(?:at|here|in|on|from)?\s*https?://[^\s)>\]]+", re.I)


def kind_of(text, labels, status):
    t = text or ""
    if STEP_RE.search(t) and not (labels and t.rstrip().endswith("?") and not re.search(r"\bmerge\b", t, re.I)):
        return "step"
    if REVIEW_RE.search(t) and not (labels and re.match(r"^(should|shall|do you want|want)\b", t, re.I)):
        return "review"
    if not labels and status == "review_ready":
        return "review"
    return "decide"


def option_label(l):
    return {"commit": "Commit it", "create_pr": "Open a pull request", "merge": "Merge it", "verify": "Check it in the app",
            "fix_ci": "Fix the checks", "address_comments": "Answer the review comments",
            "resolve_conflicts": "Resolve the conflicts", "archive": "Archive the session",
            "new_session": "Start a new session"}.get(l, l)


def title_words(t):
    return set(re.findall(r"[a-z0-9]+", (t or "").lower())) - {"the", "a", "and", "of", "for", "to", "in", "on"}


class CARD_TEXT:
    """The text helpers an operation's run reader may use for its card's words (sources/runs.py, card)."""
    clean = staticmethod(lambda t: clean(t))
    sentences = staticmethod(lambda t: sentences(t))


# ---------------------------------------------------------------- what the app itself marks
_UNREAD = {"key": None, "val": None}
_TABLES = {}
UNREAD_KEY = b"epitaxy-unread-v1"
UNREAD_FULL_KEY = b"_https://claude.ai\x00\x01" + UNREAD_KEY


def _leveldb_log_records(data):
    """The logical records of a LevelDB write-ahead log: 32 KB blocks, each record split into
    pieces with a 7-byte header (checksum, length, type: 1 whole, 2 first, 3 middle, 4 last)."""
    out, buf, pos = [], b"", 0
    while pos + 7 <= len(data):
        block_left = 32768 - pos % 32768
        if block_left < 7:
            pos += block_left
            continue
        n = data[pos + 4] | (data[pos + 5] << 8)
        typ = data[pos + 6]
        piece = data[pos + 7:pos + 7 + n]
        pos += 7 + n
        if typ == 1:
            out.append(piece)
        elif typ == 2:
            buf = piece
        elif typ == 3:
            buf += piece
        elif typ == 4:
            out.append(buf + piece)
            buf = b""
        elif typ == 0 and n == 0:
            pos += 32768 - pos % 32768 if pos % 32768 else 0
    return out


def _varint(b, p):
    n = shift = 0
    while True:
        c = b[p]
        p += 1
        n |= (c & 0x7F) << shift
        if c < 0x80:
            return n, p
        shift += 7


def _snappy(b):
    """Snappy block decompression (the format LevelDB compresses table blocks with)."""
    _, p = _varint(b, 0)
    out = bytearray()
    while p < len(b):
        tag = b[p]
        p += 1
        t = tag & 3
        if t == 0:
            n = tag >> 2
            if n >= 60:
                k = n - 59
                n = int.from_bytes(b[p:p + k], "little")
                p += k
            n += 1
            out += b[p:p + n]
            p += n
            continue
        if t == 1:
            n, off = ((tag >> 2) & 7) + 4, ((tag >> 5) << 8) | b[p]
            p += 1
        elif t == 2:
            n, off = (tag >> 2) + 1, int.from_bytes(b[p:p + 2], "little")
            p += 2
        else:
            n, off = (tag >> 2) + 1, int.from_bytes(b[p:p + 4], "little")
            p += 4
        for _ in range(n):
            out.append(out[-off])
    return bytes(out)


def _block_entries(raw):
    """(key, value) pairs of one LevelDB table block, its prefix-shared keys made whole."""
    nr = int.from_bytes(raw[-4:], "little")
    end = len(raw) - 4 - 4 * nr
    p, prev, out = 0, b"", []
    while p < end:
        shared, p = _varint(raw, p)
        own, p = _varint(raw, p)
        vlen, p = _varint(raw, p)
        k = prev[:shared] + raw[p:p + own]
        p += own
        out.append((k, raw[p:p + vlen]))
        p += vlen
        prev = k
    return out


def _table_values(path, want):
    """Every (sequence, value) for the user key want, from one LevelDB table file. The index's
    separators let it read only the block or two that can hold the key."""
    data = open(path, "rb").read()
    if len(data) < 48:
        return []

    def block(off, size):
        raw = data[off:off + size]
        return _snappy(raw) if data[off + size] == 1 else raw
    foot = data[-48:]
    _, p = _varint(foot, 0)
    _, p = _varint(foot, p)
    ioff, p = _varint(foot, p)
    isz, p = _varint(foot, p)
    out = []
    for sep, handle in _block_entries(block(ioff, isz)):
        off, q = _varint(handle, 0)
        size, _ = _varint(handle, q)
        if sep[:-8] < want:
            continue   # this block ends before the key
        for k, v in _block_entries(block(off, size)):
            if k[:-8] == want and k[-8] == 1:
                out.append((int.from_bytes(k[-8:], "little") >> 8, v))
        if sep[:-8] > want:
            break
    return out


def _parse_unread(raw):
    j = raw.find(b'{"state"')
    if j < 0:
        return None
    try:
        st = json.loads(raw[j:].decode("utf-8", "replace").rstrip("\x00"))["state"]
    except (ValueError, KeyError, TypeError):
        try:   # the value may carry trailing bytes: cut at the matching brace
            depth, k = 0, j
            while k < len(raw):
                depth += {0x7B: 1, 0x7D: -1}.get(raw[k], 0)
                if depth == 0:
                    break
                k += 1
            st = json.loads(raw[j:k + 1].decode("utf-8"))["state"]
        except (ValueError, KeyError, TypeError):
            return None
    return {"unread": set(st.get("unreadIds") or []) | set(st.get("explicitUnreadIds") or []),
            "stopped": {r.get("sessionId") for r in st.get("stoppedRuns") or [] if isinstance(r, dict) and r.get("sessionId")}}


def app_unread():
    """The app's own unread sessions and stopped scheduled runs, as its sidebar shows them:
    {"unread": set of session ids, "stopped": set of session ids}, or None when unreadable.
    The newest write of the key in its local storage: the write-ahead log first, then the table
    files by sequence number. The app owns these files; this only reads them."""
    try:
        files = sorted(glob.glob(os.path.join(APP_STORAGE, "*.log")) + glob.glob(os.path.join(APP_STORAGE, "*.ldb")))
        key = tuple((p, os.path.getsize(p), os.path.getmtime(p)) for p in files)
    except OSError:
        return None
    if _UNREAD["key"] == key:
        return _UNREAD["val"]
    best = (-1, None)
    for p in files:
        try:
            if p.endswith(".log"):
                for rec in _leveldb_log_records(open(p, "rb").read()):
                    if UNREAD_KEY not in rec or len(rec) < 12:
                        continue
                    # a write batch: sequence, count, then (type, key, value) entries in order
                    seq, q = int.from_bytes(rec[:8], "little"), 12
                    for i in range(int.from_bytes(rec[8:12], "little")):
                        typ = rec[q]
                        klen, q = _varint(rec, q + 1)
                        k = rec[q:q + klen]
                        q += klen
                        v = b""
                        if typ == 1:
                            vlen, q = _varint(rec, q)
                            v = rec[q:q + vlen]
                            q += vlen
                        if k.endswith(UNREAD_KEY) and typ == 1 and seq + i > best[0]:
                            best = (seq + i, v)
            else:
                # a table file never changes once written, so each is read once
                fk = (os.path.getsize(p), os.path.getmtime(p))
                hit = _TABLES.get(p)
                if not hit or hit[0] != fk:
                    hit = (fk, _table_values(p, UNREAD_FULL_KEY))
                    _TABLES[p] = hit
                for seq, v in hit[1]:
                    if seq > best[0]:
                        best = (seq, v)
        except (OSError, IndexError, ValueError):
            continue
    for gone in set(_TABLES) - set(files):
        _TABLES.pop(gone, None)
    val = _parse_unread(best[1]) if best[1] else None
    _UNREAD["key"], _UNREAD["val"] = key, val
    return val


def ago(ms):
    m = int(ms / 60000)
    if m < 90:
        return "%d minutes" % max(m, 1)
    h = m // 60
    if h < 36:
        return "%d hours" % h
    return "%d days" % (h // 24)


_LSOF = {"at": 0.0, "files": (), "open": set()}


def files_held_open(paths):
    """Which of these files a live process holds open, from lsof, cached 20 s (it takes about 0.4 s)."""
    paths = tuple(sorted(set(p for p in paths if p and os.path.exists(p))))
    if not paths:
        return set()
    if paths == _LSOF["files"] and time.time() - _LSOF["at"] < 20:
        return _LSOF["open"]
    try:
        r = subprocess.run(["lsof", "-n", "-P", "-O", "-Fn", "--"] + list(paths), capture_output=True, text=True, timeout=5)
        held = {ln[1:] for ln in r.stdout.splitlines() if ln.startswith("n")}
    except (OSError, subprocess.SubprocessError):
        held = set()
    _LSOF.update(at=time.time(), files=paths, open=held)
    return held


def bg_running(tx, now):
    """Background jobs that can be confirmed running: started in the last 12 hours, no end recorded,
    and a live process still holding the job's output file open. One that can't be confirmed isn't counted."""
    cands = {k: v for k, v in (tx.get("bg") or {}).items()
             if not v.get("end") and v.get("start") and now - v["start"] < 12 * 3600 * 1000 and v.get("out")}
    if not cands:
        return []
    held = files_held_open(v["out"] for v in cands.values())
    return [k for k, v in cands.items() if v["out"] in held or os.path.realpath(v["out"]) in held]


def stall_of(r, tx, now, bg_open, unread):
    """Why a session stopped without finishing its turn, in the owner's words, and when; None if it didn't."""
    edge = r.get("lastTurnEdgeAt") or 0
    in_turn = tx.get("last") == "busy"
    tx_at = tx.get("mtime") or 0
    if in_turn:
        if now - tx_at < STALE_TURN_MS or bg_open:
            return None
        return {"reason": "Went silent mid-turn %s ago with nothing running" % ago(now - tx_at), "at": tx_at, "silent": True}
    crash = next((c for c in reversed(r.get("queryCrashes") or []) if (c.get("at") or 0) >= edge - 10000), None)
    stopped_run = unread is not None and r.get("sessionId") in unread["stopped"]
    if not (crash or r.get("lastTurnCutShort") or r.get("lastTurnStopped") or stopped_run):
        return None
    msg = ((crash or {}).get("errorMessage") or "").lower()
    if crash and crash.get("errorCategory") == "unanswered_ask":
        tool = (r.get("unansweredAsk") or {}).get("toolName") or ""
        what = "run a command" if tool in ("Bash", "") else "use %s" % ("a tool" if tool.startswith("mcp__") else tool)
        reason = "Stopped when nobody answered its request to %s" % what
    elif re.search(r"usage limit|rate limit|hit your", msg):
        reason = "Hit the usage limit"
    elif crash:
        reason = "Stopped on an error"
    elif r.get("lastTurnStopped"):
        reason = "You stopped it mid-turn"
    else:
        reason = "Its turn was cut short before it finished"
    return {"reason": reason, "at": (crash or {}).get("at") or edge, "silent": False}


# ---------------------------------------------------------------- background jobs, from processes
# The Claude app tags each session's process with CLAUDE_CODE_HOST_SESSION_ID=local_<id>, and everything it
# starts inherits the tag, detached or not. A session whose turn has ended waits on a background job while
#   - a shell under its own process still runs a background command or Monitor its transcript started and
#     hasn't logged the end of (the app lists these under Background tasks), or
#   - a process group one of its commands left behind (nohup ... &) still runs after that command's shell
#     exited, now under launchd.
# Neither counts if a process in it listens on a TCP port (a server), nor does a program leading its own group
# (an app opened from a session): those are meant to stay up. macOS hides the environment of its own programs
# (zsh, sleep), so a group is tied to a session by any member whose tag shows, and remembered while it lives.
PROC_TTL_S = 10
JOB_MAX_MS = 12 * 3600 * 1000
TAG_RE = re.compile(r"\bCLAUDE_CODE_HOST_SESSION_ID=(local_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")
SHELLS = {"zsh", "bash", "sh", "dash", "fish"}
_PROCS = {"at": 0.0, "jobs": {}, "groups": {}}


def _ps(args):
    try:
        r = subprocess.run(["ps"] + args, capture_output=True, text=True, timeout=5)
        return r.stdout.splitlines() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _lstart_ms(fields):
    try:
        return int(time.mktime(time.strptime(" ".join(fields), "%a %b %d %H:%M:%S %Y")) * 1000)
    except ValueError:
        return None


def _job_name(cmd):
    """A detached job's name from its oldest process: the script it runs, else the program."""
    for part in cmd.split()[1:]:
        if re.search(r"\.(sh|py|js|mjs|rb|command)$", part):
            return os.path.basename(part)
    return os.path.basename(cmd.split()[0]) if cmd.split() else "A program"


def session_jobs():
    """{session id: {"tasks": [start ms of each shell under its own process that serves no port],
    "detached": [{"start", "name"}]}}, read at most every PROC_TTL_S seconds; the last read stands if ps fails."""
    if time.time() - _PROCS["at"] < PROC_TTL_S:
        return _PROCS["jobs"]
    rows, envs = _ps(["-Ao", "pid=,ppid=,pgid=,lstart=,command="]), _ps(["-wwAE", "-o", "pid=,command="])
    if rows is None or envs is None:
        return _PROCS["jobs"]
    P = {}
    for ln in rows:
        f = ln.split(None, 8)
        if len(f) < 9 or not (f[0].isdigit() and f[1].isdigit() and f[2].isdigit()):
            continue
        P[int(f[0])] = {"ppid": int(f[1]), "pgid": int(f[2]), "start": _lstart_ms(f[3:8]), "cmd": f[8]}
    tag = {}
    for ln in envs:
        m = TAG_RE.search(ln)
        head = ln.split(None, 1)
        if m and head and head[0].isdigit() and int(head[0]) in P:
            tag[int(head[0])] = m.group(1)
    try:
        r = subprocess.run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fp"], capture_output=True, text=True, timeout=5)
        listen = {int(x[1:]) for x in r.stdout.splitlines() if x.startswith("p") and x[1:].isdigit()}
    except (OSError, subprocess.SubprocessError):
        listen = set()
    kids, groups = collections.defaultdict(list), collections.defaultdict(set)
    for pid, q in P.items():
        kids[q["ppid"]].append(pid)
        groups[q["pgid"]].add(pid)

    def tree(root):
        out, todo = {root}, [root]
        while todo:
            for k in kids.get(todo.pop(), ()):
                if k not in out:
                    out.add(k)
                    todo.append(k)
        return out

    # each session's own process: the tagged claude the app's launcher started
    main = {}
    for pid, sid in tag.items():
        par = P.get(P[pid]["ppid"]) or {}
        if "/Helpers/disclaimer" in par.get("cmd", "") and "claude" in P[pid]["cmd"]:
            if sid not in main or (P[pid]["start"] or 0) > (P[main[sid]]["start"] or 0):
                main[sid] = pid
    jobs = collections.defaultdict(lambda: {"tasks": [], "detached": []})
    in_main = set()
    for sid, m in main.items():
        in_main |= tree(m) | {P[m]["ppid"]}
        for k in kids.get(m, ()):
            if os.path.basename(P[k]["cmd"].split()[0]) in SHELLS and not tree(k) & listen:
                jobs[sid]["tasks"].append(P[k]["start"])
    # process groups left behind: a tagged member outside every session's own tree, the group's leader gone
    found = {}
    for pid, sid in tag.items():
        g = P[pid]["pgid"]
        if pid not in in_main and g not in P:
            found.setdefault(g, sid)
    for g, sid in list(_PROCS["groups"].items()):
        if g in groups and g not in P:
            found.setdefault(g, sid)
    _PROCS["groups"] = {}
    for g, sid in found.items():
        members = groups.get(g) or set()
        if not members or members & listen or members & in_main:
            continue
        _PROCS["groups"][g] = sid
        oldest = min(members, key=lambda x: P[x]["start"] or 0)
        jobs[sid]["detached"].append({"start": P[oldest]["start"], "name": _job_name(P[oldest]["cmd"])})
    _PROCS.update(at=time.time(), jobs=dict(jobs))
    return _PROCS["jobs"]


def _job_words(desc):
    """A command's description as the job's name: "Start the weekly run in the background" reads "Weekly run"."""
    d = re.sub(r"^(re-?)?(start|run|launch|kick off|begin|watch for|wait for)s?\s+(the\s+|a\s+)?", "", (desc or "").strip(), flags=re.I)
    d = re.sub(r"\s+(in the background|detached|\(detached\)|in background)\.?$", "", d, flags=re.I).strip(" .")
    return d[:1].upper() + d[1:] if d else ""


def jobs_of(sid, txs, now, quiet):
    """[{task, startedAt, detached}] for the background jobs a session waits on, oldest first. A shell under
    its own process counts only once its thread is quiet (mid-turn it is the command running) and only when
    it started within a minute of a background command or Monitor the transcript hasn't logged the end of."""
    pj = session_jobs().get(sid)
    if not pj:
        return []
    out = []
    if quiet and pj["tasks"]:
        open_ = [(k, v) for t in txs for k, v in (t.get("bg") or {}).items()
                 if not v.get("end") and not v.get("agent") and v.get("start") and now - v["start"] < JOB_MAX_MS]
        used = set()
        for start in pj["tasks"]:
            near = [x for x in open_ if x[0] not in used and start and abs(x[1]["start"] - start) < 60000]
            if near:
                k, v = min(near, key=lambda x: abs(x[1]["start"] - start))
                used.add(k)
                out.append({"task": _job_words(v.get("desc")) or "A background command", "startedAt": v["start"], "detached": False})
    for d in pj["detached"]:
        if not d["start"] or now - d["start"] > JOB_MAX_MS:
            continue
        calls = [c for t in txs for c in t.get("calls") or [] if c.get("ts") and d["start"] - 120000 <= c["ts"] <= d["start"] + 1000]
        call = max(calls, key=lambda c: c["ts"]) if calls else None
        out.append({"task": _job_words((call or {}).get("desc")) or d["name"], "startedAt": d["start"], "detached": True})
    return sorted(out, key=lambda j: j["startedAt"] or 0)


# ---------------------------------------------------------------- subagents
SUB_MAX_MS = 12 * 3600 * 1000   # a session whose transcript is older than this has no subagent running
TS_BYTES_RE = re.compile(rb'"timestamp":\s*"([^"]+)"')


class SubagentReader:
    """Each session's subagents still running, from the records the app keeps beside its transcript:
    <session>/subagents/agent-<id>.meta.json (the task in description, requestShape, finished) and the
    subagent's own transcript agent-<id>.jsonl. One counts as running while its record says not finished,
    the session's transcript hasn't logged its end, and its own transcript grew within the stall window,
    so one killed with the app doesn't hold its session working. A folder is listed again only when its
    mtime moves, and a record is read again only when its own does; a finished record is final."""

    def __init__(self):
        self.dirs = {}    # subagents folder -> (mtime_ns, [agent ids])
        self.meta = {}    # record path -> (mtime_ns, fields)
        self.start = {}   # subagent transcript -> its first row's time, ms
        self.tail = {}    # subagent transcript -> (size, its last row's time, ms)
        self.watch = set()   # records of running subagents: their finished flag rebuilds the board
        self._watch_next = set()

    def begin(self):
        self._watch_next = set()

    def end(self):
        self.watch = self._watch_next

    def _record(self, p):
        hit = self.meta.get(p)
        if hit and hit[1]["finished"]:
            return hit[1]
        try:
            mt = os.stat(p).st_mtime_ns
        except OSError:
            return None
        if not hit or hit[0] != mt:
            try:
                with open(p) as fh:
                    d = json.load(fh)
            except (OSError, ValueError):
                return None
            hit = (mt, {"task": d.get("description") or "", "shape": d.get("requestShape") or "background",
                        "finished": bool(d.get("finished"))})
            self.meta[p] = hit
        return hit[1]

    def _first_ts(self, j):
        if j not in self.start:
            try:
                with open(j, "rb") as fh:
                    m = TS_BYTES_RE.search(fh.read(262144))
            except OSError:
                return None
            ts = iso_ms(m.group(1).decode()) if m else None
            if not ts:
                try:
                    ts = int(os.stat(j).st_birthtime * 1000)
                except (OSError, AttributeError):
                    return None
            self.start[j] = ts
        return self.start[j]

    def _last_write(self, j):
        """When the subagent's own transcript last grew: its mtime, unless its last row says earlier,
        since a copied or touched file can carry an old run's rows under a new mtime."""
        try:
            st = os.stat(j)
        except OSError:
            return None
        mt = int(st.st_mtime * 1000)
        hit = self.tail.get(j)
        if not hit or hit[0] != st.st_size:
            last = None
            try:
                with open(j, "rb") as fh:
                    fh.seek(max(0, st.st_size - 65536))
                    found = TS_BYTES_RE.findall(fh.read())
                last = iso_ms(found[-1].decode()) if found else None
            except OSError:
                pass
            hit = (st.st_size, last)
            self.tail[j] = hit
        return min(mt, hit[1]) if hit[1] else mt

    def running(self, tx_paths, txs, now):
        """[{id, task, shape, startedAt}] for the session's subagents still running, newest first."""
        ended = {k for t in txs for k, v in (t.get("bg") or {}).items() if v.get("end")}
        out = []
        for p in tx_paths:
            try:
                if now - os.stat(p).st_mtime * 1000 > SUB_MAX_MS:
                    continue
            except OSError:
                continue
            d = p[:-len(".jsonl")] + "/subagents" if p.endswith(".jsonl") else None
            try:
                mt = os.stat(d).st_mtime_ns if d else None
            except OSError:
                mt = None
            if mt is None:
                continue
            hit = self.dirs.get(d)
            if not hit or hit[0] != mt:
                try:
                    ids = sorted(n[len("agent-"):-len(".meta.json")] for n in os.listdir(d)
                                 if n.startswith("agent-") and n.endswith(".meta.json"))
                except OSError:
                    continue
                hit = (mt, ids)
                self.dirs[d] = hit
            for aid in hit[1]:
                if aid in ended:
                    continue
                rec_path = os.path.join(d, "agent-%s.meta.json" % aid)
                rec = self._record(rec_path)
                if not rec or rec["finished"]:
                    continue
                j = os.path.join(d, "agent-%s.jsonl" % aid)
                last = self._last_write(j)
                if not last or now - last >= STALE_TURN_MS:
                    continue
                self._watch_next.add(rec_path)
                out.append({"id": aid, "task": rec["task"], "shape": rec["shape"], "startedAt": self._first_ts(j) or last})
        out.sort(key=lambda x: -(x["startedAt"] or 0))
        return out


SUBAGENTS = SubagentReader()


FILE_WORDS ={"spec.md": "the spec", "state.md": "the project record", "claude.md": "the folder guide",
              "runbook.md": "the runbook", "readme.md": "the readme", "prd.md": "the PRD"}
EXT_WORDS = {"md": "the document", "html": "the page", "htm": "the page", "pdf": "the PDF", "docx": "the document",
             "pptx": "the deck", "csv": "the spreadsheet", "xlsx": "the spreadsheet", "png": "the image", "svg": "the image",
             "py": "the code", "js": "the code", "ts": "the code", "tsx": "the code", "sh": "the script", "swift": "the code",
             "json": "the data file", "jsonl": "the data file", "plist": "the schedule file", "yml": "the settings",
             "yaml": "the settings", "txt": "the text file"}
FILE_NAME_RE = re.compile(r"`?\b[\w.-]*\w\.(%s)\b`?('s)?" % "|".join(sorted(EXT_WORDS, key=len, reverse=True)), re.I)
CODE_RE = re.compile(r"`[^`]+`|\b[RPN]\d{1,2}[a-z]?\b|\b[A-Z]{2,}-\d+\b|#\d+\b|\b[a-z]+_[a-z0-9_]+\b|\b[a-z]+[A-Z][A-Za-z]*\b"
                     r"|\b\d{9,}(?:-\d+)?\b")   # a long numeric id, such as a version stamp
PAREN_CODES_RE = re.compile(r"\s*\((?:[^()]*?)\)")


def _file_word(m):
    whole = m.group(0).strip("`")
    name = re.sub(r"'s$", "", whole)
    word = FILE_WORDS.get(name.lower()) or EXT_WORDS.get(m.group(1).lower(), "the file")
    return word + ("'s" if whole.endswith("'s") else "")


def _tidy_line(line, limit):
    line = clean(line)
    line = re.sub(r"\b(the|a|an|its|your|this|that|each|every) (the) ", r"\1 ", line, flags=re.I)
    line = re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\(\s*\)", "", line)).strip(" ,;:")
    if not line:
        return ""
    line = line[:1].upper() + line[1:]
    if len(line) > limit:
        line = line[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "\u2026"
    return line


def plain_title(t):
    """A pull request's GitHub title for the board: file names said as what they are, no paths."""
    t = FILE_NAME_RE.sub(_file_word, t or "")
    t = re.sub(r"(?<=\w)/(?=\w)", " ", t)
    t = clean(t)
    return t[:1].upper() + t[1:]


def report_line(*sources, limit=220):
    """One line on where a session stands for the board: from the first source with a
    sentence that carries no internal code, file names said as what they are. Only when no source
    has one is a sentence used with its codes taken out."""
    fallback = ""
    for src in sources:
        src = re.sub(r"\b(?:PRs?|pull requests?) ?#(\d+)", r"pull request \1", src or "", flags=re.I)
        sents = sentences(re.sub(r"\s+", " ", src).strip())[:3]
        for s0 in sents:
            s1 = _scrub(s0)   # file names and paths said as what they are; a parenthesis holding a code goes whole
            if not CODE_RE.search(s1) and not REPO_RE.search(s1):
                line = _tidy_line(s1, limit)
                if line:
                    return line
            elif not fallback:
                fallback = _tidy_line(CODE_RE.sub("", s1), limit)
    return fallback


# A path in prose: one that starts at home or root, or under a folder this system uses, or ends in a file.
PROSE_PATH_RE = re.compile(r"`?(?:~/|/Users/|\b(?:Projects|Operations|Deliverables|System|Context|PM|PMM|Design|Archive|"
                     r"initiatives|plans|work-board|sources)/)(?:[\w.-]+(?: [A-Z][\w.-]*)*/)*([\w.-]*\w(?: [A-Z][\w.-]*\w)*)?/?`?")


def _path_word(m):
    last = (m.group(1) or "").strip()
    if not last:
        segs = [x for x in m.group(0).strip("`").split("/") if x and x != "~"]
        last = segs[-1] if segs else ""
    f = FILE_NAME_RE.fullmatch(last)
    if f:
        return _file_word(f)
    if not last:
        return ""
    word = humanize(last)
    return word[:1].lower() + word[1:] if last == last.lower() else word


# Any other folder path: two slashes or more, or a word ending in a slash ("sources/").
ANY_PATH_RE = re.compile(r"`?(?<![\w/:.])[\w.-]+/(?:(?:[\w.-]+/)+([\w.-]*\w)?|(?=[\s,;:)`]|\.(?:\s|$)|$))`?")


def _scrub(s):
    s = re.sub(r"\b(?:PRs?|pull requests?) ?#(\d+)", r"pull request \1", s or "", flags=re.I)
    s = URL_RE.sub("the link", s)
    s = PROSE_PATH_RE.sub(_path_word, s)
    s = ANY_PATH_RE.sub(_path_word, s)
    s = FILE_NAME_RE.sub(_file_word, s)
    return PAREN_CODES_RE.sub(lambda m: "" if CODE_RE.search(m.group(0)) or "/" in m.group(0) else m.group(0), s)


REPO_RE = re.compile(r"\b[\w-]{3,}/[\w.-]*[a-z][A-Z][\w.-]*")   # a GitHub owner/name, such as a repository slug


def plain_text(text, limit=600):
    """A project's text for the board: every sentence free of internal codes, with file names and
    paths said as what they are. A sentence that still needs a code to read is left out; only when every
    sentence does is the first one kept with its codes taken out."""
    out = []
    for s0 in sentences(re.sub(r"\s+", " ", text or "").strip()):
        s1 = _scrub(s0)
        if not CODE_RE.search(s1) and not REPO_RE.search(s1):
            s1 = _tidy_line(s1, limit)
            if s1:
                out.append(s1)
    if not out:
        for s0 in sentences(re.sub(r"\s+", " ", text or "").strip()):
            s1 = _tidy_line(CODE_RE.sub("", REPO_RE.sub("the repository", _scrub(s0))), limit)
            if s1:
                return s1
        return ""
    line = " ".join(out)
    if len(line) > limit:
        line = line[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return line


# ---------------------------------------------------------------- build
KEEP = ("sessionId", "cliSessionId", "lastAssistantCliSessionId", "title", "isArchived", "createdAt", "lastActivityAt",
        "lastTurnEdgeAt", "latestUserFrameAt", "postTurnSummary", "postTurnSummaryFor", "lastAssistantUuid", "turnWrapUp",
        "lastTurnReport", "shellFolders", "cwd", "spawnedFrom", "startChain", "prs", "publishedArtifacts", "completedTurns",
        "lastFocusedAt", "lastTurnCutShort", "lastTurnStopped", "queryCrashes", "unansweredAsk", "scheduledTaskId")
_REC_CACHE = {}


def load_records():
    recs = []
    for p in glob.glob(os.path.join(RECORDS, "*", "*", "local_*.json")):
        try:
            mt = os.stat(p).st_mtime_ns
            hit = _REC_CACHE.get(p)
            if not hit or hit[0] != mt:
                d = json.load(open(p))
                hit = (mt, {k: d.get(k) for k in KEEP})
                _REC_CACHE[p] = hit
            d = hit[1]
        except (OSError, ValueError):
            continue
        if (d.get("sessionId") or "").startswith("local_"):
            recs.append(d)
    return recs


def load_cleared():
    try:
        return json.load(open(os.path.join(LIVE, "cleared.json")))
    except (OSError, ValueError):
        return {"waits": {}, "entries": {}, "log": []}


class Builder:
    def __init__(self, rewrite_on=None):
        if rewrite_on is None:   # a test server can run without model calls: WORK_BOARD_REWRITE=0
            rewrite_on = os.environ.get("WORK_BOARD_REWRITE", "1") != "0"
        self.cache = TranscriptCache(os.path.join(LIVE, "transcript-cache.json"))
        self.dirty_cache = False
        self.rw = rewrite.Rewriter(enabled=rewrite_on)
        # moved-past asks the judge read as settled: kept, so later reports can't reopen them
        self.mp_path = os.path.join(rewrite.LIVE, "moved-past-settled.json")
        try:
            self.mp_settled = json.load(open(self.mp_path))
        except (OSError, ValueError):
            self.mp_settled = {}
        self._mp_save = False
        self.unit_by_sid = {}
        if gh_reader is not None:
            # GitHub is asked on the reader's own two-minute timer; a build only reads its last answer.
            gh_reader.start(records_fn=load_records, unit_of=lambda rec: self.unit_by_sid.get((rec or {}).get("sessionId")))
        # Published artifacts: transcripts' publish results, read incrementally, and the gallery,
        # read hourly on the reader's own thread. A build only reads what's stored.
        self.pubs = gallery_reader.Publishes() if gallery_reader is not None else None
        self._pubs_saved = time.time()
        self.art_dropped = 0
        if gallery_reader is not None and gallery_reader.calls_allowed:
            gallery_reader.start()

    def _artifacts(self, S, all_recs, units, map_unit, now):
        """Every artifact found and the unit it belongs to: the gallery's hourly read, the session
        records' published pages, and transcripts' publish results. Each goes to the work of the session that
        last published it, else to the unit whose name or sessions' titles match its title, else nowhere."""
        recs = {r["sessionId"]: r for r in all_recs if r.get("sessionId")}
        trans, arch_paths = [], {}
        for sid, r in recs.items():
            if sid in S:
                paths = S[sid]["paths"]
            else:
                paths = []
                for cid in {r.get("cliSessionId"), r.get("lastAssistantCliSessionId")}:
                    p = self.cache.locate(cid)
                    if p and p not in paths:
                        paths.append(p)
                arch_paths[sid] = paths
            trans += [(p, sid) for p in paths]
        empty = {"pubs": [], "slugs": {}, "types": {}, "typeUrls": [], "listed": None}
        pub = self.pubs.read(trans) if self.pubs is not None else empty
        if self.pubs is not None and time.time() - self._pubs_saved > 60:
            self.pubs.save()
            self._pubs_saved = time.time()
        gal = gallery_reader.get() if gallery_reader is not None else {"ok": False, "items": [], "at": None}
        type_urls, slugs = set(pub["typeUrls"]), pub["slugs"]

        def canon(u):
            m = re.match(r"https://claude\.ai/code/artifact/([0-9a-f-]{36})$", u or "")
            return slugs.get(m.group(1), u) if m else u

        A = {}

        def add(url, title=None, at=None, typ=None, sid=None, day=False):
            url = canon(url)
            if not url or url in type_urls or not url.startswith("https://claude.ai/"):
                return None
            a = A.get(url)
            if a is None:
                a = A[url] = {"url": url, "title": None, "at": 0, "day": None, "type": None, "sids": {}, "inGallery": False}
            if title and not a["title"]:
                a["title"] = title
            if at and day:
                a["day"] = at
            elif at:
                a["at"] = max(a["at"], at)
            if typ and not a["type"]:
                a["type"] = typ
            if sid:
                a["sids"][sid] = max(a["sids"].get(sid, 0), at or 0)
            return a

        # The gallery first, so its title and type win; a session's own list of it stands in until it's read.
        full = bool(gal.get("items"))
        listed = pub["listed"] or {}
        items = gal["items"] if full else (listed.get("items") or [])
        gallery_at = gal.get("at") if full else listed.get("ts")
        for it in items:
            a = add(it["url"], it.get("title"), it.get("updated"), it.get("type"), day=True)
            if a:
                a["inGallery"] = True
        for sid, r in recs.items():
            for p in r.get("publishedArtifacts") or []:
                add(p.get("url"), clean(p.get("title") or ""), p.get("updatedAt"), None, sid)
        for p in pub["pubs"]:
            add(p["url"], p.get("title"), p.get("ts"), p.get("type"), p.get("sid"))
        for url, t in pub["types"].items():
            a = A.get(canon(url))
            if a and not a["type"]:
                a["type"] = t
        self.art_dropped = 0
        if items:
            # A long link no transcript pairs with its short one: the gallery entry with its exact title.
            by_title = collections.defaultdict(list)
            for a in A.values():
                if a["inGallery"]:
                    by_title[(a["title"] or "").lower()].append(a)
            for url in [u for u, a in A.items() if not a["inGallery"] and "/code/artifact/" in u]:
                hits = by_title.get((A[url]["title"] or "").lower()) or []
                if len(hits) == 1:
                    s = A.pop(url)
                    for k, v in s["sids"].items():
                        hits[0]["sids"][k] = max(hits[0]["sids"].get(k, 0), v)
                    hits[0]["at"] = max(hits[0]["at"], s["at"])
            # One the full gallery doesn't hold, though read after it last changed, was deleted or isn't the owner's.
            if full and gallery_at:
                for url in [u for u, a in A.items() if not a["inGallery"] and (a["at"] or 0) < gallery_at - 300000]:
                    A.pop(url)
                    self.art_dropped += 1

        arch_unit = {}

        def unit_of_sid(sid):
            if sid in S:
                return S[sid]["unit"]
            if sid not in recs:
                return None
            if sid not in arch_unit:
                c = collections.Counter()
                for f in recs[sid].get("shellFolders") or []:
                    u = map_unit(unit_of_path(f))
                    if u:
                        c[u] += 5
                for p in arch_paths.get(sid, []):
                    for f in list(((self.cache.read(p) or {}).get("files") or {}))[-200:]:
                        u = map_unit(unit_of_path(f))
                        if u:
                            c[u] += 1
                best = None
                if c:
                    order = c.most_common()
                    best = order[0][0]
                    for k, _ in order:
                        if k.startswith(best + "/"):
                            best = k
                            break
                arch_unit[sid] = best
            return arch_unit[sid]

        texts = collections.defaultdict(list)
        for key, u in units.items():
            texts[key] += [u.get("name") or "", humanize(key.split(":", 1)[1].split("/")[-1])]
            texts[key] += [humanize(stem_of(e)) for e in u.get("entries") or []]
        for sid, r in recs.items():
            u = unit_of_sid(sid)
            if u:
                texts[u].append(S[sid]["title"] if sid in S else clean(r.get("title") or ""))

        for a in A.values():
            a["unit"], a["how"], a["sid"] = None, None, None
            for sid in sorted(a["sids"], key=lambda x: -a["sids"][x]):
                u = unit_of_sid(sid)
                if u:
                    a["unit"], a["how"], a["sid"] = u, "session", sid
                    break
            if a["unit"] is None and a["sids"]:
                a["sid"] = max(a["sids"], key=a["sids"].get)
            if a["unit"] is None and a["title"]:
                scores = [(title_match(a["title"], ts), k) for k, ts in texts.items()]
                best = max([s for s, _ in scores] + [0])
                if best >= 0.65:
                    top = sorted(k for s, k in scores if s == best)
                    # a tie between a project and its own initiative goes to the initiative
                    if all(k == top[-1] or top[-1].startswith(k + "/") for k in top):
                        a["unit"], a["how"] = top[-1], "title"
            at = a["at"] or 0
            if a["day"] and (not at or at < a["day"] - 12 * 3600 * 1000):
                at = min(a["day"], now)   # changed since any session published it, on the day the gallery gives
            a["entry"] = {"label": asset_label(a["title"] or "Published page"),
                          "kind": gallery_reader.type_kind(a["type"]) if gallery_reader is not None else "Page",
                          "at": at or None, "url": a["url"]}
            if a["sid"] and a["sid"] in recs:
                a["entry"]["sessionTitle"] = S[a["sid"]]["title"] if a["sid"] in S else clean(recs[a["sid"]].get("title") or "")
        self.last_arts = A   # kept for checking placements from the shell
        return A, gal

    def build(self):
        t0 = time.time()
        now = now_ms()
        all_recs = load_records()
        recs = [r for r in all_recs if not r.get("isArchived")]
        units = scan_units()
        dnotes = deliverable_notes()
        dentries = deliverable_entries()
        cleared = load_cleared()

        # ---- sessions
        S = {}
        SUBAGENTS.begin()
        for r in recs:
            sid = r["sessionId"]
            paths = []
            for cid in {r.get("cliSessionId"), r.get("lastAssistantCliSessionId")}:
                p = self.cache.locate(cid)
                if p and p not in paths:
                    paths.append(p)
            txs = [tx for tx in (self.cache.read(p) for p in paths) if tx]
            cur = max(txs, key=lambda t: t.get("mtime") or 0) if txs else new_tx_state()
            humans = sorted([h for t in txs for h in t["humans"]], key=lambda h: h["ts"] or 0)
            files = {}
            for t in txs:
                files.update(t["files"])
            created = r.get("createdAt") or 0
            last_turn = max(x for x in [r.get("lastTurnEdgeAt") or 0, r.get("latestUserFrameAt") or 0, created,
                                        (cur.get("last_ts") or 0) if cur.get("last") == "busy" else 0])
            # Moved past is timed by the end of the last turn the owner or the session itself started. A chain
            # of notice turns after their last message doesn't make a session newer.
            own_turn = last_turn
            if cur.get("turn_trigger") == "event":
                own_turn = max([t.get("own_ts") or 0 for t in txs] + [0]) or created
            S[sid] = {"sid": sid, "token": token(sid), "rec": r, "tx": cur, "humans": humans, "files": files, "paths": paths,
                      "title": clean(r.get("title") or "") or "Untitled session", "created": created,
                      "lastTurn": last_turn, "ownTurn": own_turn, "lastHuman": humans[-1]["ts"] if humans else None,
                      "parent": (r.get("spawnedFrom") or {}).get("sessionId"),
                      "root": (r.get("startChain") or {}).get("firstSessionId") or sid,
                      "subs": SUBAGENTS.running(paths, txs, now), "onSub": False,
                      # background jobs it started that a live process confirms
                      "jobs": jobs_of(sid, txs, now, not (cur.get("last") == "busy" and now - (cur.get("mtime") or 0) < STALE_TURN_MS)),
                      "onJob": False}
        SUBAGENTS.end()
        self.dirty_cache = True

        # ---- families
        up = {s: s for s in S}

        def find(x):
            while up[x] != x:
                up[x] = up[up[x]]
                x = up[x]
            return x
        for s in S.values():
            for o in (s["root"], s["parent"]):
                if o in S:
                    up[find(s["sid"])] = find(o)
        fam = collections.defaultdict(list)
        for sid in S:
            fam[find(sid)].append(sid)
        for members in fam.values():
            for m in members:
                S[m]["family"] = members

        # ---- deliverable groups: same stem, or written by the same family
        dgroup = {e: e for e in dentries}

        def dfind(x):
            while dgroup[x] != x:
                dgroup[x] = dgroup[dgroup[x]]
                x = dgroup[x]
            return x
        by_stem = collections.defaultdict(list)
        for e in dentries:
            by_stem[stem_of(e)].append(e)
        for es in by_stem.values():
            for e in es[1:]:
                dgroup[dfind(e)] = dfind(es[0])
        for members in fam.values():
            touched = []
            for m in members:
                for p in S[m]["files"]:
                    u = unit_of_path(p)
                    if u and u.startswith("de:") and u[3:] in dentries:
                        touched.append(u[3:])
            for e in touched[1:]:
                dgroup[dfind(e)] = dfind(touched[0])
        arch_writer = set()
        for r in all_recs:
            if not r.get("isArchived"):
                continue
            touched = []
            for cid in {r.get("cliSessionId"), r.get("lastAssistantCliSessionId")}:
                p = self.cache.locate(cid)
                tx = self.cache.read(p) if p else None
                for f in (tx or {}).get("files", {}):
                    arch_writer.add(norm_path(f))
                    u = unit_of_path(f)
                    if u and u.startswith("de:") and u[3:] in dentries and u[3:] not in touched:
                        touched.append(u[3:])
            for e in touched[1:]:
                dgroup[dfind(e)] = dfind(touched[0])
        dmembers = collections.defaultdict(list)
        for e in dentries:
            dmembers[dfind(e)].append(e)
        entry_unit = {}
        for root, es in dmembers.items():
            key = "d:" + stem_of(root)
            es.sort(key=lambda e: -dentries[e]["mtime"])
            for e in es:
                entry_unit[e] = key
            units[key] = {"key": key, "kind": "deliverable", "entries": es, "name": None,
                          "purpose": next((dnotes[e] for e in es if e in dnotes), "") or
                          next((first_para(os.path.join(REPO, "Deliverables", e)) for e in es if e.endswith(".md")), ""),
                          "stage": "", "mtime": max(dentries[e]["mtime"] for e in es)}

        def map_unit(u):
            if not u:
                return None
            if u.startswith("de:"):
                return entry_unit.get(u[3:])
            return u if u in units else None

        # ---- place each session
        def evidence(s):
            c = collections.Counter()
            for f in (s["rec"].get("shellFolders") or []):
                u = map_unit(unit_of_path(f))
                if u:
                    c[u] += 5
            for f in list(s["files"])[-200:]:
                u = map_unit(unit_of_path(f))
                if u:
                    c[u] += 1
            return c
        own = {sid: evidence(s) for sid, s in S.items()}
        name_index = []
        for u in units.values():
            if u["kind"] == "deliverable":
                continue
            ws = [w for w in title_words(u["name"]) if w not in GENERIC and len(w) >= 4]
            if ws:
                name_index.append((u["key"], set(ws)))
        for sid, s in S.items():
            c = own[sid]
            if not c:
                c = collections.Counter()
                for m in s["family"]:
                    c.update(own[m])
            unit = None
            if c:
                best = c.most_common()
                unit = best[0][0]
                # prefer the child initiative over its parent when both appear
                for k, _ in best:
                    if k.startswith(unit + "/"):
                        unit = k
                        break
            else:
                tw = title_words(s["title"])
                hits = [k for k, ws in name_index if ws <= tw]
                if len(hits) == 1:
                    unit = hits[0]
            s["unit"] = unit

        # ---- state of each session
        waits = []
        children_of = collections.defaultdict(list)
        for s in S.values():
            if s["parent"] in S:
                children_of[s["parent"]].append(s["sid"])
        unread = app_unread()
        for s in S.values():
            r, tx = s["rec"], s["tx"]
            summary = r.get("postTurnSummary") or {}
            in_turn = tx.get("last") == "busy"
            tx_age = now - (tx.get("mtime") or 0)
            bg_open = (bg_running(tx, now) if not (in_turn and tx_age < STALE_TURN_MS) else []) or s["jobs"]
            # Its subagents still running, foreground or background: either is something running.
            subs = s["subs"]
            s["quietThread"] = not (in_turn and tx_age < STALE_TURN_MS)
            s["state"], s["note"] = "finished", ""
            pending = tx.get("pending_q")
            if pending and in_turn:
                s["state"] = "waiting"
            elif in_turn and tx_age < STALE_TURN_MS:
                s["state"] = "working"
            elif in_turn and bg_open:
                s["state"], s["note"] = "working", "Running in the background."
            elif in_turn and subs:
                # A thread gone quiet mid-turn while a subagent runs: a foreground one is the turn's own
                # work; a background one is what it waits on (the pass after the waits marks that).
                s["state"] = "working"
            # A turn that ended without finishing, or went silent with nothing running under it.
            # It counts as the owner's turn until they open the session after it stopped, as the app clears
            # its own stopped-run mark, or marks it Done for now.
            stall = None if s["state"] in ("waiting", "working") else stall_of(r, tx, now, bg_open or subs, unread)
            if stall:
                if stall["silent"] or unread is None:
                    stall["opened"] = (r.get("lastFocusedAt") or 0) > stall["at"]
                else:
                    stall["opened"] = s["sid"] not in unread["unread"] and s["sid"] not in unread["stopped"]
                s["note"] = stall["reason"] + "."
            s["stall"] = stall
            s["turnStart"] = tx.get("turn_start")
            plan = tx.get("plan") or []
            cur_i = next((i for i, p in enumerate(plan) if p["status"] == "in_progress"), None)
            s["plan"] = {"step": clean(plan[cur_i]["content"]), "n": cur_i + 1, "of": len(plan)} if cur_i is not None and s["state"] == "working" else None
            wraps = tx.get("wraps") or []
            last_h = s["lastHuman"] or 0
            last_wrap = wraps[-1] if wraps else None
            recap = clean(last_wrap["recap"]) if last_wrap and last_wrap.get("recap") else ""
            if not recap:
                recap = clean((r.get("turnWrapUp") or {}).get("description") or "") or clean(first_sentences(r.get("lastTurnReport") or "", 2))
            s["recap"], s["recapAt"] = recap, (last_wrap or {}).get("ts") or r.get("lastTurnEdgeAt")
            raw_recap = (last_wrap or {}).get("recap") or (r.get("turnWrapUp") or {}).get("description") or first_sentences(r.get("lastTurnReport") or "", 3, 900)
            # one line for every session: its recap, else the app's summary, else its last paragraph
            paras = [b.strip() for b in re.split(r"\n\s*\n", tx.get("last_text") or "")
                     if b.strip() and not b.strip().startswith(("#", "|", "```", "Session check"))]
            s["report"] = report_line(raw_recap, summary.get("status_detail") or "", paras[-1] if paras else "",
                                      (stall["reason"] + ".") if stall else "")
            s["decisions"] = [d for d in tx.get("decisions") or [] if now - (d["ts"] or 0) < WEEK]
            s["superseded"] = []

            # what is waiting on the owner in this session
            item = None
            if stall and not stall["opened"]:
                item = {"text": stall["reason"] + ".", "labels": [], "since": stall["at"], "src": "stall"}
            elif pending and s["state"] == "waiting":
                item = {"text": pending["q"], "labels": pending["labels"], "since": pending["ts"], "src": "question"}
            elif s["state"] != "working":
                ask_wrap = next((w for w in reversed(wraps) if w["ask"]), None)
                if ask_wrap and (ask_wrap["ts"] or 0) >= last_h:
                    later_kids = [k for k in children_of[s["sid"]] if (S[k]["created"] or 0) > (ask_wrap["ts"] or 0)]
                    started = [c for c in tx.get("children_started") or [] if (c["ts"] or 0) > (ask_wrap["ts"] or 0)]
                    if not later_kids and not started and START_ASK_RE.search(ask_wrap["ask"]):
                        later_kids = [k for k in S if k != s["sid"] and (S[k]["created"] or 0) > (ask_wrap["ts"] or 0)
                                      and (k in s["family"] or (s["unit"] and S[k]["unit"] == s["unit"]))]
                    if later_kids or started:
                        by = S[later_kids[0]]["title"] if later_kids else clean(started[0]["title"])
                        s["superseded"].append({"q": clean(ask_wrap["ask"]), "since": ask_wrap["ts"], "by": "Answered when %s started." % by})
                    else:
                        item = {"text": ask_wrap["ask"], "labels": [option_label(l) for l in ask_wrap["labels"] if l],
                                "since": ask_wrap["ts"], "src": "wrap", "blocked": ask_wrap.get("blocked")}
                if not item and not s["superseded"]:
                    na = (summary.get("needs_action") or "").strip()
                    fresh = r.get("postTurnSummaryFor") and r.get("postTurnSummaryFor") == r.get("lastAssistantUuid")
                    if na and fresh and (r.get("lastTurnEdgeAt") or 0) >= last_h:
                        if na[:1].islower() or len(na) < 30:
                            sents = sentences(clean(tx.get("last_text") or ""))
                            hit = next((i for i in range(len(sents) - 1, -1, -1) if na.rstrip(".").lower() in sents[i].lower()), None)
                            qs = [x for x in sents if x.endswith("?")]
                            if hit is not None:
                                na = " ".join(sents[max(0, hit - 1):hit + 1])
                            elif qs:
                                na = qs[-1]
                            else:
                                na = na[:1].upper() + na[1:]
                        item = {"text": na, "labels": [], "since": r.get("lastTurnEdgeAt"), "src": "summary"}
                        m = POINTER_RE.search(na)
                        if m:
                            cands = [S[x] for x in s["family"] if x != s["sid"]] + [S[k] for k in children_of[s["sid"]]]
                            want = title_words(m.group(1))
                            scored = sorted(((len(want & title_words(c["title"])), c) for c in cands), key=lambda x: -x[0])
                            if scored and scored[0][0] > 0:
                                tgt = scored[0][1]
                                if (tgt["lastTurn"] or 0) > (item["since"] or 0):
                                    item = None   # the other session has moved on since
                                else:
                                    item["target"] = tgt["sid"]
                                    item["text"] = re.sub(r"\s*(?:in|to) the .+? session\b", "", item["text"], flags=re.I)
            if item:
                urls = URL_RE.findall(item["text"])
                text = URL_TAIL_RE.sub("", item["text"]).strip()
                status = summary.get("status_category")
                kind = "stalled" if item["src"] == "stall" else kind_of(text, item["labels"], status)
                output = None
                for u in urls:
                    u = u.rstrip(".,;")
                    art = next((a for a in r.get("publishedArtifacts") or [] if a.get("url") == u), None)
                    label = "Open the pull request" if "/pull/" in u else ("Open %s" % clean(art["title"])) if art else "Open the page"
                    output = {"label": label, "url": u}
                    break
                if not output:
                    arts = sorted(r.get("publishedArtifacts") or [], key=lambda a: -(a.get("updatedAt") or 0))
                    prs = [p for p in r.get("prs") or [] if p.get("state") == "OPEN" and p.get("url")]
                    if kind == "step" and prs:
                        output = {"label": "Open pull request %s" % prs[0].get("prNumber"), "url": prs[0]["url"]}
                    elif kind == "review" and arts and (arts[0].get("updatedAt") or 0) >= (s["turnStart"] or 0) - 3600 * 1000:
                        output = {"label": "Open %s" % clean(arts[0].get("title") or "the page"), "url": arts[0]["url"]}
                target = S.get(item.get("target")) or s
                wid = "%s@%s" % (s["sid"], item["since"] or 0)
                waits.append({"id": wid, "session": target["token"], "askedIn": None if target is s else s["title"],
                              "sid": target["sid"], "kind": kind, "q": clean(text)[:1:].upper() + clean(text)[1:],
                              "options": [clean(l) for l in item["labels"] if l], "since": item["since"] or s["lastTurn"],
                              "output": output, "src": item["src"], "recap": recap,
                              # The session can't go on until the owner answers (its wrap-up said so, or a dialog is open)
                              "stops": item["src"] == "question" or bool(item.get("blocked")), "quick": False,
                              # A report that only says something waits, not a question; the rewrite judges
                              "asked": item["src"] != "summary" or clean(text).rstrip().endswith("?"),
                              "checks": None, "earlier": [], "run": None, "pull": None, "teammate": False,
                              "_raw": text, "_labels": [l for l in item["labels"] if l], "_asker": s["sid"], "_report": raw_recap})
                if target is s:
                    s["state"] = "stalled" if item["src"] == "stall" else "waiting"
            elif s["state"] == "finished" and any(p.get("state") == "OPEN" and not p.get("onlySeen") and p.get("url") for p in r.get("prs") or []) \
                    and re.search(r"(waiting on your|for your review|your review|ready to merge|waiting to merge|needs your)", recap, re.I):
                pr = next(p for p in r.get("prs") if p.get("state") == "OPEN" and not p.get("onlySeen") and p.get("url"))
                since = (last_wrap or {}).get("ts") or s["lastTurn"]
                waits.append({"id": "%s@%s" % (s["sid"], since), "session": s["token"], "askedIn": None, "sid": s["sid"],
                              "kind": "step", "q": "Review and merge pull request %s." % pr.get("prNumber"), "options": [],
                              "since": since, "output": {"label": "Open pull request %s" % pr.get("prNumber"), "url": pr["url"]},
                              "src": "pr", "recap": recap, "stops": False, "quick": False, "asked": True, "checks": None,
                              "earlier": [], "run": None, "pull": None, "teammate": False, "_prUrl": pr["url"],
                              "_raw": "Review and merge pull request %s." % pr.get("prNumber"), "_labels": [], "_asker": s["sid"],
                              "_report": raw_recap})
                s["state"] = "waiting"
            elif s["state"] == "finished" and not stall and bg_open and (s["jobs"] or now - (tx.get("mtime") or 0) < STALE_TURN_MS):
                s["state"], s["note"] = "working", "Running in the background."
            if s["state"] == "finished" and now - s["lastTurn"] > WEEK:
                s["state"] = "quiet"

        # ---- dedupe: one wait per target session, newest wins
        waits.sort(key=lambda w: -(w["since"] or 0))
        seen, uniq = set(), []
        for w in waits:
            if w.get("sid") in seen:
                continue
            seen.add(w.get("sid"))
            uniq.append(w)
        waits = uniq
        for w in waits:
            if S[w["sid"]]["state"] != "working":
                S[w["sid"]]["state"] = "stalled" if w["kind"] == "stalled" else "waiting"
            w["stale"] = now - (w["since"] or now) > (WEEK if w["asked"] else UNASKED_STALE_MS)
            w["cleared"] = w["id"] in cleared.get("waits", {})
            w["unit"] = S[w["sid"]]["unit"] or ("s:" + w["session"])

        # ---- who last wrote each file: the session an "Open its session" button opens
        writer = {}
        for s in S.values():
            for f, ts in s["files"].items():
                k = norm_path(f)
                if k not in writer or (ts or 0) > writer[k][0]:
                    writer[k] = (ts or 0, s["sid"])

        # ---- Count each question once. A parent that repeats its child's question within
        # a few hours shows it once, keeping an open question dialog over a relayed copy.
        dropped = set()
        # Scheduled runs that stall in one project count once, at the newest stop,
        # the older stops listed under it. Any other session's stall counts on its own.
        sched = collections.defaultdict(list)
        for w in waits:
            if w["src"] == "stall" and S[w["sid"]]["rec"].get("scheduledTaskId"):
                sched[S[w["sid"]]["unit"] or w["sid"]].append(w)
        for ws in sched.values():
            ws.sort(key=lambda w: -(w["since"] or 0))
            for w in ws[1:]:
                dropped.add(w["id"])
                ws[0]["earlier"].append({"q": clean(w["_raw"]), "since": w["since"],
                                         "by": "In \u201c%s\u201d" % S[w["sid"]]["title"]})
        fams = collections.defaultdict(list)
        for w in waits:
            if w.get("_asker") and w["src"] != "stall":
                fams[min(S[w["_asker"]]["family"])].append(w)
        for ws in fams.values():
            ws.sort(key=lambda w: -(w["since"] or 0))
            for i, a in enumerate(ws):
                for b in ws[i + 1:]:
                    if a["id"] in dropped or b["id"] in dropped:
                        continue
                    if abs((a["since"] or 0) - (b["since"] or 0)) > 6 * 3600 * 1000 or similar(a["_raw"], b["_raw"]) < 0.55:
                        continue
                    keep, drop = (b, a) if b["src"] == "question" and a["src"] != "question" else (a, b)
                    dropped.add(drop["id"])
                    S[drop["_asker"]]["superseded"].append({"q": clean(drop["_raw"]), "since": drop["since"],
                                                            "by": "Asked again in \u201c%s\u201d, so it counts once, there." % S[keep["sid"]]["title"]})

        # ---- Open pull requests from GitHub. A session's own open ask about one carries it;
        # any other open pull request of the owner's, or one asking for their review, is an item of its own.
        tok_sid = {x["token"]: x["sid"] for x in S.values()}
        self.unit_by_sid = {x["sid"]: x["unit"] for x in S.values()}
        if gh_reader is not None:
            g = gh_reader.get()
            items = []
            for it in g.get("items") or []:
                sid = tok_sid.get(it.get("session"))
                items.append(dict(it, repo=it.get("repoShort") or it.get("repo"), repoFull=it.get("repo"),
                                  title=plain_title(it.get("title") or ""), githubTitle=it.get("title"),
                                  unit=(S[sid]["unit"] or "s:" + S[sid]["token"]) if sid else it.get("unit")))
            pulls = {"ok": bool(g.get("ok")), "at": g.get("at") or None, "error": g.get("error"), "items": items}
        else:
            pulls = {"ok": False, "at": None, "error": "The pull request reader isn't installed.", "items": []}
        gh_known = bool(pulls["at"])   # GitHub has answered at least once, so its list says what is open
        open_by_link = {it.get("link"): it for it in pulls["items"] if it.get("link")}
        claimed = set()
        for w in waits:
            if w["id"] in dropped or w["src"] in ("stall", "run"):
                continue
            link = (w.get("output") or {}).get("url") or w.get("_prUrl")
            it = open_by_link.get(link) if link else None
            if not it and w.get("_asker") and re.search(r"\b(pull request|PR|merge)\b", w["_raw"] or "", re.I):
                own = [x.get("url") for x in S[w["_asker"]]["rec"].get("prs") or [] if not x.get("onlySeen")]
                it = next((open_by_link[u] for u in own if u in open_by_link), None)
            if it:
                w["pull"] = it["key"]
                claimed.add(it["key"])
            elif w["src"] == "pr" and gh_known:
                dropped.add(w["id"])   # merged or closed on GitHub since the session reported
        for it in pulls["items"]:
            if it["key"] in claimed or it.get("draft") or not (it.get("mine") or it.get("reviewRequested")):
                continue
            sid = tok_sid.get(it.get("session"))
            teammate = not it.get("mine")
            wid = "pr:%s" % it["key"]
            title = plain_title(it.get("title") or "")
            waits.append({"id": wid, "session": it.get("session") if sid else None, "askedIn": None, "sid": sid,
                          "kind": "review" if teammate else "step", "src": "github",
                          "q": ("Review a teammate's pull request %s: %s" if teammate else "Merge pull request %s: %s") % (it.get("number"), title),
                          "options": [], "since": it.get("opened") or now,
                          "output": {"label": "Open pull request %s on GitHub" % it.get("number"), "url": it.get("link")},
                          "recap": "", "stops": False, "quick": False, "asked": True, "checks": None, "earlier": [],
                          "run": None, "pull": it["key"], "teammate": teammate,
                          "stale": False, "cleared": wid in cleared.get("waits", {}),
                          "unit": None if teammate or not sid else (S[sid]["unit"] or "s:" + S[sid]["token"])})
            if sid and S[sid]["state"] in ("finished", "quiet"):
                S[sid]["state"] = "waiting"

        # ---- Each item rewritten to read on its own, and dropped when a
        # later session in the same chain reports it done or asks a newer version of it.
        def later_in_chain(asker, since, question, wide=False):
            """What happened after the ask in its chain, and in other sessions on the same project
            that speak to the same thing (a later session on the project can answer it too)."""
            chain, project = [], []
            fam = set(S[asker]["family"])
            unit = S[asker]["unit"]
            for m, x in S.items():
                if (m == asker and not wide) or not (m in fam or (unit and x["unit"] == unit)):
                    continue
                mine = m in fam
                tag = "" if mine else " (another session on the same project)"
                if m == asker:
                    tag = " (the same session, later)"
                ev = []
                if (mine or wide) and (x["created"] or 0) > since:
                    ev.append((x["created"], 'Session "%s"%s started.' % (x["title"], tag)))
                for h in x["humans"]:
                    if (h["ts"] or 0) > since and h["text"]:
                        ev.append((h["ts"], '%s wrote in "%s"%s: "%s"' % (config.NAME, x["title"], tag, h["text"][:300])))
                for wr in x["tx"].get("wraps") or []:
                    if (wr["ts"] or 0) > since and (wr.get("recap") or wr.get("ask")):
                        t = '"%s"%s reported: %s' % (x["title"], tag, wr.get("recap") or "")
                        if wr.get("ask"):
                            t += " It asked: %s" % wr["ask"]
                        ev.append((wr["ts"], t[:900]))
                if mine:
                    chain.extend(ev)
                elif wide:
                    # moved past: everything later in the project, so the judge can say whether it settled it
                    project.extend(ev)
                else:
                    # only what speaks to the same thing, so an unrelated report doesn't reopen the item
                    project.extend(e for e in ev if similar(question, e[1]) >= 0.3)
            chain.sort(key=lambda e: e[0] or 0)
            project.sort(key=lambda e: e[0] or 0)
            if wide:
                # moved past: what came right after the ask, what speaks to the same thing, and every later
                # session's start, across the chain and the project. Not simply the newest, which changes with
                # every report and would crowd out the work that settled it.
                allev = sorted(chain + project, key=lambda e: e[0] or 0)
                sim = [e for e in allev if similar(question, e[1]) >= 0.3]
                starts = [e for e in allev if e[1].startswith('Session "')]
                keep = {id(e) for e in allev[:8] + sim[-8:] + starts[-12:]}
                out = [e for e in allev if id(e) in keep]
            else:
                out = sorted(chain[-14:] + project[-6:], key=lambda e: e[0] or 0)
            return ["%s, %s" % (rewrite.when(ts), t) for ts, t in out]

        # Moved past: within a project, an ask is moved past once they have worked
        # in a later session of it, one started after the ask or one they wrote in after it. Two sessions
        # side by side keep their own asks. Scheduled runs move nothing past: the owner didn't work in them.
        by_unit = collections.defaultdict(list)
        for x in S.values():
            if x["unit"] and not x["rec"].get("scheduledTaskId"):
                by_unit[x["unit"]].append(x)

        def moved_past(unit, since, skip):
            hits = []
            for x in by_unit.get(unit, ()) if unit and since else ():
                if x["sid"] in skip:
                    continue
                marks = [t for t in (x["created"] or 0, x["lastHuman"] or 0) if t > since]
                if marks:
                    hits.append((min(marks), max(x["created"] or 0, x["lastHuman"] or 0), x))
            if not hits:
                return None
            return {"by": max(hits, key=lambda h: h[1])[2]["token"], "at": min(h[0] for h in hits),
                    "settled": False, "settledBy": None}

        for w in waits:
            w["movedPast"] = None
            if w["id"] in dropped or w["cleared"] or w.get("teammate") or w["src"] not in ("wrap", "summary", "question", "pr", "stall"):
                continue
            w["movedPast"] = moved_past(S[w["sid"]]["unit"], w["since"], {w["sid"], w.get("_asker")})

        for w in waits:
            if w["id"] in dropped or not w.get("_asker") or w["cleared"] or w["src"] == "stall":
                continue
            asker = S[w["_asker"]]
            uk = asker["unit"] or S[w["sid"]]["unit"]
            u = units.get(uk) if uk else None
            newest = max(asker["paths"], key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0) if asker["paths"] else None
            payload = {"work": (u or {}).get("name") or ("a deliverable" if (u or {}).get("kind") == "deliverable" else "not yet part of any project"), "workKind": (u or {}).get("kind") or "session",
                       "purpose": (u or {}).get("purpose") or "", "session": asker["title"], "asked": w["since"],
                       "question": w["_raw"], "options": w["_labels"], "report": w["_report"] or "", "source": w["src"],
                       "context": turn_context(newest) if newest else "", "later": later_in_chain(asker["sid"], w["since"] or 0, w["_raw"], wide=bool(w["movedPast"]))}
            sticky = self.mp_settled.get(w["id"]) if w["movedPast"] and w["src"] in ("wrap", "summary", "pr") else None
            recent = (self.rw.cache.get(w["id"]) or {}) if w["movedPast"] else {}
            if sticky:
                # settled once by later work, it stays settled: no call, and later reports can't reopen it
                out, fresh = (self.rw.cache.get(w["id"]) or {}).get("out") or {"status": "settled"}, True
            elif recent.get("out") and now - (recent.get("at") or 0) < 30 * 60 * 1000:
                # a moved-past ask is judged again at most every 30 minutes, however busy its project is
                out, fresh = recent["out"], True
            else:
                out, fresh = self.rw.lookup(w["id"], payload)
            if not out:
                continue
            if sticky or (out.get("status") in ("settled", "replaced") and w["movedPast"] and w["src"] in ("wrap", "summary", "pr")):
                # moved past and settled by the later work: it goes into the project's fold, uncounted
                w["movedPast"]["settled"] = True
                w["movedPast"]["settledBy"] = (sticky or {}).get("settledBy") or _tidy_line(_scrub(out.get("settledBy") or ""), 400) or None
                if not sticky:
                    self.mp_settled[w["id"]] = {"settledBy": w["movedPast"]["settledBy"], "at": now}
                    self._mp_save = True
            elif out.get("status") in ("settled", "replaced") and w["src"] != "question":
                dropped.add(w["id"])
                asker["superseded"].append({"q": clean(out.get("subject") or out.get("decision") or w["_raw"]), "since": w["since"],
                                            "by": clean(out.get("settledBy") or "Settled by later work in the same chain.")})
                continue
            # A rewrite carries a subject line and a body in the session's voice; an older cached entry
            # (decision, why, options) still shows until its new rewrite lands.
            w["decision"] = clean(out.get("subject") or out.get("decision") or "")
            w["body"] = clean_body(out.get("body") or "")
            w["why"] = "" if w["body"] else clean(out.get("why") or "")
            w["choices"] = [] if w["body"] else [clean(o) for o in out.get("options") or [] if o and clean(o)]
            if out.get("kind") in ("decide", "review", "step") and w["src"] != "pr":
                w["kind"] = out["kind"]   # merging a pull request stays Your step, by the board's own definition
            w["quick"] = bool(out.get("housekeeping"))   # routine upkeep the owner can clear in seconds
            if isinstance(out.get("checks"), dict):        # what the session checked before asking
                ck = out["checks"]
                w["checks"] = {k: [clean(x) for x in ck.get(k) or [] if clean(x)] for k in ("passed", "failed", "unchecked")}
            if w["src"] == "summary" and isinstance(out.get("asked"), bool):
                w["asked"] = out["asked"]                  # did the session ask, or only report?
            w["rewritten"], w["fresh"] = True, fresh

        # Merging the owner's own pull request of up to 100 lines changed is a Quick yes.
        # Set after the rewrite, which would otherwise put back its own housekeeping call.
        pull_by_key = {it["key"]: it for it in pulls["items"]}
        for w in waits:
            it = pull_by_key.get(w.get("pull"))
            if it and it.get("mine") and not w.get("teammate") and w["kind"] == "step" \
                    and (it.get("additions") or 0) + (it.get("deletions") or 0) <= QUICK_MERGE_LINES:
                w["quick"] = True

        # A Review item carries what it asks the owner to look at: the page its session published
        # in the three days before it asked, or else a file it names, through the session that wrote it.
        for w in waits:
            if w["id"] in dropped or w["kind"] != "review" or w.get("output") or not w.get("_asker"):
                continue
            arts = sorted(S[w["_asker"]]["rec"].get("publishedArtifacts") or [], key=lambda a: -(a.get("updatedAt") or 0))
            if arts and arts[0].get("url") and (arts[0].get("updatedAt") or 0) >= (w["since"] or 0) - 3 * DAY:
                w["output"] = {"label": "Open %s" % clean(arts[0].get("title") or "the page"), "url": arts[0]["url"]}
                continue
            names = set(re.findall(r"[\w.-]+\.(?:md|html?|pdf|pptx|docx|xlsx|csv|png|jpe?g|svg)\b", (w["_raw"] or "") + " " + (w["_report"] or ""), re.I))
            hit = None
            for m in S[w["_asker"]]["family"]:
                for f in S[m]["files"]:
                    if os.path.basename(f) in names and output_kind(f) and os.path.exists(f):
                        lw = writer.get(norm_path(f))
                        if lw and (not hit or lw[0] > hit[0]):
                            hit = (lw[0], f, lw[1])
            if hit:
                w["file"] = {"label": doc_title(hit[1]), "kind": output_kind(hit[1]), "session": S[hit[2]]["token"],
                             "sameSession": hit[2] == w["sid"]}

        if dropped:
            waits = [w for w in waits if w["id"] not in dropped]
            still = {w["sid"] for w in waits}
            for s in S.values():
                if s["state"] in ("waiting", "stalled") and s["sid"] not in still and not (s["tx"].get("pending_q") and s["tx"].get("last") == "busy"):
                    s["state"] = "quiet" if now - (s["lastTurn"] or 0) > WEEK else "finished"

        # A session whose turn has ended, or whose thread has gone quiet, while a background subagent
        # runs is waiting on that subagent: it reads working, never finished or stalled. An ask or a stall
        # it left still shows, with the session waiting and the subagent listed under it.
        for s in S.values():
            if s["quietThread"] and s["state"] in ("finished", "quiet", "working") \
                    and any(x["shape"] != "foreground" for x in s["subs"]):
                s["state"], s["onSub"], s["note"], s["stall"] = "working", True, "Waiting on its subagent.", None
                plan = s["tx"].get("plan") or []
                cur_i = next((i for i, p in enumerate(plan) if p["status"] == "in_progress"), None)
                s["plan"] = {"step": clean(plan[cur_i]["content"]), "n": cur_i + 1, "of": len(plan)} if cur_i is not None else None
            # The same for a background job it started that a live process confirms: a session
            # waiting for its command or detached run to finish reads working, with the job listed under it.
            elif s["quietThread"] and s["state"] in ("finished", "quiet", "working") and s["jobs"]:
                n = len(s["jobs"])
                s["state"], s["onJob"], s["stall"] = "working", True, None
                s["note"] = "Waiting on a background job." if n == 1 else "Waiting on %d background jobs." % n
                plan = s["tx"].get("plan") or []
                cur_i = next((i for i, p in enumerate(plan) if p["status"] == "in_progress"), None)
                s["plan"] = {"step": clean(plan[cur_i]["content"]), "n": cur_i + 1, "of": len(plan)} if cur_i is not None else None

        # A report that only says something waits sits apart for its first week, then counts
        # for a week before it goes to Waited over a week. Older asks in the chain go under the newest.
        for w in waits:
            age = now - (w["since"] or now)
            w["held"] = not w["asked"] and age < WEEK
            w["stale"] = age > (WEEK if w["asked"] else UNASKED_STALE_MS)
            # Precedence: cleared, then stale, then moved past, then held. A moved-past ask folds when the
            # later work settled it, and a held report that later work moved past folds either way.
            w.setdefault("movedPast", None)
            if w["cleared"] or w["stale"]:
                w["movedPast"] = None
            w["folded"] = bool(w["movedPast"] and (w["movedPast"]["settled"] or w["held"]))
            if w["folded"]:
                w["held"] = False
            if w.get("_asker"):
                prior = [x for m in S[w["_asker"]]["family"] for x in S[m]["superseded"]]
                w["earlier"] = sorted(w["earlier"] + [{"q": x["q"], "since": x.get("since"), "by": x.get("by") or ""} for x in prior],
                                      key=lambda x: -(x["since"] or 0))[:12]

        # ---- Every scheduled run, stage by stage. A run whose last run failed a stage, or that
        # waits at a gate on the owner, is a Your step item that says what to do and opens the run there.
        runs, runs_ok, runs_at, runs_err = [], False, None, "The runs reader isn't installed."
        if runs_reader is not None:
            try:
                rr = runs_reader.read()
                runs, runs_ok, runs_at, runs_err = rr.get("items") or [], bool(rr.get("ok")), rr.get("at"), rr.get("error")
            except Exception:   # noqa: BLE001  a reader must not take the board down
                runs_ok, runs_err = False, "The runs reader hit a fault."
        for r in runs:
            last, gate = r.get("last") or {}, r.get("gate")
            failed = last.get("outcome") in ("failed", "partial", "stopped") and last.get("failedStage")
            if not last.get("needsYou") or not last.get("step") or not (failed or gate):
                continue
            started = last.get("started") or (gate or {}).get("since") or 0
            since = (gate or {}).get("since") if (gate and not failed) else (last.get("finished") or started)
            since = since or started or now
            wid = "run:%s@%s" % (r["key"], started)
            if failed:
                what = "%s failed in the %s run." % (last["failedStage"].get("label") or "A stage",
                                                     datetime.datetime.fromtimestamp(started / 1000).strftime("%A %-d %B"))
            else:
                what = (gate or {}).get("words") or ""
            waits.append({"id": wid, "session": None, "askedIn": None, "kind": "step", "src": "run", "q": clean(last["step"]),
                          "options": [], "since": since, "output": None,
                          "recap": clean(("%s %s" % (what, last.get("meant") or "")).strip()),
                          "stops": False, "quick": False, "asked": True, "held": False, "checks": None, "earlier": [],
                          "run": r.get("key"), "pull": None, "teammate": False,
                          "stale": now - since > WEEK, "cleared": wid in cleared.get("waits", {}),
                          "unit": r.get("unit") if r.get("unit") in units else None})

        # ---- units get their sessions
        for s in S.values():
            if not s["unit"]:
                key = "s:" + s["token"]
                units[key] = {"key": key, "kind": "session", "name": s["title"], "purpose": "", "stage": "", "mtime": s["lastTurn"]}
                s["unit"] = key
            units[s["unit"]].setdefault("sessions", []).append(s["sid"])
        for u in units.values():
            u.setdefault("sessions", [])
            if u["kind"] == "deliverable" and not u.get("name"):
                titles = [S[x]["title"] for x in sorted(u["sessions"], key=lambda x: -(S[x]["lastTurn"] or 0))]
                es = u["entries"]
                own_title, own_what = deliverable_identity(es)
                if own_what or not u["purpose"]:
                    u["purpose"] = own_what or u["purpose"]
                if own_title:
                    u["name"] = own_title
                    continue
                if titles:   # no readable title inside: the newest session's title, never the file name
                    u["name"] = titles[0]
                    continue
                common = os.path.commonprefix([stem_of(e) for e in es]).strip("-")
                if len(es) == 1 or len(common.split("-")) >= 2:
                    u["name"] = humanize(common if len(es) > 1 else stem_of(es[0]))
                else:
                    u["name"] = titles[0] if titles else humanize(stem_of(es[0]))

        # ---- published artifacts and the unit each belongs to
        arts, gal = self._artifacts(S, all_recs, units, map_unit, now)
        arts_by_unit = collections.defaultdict(list)
        for a in arts.values():
            if a["unit"]:
                arts_by_unit[a["unit"]].append(a)
        pr_repo, pr_names = pr_titles()

        def split_assets(outputs, unit_arts):
            """A unit's assets and its working files, each latest first. Older versions of the same
            file or page are working files, counted on the newest as `earlier`."""
            assets, working = [], []
            art_labels = {(a["title"] or "").lower() for a in unit_arts}
            groups = collections.defaultdict(list)
            for a in unit_arts:
                groups[("art", a["entry"]["kind"], re.sub(r"\s+", " ", a["entry"]["label"].lower()))].append(a["entry"])
            for o in outputs:
                if o["type"] == "file":
                    if o["kind"] == "Page" and o["label"].lower() in art_labels:
                        continue   # published: listed once, as the page, which opens in the browser
                    groups[version_key(o["_path"])].append(o)
                elif o["type"] == "pr":
                    n = int(o["label"].rsplit(" ", 1)[-1]) if o["label"].rsplit(" ", 1)[-1].isdigit() else None
                    name = pr_names.get(n) if n and pr_repo and "/%s/pull/" % pr_repo in o["url"] else None
                    e = {"label": asset_label(name) if name else o["label"], "kind": "Pull request", "at": o["at"],
                         "url": o["url"], "state": o.get("state") or None}
                    if o.get("sessionTitle"):
                        e["sessionTitle"] = o["sessionTitle"]
                    assets.append(e)

            def file_entry(o):
                e = {"label": asset_label(o["label"]), "kind": "Document" if o["kind"] == "PDF" else o["kind"], "at": o["at"]}
                for k in ("session", "sessionTitle", "where", "archived"):
                    if o.get(k):
                        e[k] = o[k]
                return e
            for gkey, g in groups.items():
                g.sort(key=lambda o: -(o["at"] or 0))
                if gkey[0] == "art":
                    head, rest = dict(g[0]), [dict(x) for x in g[1:]]
                    is_asset = True
                else:
                    head, rest = file_entry(g[0]), [file_entry(x) for x in g[1:]]
                    is_asset = file_is_asset(g[0]["_path"], g[0]["kind"])
                if rest:
                    head["earlier"] = len(rest)
                (assets if is_asset else working).append(head)
                working.extend(rest)
            assets.sort(key=lambda e: -(e["at"] or 0))
            working.sort(key=lambda e: -(e["at"] or 0))
            return assets[:200], working[:200]

        # roll children's sessions into the sidebar state of parents only for display, not ownership
        out_units = {}
        for key, u in units.items():
            ss = sorted((S[x] for x in u["sessions"]), key=lambda s: -(s["lastTurn"] or 0))
            if u.get("needsSessions") and not ss:
                continue
            uw = [w for w in waits if w["unit"] == key]
            live = [w for w in uw if not w["cleared"] and not w["stale"] and not w["held"] and not w.get("folded")]
            older = [w for w in uw if not w["cleared"] and w["stale"]]
            working = [s for s in ss if s["state"] == "working"]
            last_turn = ss[0]["lastTurn"] if ss else 0
            last_human = max([s["lastHuman"] or 0 for s in ss] or [0])
            if working:
                state = "working"
            elif live:
                state = "waiting"
            elif ss and now - last_turn < WEEK:
                state = "finished"
            else:
                state = "quiet"
            with_recap = [s for s in ss if s["recap"]]
            stands = with_recap[0]["recap"] if with_recap else ""
            undone = not_done([x["recap"] for x in with_recap]) if u["kind"] == "deliverable" else []
            # A pull request a finished session opened, now merged, is noted on its entry.
            merged, murls = [], set()
            for x in ss:
                if x["state"] != "finished" or now - (x["lastTurn"] or 0) > WEEK:
                    continue
                for pr in x["rec"].get("prs") or []:
                    if pr.get("state") == "MERGED" and pr.get("url") and not pr.get("onlySeen") and pr["url"] not in murls:
                        murls.add(pr["url"])
                        merged.append({"n": pr.get("prNumber"), "url": pr["url"], "at": pr.get("mergedSeenAt"), "session": x["title"]})
            outputs, seen_urls, seen_files = [], set(), set()

            def add_file(f):
                k = norm_path(f)
                if k in seen_files:
                    return
                seen_files.add(k)
                kind = output_kind(k)
                if not kind:
                    return
                try:
                    mt = int(os.path.getmtime(k) * 1000)
                except OSError:
                    return
                o = {"type": "file", "label": doc_title(k), "kind": kind, "at": mt, "_path": k}
                lw = writer.get(k)
                if lw:
                    o["session"], o["sessionTitle"] = S[lw[1]]["token"], S[lw[1]]["title"]
                else:
                    # Made by a script the session ran, which leaves no record of the write: the
                    # session working on this item when the file changed is the one that made it.
                    near = [x for x in ss if (x["created"] or 0) - 600000 <= mt <= (x["lastTurn"] or 0) + 600000]
                    if near:
                        x = max(near, key=lambda x: x["created"] or 0)
                        o["session"], o["sessionTitle"], o["during"] = x["token"], x["title"], True
                    elif k in arch_writer:
                        o["archived"] = True
                outputs.append(o)
            for s in ss:
                for a in s["rec"].get("publishedArtifacts") or []:
                    if a.get("url") and a["url"] not in seen_urls:
                        seen_urls.add(a["url"])
                        outputs.append({"label": clean(a.get("title") or "Published page"), "url": a["url"],
                                        "at": a.get("updatedAt"), "type": "page", "sessionTitle": s["title"]})
                for p in s["rec"].get("prs") or []:
                    if p.get("url") and p["url"] not in seen_urls and not p.get("onlySeen"):
                        seen_urls.add(p["url"])
                        outputs.append({"label": "Pull request %s" % p.get("prNumber"), "url": p["url"], "at": s["lastTurn"],
                                        "type": "pr", "state": (p.get("state") or "").lower(), "sessionTitle": s["title"]})
                for f in s["files"]:
                    add_file(f)
            if u["kind"] == "deliverable":
                for e in u["entries"]:
                    base = os.path.join(REPO, "Deliverables", e)
                    if os.path.isdir(base):
                        for root, dirs, fs in os.walk(base):
                            dirs[:] = [d for d in dirs if not d.startswith(".")] if root.count(os.sep) - base.count(os.sep) < 2 else []
                            for fn in fs:
                                add_file(os.path.join(root, fn))
                    else:
                        add_file(base)
            # A page that was also published is listed once, as the published page, which opens in the browser.
            pages = {o["label"].lower() for o in outputs if o["type"] == "page"}
            outputs = [o for o in outputs if not (o["type"] == "file" and o["kind"] == "Page" and o["label"].lower() in pages)]
            # Two files with the same title get the folder they sit in, as words, to tell them apart.
            dup = collections.Counter(o["label"].lower() for o in outputs if o["type"] == "file")
            for o in outputs:
                if o["type"] == "file" and dup[o["label"].lower()] > 1 and o.get("_path"):
                    o["where"] = humanize(os.path.basename(os.path.dirname(o["_path"])))
            assets, working_files = split_assets(outputs, arts_by_unit.get(key, []))
            for o in outputs:
                o.pop("_path", None)
            outputs.sort(key=lambda o: -(o["at"] or 0))
            moves = []
            for s in ss:
                if now - (s["lastTurn"] or 0) > WEEK:
                    continue
                if s["recap"]:
                    moves.append({"at": s["recapAt"] or s["lastTurn"], "tag": "Moved", "text": plain_text(s["recap"]), "session": s["title"]})
                for d in s["decisions"]:
                    moves.append({"at": d["ts"], "tag": "Decided", "text": "You chose “%s” on: %s" % (plain_text(d["chose"], 200), plain_text(d["ask"], 300)),
                                  "session": s["title"]})
            moves.sort(key=lambda m: -(m["at"] or 0))
            entry_mark = max([s["lastTurn"] or 0 for s in ss] or [0])
            files = []
            if u["kind"] == "deliverable":
                for e in u["entries"]:
                    ext = os.path.splitext(e)[1].lstrip(".").upper() if not dentries[e]["dir"] else "Folder"
                    files.append({"name": e, "type": ext or "File", "at": dentries[e]["mtime"]})
            name = u["name"] if u["kind"] == "session" else re.sub(r"\s*[\u2014\u2013]\s*", ": ", u["name"] or "")
            ou = {"key": key, "kind": u["kind"], "name": name or u["name"], "parent": u.get("parent"), "personal": u.get("personal", False),
                  "purpose": plain_text(u.get("purpose", "")), "stage": u.get("stage", ""), "state": state,
                  "lastTurn": last_turn, "lastHuman": last_human or None, "age": last_turn or u.get("mtime") or 0,
                  "stands": plain_text(stands), "sessions": [s["token"] for s in ss], "waits": [w["id"] for w in uw],
                  "nWaiting": len(live), "nOlder": len(older), "working": [s["token"] for s in working],
                  "outputs": outputs[:150], "nOutputs": len(outputs), "assets": assets, "workingFiles": working_files,
                  "moves": moves[:14], "files": files, "notDone": [plain_text(x) for x in undone], "merged": merged[:3],
                  "active": bool(ss) and now - last_turn < WEEK,
                  "cleared": key in cleared.get("entries", {}) and cleared["entries"][key] >= entry_mark,
                  "mark": entry_mark}
            pick = [x for x in ss if not x["rec"].get("scheduledTaskId")] or ss
            ou["newest"] = max(pick, key=lambda x: max(x["created"] or 0, x["lastHuman"] or 0))["token"] if pick else None
            # An operation whose run reader offers a summary leads its card with it: the reader decides, and
            # reads only on a Mac where the run's job is installed from this repo.
            run_card = runs_reader.card(key, CARD_TEXT) if runs_reader is not None else None
            if run_card:
                ou["ops"] = run_card["ops"]
                # Lead with the run; a side session's note moves under it with the sessions.
                ou["sideNote"] = ou["stands"]
                ou["stands"] = run_card.get("stands") or ou["stands"]
                lr = ou["ops"].get("lastRun")
                if lr:
                    run_at = lr.get("end") or lr["at"]
                    if run_at > ou["lastTurn"]:
                        ou["lastTurn"] = run_at
                        ou["age"] = run_at
                        ou["active"] = now - run_at < WEEK
                        ou["mark"] = max(ou["mark"], run_at)
                        if ou["state"] in ("quiet", "finished"):
                            ou["state"] = "working" if lr["outcome"] == "running" else "finished"
            if key == "o:design-pipeline":
                ou["ops"] = {"schedule": "On demand, one run per feature", "nextRun": None, "lastRun": None, "history": []}
            out_units[key] = ou

        # an artifact whose unit didn't make the board (or has none) is unplaced
        unplaced = sorted((a["entry"] for a in arts.values() if a["unit"] not in out_units), key=lambda e: -(e["at"] or 0))

        sessions_out = {}
        for s in S.values():
            p = S.get(s["parent"])
            r = s["rec"]
            # Seen since its turn ended, by the app's own unread marks, else by when the owner last opened it
            if s["state"] in ("finished", "waiting", "quiet"):
                if unread is not None:
                    seen = s["sid"] not in unread["unread"]
                else:
                    seen = (r.get("lastFocusedAt") or 0) >= (r.get("lastTurnEdgeAt") or 0)
            else:
                seen = None
            mp = None
            if seen is False and s["state"] == "finished":
                mp = moved_past(s["unit"], s["ownTurn"], {s["sid"]})
                mp = {"by": mp["by"], "at": mp["at"]} if mp else None
            sessions_out[s["token"]] = {
                "token": s["token"], "title": s["title"], "unit": s["unit"], "state": s["state"], "note": s["note"],
                "link": "claude://claude.ai/epitaxy/" + s["sid"], "created": s["created"], "lastTurn": s["lastTurn"],
                "turnStart": s["turnStart"], "lastHuman": s["lastHuman"], "plan": s["plan"], "recap": s["recap"],
                "parentTitle": p["title"] if p else None, "superseded": s["superseded"],
                "seen": seen, "report": s["report"], "movedPast": mp,
                "stalled": {"reason": s["stall"]["reason"], "at": s["stall"]["at"]} if s["stall"] else None,
                "wait": next((w["id"] for w in waits if w.get("sid") == s["sid"]), None),
                "children": [S[k]["token"] for k in children_of[s["sid"]]],
                # its background subagents still running, newest first, and whether it waits on them
                "subagents": [{"task": report_line(x["task"], limit=120) or "A task with no name", "startedAt": x["startedAt"]}
                              for x in s["subs"] if x["shape"] != "foreground"],
                "onSubagent": s["state"] == "working" and s["onSub"],
                # background jobs it started still running, oldest first, and whether it waits on them
                "jobs": [{"task": report_line(j["task"], limit=120) or "A background job", "startedAt": j["startedAt"],
                          "detached": j["detached"]} for j in s["jobs"]],
                "onJob": s["state"] == "working" and s["onJob"] and not s["onSub"]}
        for w in waits:
            w.setdefault("movedPast", None)
            w.setdefault("folded", False)
            for k in ("sid", "_raw", "_labels", "_asker", "_report", "_prUrl"):
                w.pop(k, None)
        waits.sort(key=lambda w: -(w["since"] or 0))

        # ---- sidebar order, Working on, Right now
        def kids(k):
            return sorted([x for x in out_units.values() if x["parent"] == k], key=lambda x: -(x["age"] or 0))
        top = [u for u in out_units.values() if not u["parent"]]
        projects = sorted([u for u in top if u["kind"] == "project"], key=lambda u: -(u["age"] or 0))
        operations = sorted([u for u in top if u["kind"] == "operation"], key=lambda u: -(u["age"] or 0))
        deliverables = sorted([u for u in top if u["kind"] == "deliverable"], key=lambda u: -(u["age"] or 0))
        loose = sorted([u for u in top if u["kind"] == "session"], key=lambda u: -(u["age"] or 0))

        def tree(lst):
            out = []
            for u in lst:
                out.append(u["key"])
                out.extend(c["key"] for c in kids(u["key"]))
            return out
        working_on = sorted([u for u in out_units.values() if u["lastHuman"] and now - u["lastHuman"] < WORKING_ON_MS],
                            key=lambda u: -u["lastHuman"])
        # Right now is today's work: every session they have messaged since the workday
        # began at 04:00, the sessions those started today, and whatever they are running. A waiting one
        # stays in Your turn until they answer it or mark it done for now; the list starts empty each day.
        live_ids = {w["id"] for w in waits if not w["cleared"] and not w["stale"] and not w["held"] and not w.get("folded")}
        d0 = datetime.datetime.now()
        start = d0.replace(hour=4, minute=0, second=0, microsecond=0)
        if d0 < start:
            start -= datetime.timedelta(days=1)
        day0 = int(start.timestamp() * 1000)
        by_token = {x["token"]: x for x in S.values()}
        mine = {t for t, x in sessions_out.items() if (x["lastHuman"] or 0) >= day0}
        mine_sids = {by_token[t]["sid"] for t in mine}
        started = {t for t, x in sessions_out.items()
                   if (x["created"] or 0) >= day0 and set(by_token[t]["family"]) & mine_sids}
        right_now = [sessions_out[t] for t in mine | started]
        for x in right_now:
            x["yourTurn"] = x["state"] == "waiting" and x.get("wait") in live_ids
        wait_by_id = {w["id"]: w for w in waits}
        order = {"waiting": 0, "working": 1, "finished": 2, "quiet": 3}
        # Your turn runs longest-waiting first; the other groups newest first.
        rank = lambda s: 0 if s.get("yourTurn") else (1 if s["state"] == "working" else 2)
        right_now.sort(key=lambda s: (rank(s), (s["lastTurn"] or 0) if s.get("yourTurn") else -(s["lastTurn"] or 0)))

        # counts.waiting is the one number the rail, the Needs you header and the tab title show
        live_waits = [w for w in waits if not w["cleared"] and not w["stale"] and not w["held"] and not w.get("folded")]
        counts = {"waiting": len(live_waits),
                  "stops": sum(1 for w in live_waits if w["stops"]),
                  "quick": sum(1 for w in live_waits if w["quick"]),
                  "stalled": sum(1 for w in live_waits if w["kind"] == "stalled"),
                  "held": sum(1 for w in waits if w["held"] and not w["cleared"]),
                  "unseen": sum(1 for x in sessions_out.values()
                                if x["state"] == "finished" and x["seen"] is False and not x["movedPast"]
                                and now - (x["lastTurn"] or 0) < WEEK),
                  "carried": sum(1 for w in live_waits if w["movedPast"]),
                  "folded": sum(1 for w in waits if w["folded"] and not w["cleared"] and not w["stale"]),
                  "foldedUnseen": sum(1 for x in sessions_out.values()
                                      if x["state"] == "finished" and x["seen"] is False and x["movedPast"]
                                      and now - (x["lastTurn"] or 0) < WEEK),
                  "pulls": sum(1 for w in live_waits if w.get("pull")),
                  "decide": sum(1 for w in live_waits if w["kind"] == "decide"),
                  "review": sum(1 for w in live_waits if w["kind"] == "review"),
                  "step": sum(1 for w in live_waits if w["kind"] == "step"),
                  "working": sum(1 for s in sessions_out.values() if s["state"] == "working"),
                  "finished": sum(1 for u in out_units.values() if u["active"] and u["state"] == "finished"),
                  "stale": sum(1 for w in waits if w["stale"] and not w["cleared"]),
                  "yourTurn": sum(1 for s in right_now if s.get("yourTurn")),
                  "sessionsWeek": sum(1 for s in S.values() if now - (s["lastTurn"] or 0) < WEEK)}
        model = {"asOf": now, "buildMs": int((time.time() - t0) * 1000), "counts": counts,
                 "units": out_units, "sessions": sessions_out, "waits": waits,
                 "sidebar": {"projects": tree(projects), "operations": tree(operations),
                             "deliverables": [u["key"] for u in deliverables], "loose": [u["key"] for u in loose]},
                 "workingOn": [u["key"] for u in working_on], "rightNow": [s["token"] for s in right_now],
                 "rewriting": self.rw.busy(),
                 "pulls": pulls, "runs": runs,
                 # artifacts found that reach no unit (Find shows the count), and the artifacts themselves
                 "assetsUnplaced": len(unplaced), "unplacedAssets": unplaced,
                 "board": {"readAt": now, "readers": {"sessions": {"ok": True, "at": now},
                                                      "gallery": {"ok": bool(gal.get("ok")), "at": gal.get("at"), "error": gal.get("error")},
                                                      "seen": {"ok": unread is not None, "at": now},
                                                      "github": {"ok": pulls["ok"], "at": pulls["at"], "error": pulls["error"]},
                                                      "runs": {"ok": runs_ok, "at": runs_at, "error": runs_err},
                                                      # rewrites off for want of the claude command, and a missing
                                                      # or unreadable config.json, each say why on every page
                                                      "rewrite": {"ok": self.rw.off_reason is None, "at": now, "error": self.rw.off_reason},
                                                      "config": {"ok": config.CONFIG_PROBLEM is None, "at": now, "error": config.CONFIG_PROBLEM}}},
                 "clearedLog": cleared.get("log", [])[-20:]}
        if self._mp_save:
            self.mp_settled = {k: v for k, v in self.mp_settled.items() if now - (v.get("at") or 0) < 30 * 86400 * 1000}
            try:
                tmp = self.mp_path + ".tmp"
                with open(tmp, "w") as fh:
                    json.dump(self.mp_settled, fh)
                os.replace(tmp, self.mp_path)
            except OSError:
                pass
            self._mp_save = False
        return model


def watch_paths():
    """Files and folders whose change should rebuild the board, beyond the session records and
    transcripts board_server.py already watches: the app's unread marks, and the readers' files."""
    paths = [APP_STORAGE]
    try:
        logs = glob.glob(os.path.join(APP_STORAGE, "*.log"))
        if logs:
            paths.append(max(logs, key=os.path.getmtime))
    except OSError:
        pass
    paths += [os.path.join(REPO, "Projects"), os.path.join(REPO, "Operations"), os.path.join(REPO, "Deliverables")]
    # the record of each subagent running at the last build: its finished flag ends the wait on it
    paths += sorted(SUBAGENTS.watch)
    for reader in (gh_reader, runs_reader, gallery_reader):
        if reader is not None:
            try:
                paths += reader.watch_paths()
            except Exception:   # noqa: BLE001
                pass
    return paths


if __name__ == "__main__":
    import sys
    now_flag = "--rewrite-now" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if gallery_reader is not None:   # a one-off build reads the stored gallery; only the live reader calls
        gallery_reader.calls_allowed = False
    b = Builder(rewrite_on=now_flag)
    if gh_reader is not None:   # a one-off build waits briefly for GitHub's first answer
        end = time.time() + 15
        while time.time() < end and not gh_reader.get().get("tried"):
            time.sleep(0.5)
    m = b.build()
    if now_flag and b.rw.busy():
        print("rewriting %d items..." % b.rw.busy())
        b.rw.drain()
        m = b.build()
    b.cache.save()
    if b.pubs is not None:
        b.pubs.save()
    sys.argv = [sys.argv[0]] + args
    if len(sys.argv) > 1:
        json.dump(m, open(sys.argv[1], "w"), indent=1)
    c = m["counts"]
    print("built in %d ms: %s" % (m["buildMs"], c))
