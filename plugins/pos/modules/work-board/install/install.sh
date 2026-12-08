#!/bin/zsh
# Installs the work board on this Mac, so it and its menu bar count start whenever you log in.
#
#   ./install.sh                 check this Mac, write your config if it's missing, say what it adds, ask y/N
#   ./install.sh --yes           the same without the question, for Claude to run on your say-so
#   ./install.sh --role "a product manager"   your role, as it would follow "Sam is"; asked for if missing
#   ./install.sh --name Sam      the name the board calls you; defaults to your git first name
#   ./install.sh --dry-run       check this Mac and show what it would write, writing nothing
#   ./install.sh --remove        take both login jobs off again; your board's data stays
#
# It adds two login jobs to ~/Library/LaunchAgents, filled from the templates in launchd/ with your
# paths: pos.workboard (the board's reader, kept running) and pos.workboard.menubar (the count). A job
# an earlier install left under another name for this same board is replaced. RUNBOOK.md covers the rest.
HERE=${0:A:h}                         # System/work-board, symlinks resolved
REPO=${HERE:h:h}
APP="$HERE/app"
LABEL=pos.workboard
MENU_LABEL=pos.workboard.menubar
AGENTS="$HOME/Library/LaunchAgents"
DOMAIN="gui/$(id -u)"
PORT=8795
URL="http://127.0.0.1:$PORT/"
POS="${POS_DATA:-$HOME/POS-Data}"
POS=${POS:a}                          # absolute; a symlinked store keeps the path sessions use
BOARD_DATA="$POS/projects/work-board"
LIVE="$BOARD_DATA/live"
CONFIG="$BOARD_DATA/config.json"
MENU_APP="$BOARD_DATA/Work board menu.app"
RECORDS="$HOME/Library/Application Support/Claude/claude-code-sessions"

YES=0; DRY=0; REMOVE=0; ROLE=""; NAME=""; ROLE_GIVEN=0
while (( $# )); do
  case $1 in
    --yes|-y) YES=1 ;;
    --dry-run) DRY=1 ;;
    --remove) REMOVE=1 ;;
    --role) ROLE=${2:-}; ROLE_GIVEN=1; shift ;;
    --name) NAME=${2:-}; shift ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) print -r -- "install.sh: unknown option $1 (see --help)" >&2; exit 2 ;;
  esac
  shift
done

say() { print -r -- "$*"; }
fail() { print -r -- "Can't install: $*" >&2; exit 1; }

# A yes from the person: --yes, or y typed at the question. No terminal and no --yes is a no.
ask() {
  (( YES )) && return 0
  if [[ ! -t 0 ]]; then
    say "No answer possible here, so nothing changed. Run it again with --yes to go ahead."
    return 1
  fi
  local reply
  read -r "reply?$1 [y/N] "
  [[ $reply == [yY]* ]]
}

job_pid() { launchctl print "$DOMAIN/$1" 2>/dev/null | awk '$1 == "pid" && $2 == "=" {print $3; exit}'; }

