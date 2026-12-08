"""Scheduled runs, stage by stage, for the work board.

Read only: it reads launch agent plists, the design pipeline's STATE.md files, and whatever each operation's
own reader reads. It never loads, unloads or edits a launch agent and never starts a run. A scheduled run
shows only when its launch agent is installed on this Mac and runs a program from this repo folder
(config.job_here), so a teammate's board lists no one else's schedule. The one thing it writes is under
the board's own data, live/runs/: how long finished runs took, so "usual length" survives a restart, and
whatever an operation's reader keeps there.

An operation shows its runs on Processes in one of two ways:

    Operations/<slug>/board_runs.py   its own reader, for runs that need reading from logs or records. It
        defines RUNS, a list of (name, launch agent label or None, reader), where reader(now) returns one
        run; optionally watch_paths(), the files whose change should rebuild the board; and optionally
        card(unit_key, text), the run summary that unit's card leads with. After the file loads, the board
        sets its `board` to this module, so a reader uses the helpers here (board.stage, board.next_fire,
        board.job_here and the rest) and imports nothing from the board.
    <POS_DATA>/runs/<slug>/last-run.json   for an operation with no reader: the run writes its own record,
        and it shows under the operation's card. The record:
            name        the run's name, else the folder's name
            job         optional: its launch agent label, for the schedule and the next run
            schedule    optional: the schedule in words, when there is no job
            started, finished   local "YYYY-MM-DD HH:MM:SS" or ISO 8601 times; finished is absent while it runs
            outcome     ok | partial | failed | running | waiting | stopped | skipped
            stages      [{id, label, outcome, note}] in the order they run
            step        what the owner does about it, in words; needsYou whether they must act
            meant       optional: what the failure meant for the rest of the run
            history     optional: earlier runs in the same shape, newest first

    read(now_ms=None) -> {"ok": bool, "at": ms, "error": str or None, "items": [run, ...]}

Each run (the shape of `runs` in the model):

    key, unit, name, schedule (words), next (ms or None), last, gate, history, stalled
    last    {started, finished (ms or None), outcome, stages, failedStage, step, needsYou, meant, partial?}
            outcome: ok | partial | failed | running | waiting | stopped | skipped
              partial = finished, but a stage failed and the run carried on
              waiting = nothing failed; the rest waits (stages held for a later day, a run at a gate)
              stopped = it began and its process is gone without a finish line
    stages  [{id, label (words), outcome: ok|failed|skipped|running|waiting, attempts, note}] in the order they run;
            extra keys where known: seconds, bestEffort, atGate
    failedStage {id, label} or None (the first stage that failed); failedStages lists them all
    step    what the person does about it, in words, or None; needsYou says whether they must act
    gate    {name, number, since (ms), waitingOn, words} or None (the design pipeline run)
    history [{date, title, note, outcome, failedStage, step, stages}] newest first; a history run's stages
            may also be `unknown`, where the record doesn't say how a stage went
    process, processName, processUnit: the process the run belongs to, so two runs of one process
            (two design pipeline runs) show side by side on Processes; processUnit is the card it opens.
    runName the run's own name when a process runs more than once at a time (the pipeline's feature), else None
    cardWord optional: the word after the day in the run's card name, such as "night" for "Sunday night"; else "run"
    phases  [{name, stages: [stage ids], starts (words) or None, gate (words) or None}] in order: the
            process's workflow grouped into phases, one column each on Processes

No paths, ids or codes appear in any text, and no customer names: a reader keeps counts, not names.

`watch_paths()` lists the files and folders whose change matters. `card(unit_key, text)` asks the readers
for a unit's run summary. From the shell: `python3 sources/runs.py`.
"""
import datetime
import glob
import importlib.util
import json
import os
import plistlib
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

HOME = config.HOME
REPO = config.REPO
POS = config.POS_DATA
LAUNCH = config.LAUNCH_AGENTS
LIVE = config.LIVE
STORE = os.path.join(LIVE, "runs")
# A run folder sits in runs/, or in pipeline/runs/ where the pipeline's method files share a pipeline/ folder.
PIPE_RUNS = [os.path.join(REPO, "Operations", "design-pipeline", "runs"),
             os.path.join(REPO, "Operations", "design-pipeline", "pipeline", "runs")]
