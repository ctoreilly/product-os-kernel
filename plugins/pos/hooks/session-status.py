#!/usr/bin/env python3
"""UserPromptSubmit: tell Claude to say where a long session stands.

Drift sets in long before the context window fills, so context use alone is a
weak signal. This reads the transcript and works out the session's age, how
many messages the owner has typed, how many times it was compacted, and how much
of the context window the last reply used. When any threshold below is
crossed, it adds context asking Claude to open its reply with one plain line
on where the session is, and to check the plan's 5-hour limit where the
client can report it.

Silent below every threshold. Exits 0 and stays silent on any unexpected
condition: a broken status check must never hold a prompt.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone

MAX_AGE_HOURS = 24
MAX_MESSAGES = 40
MAX_CONTEXT = 0.60
# The context window in tokens. Set POS_CONTEXT_WINDOW=1000000 for a model run
# with the 1M-token window.
WINDOW = int(os.environ.get("POS_CONTEXT_WINDOW", "200000"))

# Messages the harness writes as the user: notifications, command echoes,
# compaction summaries. None of them is the owner typing.
NOT_TYPED = re.compile(
    r"^\s*<(task-notification|side-sessions-event|ci-monitor-event|command-name|"
    r"command-message|local-command-stdout|local-command-caveat|system-reminder)",
)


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
    if prompt and (not typed or typed[-1].strip() != prompt.strip()):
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
    hook = json.load(sys.stdin)
    path = hook.get("transcript_path")
    if not path or not os.path.isfile(path):
        return 0
    s = status(load(path), hook.get("prompt") or "", datetime.now(timezone.utc))
    reasons = crossed(s)
    if not reasons:
        return 0
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": message(s, reasons),
    }}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
