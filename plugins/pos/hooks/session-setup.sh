#!/usr/bin/env bash
# SessionStart: make the customer-data guard self-installing.
#
# git hooks do not travel with a clone, so a teammate's commits would skip
# .githooks/pre-commit until someone set core.hooksPath by hand. This sets it
# on every session start, and tells the session to point the person at
# /pos:setup until its guard step is done, or at setup.sh when the store is
# missing after setup. Silent when everything is in place;
# never blocks.
#
# The data store is POS_DATA if set, else data_store in pos.config.json, else
# ~/POS-Data.
set -uo pipefail

REPO="${CLAUDE_PROJECT_DIR:-$PWD}"
[ -d "$REPO/.githooks" ] || exit 0

[ "$(git -C "$REPO" config core.hooksPath 2>/dev/null)" = ".githooks" ] || \
  git -C "$REPO" config core.hooksPath .githooks 2>/dev/null

command -v jq >/dev/null 2>&1 || exit 0

STORE="${POS_DATA:-}"
if [ -z "$STORE" ] && [ -f "$REPO/pos.config.json" ]; then
  STORE=$(jq -r '.data_store // empty' "$REPO/pos.config.json" 2>/dev/null)
fi
[ -n "$STORE" ] || STORE="$HOME/POS-Data"
case "$STORE" in
  "~"|"~/"*) STORE="$HOME${STORE#\~}" ;;
esac

# Setup counts as finished for the store once step 5 (the guard) is done or
# skipped in .pos/setup-state.json. Until then, the person is sent to the
# setup interview, which creates the store in its own step; setup.sh alone is
# the fix only when setup finished and the store went missing afterwards.
STEP5=""
STATE="$REPO/.pos/setup-state.json"
[ -f "$STATE" ] && STEP5=$(jq -r '.steps["5-guard"].status // empty' "$STATE" 2>/dev/null)

if [ "$STEP5" != "done" ] && [ "$STEP5" != "skipped" ]; then
  jq -n '{hookSpecificOutput:{hookEventName:"SessionStart",additionalContext:"Setup has not finished in this repo (no .pos/setup-state.json, or its step 5, the customer-data guard, is not done). Before other work, offer to run /pos:setup, which resumes where it stopped. Customer data never goes in the repo."}}'
elif [ ! -d "$STORE" ]; then
  jq -n --arg s "$STORE" '{hookSpecificOutput:{hookEventName:"SessionStart",additionalContext:("This laptop has no local customer-data store (expected at \($s)), though setup has run. Before any work that pulls calls or CRM data, tell the user to run bash System/setup/setup.sh from the repo root. Customer data never goes in the repo.")}}'
fi
exit 0
