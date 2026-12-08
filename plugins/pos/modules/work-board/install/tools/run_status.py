#!/usr/bin/env python3
"""Write an operation's last-run.json, so its runs show on the work board's Processes page.

A scheduled job calls this at the start of a run, after each stage, and at the end. The board reads
<POS_DATA>/runs/<slug>/last-run.json for any operation in Operations/<slug>/ that has no reader of its
own; app/sources/runs.py describes the record's fields.

    run_status.py <slug> start --name "Weekly deal review" --stages "pull=Pull the CRM export,score=Score each deal"
                               [--job <launch agent label>] [--schedule "Mondays at 7"]
    run_status.py <slug> stage <id> ok|failed|skipped|running|waiting [--note "what happened"]
    run_status.py <slug> finish ok|partial|failed|stopped [--step "what to do about it"] [--needs-you] [--meant "..."]
    run_status.py <slug> show

`start` moves the previous run into history (newest first, ten kept) and marks every stage waiting.
`finish` with ok turns into partial when a stage failed. Times are local. POS_DATA comes from the
environment, else data_store in the repo's pos.config.json, else ~/POS-Data. Standard library only.
"""
import argparse
import datetime
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
STAGE_OUTCOMES = ("ok", "failed", "skipped", "running", "waiting")
FINISH_OUTCOMES = ("ok", "partial", "failed", "stopped")
KEEP = 10


def pos_data():
    if os.environ.get("POS_DATA"):
        return os.path.expanduser(os.environ["POS_DATA"])
    try:
        with open(os.path.join(REPO, "pos.config.json")) as f:
            store = json.load(f).get("data_store")
        if store:
            return os.path.expanduser(store)
    except (OSError, ValueError, AttributeError):
        pass
    return os.path.expanduser("~/POS-Data")


def now_words():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def record_path(slug):
    return os.path.join(pos_data(), "runs", slug, "last-run.json")


def load(slug):
    try:
        with open(record_path(slug)) as f:
            rec = json.load(f)
        return rec if isinstance(rec, dict) else {}
    except (OSError, ValueError):
        return {}


def save(slug, rec):
    path = record_path(slug)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".last-run.")
    with os.fdopen(fd, "w") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def parse_stages(text):
    stages = []
    for i, part in enumerate(x.strip() for x in (text or "").split(",")):
        if not part:
            continue
        sid, _, label = part.partition("=")
        stages.append({"id": sid.strip() or str(i + 1), "label": (label or sid).strip(), "outcome": "waiting", "note": ""})
    return stages


def start(args):
    old = load(args.slug)
    history = old.pop("history", []) if isinstance(old.get("history"), list) else []
    if old.get("started"):
        history.insert(0, {k: v for k, v in old.items() if k not in ("name", "job", "schedule")})
    rec = {"name": args.name or old.get("name") or args.slug.replace("-", " ").capitalize(),
           "started": now_words(), "outcome": "running",
           "stages": parse_stages(args.stages) if args.stages else
                     [dict(s, outcome="waiting", note="") for s in old.get("stages") or []],
           "history": history[:KEEP]}
    for key in ("job", "schedule"):
        value = getattr(args, key) or old.get(key)
        if value:
            rec[key] = value
    save(args.slug, rec)


def set_stage(args):
    rec = load(args.slug)
    if not rec.get("started"):
        sys.exit("run_status: no run started for %s; call start first" % args.slug)
    stages = rec.setdefault("stages", [])
    hit = next((s for s in stages if s.get("id") == args.id), None)
    if hit is None:
        hit = {"id": args.id, "label": args.id, "outcome": "waiting", "note": ""}
        stages.append(hit)
    hit["outcome"] = args.outcome
    if args.note is not None:
        hit["note"] = args.note
    save(args.slug, rec)


def finish(args):
    rec = load(args.slug)
    if not rec.get("started"):
        sys.exit("run_status: no run started for %s; call start first" % args.slug)
    outcome = args.outcome
    if outcome == "ok" and any(s.get("outcome") == "failed" for s in rec.get("stages") or []):
        outcome = "partial"
    rec.update(finished=now_words(), outcome=outcome)
    for key, value in (("step", args.step), ("meant", args.meant)):
        if value:
            rec[key] = value
        else:
            rec.pop(key, None)
    if args.needs_you:
        rec["needsYou"] = True
    else:
        rec.pop("needsYou", None)
    save(args.slug, rec)


def main(argv):
    ap = argparse.ArgumentParser(description="Write an operation's last-run.json for the work board.")
    ap.add_argument("slug", help="the operation's folder name under Operations/")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--name")
    s.add_argument("--stages", help='comma-separated id=label pairs, in the order they run')
    s.add_argument("--job", help="the launch agent label, for the schedule and the next run")
    s.add_argument("--schedule", help="the schedule in words, when there is no launch agent")
    s.set_defaults(fn=start)
    g = sub.add_parser("stage")
    g.add_argument("id")
    g.add_argument("outcome", choices=STAGE_OUTCOMES)
    g.add_argument("--note")
    g.set_defaults(fn=set_stage)
    f = sub.add_parser("finish")
    f.add_argument("outcome", choices=FINISH_OUTCOMES)
    f.add_argument("--step")
    f.add_argument("--meant")
    f.add_argument("--needs-you", action="store_true")
    f.set_defaults(fn=finish)
    sub.add_parser("show").set_defaults(fn=lambda a: print(json.dumps(load(a.slug), indent=2)))
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main(sys.argv[1:])
