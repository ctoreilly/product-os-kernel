"""An example reader: how an operation shows runs the board has to read from a log.

Copy this file to Operations/<slug>/board_runs.py and change the four settings below. The board loads every
Operations/*/board_runs.py at start, then sets the module global `board` to its runs reader
(app/sources/runs.py), so a reader uses board.report_record, board.load_plist and the other helpers there,
and imports nothing from the board. Nothing at the top level may use `board`, because it is set after the
file loads.

Most operations don't need a reader: a run that can call tools/run_status.py writes its own record. A reader
is for a job you'd rather not change, whose log already says what happened.

This example reads the weekly renewal board job at Tallyfold, a fictional company. Its script writes one
line per event to a log:

    2026-12-06 06:00:01 start
    2026-12-06 06:00:04 stage pull ok
    2026-12-06 06:04:40 stage score ok
    2026-12-06 06:05:10 stage page failed the export had no renewal dates
    2026-12-06 06:05:11 finish failed
"""
import datetime
import os
import re

board = None

SLUG = "renewal-board"                              # the folder under Operations/
JOB = "tallyfold.renewal-board.weekly"              # the launch agent label, or None for a run started by hand
LOG = os.path.expanduser("~/Library/Logs/tallyfold-renewal-board.log")
STAGES = [("pull", "Pull the account export"),     # every stage, in the order they run
          ("score", "Score each renewal"),
          ("page", "Build the renewal page")]

LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (start|stage|finish)\s*(\S*)\s*(\S*)\s*(.*)$")


def _runs_in_log():
    """Each run in the log as a last-run.json-shaped record, newest first."""
    try:
        with open(LOG, errors="replace") as f:
            lines = f.read().splitlines()[-2000:]
    except OSError:
        return []
    runs, cur = [], None
    for line in lines:
        m = LINE.match(line.strip())
        if not m:
            continue
        at, kind, a, b, rest = m.groups()
        if kind == "start":
            cur = {"started": at, "outcome": "running",
                   "stages": [{"id": i, "label": label, "outcome": "waiting", "note": ""} for i, label in STAGES]}
            runs.append(cur)
        elif cur and kind == "stage":
            for s in cur["stages"]:
                if s["id"] == a:
                    s["outcome"], s["note"] = b or "ok", rest
        elif cur and kind == "finish":
            cur.update(finished=at, outcome=a or "ok")
            if cur["outcome"] == "ok" and any(s["outcome"] == "failed" for s in cur["stages"]):
                cur["outcome"] = "partial"
            cur = None
    for r in runs:
        if r["outcome"] in ("failed", "partial"):
            r["step"] = "Open the renewal board's runbook and rerun the failed stage once the export is fixed."
    return runs[::-1]


def renewal_run(now):
    """The run the board shows: the latest in the log, with the schedule and earlier runs."""
    runs = _runs_in_log()
    if not runs:
        return None
    last = board.report_record(runs[0], now)
    here = bool(JOB) and board.job_here(JOB)
    intervals = board.intervals_of(board.load_plist(JOB)) if here else []
    nxt = board.next_fire(intervals, datetime.datetime.fromtimestamp(now / 1000)) if intervals else None
    name = "Renewal board weekly run"
    return {"key": SLUG + "-weekly", "unit": "o:" + SLUG, "name": name,
            "schedule": board.schedule_words(intervals) if intervals else "Started by hand",
            "next": int(nxt.timestamp() * 1000) if nxt else None, "last": last, "gate": None,
            "history": [board.history_entry(board.report_record(r, now)) for r in runs[1:9]],
            "stalled": board.is_stalled(SLUG + "-weekly", last, now, tag=str(last["started"])),
            "process": SLUG, "processName": "Renewal board", "processUnit": "o:" + SLUG, "runName": None,
            "phases": [board.phase("Stages", [i for i, _ in STAGES], board.at_words(intervals))]}


# What the board reads: (name, launch agent label or None, reader). A run whose label is set shows only on a
# Mac where that launch agent is installed and runs a program from this repo.
RUNS = [("Renewal board weekly run", JOB, renewal_run)]


def watch_paths():
    """Files whose change should rebuild the board straight away, rather than at its next 30-second pass."""
    return [LOG]
