# The work board

A page and a menu bar count on your Mac that show what each of your Claude sessions is waiting on you for, grouped by the work it belongs to, with one click into the session where you act.

[Open the demo](work-board-demo/index.html) to see the board on a Wednesday morning for Maren, Head of Product at Tallyfold, a made-up restaurant software company. The data is invented; the page is the board's own code.

## The problem

Running several Claude sessions side by side keeps each one's context clean, and it also spreads your work faster than you can follow it. Each project's state file keeps Claude on track, but nothing keeps you on track. You find out what to do next by reading down the app's list of sessions and asking each one where it got to. A question a session asked yesterday sits behind today's work, a job that failed overnight says nothing until you look, and a pull request a teammate wants you to review never reaches any session at all. Running fewer sessions isn't the fix, because the parallel work is the point.

## How it works

The board reads the session records the Claude desktop app keeps on your Mac, and your repo's `Projects/`, `Operations/` and `Deliverables/` folders. From those it builds:

- **Needs you**, the page you start on: everything waiting on you, under the project, process or deliverable it belongs to, each marked as a decision, a review or a step only you can take, with Stops work on anything a session can't go on without.
- **A card for every project, process and deliverable**: what it's for, where it stands, its sessions, and the pages and documents it has produced.
- **Processes**: each scheduled job's runs, stage by stage, with a failed run turned into a step for you that says what to do.
- **Pull requests**: the ones your sessions opened and the ones teammates asked you to review.
- **A count in the menu bar**, so you know how much is waiting without opening anything.

A short Claude call rewrites each waiting item in plain words when its question changes: what's being asked, the options, and what the session already checked before asking. One click opens the session where you answer.

## Decisions that made it work

- **Organised by the work, not by sessions.** Sessions come and go, but you think in projects, processes and deliverables, so each item sits under the work it moves.
- **Only the newest ask counts.** When a session hands work to another, or a later session on the same project answers an earlier question, the older ask folds away instead of adding to the count. The count is what's actually waiting.
- **Each item says what was already checked.** Failures and anything unchecked come first, so your reading goes to what didn't pass, not to the whole output.
- **Anything that stopped says so.** A session that stopped mid-turn on an error or a usage limit shows as stalled and counts as your turn, and a failed run shows at the stage that failed.
- **It adds nothing to any session.** The board only reads the app's records, so a session works the same whether the board is running or not.
- **It runs on your Mac and nowhere else.** Two login jobs read only your own sessions. What the board stores lives in your data store outside the repo, because rewritten items can name customers.

## Result

The board is where I start each day. Instead of opening sessions to find out where they are, I see what's waiting, take anything that stops work first, and go straight to the session. Scheduled jobs that fail overnight show up the next morning as a step with what to do, rather than when someone notices missing output, and teammates' review requests are on the same board as everything else.

## My role

I set the problem from my own weeks of running many sessions at once, wrote the requirements, and chose between the design rounds. Claude wrote the code and ran the design reviews, and I tested each version against my own sessions before it replaced the last.

## Build it yourself

### What you need

- A Mac with the Claude desktop app, where your Claude Code sessions run.
- Python 3.8 or later.
- Your own copy of the Product OS starter, set up with `/pos:setup`, so the board has your `Projects/`, `Operations/` and `Deliverables/` folders and your data store to work with. [Start here](index.md) walks through it.
- Optional: the `claude` command for the plain-language rewrites, the GitHub CLI (`gh`) signed in for pull requests, and Xcode's command line tools on macOS 14 or later for the menu bar count.

### Setup

1. Run `/pos:add-module work-board`, which copies the board into `System/work-board/`.
2. Run `/pos:work-board`. It runs the installer, asks before it adds the two login jobs, and opens the board at `http://127.0.0.1:8795`.
3. Add each project to the table in `Projects/CLAUDE.md` and each deliverable to the list in `Deliverables/CLAUDE.md`, so every card shows its stage and what it's for. A folder that isn't listed still shows, named from its folder.
4. If you want the menu bar count, ask `/pos:work-board` to build it.

### How to run it

- The board starts at login and keeps itself current, so there's nothing to run. Start the day on Needs you, open an item, and click through to its session.
- To show a scheduled job's runs on Processes, call `System/work-board/tools/run_status.py` from the job at the start, after each stage and at the end. A job that only writes a log can carry a small reader instead, as `System/work-board/examples/board_runs.py` shows. On the demo, [the weekly deal review](deal-review.md) reports the first way and [the renewal board](renewal-board.md) the second.
- The board spends a little of your Claude usage: one short call when a waiting item's question changes, at most 80 an hour, and one call an hour to read your published pages, capped at $0.10. The installed `RUNBOOK.md` says how to turn either off.
- If the page or the count stops, run `/pos:work-board-diagnose`. It checks both login jobs, the port, the board's log and the tools it needs, and names the cause before it restarts anything.
