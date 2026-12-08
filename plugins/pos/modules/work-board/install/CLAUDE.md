# Work board

The system's front door: a local page at `http://127.0.0.1:8795` and a menu bar count showing what each of the owner's Claude desktop sessions is waiting on them for. It runs on the owner's Mac; everything it stores lives under their `POS_DATA`.

- `RUNBOOK.md`: how it starts, what it reads and calls, how a session is placed, how an operation shows its runs, installing, restarting, testing a change, and the rewrite prompt warning.
- `install.sh`: adds the two login jobs after a y/N, `--remove` takes them off, `--dry-run` writes nothing.
- `launchd/`: the two login-job templates install.sh fills with the owner's paths.
- `config.example.json`: the layout of the owner's `config.json`, which lives under `POS_DATA`.
- `app/config.py`: where the repo and data are, the owner's name and role, and the tool lookup.
- `app/board_server.py`: serves the page, the model and `/api/summary` for the menu bar.
- `app/model.py`: builds the model from the app's records; `app/rewrite.py` rewrites waiting items.
- `app/sources/`: the GitHub, scheduled runs and artifact gallery readers. An operation's own runs are read by its `Operations/<slug>/board_runs.py`, or from the `last-run.json` it writes.
- `app/index.html`, `app/pages/`: the page, its palette and one script per page.
- `app/menubar/`: the menu bar count in Swift, built by `build.sh`.
- `tools/run_status.py`: writes an operation's `last-run.json` from its scheduled job.
- `tools/same_model.py`: builds the model from old and new code against the same inputs and lists every difference.
- `examples/board_runs.py`: a worked reader for runs the board reads from a log.

## Load for

- The board stopped or shows the wrong thing: run `/pos:work-board-diagnose`, then `RUNBOOK.md`.
- Making an operation's runs show on Processes: `RUNBOOK.md`, How an operation shows its runs.
- Changing what the board shows: `RUNBOOK.md`, Testing a change, then the file above.

## Do not load by default

- `app/model.py`: about 3,000 lines; grep it for the function you need.
