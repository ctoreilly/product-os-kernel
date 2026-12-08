#!/usr/bin/env python3
"""Build the demo's fake world and the board's model of it.

    python3 generate.py [--out DIR]

It writes, under DIR (default: out/ beside this file, which git ignores):

    tallyfold-home/                      a made-up home folder for Maren Kettleby at Tallyfold, a fictional company
      product-os/                        a starter repo: Tallyfold's Context and PM files from plugins/pos/examples/,
                                         the scenario's Projects, Operations and Deliverables, the work board installed
                                         in System/work-board/ as /pos:add-module puts it, and a git history
      POS-Data/                          the board's config.json and caches, and one operation's last-run.json
      Library/Application Support/Claude/claude-code-sessions/   the desktop app's session records
      .claude/projects/                  the session transcripts, in the shapes Claude Code writes
      Library/LaunchAgents/, Library/Logs/   the two scheduled jobs and the renewal board's log
    model.json                           the model the real board builds from all of that

Then it runs the board's own model.py, from the installed copy, with HOME, POS_DATA, WORK_BOARD_REPO and
WORK_BOARD_DATA pointed at the fake tree, the clock held at the scenario moment in UTC, ps and lsof answering
nothing, GitHub answering from the scenario, and the app's unread marks taken from the scenario. The rewrites
are the scenario's own, seeded into the board's rewrite cache, so no model is called.

It fails if model.json holds a path under /Users/, this machine's user name, the fake tree's own path, or a
term the leak scan blocks. The scenario itself is scenario.py; SCENARIO.md one folder up is its outline.
"""
import argparse
import datetime
import getpass
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(os.path.dirname(HERE))                      # plugins/pos/modules/work-board
PLUGIN = os.path.dirname(os.path.dirname(MODULE))                    # plugins/pos
KERNEL = os.path.dirname(os.path.dirname(PLUGIN))                    # the kernel repo
TALLYFOLD = os.path.join(PLUGIN, "examples", "tallyfold")
INSTALL = os.path.join(MODULE, "install")
MARK = ".work-board-demo-fixture"                                     # marks an out folder this script may clear

sys.path.insert(0, HERE)
import scenario as S  # noqa: E402