LENGTHS = os.path.join(STORE, "lengths.json")
REPORTS = os.path.join(POS, "runs")          # <slug>/last-run.json, for an operation with no reader of its own
READERS = config.READERS                      # where Operations/<slug>/board_runs.py is looked for: REPO, but for a test
job_here = config.job_here

HOUR, DAY = 3600 * 1000, 86400 * 1000
ACRONYMS = {"ai": "AI", "mcp": "MCP", "ux": "UX", "ui": "UI", "prd": "PRD", "api": "API"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


# ---------------------------------------------------------------- small helpers
def now_ms():
    return int(time.time() * 1000)


def local_ms(s):
    """A local, zone-less time string ('2026-03-30 09:00:03' or with a T) as ms."""
    if not s:
        return None
    try:
        return int(datetime.datetime.strptime(s[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S").timestamp() * 1000)
    except ValueError:
        return None


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def read_text(path, limit=None):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read() if limit is None else f.read(limit)
    except OSError:
        return None


def when_words(ms):
    d = datetime.datetime.fromtimestamp(ms / 1000)
    return "%s %d %s at %02d:%02d" % (WEEKDAYS[(d.weekday() + 1) % 7], d.day, MONTHS[d.month - 1], d.hour, d.minute)


def day_words(ms):
    d = datetime.datetime.fromtimestamp(ms / 1000)
    return "%d %s" % (d.day, MONTHS[d.month - 1])


def span_words(ms):
    m = int(round(ms / 60000))
    if m < 60:
        return "%d min" % m
    return "%d h %02d min" % (m // 60, m % 60)


def median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


# ---------------------------------------------------------------- launch agents
def load_plist(label):
    try:
        with open(os.path.join(LAUNCH, label + ".plist"), "rb") as f:
            return plistlib.load(f)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None


def intervals_of(plist):
    sci = (plist or {}).get("StartCalendarInterval")
    if isinstance(sci, dict):
        return [sci]
    return [x for x in sci or [] if isinstance(x, dict)]


def next_fire(intervals, after_dt):
    """The first time after `after_dt` any calendar interval fires. A missing key means any; Weekday 0 and 7 are Sunday."""
    best = None
    for iv in intervals:
        hours = [iv["Hour"]] if "Hour" in iv else range(24)
        minutes = [iv["Minute"]] if "Minute" in iv else range(60)
        for add in range(0, 800):
            day = after_dt.date() + datetime.timedelta(days=add)
            if "Month" in iv and iv["Month"] != day.month:
                continue
            if "Day" in iv and iv["Day"] != day.day:
                continue
            if "Weekday" in iv and iv["Weekday"] % 7 != (day.weekday() + 1) % 7:
                continue
            for h in hours:
                for m in minutes:
                    cand = datetime.datetime(day.year, day.month, day.day, h, m)
                    if cand > after_dt and (best is None or cand < best):
                        best = cand
            if best is not None and best.date() <= day:
                break
    return best


def schedule_words(intervals):
    if not intervals:
        return "No schedule"
    times = {(iv.get("Hour"), iv.get("Minute", 0)) for iv in intervals}
    if len(times) == 1:
        h, m = next(iter(times))
        at = "at %02d:%02d" % (h, m) if h is not None else "every hour"
        days = sorted({iv["Weekday"] % 7 for iv in intervals if "Weekday" in iv})
        if any("Month" in iv and "Day" in iv for iv in intervals):
            iv = intervals[0]
            return "On %d %s %s" % (iv["Day"], MONTHS[iv["Month"] - 1], at)
        if days == [1, 2, 3, 4, 5]:
            return "Weekdays %s" % at
        if len(days) == 1:
            return "Every %s %s" % (WEEKDAYS[days[0]], at)
        if days:
            return "Every %s %s" % (", ".join(WEEKDAYS[d][:3] for d in days), at)
        return "Every day %s" % at
    return "On a schedule"


# ---------------------------------------------------------------- stage tables
# The design pipeline, from its pipeline/CLAUDE.md table: id, words, gate number (None for a pass), gate heading in STATE.md
PIPE_STAGES = [
    ("brief", "Writing the brief", None, None),
    ("gate0", "Brief check: the run owner approves or corrects the brief", 0, "Brief check"),
    ("1a", "Pass 1, stage A: three directions drawn as happy paths", None, None),
    ("rev-direction", "Direction review", None, None),
    ("gate1", "Direction check: the run owner chooses a direction", 1, "Direction check"),
    ("1b", "Pass 1, stage B: the chosen direction drawn in full", None, None),
    ("rev-concept", "Concept review", None, None),
    ("gate2", "Concept check: the run owner reviews the concept and the review", 2, "Concept check"),
    ("2", "Pass 2: the concept in the product's own UI", None, None),
    ("3", "Pass 3: rebuilt on the product's own components", None, None),
    ("gate3", "Final review: the run owner signs off pass 3 and the feedback to elevate", 3, "Final review"),
]


# ---------------------------------------------------------------- phases: each process's workflow in columns
# Nothing in the runs' own records names these. They come from each process's launch agents, stage table and
# gates; the pipeline's come from its stage table and gates.
def phase(name, stages, starts=None, gate=None):
    return {"name": name, "stages": list(stages), "starts": starts, "gate": gate}


def at_words(intervals):
    """When a phase starts: 'Sunday at 20:00' for one weekly time, 'every day at 19:56' for a daily one, else None."""
    times = {(iv.get("Hour"), iv.get("Minute", 0)) for iv in intervals or []}
    days = sorted({iv["Weekday"] % 7 for iv in intervals or [] if "Weekday" in iv})
    if len(times) != 1:
        return None
    h, m = next(iter(times))
    if h is None:
        return None
    if len(days) == 1:
        return "%s at %02d:%02d" % (WEEKDAYS[days[0]], h, m)
    return "every day at %02d:%02d" % (h, m) if not days else None


PIPE_PHASES = [phase("Brief", ["brief", "gate0"], gate="Gate 0: Brief check"),
               phase("Pass 1A", ["1a", "rev-direction", "gate1"], gate="Gate 1: Direction check"),
               phase("Pass 1B", ["1b", "rev-concept", "gate2"], gate="Gate 2: Concept check"),
               phase("Pass 2", ["2"]),
               phase("Pass 3", ["3", "gate3"], gate="Gate 3: Final review")]


def stage(id_, label, outcome, attempts=0, note="", **extra):
    d = {"id": id_, "label": label, "outcome": outcome, "attempts": attempts, "note": note}
    d.update(extra)
    return d


# ---------------------------------------------------------------- lengths (for "usual length")
def record_length(key, tag, started, finished):
    """Remember how long a finished run took, once per run."""
    if not started or not finished or finished <= started:
        return
    book = load_json(LENGTHS, {}) or {}
    rows = book.setdefault(key, {})
    if tag not in rows:
        rows[tag] = int(finished - started)
        try:
            write_json(LENGTHS, book)
        except OSError:
            pass


def usual_length(key, exclude=None):
    rows = (load_json(LENGTHS, {}) or {}).get(key, {})
    return median([v for k, v in rows.items() if k != exclude])


def is_stalled(key, last, now, tag=None, waiting_on_limit=False):
    """A run still going past twice its usual length. A deliberate wait (usage limit, shared lock) is not a stall."""
    if not last or last.get("outcome") != "running" or waiting_on_limit or not last.get("started"):
        return False
    usual = usual_length(key, exclude=tag)
    return bool(usual) and (now - last["started"]) > 2 * usual


# ---------------------------------------------------------------- a shared lock (is the run's process alive?)
def lock_alive(owner_file, job):
    """True when `owner_file` (a lock's one-line owner record: job=<name> pid=<n>) names `job` and its process is alive."""
    txt = read_text(owner_file)
    if not txt:
        return False
    j = re.search(r"job=(\S+)", txt)
    p = re.search(r"pid=(\d+)", txt)
    if not j or not p or j.group(1) != job:
        return False
    try:
        os.kill(int(p.group(1)), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


# ---------------------------------------------------------------- a run record as a history entry
def history_entry(rec):
    f = rec.get("failedStage")
    if rec["outcome"] == "ok":
        title, note = "Finished all %d stages" % len(rec["stages"]), ""
    elif f:
        n = next((s["note"] for s in rec["stages"] if s["id"] == f["id"]), "")
        title, note = "%s failed" % f["label"], " ".join(x for x in (n, rec.get("meant")) if x and x not in (n or ""))
        note = (n + (" " + rec["meant"] if rec.get("meant") and rec["meant"] not in n else "")).strip()
    else:
        title, note = "Ended %s" % rec["outcome"], ""
    return {"date": rec["date"], "title": title, "note": note, "outcome": rec["outcome"], "failedStage": f,
            "step": rec.get("step"), "stages": rec["stages"]}


# ================================================================ Design pipeline
def _clean_waiting(text):
    """'the run owner, to review `pass1/CONCEPT.html` and answer its five decisions.' -> words the owner reads."""
    m = re.search(r",\s*to (.+?)\.?$", text.strip())
    body = m.group(1) if m else text.strip().rstrip(".")
    body = re.sub(r"`([^`]*?/)?([^`/.]+)(\.[A-Za-z0-9]+)?`", lambda mm: "the " + mm.group(2).replace("-", " ").replace("_", " ").lower(), body)
    body = body.replace("the the ", "the ")
    return body[:1].upper() + body[1:] + "."


def pipeline_run(path, now):
    state = read_text(os.path.join(path, "STATE.md"))
    if not state:
        return None
    slug = os.path.basename(path)
    sm = re.search(r"^Stage:\s*(.+?)\.\s*Waiting on:\s*(.+)$", state, re.M)
    stage_name = sm.group(1).strip() if sm else ""
    waiting_on = sm.group(2).strip() if sm else ""
    heads = re.findall(r"^### (.+)$", state.split("## Gates", 1)[1].split("## Log", 1)[0], re.M) if "## Gates" in state else []
    dates = re.findall(r"^(?:- )?(\d{4}-\d\d-\d\d)\b", state, re.M)
    first_day = min(dates) if dates else None
    last_day = max(dates) if dates else None
    mt = None
    try:
        mt = int(os.stat(os.path.join(path, "STATE.md")).st_mtime * 1000)
    except OSError:
        pass
    # The log dates its lines by day only. The run reached the gate when it last wrote STATE.md, so the
    # file's time is the gate's time when it falls on the last logged day. On another day something
    # touched the file later, and the logged day's midnight keeps the day count right.
    since = local_ms(last_day + " 00:00:00") if last_day else mt
    if last_day and mt and datetime.datetime.fromtimestamp(mt / 1000).strftime("%Y-%m-%d") == last_day:
        since = mt
    gate_idx = next((i for i, s in enumerate(PIPE_STAGES) if s[3] and s[3].lower() == stage_name.lower()), None)
    stages = []
    for i, (sid, words, gnum, gname) in enumerate(PIPE_STAGES):
        if gate_idx is None:
            outcome = "waiting"
        elif i < gate_idx:
            outcome = "ok"
        elif i == gate_idx:
            outcome = "waiting"
        else:
            outcome = "waiting"
        note = ""
        if i == gate_idx:
            note = "Waiting on you since %s." % day_words(since) if since else "Waiting on you."
        stages.append(stage(sid, words, outcome, 0, note, atGate=(i == gate_idx)))
        if i > (gate_idx if gate_idx is not None else -1):
            stages[-1]["note"] = stages[-1]["note"] or "Not started."
    gate = None
    step = None
    if gate_idx is not None:
        g = PIPE_STAGES[gate_idx]
        gate = {"name": g[3], "number": g[2], "since": since, "waitingOn": "the run owner",
                "words": "Waiting at gate %d, the %s, since %s" % (g[2], g[3].lower(), day_words(since) if since else "an unknown date")}
        step = _clean_waiting(waiting_on) if waiting_on else None
    words = re.sub(r"^\d{4}-\d\d-\d\d-", "", slug).split("-")
    words = [ACRONYMS.get(w, w) for w in words]
    feature = " ".join(words)
    feature = feature[:1].upper() + feature[1:]
    last = {"started": local_ms(first_day + " 00:00:00") if first_day else None, "finished": None,
            "outcome": "waiting", "stages": stages, "failedStage": None, "failedStages": [],
            "step": step, "needsYou": gate is not None, "meant": None, "date": last_day}
    return {"key": "design-pipeline-" + re.sub(r"^\d{4}-\d\d-\d\d-", "", slug), "unit": "o:design-pipeline/" + slug,
            "name": "Design pipeline: %s" % feature, "schedule": "Started by hand; waits for its run owner at four gates",
            "next": None, "last": last, "gate": gate, "history": [], "stalled": False,
            "process": "design-pipeline", "processName": "Design pipeline", "processUnit": "o:design-pipeline",
            "runName": feature, "phases": [dict(p, stages=list(p["stages"])) for p in PIPE_PHASES]}


def pipeline_runs(now):
    out = []
    for p in sorted(p for root in PIPE_RUNS for p in glob.glob(os.path.join(root, "*", "STATE.md"))):
        r = pipeline_run(os.path.dirname(p), now)
        if r:
            out.append(r)
    return out


# ================================================================ operations' own readers
_READERS = {}   # path -> module, or False when it wouldn't load; each is loaded once, as the board loads its own code


def operation_readers():
    """[(slug, module or False)] for every Operations/<slug>/board_runs.py, each loaded once and given this module as `board`."""
    out = []
    for path in sorted(glob.glob(os.path.join(READERS, "Operations", "*", "board_runs.py"))):
        slug = os.path.basename(os.path.dirname(path))
        mod = _READERS.get(path)
        if mod is None:
            try:
                spec = importlib.util.spec_from_file_location("board_runs_" + re.sub(r"\W", "_", slug), path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                mod.board = sys.modules[__name__]
            except Exception:   # noqa: BLE001  a reader that won't load must not take the board down
                mod = False
            _READERS[path] = mod
        out.append((slug, mod))
    return out


def card(unit_key, text):
    """The run summary a unit's card leads with, from the first reader that offers one, else None."""
    for slug, mod in operation_readers():
        fn = getattr(mod, "card", None) if mod else None
        if fn is None:
            continue
        try:
            got = fn(unit_key, text)
        except Exception:   # noqa: BLE001
            got = None
        if got:
            return got
    return None


# ================================================================ runs an operation reports itself
OUTCOMES = {"ok", "partial", "failed", "running", "waiting", "stopped", "skipped"}
STAGE_OUTCOMES = {"ok", "failed", "skipped", "running", "waiting", "unknown"}


def report_ms(v):
    """A last-run.json time as ms: epoch seconds or ms, ISO 8601 with or without a zone, or local time."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v if v > 1e11 else v * 1000)
    if not isinstance(v, str) or not v.strip():
        return None
    try:
        d = datetime.datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
        return int(d.timestamp() * 1000)
    except ValueError:
        return local_ms(v)


def report_record(rec, now):
    """One run from a last-run.json record, as a `last`."""
    started, finished = report_ms(rec.get("started")), report_ms(rec.get("finished"))
    stages = []
    for i, s in enumerate(rec.get("stages") or []):
        if not isinstance(s, dict):
            continue
        out = s.get("outcome") if s.get("outcome") in STAGE_OUTCOMES else "ok"
        stages.append(stage(str(s.get("id") or i + 1), str(s.get("label") or "Step %d" % (i + 1)), out,
                            int(s.get("attempts") or 0), str(s.get("note") or "")))
    outcome = rec.get("outcome") if rec.get("outcome") in OUTCOMES else ("running" if not finished else "ok")
    failed = [s for s in stages if s["outcome"] == "failed"]
    step = rec.get("step") or None
    if not step and (failed or outcome in ("failed", "stopped")):
        step = "Ask a session to read what the run recorded and fix it."
    needs = rec.get("needsYou")
    needs = bool(needs) if needs is not None else outcome in ("failed", "partial", "stopped")
    last = {"started": started, "finished": finished if outcome != "running" else None, "outcome": outcome,
            "stages": stages, "failedStage": ({"id": failed[0]["id"], "label": failed[0]["label"]} if failed else None),
            "failedStages": [{"id": s["id"], "label": s["label"]} for s in failed], "step": step, "needsYou": needs,
            "meant": rec.get("meant") or None,
            "date": datetime.datetime.fromtimestamp(started / 1000).strftime("%Y-%m-%d") if started else None}
    if failed and outcome == "partial":
        last["partial"] = True
    return last


def report_run(slug, now):
    rec = load_json(os.path.join(REPORTS, slug, "last-run.json"))
    if not isinstance(rec, dict) or not report_ms(rec.get("started")):
        return None
    last = report_record(rec, now)
    if last["outcome"] in ("ok", "partial") and last["finished"]:
        record_length(slug, str(last["started"]), last["started"], last["finished"])
    job = rec.get("job")
    wi = intervals_of(load_plist(job)) if job and job_here(job) else []
    nxt = next_fire(wi, datetime.datetime.fromtimestamp(now / 1000)) if wi else None
    sched = schedule_words(wi) if wi else (rec.get("schedule") or "Started by hand")
    history = [history_entry(report_record(h, now)) for h in (rec.get("history") or [])[:8]
               if isinstance(h, dict) and report_ms(h.get("started"))]
    name = str(rec.get("name") or "").strip() or (slug.replace("-", " ").replace("_", " ")[:1].upper() + slug.replace("-", " ").replace("_", " ")[1:])
    return {"key": slug, "unit": "o:" + slug, "name": name, "schedule": sched,
            "next": int(nxt.timestamp() * 1000) if nxt else None, "last": last, "gate": None, "history": history,
            "stalled": is_stalled(slug, last, now, tag=str(last["started"])),
            "process": slug, "processName": name, "processUnit": "o:" + slug, "runName": None,
            "phases": [phase("Stages", [s["id"] for s in last["stages"]], at_words(wi))]}


def reported_slugs(with_reader):
    """Operations in this repo with no reader of their own whose runs wrote a last-run.json."""
    out = []
    for path in sorted(glob.glob(os.path.join(REPORTS, "*", "last-run.json"))):
        slug = os.path.basename(os.path.dirname(path))
        if slug not in with_reader and os.path.isdir(os.path.join(REPO, "Operations", slug)):
            out.append(slug)
    return out


# ================================================================ the reader
_LAST_GOOD = {}


def read(now=None):
    """Every run, built from the sources. One run that can't be read keeps its last good entry and sets ok false."""
    now = now_ms() if now is None else now
    items, bad = [], []

    def one(name, fn):
        try:
            r = fn()
        except Exception:   # noqa: BLE001  a reader must not take the board down
            bad.append(name)
            if name in _LAST_GOOD:
                items.append(_LAST_GOOD[name])
            return
        if r:
            _LAST_GOOD[name] = r
            items.append(r)

    readers = operation_readers()
    for slug, mod in readers:
        if not mod:
            bad.append("the %s reader" % slug.replace("-", " "))
            continue
        for name, label, fn in getattr(mod, "RUNS", []):
            if label and not job_here(label):   # not scheduled on this Mac from this repo
                continue
            one(name, lambda fn=fn: fn(now))
    try:
        for r in pipeline_runs(now):
            _LAST_GOOD["pipe:" + r["key"]] = r
            items.append(r)
    except Exception:   # noqa: BLE001
        bad.append("Design pipeline")
        items.extend(v for k, v in _LAST_GOOD.items() if k.startswith("pipe:"))
    for slug in reported_slugs({s for s, _ in readers}):
        one("report:" + slug, lambda slug=slug: report_run(slug, now))
    bad = [b[len("report:"):].replace("-", " ") if b.startswith("report:") else b for b in bad]
    return {"ok": not bad, "at": now, "error": ("Couldn't read: %s" % ", ".join(bad)) if bad else None, "items": items}


def watch_paths():
    """Files and folders whose change should rebuild the model."""
    paths = []
    for slug, mod in operation_readers():
        if not mod:
            continue
        paths += [os.path.join(LAUNCH, label + ".plist") for _, label, _ in getattr(mod, "RUNS", []) if label]
        try:
            paths += list(mod.watch_paths()) if hasattr(mod, "watch_paths") else []
        except Exception:   # noqa: BLE001
            pass
    paths += [p for root in PIPE_RUNS for p in glob.glob(os.path.join(root, "*", "STATE.md"))]
    paths += [REPORTS] + glob.glob(os.path.join(REPORTS, "*", "last-run.json"))
    return paths


# ---------------------------------------------------------------- shell
def _main(argv):
    res = read()
    print("ok=%s error=%s" % (res["ok"], res["error"]))
    for r in res["items"]:
        last = r["last"] or {}
        print("\n%s | %s | next %s | stalled %s" % (r["name"], r["schedule"], when_words(r["next"]) if r["next"] else "none", r["stalled"]))
        if r.get("nextWords"):
            print("  next, in words: %s" % r["nextWords"])
        if r["gate"]:
            print("  gate: %s" % r["gate"]["words"])
        if last:
            print("  last: %s, started %s, failed stage %s" % (last["outcome"], when_words(last["started"]) if last["started"] else "?",
                                                         last["failedStage"]))
            for s in last["stages"]:
                print("    %-4s %-8s %s %s" % (s["id"], s["outcome"], s["label"], ("| " + s["note"]) if s["note"] else ""))
            if last.get("step"):
                print("  step: %s" % last["step"])
        for h in r["history"][:4]:
            print("  history %s: %s | %s | step: %s" % (h["date"], h["title"], h["note"], h.get("step")))
    if "--json" in argv:
        print(json.dumps(res, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
