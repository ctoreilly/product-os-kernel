#!/usr/bin/env bash
# Writing style guard for the Product Operating System.
#
# Enforces System/writing-standard/writing-guide.md mechanically, so the
# standard survives long sessions and compaction instead of decaying with
# context depth. The gate requires the full guide, read in full; the core at
# System/writing-standard/core.md is the rule list the lint cites, and
# System/writing-standard/card.md is the per-turn reminder. All three live in
# the user's repo, located through $CLAUDE_PROJECT_DIR. If the guide is absent
# the gate and lint stay off, and if the card is absent the reminder does.
#
# Modes (passed as $1):
#   reminder   UserPromptSubmit      Re-injects the non-negotiables every turn.
#   mark-read  PostToolUse:Read|Bash Records that the guide was read in full this session.
#   gate       PreToolUse:Write|Edit Blocks substantial prose writes until it is.
#   lint       PostToolUse:Write|Edit Blocks on hard violations in new content.
#
# Every mode exits 0 and stays silent on any unexpected condition. A broken
# guard must never block real work.

set -uo pipefail

MODE="${1:-}"
GUIDE_REL="System/writing-standard/writing-guide.md"
CORE_REL="System/writing-standard/core.md"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$PWD}"
MARKER_DIR="${TMPDIR:-/tmp}/claude-style-guard"
CARD_FILE="$PROJECT_DIR/System/writing-standard/card.md"

command -v jq >/dev/null 2>&1 || exit 0

INPUT=$(cat 2>/dev/null) || exit 0
[ -n "$INPUT" ] || exit 0

jq_get() { printf '%s' "$INPUT" | jq -r "$1 // empty" 2>/dev/null; }

SESSION_ID=$(jq_get '.session_id')
[ -n "$SESSION_ID" ] || SESSION_ID="unknown"
MARKER="$MARKER_DIR/$SESSION_ID"

# ---------------------------------------------------------------------------
# Which files carry the writing standard
# ---------------------------------------------------------------------------
# Markdown only, and only where a human reader is the audience. The guide
# and the core and card beside it quote every phrase they ban, as does the
# copy guide's list of category phrases, and .claude/ holds configuration, so
# all of them are exempt from their own checks.
is_prose_file() {
  local p="$1"
  case "$p" in
    *.md|*.markdown) ;;
    *) return 1 ;;
  esac
  # Plan-mode plans live under ~/.claude/plans/ and are the most carefully
  # read prose in the system, so they are checked before the .claude exemption.
  case "$p" in
    */.claude/plans/*) return 0 ;;
  esac
  case "$p" in
    */.claude/*|*/Archive/*|*/data/*|*/state/*|*/System/writing-standard/*|*/System/copy-guide.md) return 1 ;;
    */STATE.md|*/state.md) return 1 ;;
  esac
  return 0
}

# New content only. You are responsible for what you just wrote, not for
# every legacy line in a file you touched.
new_content() {
  local new file
  new=$(printf '%s' "$INPUT" | jq -r '.tool_input.content // .tool_input.new_string // ""' 2>/dev/null)
  file=$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // ""' 2>/dev/null)
  # An Edit's new_string can be a fragment inside a quote, which hides the
  # quote marks the exemption relies on. Widen it to the full lines it landed in.
  if [ -n "$new" ] && [ -f "$file" ] && printf '%s' "$INPUT" | jq -e '.tool_input.new_string' >/dev/null 2>&1; then
    NEW="$new" perl -0777 -ne '$n=$ENV{NEW}; $i=index($_,$n); if($i<0){print $n; exit} $s=rindex($_,"\n",$i)+1; $e=index($_,"\n",$i+length($n)); $e=length($_) if $e<0; print substr($_,$s,$e-$s)' "$file"
    return
  fi
  printf '%s' "$new"
}

# "More than 3 sentences" in practice. Short factual edits stay frictionless.
SUBSTANTIAL_WORDS=40

case "$MODE" in

# ---------------------------------------------------------------------------
reminder)
  # The card lives in its own file so the text can be edited without touching
  # shell code, and so bash 3.2 never has to parse prose containing quotes.
  [ -f "$CARD_FILE" ] || exit 0
  jq -Rs '{hookSpecificOutput:{hookEventName:"UserPromptSubmit",additionalContext:.}}' < "$CARD_FILE"
  exit 0
  ;;