# Jobs an earlier install left under another name: any other *.workboard or *.workboard.menubar job whose
# program is this repo's board or this data store's menu bar count. Installing or removing takes them off.
old_jobs() {
  local f l
  for f in $AGENTS/*.workboard.plist(N) $AGENTS/*.workboard.menubar.plist(N); do
    l=${f:t:r}
    [[ $l == $LABEL || $l == $MENU_LABEL ]] && continue
    plutil -p "$f" 2>/dev/null | grep -qF -e "$APP/board_server.py" -e "$MENU_APP" && print -r -- $l
  done
}
OLD=( $(old_jobs) )
our_pids() { local l; for l in $LABEL $MENU_LABEL $OLD; do job_pid $l; done; }

# ---------------------------------------------------------------- remove
if (( REMOVE )); then
  say "This takes the work board's two login jobs off this Mac and stops them. Your board's data in"
  say "$BOARD_DATA stays as it is, so installing again picks up where it left off."
  if (( DRY )); then
    for l in $MENU_LABEL $LABEL $OLD; do
      if [[ -f $AGENTS/$l.plist ]]; then say "would stop $l and delete $AGENTS/$l.plist"
      else say "$l isn't installed, so nothing to remove"; fi
    done
    say "Dry run: nothing changed."
    exit 0
  fi
  ask "Remove them?" || exit 0
  for l in $MENU_LABEL $LABEL $OLD; do
    launchctl bootout "$DOMAIN/$l" 2>/dev/null
    rm -f "$AGENTS/$l.plist"
    say "removed $l"
  done
  exit 0
fi

# ---------------------------------------------------------------- check this Mac
[[ $(uname) == Darwin ]] || fail "the work board runs on macOS only."
[[ -d $RECORDS ]] || fail "the Claude desktop app's session records aren't on this Mac. Install the Claude desktop app and open one Code session, then run this again."

PY=$(command -v python3 2>/dev/null)
if [[ -z $PY ]] || { [[ $PY == /usr/bin/python3 ]] && ! xcode-select -p >/dev/null 2>&1; }; then
  fail "python3 isn't installed. Run: xcode-select --install"
fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' 2>/dev/null \
  || fail "python3 is older than 3.8 ($("$PY" --version 2>&1)). Install a newer one, then run this again."

[[ -d $POS ]] || fail "your customer-data store, $POS, isn't set up. Run System/setup/setup.sh first."

for place in "$REPO" "$POS"; do
  case $place in
    $HOME/Documents/*|$HOME/Desktop/*|$HOME/Downloads/*)
      fail "$place is under ~/Documents, ~/Desktop or ~/Downloads, which macOS doesn't let login jobs read. Move it to your home folder first." ;;
  esac
done

# Something else on the board's port, such as a board started by hand, would stop the login job serving,
# and a count started by hand holds the count's lock, so the login job's count would quit at once.
blockers=()
listener=$(lsof -nP -iTCP:$PORT -sTCP:LISTEN -t 2>/dev/null | head -1)
if [[ -n $listener ]] && ! our_pids | grep -qx "$listener"; then
  blockers+=("something already serves on port $PORT (…$(ps -o command= -p $listener | rev | cut -c1-100 | rev)). If it's an older work board started by hand, stop it with: kill $listener")
fi
hand_menu=$(pgrep -f 'Work board menu.app/Contents/MacOS/WorkBoardMenu' 2>/dev/null | grep -vxF -f <(our_pids; print 0) | head -1)
if [[ -n $hand_menu ]]; then
  blockers+=("a menu bar count started by hand is running. Quit it from its drop-down (Quit the work board count).")
fi
if (( ${#blockers} )); then
  if (( DRY )); then
    for b in $blockers; do say "Before installing: $b"; done
  else
    fail "${blockers[1]}"
  fi
fi

CAN_MENU=0
xcode-select -p >/dev/null 2>&1 && xcrun --find swiftc >/dev/null 2>&1 && CAN_MENU=1

# ---------------------------------------------------------------- your config
if [[ -f $CONFIG ]]; then
  say "Keeping your settings in $CONFIG."
else
  [[ -n $NAME ]] || NAME=$(git -C "$REPO" config user.name 2>/dev/null | awk '{print $1}')
  [[ -n $NAME ]] || NAME="$(id -un)"
  if (( ! ROLE_GIVEN )) && (( ! YES )) && [[ -t 0 ]]; then
    read -r "ROLE?Your role, as it would follow \"$NAME is\" (for example: a product manager): "
  fi
  say "Your settings, $CONFIG: the board calls you $NAME${ROLE:+, $ROLE}."
  if (( ! DRY )); then
    mkdir -p "$BOARD_DATA" || fail "couldn't make $BOARD_DATA."
    "$PY" - "$CONFIG" "$NAME" "$ROLE" <<'PYEOF' || fail "couldn't write $CONFIG."
import json, sys
path, name, role = sys.argv[1:4]
with open(path, "w", encoding="utf-8") as f:
    json.dump({"name": name, "role": role, "about": "", "names": {}, "dataFolders": {}, "personalFolders": [], "words": {}},
              f, indent=2)
    f.write("\n")
PYEOF
  fi
fi

# ---------------------------------------------------------------- say what it adds, then ask
say ""
say "This adds login jobs to $AGENTS, so the work board starts whenever you log in:"
say "  $LABEL: the board's reader. It serves the board at $URL to this Mac only, and restarts if it stops."
if (( CAN_MENU )); then
  say "  $MENU_LABEL: the menu bar count of what's waiting on you."
else
  say "  (No menu bar count: Apple's swiftc compiler isn't on this Mac. The board works without it;"
  say "   run xcode-select --install and then this again to add the count.)"
fi
say "The board reads your Claude desktop sessions and never writes to them. It writes only under $BOARD_DATA."
say "It rewrites each waiting item with your own Claude usage, at most 80 calls an hour."
(( ${#OLD} )) && say "It replaces ${(j:, :)OLD}, the same board installed under an older name."
say "./install.sh --remove takes the jobs off again and leaves your data."

fill() {   # template -> plist with this person's paths, each XML-escaped
  "$PY" - "$1" "$2" "$PY" "$APP" "$POS" "$LIVE" "$MENU_APP" "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin" <<'PYEOF'
import sys
from xml.sax.saxutils import escape
src, dst, py, app, pos, live, menu, path = sys.argv[1:9]
text = open(src, encoding="utf-8").read()
for k, v in (("__PYTHON__", py), ("__APP__", app), ("__POS_DATA__", pos), ("__LIVE__", live), ("__MENU_APP__", menu), ("__PATH__", path)):
    text = text.replace(k, escape(v))
open(dst, "w", encoding="utf-8").write(text)
PYEOF
}

if (( DRY )); then
  TMP=$(mktemp -d)
  for l in $LABEL $MENU_LABEL; do
    (( CAN_MENU )) || [[ $l == $LABEL ]] || continue
    fill "$HERE/launchd/$l.plist.template" "$TMP/$l.plist" && plutil -lint "$TMP/$l.plist" >/dev/null \
      && say "" && say "Would write $AGENTS/$l.plist:" && plutil -p "$TMP/$l.plist"
  done
  rm -rf "$TMP"
  say ""
  say "Dry run: nothing was written."
  exit 0
fi

say ""
ask "Add them and start the board now?" || { say "Nothing added."; exit 0; }

# ---------------------------------------------------------------- build the count, write and load the jobs
mkdir -p "$LIVE" "$AGENTS" || fail "couldn't make $LIVE."
if (( CAN_MENU )); then
  POS_DATA="$POS" zsh "$APP/menubar/build.sh" >/dev/null 2>&1 || { say "The menu bar count didn't build; the board works without it."; CAN_MENU=0; }
fi
for l in $OLD; do
  launchctl bootout "$DOMAIN/$l" 2>/dev/null
  rm -f "$AGENTS/$l.plist"
  say "replaced $l"
done
for l in $LABEL $MENU_LABEL; do
  launchctl bootout "$DOMAIN/$l" 2>/dev/null
  if [[ $l == $MENU_LABEL ]] && (( ! CAN_MENU )); then
    rm -f "$AGENTS/$l.plist"
    continue
  fi
  fill "$HERE/launchd/$l.plist.template" "$AGENTS/$l.plist" || fail "couldn't write $AGENTS/$l.plist."
  plutil -lint "$AGENTS/$l.plist" >/dev/null || fail "the job file for $l didn't come out right."
  launchctl bootstrap "$DOMAIN" "$AGENTS/$l.plist" || fail "couldn't load $l."
  say "installed $l"
done

# ---------------------------------------------------------------- wait for the board, then open it
for i in {1..30}; do
  curl -s -m 1 "${URL}health" >/dev/null 2>&1 && break
  sleep 1
done
if ! curl -s -m 1 "${URL}health" >/dev/null 2>&1; then
  fail "the board didn't answer within 30 seconds. Its log is $LIVE/server.log; ask Claude to run work-board-diagnose."
fi
if [[ -d "/Applications/Google Chrome.app" ]]; then
  open -a "Google Chrome" "$URL"
else
  open "$URL"
fi
say "The work board is running at $URL and starts at every login."
