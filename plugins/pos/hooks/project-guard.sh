#!/usr/bin/env bash
# PreToolUse:Write|Edit|NotebookEdit guard for the Projects/ spine.
#
# The new-project skill auto-invokes about 70% of the time, so this sets up any
# project a write lands in that lacks the four parts LIFECYCLE.md requires:
# STATE.md with a Grounding section, a CLAUDE.md, a plans/ folder, and a row in
# Projects/CLAUDE.md. A child under initiatives/ gets its own STATE.md with
# Grounding too. A missing SPEC.md is flagged but never created. It adds only
# what is missing, never blocks the write, and tells the session which parts
# still need a person's words. Writing STATE.md or CLAUDE.md is left alone, so
# the skill can scaffold. Any unexpected condition exits silently.
#
# The row format is the one the starter's Projects/CLAUDE.md sets and the work
# board reads: | `<slug>` | <stage> | <purpose> |.
#
# It reads no file of the owner's that could be deleted to stop it, so
# POS_PROJECT_GUARD=off, set in the env block of .claude/settings.json, turns
# it off.
set -uo pipefail

[ "${POS_PROJECT_GUARD:-}" = "off" ] && exit 0
command -v jq >/dev/null 2>&1 || exit 0
INPUT=$(cat 2>/dev/null) || exit 0
FILE=$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // .tool_input.notebook_path // empty' 2>/dev/null)
[ -n "$FILE" ] || exit 0

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$PWD}"
PROJECTS="$PROJECT_DIR/Projects"
case "$FILE" in
  "$PROJECTS"/*/*) ;;
  *) exit 0 ;;
esac

REL="${FILE#"$PROJECTS"/}"
SLUG="${REL%%/*}"
ROOT="$PROJECTS/$SLUG"
BASE="$(basename "$FILE")"
case "$BASE" in
  STATE.md|CLAUDE.md) exit 0 ;;
esac

TODAY=$(date +%Y-%m-%d)
ADDED=()

state_stub() {
  printf '# %s\n\nStatus: set up %s by the project guard.\n\n## Goal\n\nNot yet written.\n\n' "$1" "$TODAY"
  grounding_stub
  printf '\n## Decisions\n\n## Open\n\n## Resume instruction\n'
}
grounding_stub() {
  printf '## Grounding\n\nNot yet chosen. Name two to four files a session needs, each with one line saying what it answers.\n'
}
ensure_state() {
  local dir="$1" name="$2" label="$3"
  if [ ! -f "$dir/STATE.md" ]; then
    mkdir -p "$dir" && state_stub "$name" > "$dir/STATE.md" && ADDED+=("$label")
  elif ! grep -q '^## Grounding' "$dir/STATE.md"; then
    { printf '\n'; grounding_stub; } >> "$dir/STATE.md" && ADDED+=("a Grounding section in $label")
  fi
}

ensure_state "$ROOT" "$SLUG" "STATE.md"

if [ ! -f "$ROOT/CLAUDE.md" ]; then
  printf '# %s\n\nNot yet written: what this folder is, one line per file, what to load for which task, what not to load by default.\n' "$SLUG" \
    > "$ROOT/CLAUDE.md" && ADDED+=("CLAUDE.md")
fi

if [ ! -d "$ROOT/plans" ]; then
  mkdir -p "$ROOT/plans" && ADDED+=("plans/")
fi

INDEX="$PROJECTS/CLAUDE.md"
if [ -f "$INDEX" ] && ! grep -qF "$SLUG" "$INDEX"; then
  ROW="| \`$SLUG\` | Active, setup | Purpose not yet written. |"
  TMP=$(mktemp)
  # Insert the row after the last line of the table that starts at "| Project |".
  awk -v row="$ROW" '
    { lines[NR] = $0 }
    /^\| Project \|/ && !start { start = NR }
    END {
      end = 0
      if (start) { for (i = start; i <= NR && lines[i] ~ /^\|/; i++) end = i }
      for (i = 1; i <= NR; i++) { print lines[i]; if (i == end) print row }
    }
  ' "$INDEX" > "$TMP" && grep -qF "$ROW" "$TMP" && mv "$TMP" "$INDEX" && ADDED+=("a row in Projects/CLAUDE.md")
  rm -f "$TMP" 2>/dev/null
fi

REST="${REL#"$SLUG"/}"
case "$REST" in
  initiatives/*/*)
    CHILD="${REST#initiatives/}"; CHILD="${CHILD%%/*}"
    ensure_state "$ROOT/initiatives/$CHILD" "$CHILD" "initiatives/$CHILD/STATE.md"
    ;;
esac

# SPEC.md is flagged, never stubbed: it needs answers from the owner, so a stub would
# only look finished. A new project is flagged when the guard sets it up; an older
# project is flagged when a plan is written, which is where build work starts.
SPEC_NOTE=""
if [ ! -f "$ROOT/SPEC.md" ]; then
  case "$REST" in
    plans/*) SPEC_NOTE="yes" ;;
  esac
  [ "${#ADDED[@]}" -gt 0 ] && SPEC_NOTE="yes"
  [ "$REL" = "$SLUG/SPEC.md" ] && SPEC_NOTE=""
fi

if [ "${#ADDED[@]}" -eq 0 ]; then
  [ -n "$SPEC_NOTE" ] || exit 0
  jq -n --arg s "$SLUG" '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      additionalContext: (
        "Project \"\($s)\" has no SPEC.md. Before more plan or build work, follow the spec step of the new-project skill: write SPEC.md from PM/templates/SPEC.md, interview the owner on what is left, and get their approval."
      )
    }
  }'
  exit 0
fi

LIST=$(printf '%s; ' "${ADDED[@]}"); LIST="${LIST%; }"
SPEC_TEXT=""
[ -n "$SPEC_NOTE" ] && SPEC_TEXT=" The project also has no SPEC.md; write it with the spec step of the skill and get the owner's approval before build work."
jq -n --arg s "$SLUG" --arg l "$LIST" --arg spec "$SPEC_TEXT" '{
  hookSpecificOutput: {
    hookEventName: "PreToolUse",
    additionalContext: (
      "Project \"\($s)\" was missing parts LIFECYCLE.md requires, so the project guard added: \($l). The write goes ahead. Before ending the turn, follow the new-project skill to replace the \"Not yet\" text with the Goal and Grounding in STATE.md, the file index in CLAUDE.md, and the purpose in the Projects/CLAUDE.md row.\($spec) If this work is a one-off deliverable rather than a project, move it to Deliverables/ and remove the folder."
    )
  }
}'
exit 0
