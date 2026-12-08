#!/usr/bin/env python3
"""Does a change to the work board's code move what the board shows? This builds the model from two
copies of the code in one process, against the same inputs, and lists every difference.

    python3 tools/same_model.py OLD_APP NEW_APP --data SNAPSHOT [--repo REPO] [--readers DIR] [--old-readers DIR] [--out DIR]

    OLD_APP, NEW_APP  two System/work-board/app folders: the code before the change (for example
                      `git archive origin/main System/work-board/app`, unpacked in a scratch folder) and after it
    --data SNAPSHOT   a copy of the board's data folder (config.json and live/). Each build works on its own
                      fresh copy of it, so the live board's files are never written
    --repo REPO       the checkout whose Projects, Operations and Deliverables both builds read (WORK_BOARD_REPO);
                      by default the one NEW_APP sits in
    --readers DIR     where the new build loads operations' run readers from (WORK_BOARD_READERS), when the
                      change moves or edits one in a worktree
    --old-readers DIR  the same for the old builds, when the old code's readers aren't in REPO (an export of
                      the old commit, for example)
    --out DIR         write the three models there, for a closer look. They hold session titles and customer
                      words, so DIR belongs in a scratch folder, never in the repo

It builds OLD, OLD again, then NEW. Old against old must match: if it doesn't, an input moved under the
check (a session wrote to its transcript between builds) and the comparison means nothing, so run it
again. Then old against new prints every difference, by path in the model. Exit 0 when old against new
matches, 1 when it differs, 2 when old against old didn't match.

What every build shares:
- the clock: time.time and datetime.now are fixed at the moment the check starts
- every command the board runs (ps, lsof, git): recorded on the first build, in memory only, and replayed
- GitHub: the pull request reader answers with the snapshot's github-pulls.json and never calls gh
- the Claude app's unread marks: read once and replayed
- no rewrite calls and no gallery call; cached rewrites and the stored gallery still show

Session records and transcripts are read as they are. The builds run back to back, which is why old
against old comes first. Scheduled runs come back in reader order, which a change of readers can alter;
the Processes page sorts them itself, so runs are compared by key.
"""
import argparse
import copy
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

_REAL_TIME = time.time
_REAL_RUN = subprocess.run
_REAL_DT = datetime.datetime
FIXED = _REAL_TIME()


class _FixedDateTime(_REAL_DT):
    """datetime.datetime with now() and today() held at FIXED."""
    @classmethod
    def now(cls, tz=None):
        d = _REAL_DT.fromtimestamp(FIXED, tz)
        return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond, d.tzinfo)

    @classmethod
    def today(cls):
        return cls.now()


_RECORDED = {}


def _replay_run(args, *a, **kw):
    """subprocess.run, answered from the first build's call with the same arguments."""
    key = json.dumps(args if isinstance(args, (list, tuple)) else [args], default=str)
    if key not in _RECORDED:
        try:
            _RECORDED[key] = ("ok", _REAL_RUN(args, *a, **kw))
        except Exception as e:   # noqa: BLE001  replay the same failure
            _RECORDED[key] = ("raise", e)
    kind, val = _RECORDED[key]
    if kind == "raise":
        raise val
    return copy.copy(val)


def _hold_inputs():
    time.time = lambda: FIXED
    datetime.datetime = _FixedDateTime
    subprocess.run = _replay_run


def _purge():
    for name in list(sys.modules):
        if name in ("config", "rewrite", "model", "sources", "board_server") or name.startswith("sources.") \
                or name.startswith("board_runs_"):
            del sys.modules[name]


_SHARED = {}


