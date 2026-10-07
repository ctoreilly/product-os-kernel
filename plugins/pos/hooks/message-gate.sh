#!/usr/bin/env bash
# Stop-event gate for chat messages.
#
# The write gate and lint guard files. Nothing guarded a chat message, so the
# standard applied to prose on disk and not to the thing the owner actually
# reads. This fires on Stop, reads the message just composed, and blocks once
# so the draft is checked at the moment it exists rather than at the top of
# the turn, where the card is injected and then buried by tool output.
#
# Wiring: registered as a Stop hook in the plugin's hooks/hooks.json. The card
# it shows lives in the user's repo at
# System/writing-standard/message-gate-card.md; without it the gate is off.
#
# Blocks once per message. A second Stop for the same message passes, so a
# revision is never held hostage to a judgement call.
#
# Exits 0 and stays silent on any unexpected condition. A broken gate must
# never hold a message.

set -uo pipefail

MIN_WORDS=120
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$PWD}"
CARD="$PROJECT_DIR/System/writing-standard/message-gate-card.md"
MARKER_DIR="${TMPDIR:-/tmp}/claude-message-gate"

command -v jq >/dev/null 2>&1 || exit 0
[ -f "$CARD" ] || exit 0

INPUT=$(cat 2>/dev/null) || exit 0
[ -n "$INPUT" ] || exit 0

jq_get() { printf '%s' "$INPUT" | jq -r "$1 // empty" 2>/dev/null; }

# The harness sets stop_hook_active when a Stop hook already blocked this
# turn. Ignoring it is an infinite loop.
[ "$(jq_get '.stop_hook_active')" = "true" ] && exit 0

TRANSCRIPT=$(jq_get '.transcript_path')
[ -f "$TRANSCRIPT" ] || exit 0

# Last assistant turn in the transcript: its uuid, and its text blocks joined.
LAST=$(tac "$TRANSCRIPT" 2>/dev/null || tail -r "$TRANSCRIPT" 2>/dev/null) || exit 0
ENTRY=$(printf '%s' "$LAST" | jq -c 'select(.type=="assistant" and (.isSidechain|not))' 2>/dev/null | head -1)
[ -n "$ENTRY" ] || exit 0

UUID=$(printf '%s' "$ENTRY" | jq -r '.uuid // empty')
TEXT=$(printf '%s' "$ENTRY" | jq -r '[.message.content[]? | select(.type=="text") | .text] | join("\n")' 2>/dev/null)
[ -n "$TEXT" ] || exit 0

WORDS=$(printf '%s' "$TEXT" | wc -w | tr -d ' ')
[ "${WORDS:-0}" -ge "$MIN_WORDS" ] || exit 0

SESSION=$(jq_get '.session_id')
MARKER="$MARKER_DIR/${SESSION:-x}-${UUID:-y}"
[ -f "$MARKER" ] && exit 0
mkdir -p "$MARKER_DIR" 2>/dev/null && : > "$MARKER" 2>/dev/null

{
  printf 'Message gate: %s words. Check the draft against the card below before it goes out.\n\n' "$WORDS"
  cat "$CARD"
  printf '\nIf the draft already passes, send it again unchanged; this gate will not fire twice on it.\n'
} >&2
exit 2
