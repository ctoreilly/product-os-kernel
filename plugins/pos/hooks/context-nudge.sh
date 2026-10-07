#!/usr/bin/env bash
# UserPromptSubmit nudge toward the user's context library.
#
# The org-context skill auto-invokes about 70% of the time, and nothing else
# routes a session into Context/. When a prompt names a company topic, this
# adds one line telling the session to load the skill. It never blocks, and
# any unexpected condition exits silently.
#
# Topics are a built-in set of generic ones (ICP, persona, competitor,
# positioning, and similar), which every company's library answers, plus
# every entry in context_topics and company.name and company.product from
# pos.config.json in the user's repo. With no config the hook does nothing,
# since the repo is not a product-os repo.
set -uo pipefail

command -v jq >/dev/null 2>&1 || exit 0
PROMPT=$(jq -r '.prompt // empty' 2>/dev/null) || exit 0
[ -n "$PROMPT" ] || exit 0

CONFIG="${CLAUDE_PROJECT_DIR:-$PWD}/pos.config.json"
[ -f "$CONFIG" ] || exit 0

# Generic topics every Context library covers. Plurals are matched here
# because the boundary check below would otherwise miss "personas".
GENERIC='icp|ideal customers?|customer profiles?|personas?|competitors?|competitive|positioning|messaging|glossary|pricing|roadmaps?|strategy|proof points?|use cases?'

# One topic per line, regex metacharacters escaped, spaces made flexible so
# "battle card" also matches "battlecard". Empty entries are dropped.
TOPICS=$(jq -r '
  [ (.context_topics // [])[]?, .company.name?, .company.product? ]
  | map(select(type == "string") | gsub("^\\s+|\\s+$"; "") | select(length > 0))
  | unique | .[]
' "$CONFIG" 2>/dev/null) || TOPICS=""

REGEX="$GENERIC"
if [ -n "$TOPICS" ]; then
  OWN=$(printf '%s\n' "$TOPICS" \
    | sed -e 's/[][\.*^$+?(){}|/]/\\&/g' -e 's/[[:space:]][[:space:]]*/ ?/g' \
    | paste -sd'|' -)
  [ -n "$OWN" ] && REGEX="$GENERIC|$OWN"
fi

printf '%s' "$PROMPT" | grep -qiE "(^|[^[:alnum:]_])($REGEX)([^[:alnum:]_]|$)" || exit 0

jq -n '{hookSpecificOutput:{hookEventName:"UserPromptSubmit",additionalContext:"This prompt names a company topic. Invoke the org-context skill before answering, or read Context/CLAUDE.md and load at most three sections it routes to. Never describe product behaviour from assumption."}}'
exit 0