UTC = datetime.timezone.utc
NOW_DT = datetime.datetime.strptime(S.NOW, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
NOW = int(NOW_DT.timestamp() * 1000)
NS = uuid.UUID("6f1c2a4e-0d5b-4c3a-9e7f-2b8d1a6c5e40")               # every id is derived from the scenario


def at(day, hm):
    """A scenario time, (day counted from the scenario's day, "HH:MM" or "HH:MM:SS"), as epoch ms."""
    parts = [int(x) for x in hm.split(":")] + [0]
    d = (NOW_DT + datetime.timedelta(days=day)).replace(hour=parts[0], minute=parts[1], second=parts[2], microsecond=0)
    return int(d.timestamp() * 1000)


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (ms % 1000)


def local(ms):
    """The board's local time string; the model is built in UTC."""
    return datetime.datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%d %H:%M:%S")


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def write(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if mode:
        os.chmod(path, mode)


def write_json(path, obj):
    write(path, json.dumps(obj, indent=1) + "\n")


def touch(path, ms):
    if os.path.exists(path):
        os.utime(path, (ms / 1000, ms / 1000))


class World:
    def __init__(self, root):
        self.root = root
        self.home = os.path.join(root, "tallyfold-home")
        self.repo = os.path.join(self.home, "product-os")
        self.pos = os.path.join(self.home, "POS-Data")
        self.data = os.path.join(self.pos, "projects", "work-board")
        self.live = os.path.join(self.data, "live")
        self.records = os.path.join(self.home, "Library", "Application Support", "Claude", "claude-code-sessions",
                                    uid("account"), uid("workspace"))
        self.transcripts = os.path.join(self.home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", self.repo))
        self.agents = os.path.join(self.home, "Library", "LaunchAgents")
        self.times = {}        # repo-relative path -> ms, the time the file last changed in the scenario

    def r(self, rel):
        return os.path.join(self.repo, rel)

    def changed(self, rel, ms):
        self.times[rel] = max(self.times.get(rel, 0), ms)


# ================================================================ the repo
def build_repo(w):
    # Tallyfold's own system files, as setup left them
    os.makedirs(w.repo, exist_ok=True)
    for name in ("CLAUDE.md", "pos.config.json", "Context", "PM"):
        src = os.path.join(TALLYFOLD, name)
        if os.path.isdir(src):
            shutil.copytree(src, w.r(name))
        else:
            shutil.copy2(src, w.r(name))
    # the work board, where /pos:add-module puts it (MODULE.md installs)
    for src, dst in (("app", "app"), ("install.sh", "install.sh"), ("launchd", "launchd"), ("config.example.json", "config.example.json"),
                     ("tools", "tools"), ("examples", "examples"), ("RUNBOOK.md", "RUNBOOK.md"), ("CLAUDE.md", "CLAUDE.md")):
        s, d = os.path.join(INSTALL, src), w.r(os.path.join("System", "work-board", dst))
        if os.path.isdir(s):
            shutil.copytree(s, d, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)

    # Projects: the router's table and one folder each
    rows = ["| Project | Stage | Purpose |", "|---|---|---|"]
    for p in S.PROJECTS:
        rows.append("| `%s` | %s | %s |" % (p["slug"], p["stage"], p["purpose"]))
        base = os.path.join("Projects", p["slug"])
        write(w.r(base + "/CLAUDE.md"), "# %s\n\n%s\n\n- `STATE.md`: where the work stands and what's next.\n"
              % (p["slug"].replace("-", " ").capitalize(), p["purpose"]))
        write(w.r(base + "/STATE.md"), "# State\n\n%s\n" % p["state"])
        w.changed(base + "/STATE.md", at(*p["changed"]))
        w.changed(base + "/CLAUDE.md", at(*p["changed"]) - 3 * 86400000)
    write(w.r("Projects/CLAUDE.md"), "# Projects\n\nActive builds, each with a `STATE.md`. The work board reads this table "
          "for each project's stage and purpose.\n\n## Projects\n\n" + "\n".join(rows) + "\n")

    # Operations
    for slug, op in S.OPERATIONS.items():
        write(w.r("Operations/%s/RUNBOOK.md" % slug), "# %s, runbook\n\n%s\n" % (slug.replace("-", " ").capitalize(), op["runbook"]))
    stages = ",".join("%s=%s" % s for s in S.DEAL_REVIEW_STAGES)
    write(w.r("Operations/weekly-deal-review/run.sh"),
          "#!/bin/zsh\n# The weekly deal review's job. Each stage reports to the work board through run_status.py.\n"
          "cd \"$(dirname \"$0\")/../..\"\nstatus() { python3 System/work-board/tools/run_status.py weekly-deal-review \"$@\"; }\n"
          "status start --name \"Weekly deal review\" --stages \"%s\" --job tallyfold.weekly-deal-review\n"
          "# ... each stage runs here, then: status stage <id> ok|failed --note \"...\"\nstatus finish ok\n" % stages, 0o755)
    shutil.copy2(os.path.join(INSTALL, "examples", "board_runs.py"), w.r("Operations/renewal-board/board_runs.py"))
    write(w.r("Operations/renewal-board/run.sh"), "#!/bin/zsh\n# The renewal board's weekly job; it logs each stage to "
          "~/Library/Logs/tallyfold-renewal-board.log, which board_runs.py reads.\n", 0o755)
    run = "Operations/design-pipeline/runs/%s/" % S.PIPELINE_RUN
    write(w.r(run + "STATE.md"), S.PIPELINE_STATE)
    shutil.copy2(os.path.join(MODULE, "..", "design-pipeline", "examples", "BRIEF-suggested-pars-review.md"), w.r(run + "BRIEF.md"))
    write(w.r(run + "pass1/DIRECTIONS.md"), "# Pass 1A: three directions\n\nA, the change list; B, the exceptions first; "
          "C, accept by supplier.\n")
    write(w.r(run + "pass1/DIRECTION-REVIEW.md"), "# Direction review\n\nDirection B carries the phase 3 test with the "
          "fewest controls.\n")
    w.changed(run + "STATE.md", at(-1, "17:28"))
    w.changed(run + "BRIEF.md", at(-8, "11:40"))
    w.changed(run + "pass1/DIRECTIONS.md", at(-1, "16:55"))
    w.changed(run + "pass1/DIRECTION-REVIEW.md", at(-1, "17:25"))

    # Deliverables
    lines = ["# Deliverables", "", "Finished outputs, one line each.", ""]
    for d in S.DELIVERABLES:
        lines.append("- `%s` - %s" % (d["name"], d["note"]))
        w.changed("Deliverables/" + d["name"], at(*d["changed"]))
    write(w.r("Deliverables/CLAUDE.md"), "\n".join(lines) + "\n")

    for rel, text in S.FILES.items():
        write(w.r(rel), text)


def git_history(w):
    """A short history on main with squash-merged pull requests, dated before the scenario."""
    env = dict(os.environ, GIT_AUTHOR_NAME=S.GIT_USER[0], GIT_AUTHOR_EMAIL=S.GIT_USER[1],
               GIT_COMMITTER_NAME=S.GIT_USER[0], GIT_COMMITTER_EMAIL=S.GIT_USER[1], GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1")

    def git(*args, when=None):
        e = dict(env)
        if when:
            e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = "%d +0000" % (when // 1000)
        subprocess.run(["git", "-C", w.repo] + list(args), env=e, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.name", S.GIT_USER[0])
    git("config", "user.email", S.GIT_USER[1])
    write(w.r(".gitignore"), "Projects/\nDeliverables/\n.DS_Store\n")
    git("add", "-A")
    git("commit", "-q", "-m", "Set up the Product Operating System for Tallyfold", when=at(-60, "10:00"))
    for n, day, hm, title in S.MERGED:
        git("commit", "-q", "--allow-empty", "-m", "%s (#%d)" % (title, n), when=at(day, hm))
    git("remote", "add", "origin", S.REMOTE)


# ================================================================ the data store and the scheduled jobs
def build_data(w):
    write_json(os.path.join(w.data, "config.json"),
               {"name": S.OWNER["name"], "role": S.OWNER["role"], "company": S.OWNER["company"], "words": S.OWNER["words"]})
    os.makedirs(w.live, exist_ok=True)

    def stage_list(run):
        return [{"id": i, "label": label, "outcome": run["stages"].get(i, ("ok", ""))[0], "note": run["stages"].get(i, ("ok", ""))[1]}
                for i, label in S.DEAL_REVIEW_STAGES]
    runs = [dict({k: v for k, v in r.items() if k in ("outcome", "step", "meant")},
                 started=local(at(*r["started"])), finished=local(at(*r["finished"])), stages=stage_list(r))
            for r in S.DEAL_REVIEW_RUNS]
    last = dict(runs[0], name="Weekly deal review", job="tallyfold.weekly-deal-review", needsYou=True, history=runs[1:])
    write_json(os.path.join(w.pos, "runs", "weekly-deal-review", "last-run.json"), last)

    for slug, op in S.OPERATIONS.items():
        if not op.get("job"):
            continue
        cal = dict(op["calendar"])
        pl = {"Label": op["job"], "ProgramArguments": ["/bin/zsh", w.r(op["program"])], "StartCalendarInterval": cal,
              "StandardOutPath": os.path.join(w.home, "Library", "Logs", op["job"] + ".out")}
        os.makedirs(w.agents, exist_ok=True)
        with open(os.path.join(w.agents, op["job"] + ".plist"), "wb") as f:
            plistlib.dump(pl, f)
    log = "\n".join("%s %s" % (local(at(*t)), line) for t, line in S.RENEWAL_LOG) + "\n"
    write(os.path.join(w.home, "Library", "Logs", "tallyfold-renewal-board.log"), log)
    touch(os.path.join(w.home, "Library", "Logs", "tallyfold-renewal-board.log"), at(*S.RENEWAL_LOG[-1][0]))

    tokens = {s["key"]: hashlib.sha1(sid_of(s).encode()).hexdigest()[:10] for s in S.SESSIONS}
    items = []
    for p in S.PULLS:
        link = "https://github.com/%s/pull/%d" % (S.REPO_SLUG, p["number"])
        items.append({"key": "%s#%d" % (S.REPO_SLUG, p["number"]), "repo": S.REPO_SLUG, "repoShort": S.REPO_SLUG.split("/")[1],
                      "number": p["number"], "title": p["title"], "mine": p["mine"], "reviewRequested": p["reviewRequested"],
                      "draft": p["draft"], "checks": p["checks"], "additions": p["additions"], "deletions": p["deletions"],
                      "files": p["files"], "opened": at(*p["opened"]), "session": tokens.get(p["session"]), "unit": None,
                      "link": link})
    write_json(os.path.join(w.live, "github-pulls.json"),
               {"ok": True, "at": NOW - 70000, "tried": NOW - 70000, "error": None, "items": items})


# ================================================================ sessions: records and transcripts
def sid_of(s):
    return "local_" + uid("session", s["key"])


class Transcript:
    """Rows in the shapes Claude Code writes, compact JSON one per line, as the board's reader expects."""

    def __init__(self, w, s, cli):
        self.w, self.s, self.cli = w, s, cli
        self.rows, self.parent, self.n = [], None, 0
        self.last_assistant = None

    def _base(self, typ, ts):
        self.n += 1
        u = uid(self.s["key"], "row", self.n)
        row = {"parentUuid": self.parent, "isSidechain": False, "type": typ, "uuid": u, "timestamp": iso(ts),
               "userType": "external", "entrypoint": "claude-desktop", "cwd": self.w.repo, "sessionId": self.cli,
               "version": "2.1.40", "gitBranch": "main"}
        self.parent = u
        return row

    def human(self, ts, text):
        row = self._base("user", ts)
        row.update(message={"role": "user", "content": text}, promptId=uid(self.s["key"], "prompt", self.n),
                   permissionMode="default", origin={"kind": "human"}, promptSource="typed", sentAtMs=ts)
        self.rows.append(row)

    def assistant(self, ts, content, stop):
        row = self._base("assistant", ts)
        row["message"] = {"model": "claude-opus-5-5", "id": "msg_" + uid(self.s["key"], "msg", self.n).replace("-", "")[:24],
                          "type": "message", "role": "assistant", "content": content, "stop_reason": stop,
                          "stop_sequence": None, "usage": {"input_tokens": 6, "output_tokens": 180}}
        row["requestId"] = "req_" + uid(self.s["key"], "req", self.n).replace("-", "")[:24]
        self.rows.append(row)
        self.last_assistant = row["uuid"]
        return row

    def tool(self, ts, name, inp):
        tid = "toolu_" + uid(self.s["key"], "tool", self.n).replace("-", "")[:24]
        self.assistant(ts, [{"type": "tool_use", "id": tid, "name": name, "input": inp}], "tool_use")
        return tid

    def result(self, ts, tid, text):
        row = self._base("user", ts)
        row.update(message={"role": "user", "content": [{"tool_use_id": tid, "type": "tool_result",
                                                         "content": [{"type": "text", "text": text}]}]},
                   toolUseResult=[{"type": "text", "text": text}], sourceToolAssistantUUID=self.last_assistant)
        self.rows.append(row)

    def error(self, ts, text):
        row = self._base("assistant", ts)
        row["message"] = {"model": "<synthetic>", "id": "msg_" + uid(self.s["key"], "err", self.n).replace("-", "")[:24],
                          "type": "message", "role": "assistant", "content": [{"type": "text", "text": text}],
                          "stop_reason": "stop_sequence", "stop_sequence": "", "usage": {"input_tokens": 0, "output_tokens": 0}}
        row["isApiErrorMessage"] = True
        self.rows.append(row)

    def stop(self, ts):
        row = self._base("system", ts)
        row.update(subtype="stop_hook_summary", hookCount=1, hookInfos=[], hookErrors=[], failedHookErrorIndexes=[],
                   hookAdditionalContext=[], preventedContinuation=False, stopReason="", hasOutput=False, level="suggestion")
        self.rows.append(row)

    def text(self):
        return "".join(json.dumps(r, separators=(",", ":"), ensure_ascii=False) + "\n" for r in self.rows)


def play_step(t, w, s, step, ts, gap, last, rec):
    """One tool call and, unless it is still running, its result. Returns the tool id."""
    kind = step[0]
    if kind == "plan":
        tid = t.tool(ts, "mcp__ccd_turn__update_plan",
                     {"items": [{"content": c, "status": "in_progress" if i == 0 else "pending"} for i, c in enumerate(step[1])],
                      "scope": "first_task"})
        out = "Plan shown (%d steps)." % len(step[1])
    elif kind == "advance":
        tid = t.tool(ts, "mcp__ccd_turn__update_plan", {"advance": True})
        out = "Plan updated."
    elif kind == "read":
        tid = t.tool(ts, "Read", {"file_path": w.r(step[1])})
        out = "     1\t# %s\n" % os.path.basename(step[1])
    elif kind in ("write", "edit"):
        path = w.r(step[1])
        if kind == "write":
            tid = t.tool(ts, "Write", {"file_path": path, "content": S.FILES.get(step[1], "")})
            out = "File created successfully at: %s" % path
        else:
            tid = t.tool(ts, "Edit", {"file_path": path, "old_string": "", "new_string": ""})
            out = "The file %s has been updated successfully." % path
        w.changed(step[1], ts + 500)
    elif kind == "bash":
        tid = t.tool(ts, "Bash", {"command": "python3 scratch/query.py", "description": step[1]})
        out = "done"
    elif kind == "agent":
        tid = t.tool(ts, "Agent", {"description": step[1], "prompt": step[1] + ".", "subagent_type": "general-purpose",
                                   "run_in_background": True})
        out = ("Async agent launched successfully.\nagentId: %s (use SendMessage to continue this agent)\n"
               "The agent is working in the background. You will be notified when it completes." % step[2])
    elif kind == "publish":
        slug = uid("artifact", step[2])
        tid = t.tool(ts, "mcp__claude-artifacts__publish_files",
                     {"title": step[1], "icon": "doc", "files": [{"as": "index.html", "path": w.r("Projects/page.html")}]})
        url = "https://claude.ai/code/artifact/" + slug
        out = json.dumps({"slug": slug, "version": "v1", "url": url, "read": "owner", "title": step[1]})
        rec.setdefault("publishedArtifacts", []).append({"url": url, "title": step[1], "updatedAt": ts + 1000})
    else:
        raise ValueError("unknown step %r" % (step,))
    if not last:
        t.result(ts + min(gap // 2, 4000), tid, out)
    return tid


def build_session(w, s):
    sid, cli = sid_of(s), uid("cli", s["key"])
    t = Transcript(w, s, cli)
    rec = {"sessionId": sid, "cliSessionId": cli, "lastAssistantCliSessionId": cli, "title": s["title"], "titleSource": "auto",
           "isArchived": bool(s.get("archived")), "cwd": w.repo, "originCwd": w.repo, "shellFolders": [w.repo],
           "model": "claude-opus-5-5", "permissionMode": "default", "effort": "high", "completedTurns": 0}
    in_turn, recap, final = False, "", ""
    for ti, turn in enumerate(s["turns"]):
        t0, t1 = at(*turn["start"]), at(*turn["end"])
        t.human(t0, turn["human"])
        steps = turn["steps"]
        close = turn["close"]
        slots = len(steps) + 3
        gap = (t1 - t0) // slots
        busy = close[0] == "busy"
        for i, step in enumerate(steps):
            play_step(t, w, s, step, t0 + gap * (i + 1), gap, busy and i == len(steps) - 1, rec)
        end_ts = t1
        if close[0] == "wrap":
            _, recap, ask, labels, blocked = close
            inp = {"recap": recap}
            if ask:
                inp.update(ask=ask, actions=[{"label": l} for l in labels])
                if blocked:
                    inp["blocked"] = True
            tid = t.tool(t1 - 20000, "mcp__ccd_turn__wrap_up", inp)
            t.result(t1 - 15000, tid, "Next-step box filled.")
            final = turn.get("text") or recap
            t.assistant(t1, [{"type": "text", "text": final}], "end_turn")
            t.stop(t1 + 400)
            rec["turnWrapUp"] = {"description": recap}
        elif close[0] == "plain":
            final = turn.get("text") or ""
            t.assistant(t1, [{"type": "text", "text": final}], "end_turn")
            t.stop(t1 + 400)
        elif close[0] == "ask":
            _, q, header, options = close
            t.assistant(t1 - 30000, [{"type": "text", "text": turn.get("text") or ""}], "tool_use")
            t.tool(t1, "AskUserQuestion", {"questions": [{"question": q, "header": header, "multiSelect": False,
                                                          "options": [{"label": l, "description": d} for l, d in options]}]})
            in_turn = True
        elif close[0] == "busy":
            in_turn = True
            end_ts = t0 + gap * len(steps)
        elif close[0] == "crash":
            t.error(t1, close[1])
            t.stop(t1 + 300)
            limit = "usage limit" in close[1].lower()
            rec["queryCrashes"] = [{"at": t1, "errorMessage": close[1], "errorCategory": "rate_limit" if limit else "api_error"}]
        if not in_turn:
            rec["completedTurns"] += 1
        rec["lastTurnEdgeAt"] = t0 if in_turn else end_ts + 400
        rec["latestUserFrameAt"] = t0
        rec["lastActivityAt"] = end_ts
    rec["createdAt"] = at(*s["turns"][0]["start"]) - 2000
    rec["lastAssistantUuid"] = t.last_assistant
    if final:
        rec["lastTurnReport"] = final
    if s.get("summary"):
        rec["postTurnSummary"] = dict(s["summary"], summarizes_uuid=t.last_assistant)
        rec["postTurnSummaryFor"] = t.last_assistant
    seen = s.get("seen", True)
    edge = rec["lastTurnEdgeAt"]
    rec["lastFocusedAt"] = min(edge + 120000, NOW - 60000) if seen else edge - 600000
    if s.get("prs"):
        rec["prs"] = [{"prNumber": p["number"], "repo": S.REPO_SLUG, "host": "github.com", "provider": "github",
                       "url": "https://github.com/%s/pull/%d" % (S.REPO_SLUG, p["number"]), "branch": p["branch"],
                       "baseRef": "main", "state": p["state"]} for p in s["prs"]]
        for p, pr in zip(s["prs"], rec["prs"]):
            if p["state"] == "MERGED":
                pr["mergedSeenAt"] = at(*p["merged"])

    write_json(os.path.join(w.records, sid + ".json"), rec)
    touch(os.path.join(w.records, sid + ".json"), rec["lastActivityAt"])
    path = os.path.join(w.transcripts, cli + ".jsonl")
    write(path, t.text())
    touch(path, at(*s["mtime"]) if s.get("mtime") else iso_ms_of_last(t))
    sub = s.get("subagent")
    if sub:
        d = os.path.join(w.transcripts, cli, "subagents")
        write_json(os.path.join(d, "agent-%s.meta.json" % sub["id"]),
                   {"description": sub["task"], "requestShape": "background", "finished": False})
        a0, a1 = at(*sub["start"]), at(*sub["last"])
        rows = [{"type": "user", "isSidechain": True, "timestamp": iso(a0), "message": {"role": "user", "content": sub["task"] + "."}},
                {"type": "assistant", "isSidechain": True, "timestamp": iso(a1),
                 "message": {"role": "assistant", "content": [{"type": "text", "text": "Reading the second help center."}]}}]
        jp = os.path.join(d, "agent-%s.jsonl" % sub["id"])
        write(jp, "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows))
        touch(jp, a1)
        touch(d, a1)
    return sid


def iso_ms_of_last(t):
    ts = t.rows[-1]["timestamp"]
    return int(datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp() * 1000)


# ================================================================ the board's model, built by the board's own code
DRIVER = r'''
import copy, datetime, json, os, subprocess, sys, time
spec = json.load(open(sys.argv[1]))
FIXED = spec["now"] / 1000.0
time.tzset()
_REAL_DT, _REAL_RUN = datetime.datetime, subprocess.run

class _Fixed(_REAL_DT):
    @classmethod
    def now(cls, tz=None):
        d = _REAL_DT.fromtimestamp(FIXED, tz)
        return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond, d.tzinfo)

    @classmethod
    def today(cls):
        return cls.now()

def _run(args, *a, **kw):
    name = os.path.basename(str(args[0])) if isinstance(args, (list, tuple)) and args else ""
    if name in ("ps", "lsof", "gh", "claude"):
        return subprocess.CompletedProcess(args, 0, "", "")
    return _REAL_RUN(args, *a, **kw)

time.time = lambda: FIXED
datetime.datetime = _Fixed
subprocess.run = _run
sys.path.insert(0, spec["app"])
import model, rewrite
# The fake home sits in a temporary folder, which the board skips as scratch; let its files count as outputs.
model.SKIP_PREFIXES = tuple(p for p in model.SKIP_PREFIXES if p not in ("/tmp/", "/private/", "/var/"))
pulls = json.load(open(os.path.join(model.LIVE, "github-pulls.json")))
if model.gh_reader is not None:
    model.gh_reader.start = lambda *a, **kw: None
    model.gh_reader.get = lambda: copy.deepcopy(pulls)
unread = {"unread": set(spec["unread"]), "stopped": set()}
model.app_unread = lambda: copy.deepcopy(unread)

b = model.Builder(rewrite_on=False)
b.build()
cache = {}
for wid, payload in b.rw.payloads.items():
    out = spec["rewrites"].get(wid.split("@")[0])
    if out:
        cache[wid] = {"hash": rewrite.Rewriter.digest(payload), "out": out, "at": spec["now"] - 600000, "v": rewrite.PROMPT_VERSION}
os.makedirs(model.LIVE, exist_ok=True)
json.dump(cache, open(rewrite.CACHE, "w"), indent=1)
b = model.Builder(rewrite_on=False)
m = b.build()
json.dump(m, open(spec["out"], "w"), indent=1, default=str, sort_keys=True)
print("built: %s" % json.dumps(m["counts"], sort_keys=True))
'''


def rewrite_out(rw):
    out = {"subject": rw["subject"], "body": rw["body"], "kind": rw["kind"], "housekeeping": bool(rw.get("housekeeping")),
           "asked": rw.get("asked", True), "status": rw.get("status", "open"), "settledBy": rw.get("settledBy", "")}
    ck = rw.get("checks") or {}
    out["checks"] = {k: list(ck.get(k) or []) for k in ("passed", "failed", "unchecked")}
    return out


def build_model(w, unread, out_path):
    spec = {"now": NOW, "app": w.r("System/work-board/app"), "out": out_path, "unread": unread,
            "rewrites": {sid_of(s): rewrite_out(s["rewrite"]) for s in S.SESSIONS if s.get("rewrite")}}
    spec_path = os.path.join(w.root, "build-spec.json")
    write_json(spec_path, spec)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": w.home, "POS_DATA": w.pos, "TZ": "UTC",
           "WORK_BOARD_REPO": w.repo, "WORK_BOARD_DATA": w.data, "WORK_BOARD_REWRITE": "0", "WORK_BOARD_GALLERY": "0",
           "PYTHONDONTWRITEBYTECODE": "1", "LANG": "en_US.UTF-8"}
    r = subprocess.run([sys.executable, "-I", "-c", DRIVER, spec_path], env=env, capture_output=True, text=True, cwd=w.root)
    if r.returncode != 0:
        sys.exit("The board couldn't build the model:\n" + r.stderr[-4000:])
    print(r.stdout.strip())


# ================================================================ the leak check
def leak_check(path, root):
    text = open(path, encoding="utf-8").read()
    bad = []
    me = getpass.getuser()
    for needle, why in (("/Users/", "a path under /Users/"), (me, "this machine's user name"),
                        (root, "the fake tree's own path"), ("/private/", "a temporary folder's path")):
        if needle and needle in text:
            bad.append(why)
    scan = os.path.join(KERNEL, "maintainer", "leakscan.py")
    if os.path.exists(scan):
        r = subprocess.run([sys.executable, scan, path], capture_output=True, text=True)
        hits = [ln for ln in r.stdout.splitlines() if ln.split(" ", 1)[0] in ("HARD", "NAME", "OWNER", "HOME", "DASH")]
        bad += ["leak scan: " + h[:160] for h in hits]
        if r.returncode not in (0, 1):
            bad.append("the leak scan didn't run: " + (r.stderr.strip()[-300:] or "no output"))
    else:
        bad.append("the leak scan isn't at maintainer/leakscan.py")
    return bad


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    o = ap.parse_args(argv)
    root = os.path.realpath(o.out)
    if os.path.exists(root):
        if not os.path.exists(os.path.join(root, MARK)):
            sys.exit("%s exists and wasn't made by this script; choose another --out." % root)
        shutil.rmtree(root)
    os.makedirs(root)
    write(os.path.join(root, MARK), "Made by generate.py; it clears this folder on its next run.\n")
    w = World(root)
    build_repo(w)
    git_history(w)
    build_data(w)
    unread = []
    for s in S.SESSIONS:
        sid = build_session(w, s)
        if s.get("seen", True) is False:
            unread.append(sid)
    # Every file and folder in the repo gets its scenario time, folders the newest of what they hold,
    # since the board reads both to say what moved this week.
    base = at(-60, "10:00")
    for dirpath, dirnames, filenames in os.walk(w.repo, topdown=False):
        if "/.git" in dirpath + "/" and not dirpath.endswith(w.repo):
            continue
        newest = base
        for f in filenames:
            p = os.path.join(dirpath, f)
            ms = w.times.get(os.path.relpath(p, w.repo), base)
            touch(p, ms)
            newest = max(newest, ms)
        for d in dirnames:
            if d != ".git":
                newest = max(newest, int(os.path.getmtime(os.path.join(dirpath, d)) * 1000))
        touch(dirpath, newest)
    out = os.path.join(root, "model.json")
    build_model(w, unread, out)
    bad = leak_check(out, root)
    if bad:
        sys.exit("model.json failed the leak check:\n  " + "\n  ".join(bad))
    print("model.json passed the leak check: %s" % out)


if __name__ == "__main__":
    main(sys.argv[1:])