def build(app, snapshot, repo, readers, label):
    """One model, built from the code in `app` on a fresh copy of the snapshot."""
    data = tempfile.mkdtemp(prefix="same-model-%s-" % label)
    shutil.rmtree(data)
    shutil.copytree(snapshot, data)
    env = {"WORK_BOARD_DATA": data, "WORK_BOARD_REPO": repo, "WORK_BOARD_GALLERY": "0", "WORK_BOARD_REWRITE": "0"}
    saved = {k: os.environ.get(k) for k in list(env) + ["WORK_BOARD_READERS"]}
    os.environ.update(env)
    if readers:
        os.environ["WORK_BOARD_READERS"] = readers
    else:
        os.environ.pop("WORK_BOARD_READERS", None)
    _purge()
    sys.path.insert(0, app)
    try:
        import model   # noqa: E402  the copy in `app`, freshly imported
        gh = getattr(model, "gh_reader", None)
        if gh is not None:
            pulls = _SHARED.setdefault("pulls", _load(os.path.join(snapshot, "live", "github-pulls.json"),
                                                      {"ok": False, "at": 0, "tried": 0, "error": "no snapshot", "items": []}))
            gh.start = lambda *a, **kw: None
            gh.get = lambda: copy.deepcopy(pulls)
        if "unread" not in _SHARED:
            _SHARED["unread"] = model.app_unread()
        model.app_unread = lambda: copy.deepcopy(_SHARED["unread"])
        builder = model.Builder(rewrite_on=False)
        return json.loads(json.dumps(builder.build(), default=str))
    finally:
        sys.path.remove(app)
        _purge()
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(data, ignore_errors=True)


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def normal(m):
    """The model as compared: build timings out, runs keyed by key."""
    m = copy.deepcopy(m)
    m.pop("buildMs", None)
    if isinstance(m.get("runs"), list):
        m["runs"] = {r.get("key"): r for r in m["runs"]}
    return m


def diff(a, b, path="", out=None):
    out = [] if out is None else out
    if type(a) is not type(b):
        out.append((path, a, b))
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            p = "%s.%s" % (path, k) if path else str(k)
            if k not in a:
                out.append((p, "(absent)", b[k]))
            elif k not in b:
                out.append((p, a[k], "(absent)"))
            else:
                diff(a[k], b[k], p, out)
    elif isinstance(a, list):
        for i in range(max(len(a), len(b))):
            p = "%s[%d]" % (path, i)
            if i >= len(a):
                out.append((p, "(absent)", b[i]))
            elif i >= len(b):
                out.append((p, a[i], "(absent)"))
            else:
                diff(a[i], b[i], p, out)
    elif a != b:
        out.append((path, a, b))
    return out


def short(v, n=140):
    s = v if isinstance(v, str) else json.dumps(v, default=str)
    return s if len(s) <= n else s[:n - 3] + "..."


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--data", required=True)
    ap.add_argument("--repo")
    ap.add_argument("--readers")
    ap.add_argument("--old-readers")
    ap.add_argument("--out")
    o = ap.parse_args(argv)
    old, new = os.path.realpath(o.old), os.path.realpath(o.new)
    repo = os.path.realpath(o.repo or os.path.join(new, "..", "..", ".."))
    _hold_inputs()
    print("Clock held at %s; reading %s" % (_REAL_DT.fromtimestamp(FIXED).strftime("%Y-%m-%d %H:%M:%S"), repo))
    t0 = _REAL_TIME()
    old_readers = o.old_readers and os.path.realpath(o.old_readers)
    m_old = build(old, o.data, repo, old_readers, "old")
    m_old2 = build(old, o.data, repo, old_readers, "old2")
    m_new = build(new, o.data, repo, o.readers and os.path.realpath(o.readers), "new")
    print("Three builds in %.1f s." % (_REAL_TIME() - t0))
    if o.out:
        os.makedirs(o.out, exist_ok=True)
        for name, m in (("old", m_old), ("old2", m_old2), ("new", m_new)):
            with open(os.path.join(o.out, "model-%s.json" % name), "w", encoding="utf-8") as f:
                json.dump(m, f, indent=1, sort_keys=True)
    noise = diff(normal(m_old), normal(m_old2))
    if noise:
        print("\nOld against old: %d differences, so an input moved during the check. Run it again." % len(noise))
        for p, a, b in noise[:40]:
            print("  %s\n    old : %s\n    old2: %s" % (p, short(a), short(b)))
        return 2
    print("Old against old: identical.")
    found = diff(normal(m_old), normal(m_new))
    if not found:
        print("Old against new: identical.")
        return 0
    print("Old against new: %d differences.\n" % len(found))
    for p, a, b in found:
        print("  %s\n    old: %s\n    new: %s" % (p, short(a), short(b)))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
