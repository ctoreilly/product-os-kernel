---
name: work-board
version: 0.1.0
description: A local page and a menu bar count showing what each of your Claude desktop sessions is waiting on you for, grouped by project, process and deliverable.
entry_skill: work-board
needs:
  context: []
  integrations: []
  config: []
  tools:
    - name: macOS
      check: "[ \"$(uname)\" = Darwin ]"
      meet: "the board reads the Claude desktop app's records and runs as macOS login jobs, so it needs a Mac"
    - name: The Claude desktop app, with at least one Code session
      check: "test -d \"$HOME/Library/Application Support/Claude/claude-code-sessions\""
      meet: "install the Claude desktop app and open one session in its Code tab, so its session records exist"
    - name: Python 3.8 or later
      check: "python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))'"
      meet: "install Python 3.8 or later (macOS: xcode-select --install)"
    - name: The customer-data store, outside the repo
      check: "d=\"${POS_DATA:-$(jq -r '.data_store // empty' pos.config.json 2>/dev/null)}\"; d=\"${d:-$HOME/POS-Data}\"; test -d \"${d/#\\~/$HOME}\""
      meet: "run bash System/setup/setup.sh, which makes it"
    - name: The repo outside ~/Documents, ~/Desktop and ~/Downloads
      check: "case \"$PWD\" in \"$HOME/Documents\"*|\"$HOME/Desktop\"*|\"$HOME/Downloads\"*) exit 1;; esac"
      meet: "move the repo to your home folder, for example ~/product-os; macOS stops login jobs reading those three folders"
    - name: The claude command, for rewriting each waiting item so it reads on its own
      check: "command -v claude >/dev/null 2>&1 || test -x \"$HOME/.claude/local/claude\""
      meet: "install Claude Code's command line tool"
      optional: true
      fallback: "The board shows each session's question as the session wrote it, and says rewrites are off."
    - name: The GitHub CLI, signed in, for your open pull requests
      check: "gh auth status >/dev/null 2>&1"
      meet: "install gh (brew install gh) and run gh auth login"
      optional: true
      fallback: "The pull requests page says GitHub isn't answering, and the rest of the board works."
    - name: Apple's Swift compiler on macOS 14 or later, for the menu bar count
      check: "command -v swiftc >/dev/null 2>&1 && [ \"$(sw_vers -productVersion | cut -d. -f1)\" -ge 14 ]"
      meet: "run xcode-select --install for the Swift compiler"
      optional: true
      fallback: "The board runs without the count in the menu bar."
installs:
  - from: install/app
    to: System/work-board/app
  - from: install/install.sh
    to: System/work-board/install.sh
  - from: install/launchd
    to: System/work-board/launchd
  - from: install/config.example.json
    to: System/work-board/config.example.json
  - from: install/tools
    to: System/work-board/tools
  - from: install/examples
    to: System/work-board/examples
  - from: install/RUNBOOK.md
    to: System/work-board/RUNBOOK.md
  - from: install/CLAUDE.md
    to: System/work-board/CLAUDE.md
config: {}
owner_gates:
  - The owner says yes before install.sh adds the board's two login jobs to their Mac.
---

# Work board

## What it does

The board is where you start the day with this system. It reads your Claude desktop app's sessions and shows, on a page at `http://127.0.0.1:8795`, what each one is waiting on you for: a question to answer, a draft to review, a pull request to merge. Each item is grouped under the project, process or deliverable it belongs to, from your repo's `Projects/`, `Operations/` and `Deliverables/`, and one click opens the session. A count in the menu bar shows how many items need you.

It runs on your Mac only, as two login jobs, and reads only your own sessions. What it stores (your settings, a rewrite cache, what you cleared) lives under your customer-data store at `$POS_DATA/projects/work-board/`, never in the repo, because rewritten items can carry customer names.

## How to run it

Install it with `/pos:add-module work-board`, which copies the board into `System/work-board/`. Then run `/pos:work-board`, which runs the installer, asks before it adds the login jobs, and opens the board. From a terminal, the same installer is:

```bash
System/work-board/install.sh
```

`--dry-run` shows what it would write without writing anything, and `--remove` takes both login jobs off and leaves your data in place.

The board reads your name and role from `$POS_DATA/projects/work-board/config.json`, which the installer writes on its first run. `System/work-board/config.example.json` lists the other settings: names for folders that read badly, words to capitalise, and your company, which the rewrites use.

## How to tell it worked

`http://127.0.0.1:8795` opens to the Needs you page, with the sessions waiting on you, and the menu bar shows a count. `curl -s http://127.0.0.1:8795/health` answers `{"ok": true}`. A brand-new repo with few sessions shows mostly empty pages; that's expected, and they fill as you work.

When it doesn't load, run `/pos:work-board-diagnose`, which checks both login jobs, the port, the board's log and the tools, and names the cause before it restarts anything.

## Things to know

- **Usage.** The board spends your own Claude usage in two places: one short call on Sonnet when a waiting item's question changes, at most 80 an hour, and one call on Haiku an hour to read your artifact gallery, capped at $0.10. The second runs even when you have no artifacts. `RUNBOOK.md` in the installed folder says how to turn either off.
- **Your folders.** The board reads the project table in `Projects/CLAUDE.md` (`| \`slug\` | stage | purpose |`) and the one-line list in `Deliverables/CLAUDE.md` (``- `name` - description``) for each item's stage and purpose. A folder missing from them still shows, named from its folder.
- **Scheduled runs.** An operation shows its runs on the Processes page by calling `System/work-board/tools/run_status.py` from its job, or by carrying a reader, `Operations/<slug>/board_runs.py`, for runs the board has to read from a log. `System/work-board/examples/board_runs.py` is a worked reader. `RUNBOOK.md`, How an operation shows its runs, has both.
- **Changing the code.** The installed files are yours. Restart the board after a change, and test on another port first, as `RUNBOOK.md` says.