# ---------------------------------------------------------------------------
mark-read)
  TOOL=$(jq_get '.tool_name')
  GUIDE_LINES=$(wc -l < "$PROJECT_DIR/$GUIDE_REL" 2>/dev/null | tr -d ' ')
  [ -n "$GUIDE_LINES" ] || GUIDE_LINES=250
  case "$TOOL" in
    Read)
      FILE=$(jq_get '.tool_input.file_path')
      case "$FILE" in
        *"$GUIDE_REL") ;;
        *) exit 0 ;;
      esac
      # "Read it in full" means in full. A truncated or offset read leaves the
      # guide only partly in context, so it does not count as loading it.
      LIMIT=$(jq_get '.tool_input.limit')
      OFFSET=$(jq_get '.tool_input.offset')
      if [ -n "$LIMIT" ] && [ "$LIMIT" -lt "$GUIDE_LINES" ] 2>/dev/null; then
        exit 0
      fi
      if [ -n "$OFFSET" ] && [ "$OFFSET" -gt 1 ] 2>/dev/null; then
        exit 0
      fi
      ;;
    Bash)
      # Auto mode reads files with cat. A plain cat of the guide counts; a
      # head, tail, or sed slice does not.
      CMD=$(jq_get '.tool_input.command')
      case "$CMD" in
        *cat*"$GUIDE_REL"*) ;;
        *) exit 0 ;;
      esac
      case "$CMD" in
        *head*|*tail*|*"sed -n"*) exit 0 ;;
      esac
      ;;
    *) exit 0 ;;
  esac
  mkdir -p "$MARKER_DIR" 2>/dev/null && : > "$MARKER" 2>/dev/null
  exit 0
  ;;

# ---------------------------------------------------------------------------
gate)
  [ -f "$PROJECT_DIR/$GUIDE_REL" ] || exit 0
  [ -f "$MARKER" ] && exit 0

  FILE=$(jq_get '.tool_input.file_path')
  [ -n "$FILE" ] || exit 0
  is_prose_file "$FILE" || exit 0

  WORDS=$(new_content | wc -w | tr -d ' ')
  [ "${WORDS:-0}" -ge "$SUBSTANTIAL_WORDS" ] || exit 0

  jq -n --arg g "$GUIDE_REL" --arg c "$CORE_REL" '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: (
        "Writing standard not loaded. You are about to write substantial prose but have not read \($g) in full this session. Read the whole file with the Read tool and no limit, then write. The core at \($c) is a quick reference and does not satisfy this gate. Do not work from memory of the guide."
      )
    }
  }'
  exit 0
  ;;

