# The work board demo

A copy of the work board that opens in a browser with no install, set at Tallyfold, the fictional company in `plugins/pos/examples/tallyfold/`. `SCENARIO.md` says what it shows and why. The built page lives in `docs/work-board-demo/` at the top of this repository.

## Rebuild it

```bash
python3 plugins/pos/modules/work-board/demo/build_demo.py
```

That runs `fixture/generate.py`, which builds a fake home folder and starter repo in `fixture/out/` (git ignores it) and runs the board's own `model.py` over them, then writes `docs/work-board-demo/`. Open `index.html` there to check it. Run it again after any change to the board's pages or to the scenario, so the demo shows the board as it is.

Both scripts stop if what they wrote holds a path under `/Users/`, the machine's user name, or a term `maintainer/leakscan.py` blocks.

## What each file does

- `fixture/scenario.py` holds the scenario as data: the moment, the projects, the processes and their runs, every session's turns, and the pull requests. Change the demo here.
- `fixture/generate.py` turns the scenario into session records and transcripts in the shapes the Claude app and Claude Code write, a starter repo with the board installed and a git history, the board's caches, and file times relative to the moment. It then builds the model with the clock held at the moment, ps, lsof, gh and claude answering from the scenario, and the scenario's rewrites seeded into the rewrite cache, so no model is called.
- `build_demo.py` writes the page: the board's own `index.html` and `pages/` copied as they are, with the intro, `demo.css`, and two scripts added.
- `page/demo-shim.js` stands in for the board's server. It answers the page's requests from the model, keeps Done for now and Undo in memory, runs the clock from the scenario's moment in UTC, shows a note in place of links to sessions, published pages and pull requests, and hides the notification offer.
- `page/intro.html` and `page/demo.css` are the intro the page opens with and its look.
