# Work board, runbook

The work board is where you start: a page at `http://127.0.0.1:8795` and a menu bar count, showing what each of your Claude desktop sessions is waiting on you for and opening the right session in one click. It runs on your own Mac and reads only your own sessions.

## Operator, machine and diagnostic skill

- **Operator.** You, for the board on your own Mac. The code in `System/work-board/` is yours once installed; `/pos:upgrade` offers a newer version and shows what changed before replacing a file you edited.
- **Machine and scheduler.** Your Mac, through two login jobs that `install.sh` adds to `~/Library/LaunchAgents`:
  - `pos.workboard` runs `app/board_server.py`, starts at login and restarts if it stops.
  - `pos.workboard.menubar` runs the menu bar count from `$POS_DATA/projects/work-board/Work board menu.app`. Quitting it from its drop-down keeps it off until the next login.
- **Diagnostic skill.** `/pos:work-board-diagnose`, when the board or the count stops, shows the wrong thing, or won't install.

## The cycle

The board never runs on a timetable of its own: it watches and rebuilds.

1. **Every second** it checks whether any Claude desktop session record or transcript has changed. When one has, it rebuilds the model, at most once every 1.5 seconds, and it rebuilds every 30 seconds regardless.
2. **Each rebuild reads**, and never writes to:
   - the app's session records (`~/Library/Application Support/Claude/claude-code-sessions/`), transcripts (`~/.claude/projects/`) and unread marks;
   - this repo's `Projects/`, `Operations/` and `Deliverables/`, with the project table in `Projects/CLAUDE.md` and the list in `Deliverables/CLAUDE.md`;
   - the process list, at most every 10 seconds, to tell a session's background job from a finished turn;
   - each operation's runs, as the next section says, and any design pipeline runs under `Operations/design-pipeline/runs/`.
3. **Every 2 minutes** it asks GitHub for your open pull requests through `gh`, read-only.
4. **Once an hour** it reads your artifact gallery with one `claude -p` call limited to the Artifact tool, on Haiku, capped at $0.10 a call.
5. **When a waiting item's question or report changes**, it rewrites the item so it reads on its own, with one `claude -p` call on Sonnet with no tools, three at a time and at most 80 calls an hour.

Steps 4 and 5 spend your own Claude usage, and a board with more sessions spends more. To stop either, add `WORK_BOARD_GALLERY=0` or `WORK_BOARD_REWRITE=0` to the `EnvironmentVariables` of `~/Library/LaunchAgents/pos.workboard.plist` and restart the board. Without rewrites, each item shows the session's question as it was written.

## How the board places a session

A session belongs to a project, process or deliverable when it works on files in one: `Projects/<slug>/`, `Operations/<slug>/` or `Deliverables/<entry>`. Its stage and purpose come from the routers:

- `Projects/CLAUDE.md`: a table with a row per project, ``| `slug` | stage | purpose |``.
- `Deliverables/CLAUDE.md`: one line per deliverable, ``- `name` - description``.
- `Operations/<slug>/RUNBOOK.md`: its first paragraph says what the operation does.

A session that works on none of them shows on the Outside page. `config.json` can name a folder under `POS_DATA` whose sessions belong to a project (`dataFolders`), and folders outside the repo whose subfolders count as projects of your own (`personalFolders`).

## How an operation shows its runs

The board knows no operation by name. An operation in `Operations/` tells it about its runs in one of two ways, and a scheduled run shows only on a Mac where its launch agent is installed and runs a program from this repo:

- `$POS_DATA/runs/<slug>/last-run.json`, a record the run writes itself. The simplest way to write it is `tools/run_status.py`, called at the start of a run, after each stage and at the end:

  ```bash
  python3 System/work-board/tools/run_status.py weekly-deal-review start --name "Weekly deal review" \
    --stages "pull=Pull the CRM export,score=Score each deal,post=Post the summary" --job my.weekly-deal-review
  python3 System/work-board/tools/run_status.py weekly-deal-review stage pull ok
  python3 System/work-board/tools/run_status.py weekly-deal-review finish failed --step "Re-export the CRM report and rerun"
  ```

- `Operations/<slug>/board_runs.py`, a reader the board loads at start, for runs it has to read from a log you'd rather not change. `examples/board_runs.py` is a worked one to copy.

The reader's contract and the record's fields are at the top of `app/sources/runs.py`. A change to a reader reaches the board at its next restart, as a change to the board's own code does.

## What it writes

Everything is under `$POS_DATA/projects/work-board/`: `config.json` (your name, role and local names), `live/` (the server log, the rewrite cache, what you cleared, the readers' caches) and the menu bar app. Customer names can reach the rewrite cache, which is why none of it lives in the repo.

## Install, remove, restart

From the repo root, after `System/setup/setup.sh` has made the customer-data store:

```bash
System/work-board/install.sh
```

It checks the Mac (macOS, the Claude desktop app, `python3` 3.8 or later, `POS_DATA`, and a repo outside `~/Documents`, `~/Desktop` and `~/Downloads`, which login jobs can't read), writes `config.json` if it's missing, says what it will add and asks y/N. `--yes` skips the question when Claude runs it on your say-so, and `--dry-run` shows what it would write without writing anything. It builds the menu bar count when Apple's `swiftc` is present; without it the board runs without the count. It refuses to start while a board or count started by hand is still running, and says how to stop it. Jobs an earlier install left under another name for the same board are replaced.

`System/work-board/install.sh --remove` unloads and deletes both jobs and leaves the data in place.

The board reads its code once, at start. After changing `System/work-board/app/`, restart it:

```bash
launchctl kickstart -k gui/$UID/pos.workboard
```

After a change to `app/menubar/`, rebuild the count with `zsh System/work-board/app/menubar/build.sh`, then `launchctl kickstart -k gui/$UID/pos.workboard.menubar`.

The board runs from whatever the checkout holds. A checkout left on a branch without `System/work-board/` stops the board until it's back.

## Testing a change

Never test on 8795. Copy `$POS_DATA/projects/work-board/live/` and `config.json` to a scratch folder, then run the changed `board_server.py` on another port with these settings, so the test reads the same sessions without writing to the live board's files or spending usage:

| Setting | Value | Why |
|---|---|---|
| `WORK_BOARD_PORT` | `8805` | the live board keeps 8795 |
| `WORK_BOARD_DATA` | the scratch folder | the board's own files, apart from the live board's |
| `WORK_BOARD_REWRITE` | `0` | no rewrite calls; cached rewrites still show |
| `WORK_BOARD_GALLERY` | `0` | no gallery call |
| `WORK_BOARD_REPO` | your main checkout | only when running from a git worktree, so the test reads the real `Projects/`, `Operations/` and `Deliverables/` |
| `WORK_BOARD_READERS` | the worktree | only when the change is to an operation's `board_runs.py`, so the test loads the changed reader while `WORK_BOARD_REPO` still reads the real folders |

`WORK_BOARD_MODEL=<saved model.json>` instead serves a saved model and reads nothing else, for a page change. Compare the test's `/api/summary` with the live board's: a change that shouldn't move what the board shows matches item by item.

For a change to the board's Python that shouldn't move what it shows, `tools/same_model.py` gives the exact answer: it builds the model from the old code and the new code in one process, with the clock, the commands it runs, GitHub and the unread marks held the same, and lists every difference. Its first lines say how to run it.

## Changing the rewrite prompt

Raising `PROMPT_VERSION` in `app/rewrite.py` makes the board rewrite all its open items once, at up to 80 calls an hour until done. Raise it only when the instructions mean something new, and leave it when a change is wording alone.
