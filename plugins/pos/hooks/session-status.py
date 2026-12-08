#!/usr/bin/env python3
"""UserPromptSubmit: tell Claude to say where a long session stands.

Drift sets in long before the context window fills, so context use alone is a
weak signal. This reads the transcript and works out the session's age, how
many messages the owner has typed, how many times it was compacted, and how much
of the context window the last reply used. When a threshold below is first
crossed, it adds context asking Claude to open its reply with one plain line
on where the session is, and to check the plan's 5-hour limit where the
client can report it.

It speaks once per crossing, not before every reply. It speaks again only when
something new is crossed: another compaction, another day of age, or a
threshold not yet announced. What it last announced is kept per session in the
temp folder; if that record is lost, it speaks once more.

POS_SESSION_STATUS=off, set in the env block of .claude/settings.json, turns it
off.

Silent below every threshold. Exits 0 and stays silent on any unexpected
condition: a broken status check must never hold a prompt.
"""

import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone

MAX_AGE_HOURS = 24
MAX_MESSAGES = 40
MAX_CONTEXT = 0.60
# The context window in tokens. The transcript doesn't record it, so it is
# assumed. Claude Code's default model runs a 1M-token window; set
# POS_CONTEXT_WINDOW=200000 for a model with a 200k window. Without it, such a
# session is still flagged at its first compaction.
WINDOW = int(os.environ.get("POS_CONTEXT_WINDOW", "1000000"))
# One small file per session recording what was last announced.
STATE_DIR = os.path.join(tempfile.gettempdir(), "pos-session-status")

# Messages the harness writes as the user: notifications, command echoes,
# compaction summaries, and the brief a session gets when another session starts
# it. None of them is the owner typing.
NOT_TYPED = re.compile(
    r"^\s*(<(task-notification|side-sessions-event|ci-monitor-event|command-name|"
    r"command-message|local-command-stdout|local-command-caveat|system-reminder)"
    r"|(Background|Task) \(from the session that started this one\))",
)
# The app can put a note, such as the linked-sessions reminder or the artifact
# being viewed, in front of what the owner types. The note is not theirs; the
# words after it are.
REMINDER = re.compile(r"<(system-reminder|artifact-view-context)\b[^>]*>.*?</\1>", re.S)


def load(path):
    entries = []
    with open(path) as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except ValueError:
                pass
    return [e for e in entries if not e.get("isSidechain")]


def typed_text(entry):
    """The text the owner typed in this entry, or None if they typed nothing."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary"):
        return None
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        text = content
    else:
        parts = [b.get("text", "") for b in content or []
                 if isinstance(b, dict) and b.get("type") == "text"]
        if not parts:
            return None
        text = "\n".join(parts)
    text = REMINDER.sub("", text)
    if not text.strip() or NOT_TYPED.match(text):
        return None
    return text


def parse_time(stamp):
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def status(entries, prompt, now):
    typed = [t for t in (typed_text(e) for e in entries) if t is not None]
    messages = len(typed)
    # The prompt being submitted may not be in the transcript yet.
    current = typed_text({"type": "user", "message": {"content": prompt}}) if prompt else None
    if current and (not typed or typed[-1].strip() != current.strip()):
        messages += 1

    compactions = sum(
        1 for e in entries if e.get("type") == "system" and e.get("subtype") == "compact_boundary"
    )

    times = [t for t in (parse_time(e.get("timestamp")) for e in entries) if t]
    age_hours = (now - min(times)).total_seconds() / 3600 if times else 0.0

    context = 0.0
    for e in reversed(entries):
        usage = (e.get("message") or {}).get("usage") if e.get("type") == "assistant" else None
        if usage:
            used = sum(usage.get(k) or 0 for k in
                       ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            context = used / WINDOW
            break

    return {"age_hours": age_hours, "messages": messages,
            "compactions": compactions, "context": context}


def crossed(s):
    reasons = []
    if s["compactions"]:
        reasons.append("compacted %d time%s" % (s["compactions"], "" if s["compactions"] == 1 else "s"))
    if s["age_hours"] > MAX_AGE_HOURS:
        reasons.append("older than a day")
    if s["messages"] >= MAX_MESSAGES:
        reasons.append("%d of your messages" % s["messages"])
    if s["context"] > MAX_CONTEXT:
        reasons.append("context over %d%%" % round(MAX_CONTEXT * 100))
    return reasons


def marks(s):
    """What has been crossed, as counts that only grow within a session."""
    return {
        "compactions": s["compactions"],
        "days": int(s["age_hours"] // 24) if s["age_hours"] > MAX_AGE_HOURS else 0,
        "messages": int(s["messages"] >= MAX_MESSAGES),
        "context": int(s["context"] > MAX_CONTEXT),
    }


def state_path(hook, transcript):
    sid = hook.get("session_id") or os.path.splitext(os.path.basename(transcript))[0]
    sid = re.sub(r"[^A-Za-z0-9_-]", "", sid)
    return os.path.join(STATE_DIR, sid + ".json") if sid else None


def read_announced(path):
    """The marks last announced in this session; empty if none or unreadable."""
    if not path:
        return {}
    try:
        with open(path) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, int)}


def save_announced(path, announced):
    if not path:
        return
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(path, "w") as f:
            json.dump(announced, f)
    except OSError:
        pass


def age_words(hours):
    if hours < 1:
        return "under an hour"
    if hours < 48:
        return "%d hours" % round(hours)
    return "%d days" % round(hours / 24)


def message(s, reasons):
    return (
        "Session status: %s old, %d of the owner's messages, %d compaction%s, context about %d%% used. "
        "Threshold crossed: %s.\n\n"
        "Open your reply with one plain line saying where this session is, for example: "
        "\"Session check: 2 days old, 46 of your messages, compacted twice. A fresh session "
        "started from STATE.md or the spec will hold the thread better than this one.\" "
        "If this client offers mcp__ccd_session_mgmt__get_usage (the Claude desktop app does; load it "
        "with ToolSearch if it is deferred), call it before writing that line, and if the 5-hour limit "
        "is over 80%%, add it to the line with when it resets. "
        "Then answer the prompt as usual."
    ) % (age_words(s["age_hours"]), s["messages"], s["compactions"],
         "" if s["compactions"] == 1 else "s", round(s["context"] * 100), ", ".join(reasons))


def main():
    if os.environ.get("POS_SESSION_STATUS") == "off":
        return 0
    hook = json.load(sys.stdin)
    path = hook.get("transcript_path")
    if not path or not os.path.isfile(path):
        return 0
    s = status(load(path), hook.get("prompt") or "", datetime.now(timezone.utc))
    reasons = crossed(s)
    if not reasons:
        return 0
    current, record = marks(s), state_path(hook, path)
    announced = read_announced(record)
    if not any(v > announced.get(k, 0) for k, v in current.items()):
        return 0
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": message(s, reasons),
    }}))
    save_announced(record, {k: max(v, announced.get(k, 0)) for k, v in current.items()})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