# ---------------------------------------------------------------------------
lint)
  [ -f "$PROJECT_DIR/$GUIDE_REL" ] || exit 0
  FILE=$(jq_get '.tool_input.file_path')
  [ -n "$FILE" ] || exit 0
  is_prose_file "$FILE" || exit 0

  # No length threshold here. The gate asks "is this substantial enough to
  # require the guide"; the lint asks "is this text wrong". An em-dash in a
  # one-line edit is still an em-dash. Only skip genuinely trivial changes.
  CONTENT=$(new_content)
  WORDS=$(printf '%s' "$CONTENT" | wc -w | tr -d ' ')
  [ "${WORDS:-0}" -ge 5 ] || exit 0

  HARD=""
  SOFT=""
  add_hard() { HARD="${HARD}
  - $1"; }
  add_soft() { SOFT="${SOFT}
  - $1"; }

  # Quoted text is exempt: a customer quote has to stay verbatim, so the
  # checks run on the content with quoted spans and blockquote lines removed.
  UNQUOTED=$(printf '%s' "$CONTENT" | grep -v '^[[:space:]]*>' | perl -pe 's/"[^"]*"//g; s/\x{201C}[^\x{201D}]*\x{201D}//g' -CS)
  has() { printf '%s' "$UNQUOTED" | grep -qiE "$1"; }
  count() { printf '%s' "$UNQUOTED" | grep -oiE "$1" | wc -l | tr -d ' '; }

  # Hard violations: unambiguous, always wrong, always fixable in place.
  has '—' && add_hard "Em-dash found ($(count '—') occurrence(s)). The guide bans these outright. Restructure the sentence rather than swapping in a hyphen where the clause was doing real work."
  has '[[:space:]]–[[:space:]]' && add_hard "En dash used as a dash separator ($(count '[[:space:]]–[[:space:]]') occurrence(s)). That is the em-dash rule wearing a different character. Restructure the sentence or use a plain hyphen."
  has '\bsynerg(y|ies|istic)\b' && add_hard "\"Synergy\" is the canonical aggrandizing offender. Say benefit, or name the actual benefit."
  has '\blearnings\b' && add_hard "\"Learnings\" is aggrandizing. You learned things; say what you learned."
  has '\bseamless(ly)?\b' && add_hard "\"Seamless\" is banned outright. Say what actually connects, or drop the claim."
  has '\bholistic(ally)?\b' && add_hard "\"Holistic\" is banned outright. Name what it actually covers."
  has '\bstreamlin(e|es|ed|ing)\b' && add_hard "\"Streamline\" is banned outright. Say what got simpler or faster, specifically."
  has '\bempower(s|ed|ing|ment)?\b' && add_hard "\"Empower\" is banned outright. Say what the person can now do."
  has '\bcutting.edge\b' && add_hard "\"Cutting-edge\" is banned outright. Say what is actually new."
  has '\bgame.changing\b' && add_hard "\"Game-changing\" is banned outright. Say what actually changed."
  has '(\bleverag(es|ed|ing)\b|\bleverage (the|a|an|our|their|its|existing|expert)\b)' && add_hard "\"Leverage\" as a verb is banned. Say \"use\" or name the action. The noun survives: \"highest-leverage\", \"negotiation leverage\"."
  has '(we all know|as everyone is aware|it goes without saying|needless to say)' && add_hard "Assumed consensus detected. If the argument is good, make it."
  has '^[[:space:]]*[·•]' && add_hard "Non-standard bullet character. Use \"-\" with a two-space indent for nesting."
  # Case-sensitive by design: the trailing "three lowercase words" is what
  # tells a real elaboration apart from a range, a flag, or a path.
  printf '%s' "$CONTENT" | grep -qE '^[[:space:]]*- .{10,}[[:alnum:]`)"] - [a-z]+ [a-z]+ [a-z]+' && add_hard "Elaboration tacked onto a bullet with a dash. Nest it as a sub-bullet, give it its own bullet, or write both as prose."

  # Bold-wrapped headings (^#{1,6}[[:space:]]*\*\*) are deliberately not
  # checked. Many templates wrap headings in bold by default, so this check
  # would fire on template structure rather than on new prose.

  # Soft signals: usually wrong, occasionally correct. Advisory, not blocking.
  # grep is line-oriented, so a sentence start is either the line start or a
  # terminator followed by whitespace. Matching only "^" misses most of them.
  # The "And" check skips blockquotes and any line carrying a quotation mark,
  # since quoted interview speech accounts for most of its false positives,
  # and drops code spans and fenced code blocks. It is case-sensitive: a
  # capital "And" starts a sentence, while a lowercase "and" at the start of a
  # hard-wrapped line, or after "(see above)", is mid-sentence.
  AND_CONTENT=$(printf '%s' "$CONTENT" | awk '/^[[:space:]]*(```|~~~)/{f=!f; next} !f' \
    | grep -v '^[[:space:]]*>' | grep -vE '["“”]' | sed -e 's/`[^`]*`//g')
  printf '%s' "$AND_CONTENT" | grep -qE '(^|[.!?)][[:space:]]+)And [a-z]' && add_soft "Sentence starting with \"And\". Almost always means one idea got split. Merge it into a single sentence."
  # Process narration: the research replayed instead of the result stated.
  # Same quote-stripped content as the "And" check, for the same reason.
  printf '%s' "$AND_CONTENT" | grep -qiE '(\breconnaissance\b|\bagents? (queried|ran|checked|confirmed|established|validated)\b|(^|[.!?][[:space:]]+)(I|we|the agent) (ran|queried|checked|validated|confirmed|verified) |\b(what|which) (we|I) (found|established|discovered)\b|\balready established\b)' && add_soft "Process narration (\"reconnaissance\", \"agents queried\", \"I validated\", or similar). State what is true or what will be done, with the evidence attached to the decision it drives. How you found out belongs in STATE.md."
  has '(at the end of the day|with this in mind|for transparency|to get started,)' && add_soft "Phrase-bank filler. Cut it, or make it carry meaning."
  has '(it.{0,3}s (important|worth) (to note|noting)|worth noting that|notably,)' && add_soft "Machine filler phrase (\"it's worth noting\", \"notably,\" or similar). Cut it, or make it carry real meaning."
  has '(let.s move on|now it.s time to|let.s dive|without further ado)' && add_soft "Decorative transition (\"let's dive in\", \"without further ado\", or similar). State the thing itself; no announcement needed."
  has '(this (document|section) (will|aims to|is intended to)|(^|[.!?] )in this (section|document),? (i |we )?(will|explain|outline|cover))' && add_soft "Rhetorical self-narration. Just say the thing."
  has '\bunlock(s|ing|ed)?\b' && add_soft "\"Unlock\" used figuratively is aggrandizing. Literal use is fine."
  # "customer journey" is an established term of art. Strip it first, then see
  # if any bare "journey" survives, so a line containing both is still caught.
  printf '%s' "$CONTENT" | sed 's/[Cc]ustomer [Jj]ourney//g' | grep -qiE '\bjourney' && add_soft "\"Journey\" outside \"customer journey\" reads as aggrandizing."
  has '(\bTBD\b|\bTODO\b|\bXX%|\[X\]|\[insert|<placeholder|\$X\b|TBC)' && add_soft "Placeholder in finished prose. Placeholders get missed in review. Ask for the figure or restructure the claim."

  if [ -n "$HARD" ]; then
    MSG="Writing standard violated in $(basename "$FILE"). Fix these now, in this file, before continuing:
${HARD}"
    [ -n "$SOFT" ] && MSG="${MSG}

Also worth a second look:
${SOFT}"
    MSG="${MSG}

Re-read $GUIDE_REL if any of these are unclear; $CORE_REL is the quick reference."
    printf '%s' "$MSG" | jq -Rs '{decision:"block", reason:.}'
    exit 0
  fi

  if [ -n "$SOFT" ]; then
    printf '%s' "Writing standard advisory for $(basename "$FILE") (not blocking, but review):
${SOFT}" | jq -Rs '{hookSpecificOutput:{hookEventName:"PostToolUse",additionalContext:.}, suppressOutput:true}'
  fi
  exit 0
  ;;

esac

exit 0
