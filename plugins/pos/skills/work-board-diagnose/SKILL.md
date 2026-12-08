---
name: work-board-diagnose
description: Use when the work board or its menu bar count has stopped, reads "Board stopped", shows an old count, says rewrites or pull requests are off, or won't install, for questions like "the board isn't loading" or "why does the menu bar say Board stopped". Checks both login jobs, the port, the board's log, the claude and gh commands, POS_DATA and where the repo sits, names the cause, and asks before restarting anything. Run explicitly as /pos:work-board-diagnose; auto-invocation is not guaranteed.
---

# Work board diagnose

Diagnostic only. Read state, name the cause, propose the fix, and ask before restarting, reinstalling or stopping anything. Never edit the owner's `config.json` or the files under `live/` without saying so first. Work from the repo root.

## What runs

`System/work-board/RUNBOOK.md` is the full account. In short, two login jobs on the owner's Mac:

| Job | Runs | Writes |
|---|---|---|
| `pos.workboard` | `System/work-board/app/board_server.py`, kept alive, serving `http://127.0.0.1:8795` | `$POS_DATA/projects/work-board/live/`, log in `live/server.log` |
| `pos.workboard.menubar` | `$POS_DATA/projects/work-board/Work board menu.app`, reading `/api/summary` every 10 seconds | `live/menubar.log`, a lock and a status file per port |

`POS_DATA` defaults to `~/POS-Data`. The board's own settings are `$POS_DATA/projects/work-board/config.json`.

## Diagnostic sequence

1. `launchctl list | grep workboard`: both jobs loaded, the reader with a pid, and their last exit codes. `ls ~/Library/LaunchAgents/*workboard*.plist`: the job files exist.
2. `curl -s -m 2 http://127.0.0.1:8795/health`, then `curl -s -m 5 http://127.0.0.1:8795/api/summary | head -c 400`: the board answers, and `readAt` in the summary is within the last minute. `lsof -nP -iTCP:8795 -sTCP:LISTEN`: which process holds the port.
3. `tail -n 60 "$POS_DATA/projects/work-board/live/server.log"`: a `build failed` traceback, a `watcher error`, or the last start line.
4. The tools, without printing secrets: `zsh -lc 'command -v claude gh'`, `gh auth status`, and `claude --version`. The board also looks in `/opt/homebrew/bin`, `/usr/local/bin` and `~/.local/bin`.
5. `echo ${POS_DATA:-$HOME/POS-Data}` and that folder exists (when it doesn't, `bash System/setup/setup.sh` makes it); `plutil -p ~/Library/LaunchAgents/pos.workboard.plist` shows the same `POS_DATA` and a `board_server.py` path that exists.
6. Where the repo sits: the job's `board_server.py` path must not be under `~/Documents`, `~/Desktop` or `~/Downloads`, and `git -C <repo> branch --show-current` should be `main`.
7. `pgrep -fl WorkBoardMenu` and `tail -n 20 "$POS_DATA/projects/work-board/live/menubar.log"`: whether the count runs, and whether it was started by hand or by its job.

## Symptoms, causes, fixes

- Neither job in `launchctl list` and no job files: never installed, or removed. Fix: `System/work-board/install.sh`, on the owner's yes, or `/pos:work-board`.
- Jobs under a label other than `pos.workboard` and `pos.workboard.menubar` that run this repo's board: an install under an older name. Fix: rerun `install.sh` on the owner's yes; it replaces them.
- The reader's job keeps restarting and `server.log` shows `Address already in use`: something else holds 8795, often a board started by hand. Fix: stop that process on the owner's yes, then `launchctl kickstart -k gui/$UID/pos.workboard`.
- `server.log` shows `can't open file` or `No such file` for `board_server.py`: the checkout is on a branch without `System/work-board/`, or the repo moved. Fix: switch the checkout back to `main`, or rerun `install.sh` from the repo's new place.
- The job runs but nothing loads, and the repo is under `~/Documents`: macOS stops login jobs reading those folders. Fix: move the repo to the home folder and rerun `install.sh`.
- The page says "Rewrites are off": no `claude` command found. Fix: install Claude Code's command line tool, then restart the reader.
- The page says pull requests aren't showing because `gh` isn't on this Mac, or GitHub's sign-in needs renewing: install `gh` or run `gh auth login`, which only the owner can do.
- The page says the board has no `config.json`: rerun `install.sh` on the owner's yes. It writes the missing file and reloads both jobs.
- The menu bar reads "Board stopped" while `/health` answers: the board stopped reading the Claude app. Check `server.log` for a build failure; a restart of the reader usually clears it.
- No count in the menu bar and its job is loaded with exit 0: the owner quit it from its drop-down, or a count started by hand holds the lock. Fix: quit the hand-started one, then `launchctl kickstart -k gui/$UID/pos.workboard.menubar`.
- A change to `System/work-board/` doesn't show: the board reads its code at start. Fix: restart the reader.

## Restarting

A restart is safe at any time and loses nothing: what the owner cleared and the rewrite cache are on disk. `launchctl kickstart -k gui/$UID/pos.workboard` restarts the reader; add `.menubar` to the label for the count. Ask first, say which, and confirm `/health` answers afterwards.

## What to hand back

A short diagnosis naming what stopped and why, the fix applied or proposed, and whether anything was restarted.
