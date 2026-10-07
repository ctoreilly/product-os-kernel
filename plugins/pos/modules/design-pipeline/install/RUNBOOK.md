# Design pipeline, runbook

Takes a feature from a PRD to engineering-ready screens of the product: a brief, three design passes, two independent reviews, and four checks where the run owner decides before the next stage starts. It was installed as a module rather than promoted from a project, so it has no promotion manifest.

## Operator

The run owner, meaning whoever hands over a feature's inputs and starts the run. They answer every gate and propose which project feedback becomes a team rule; that change reaches `FEEDBACK.md` only through a pull request, reviewed as the repo routes reviews (for example through `.github/CODEOWNERS`).

## Where it runs

On demand, in a Claude Code session opened at the repository root on the run owner's laptop. There's no scheduler: a run starts when someone hands over a feature's inputs. Each run's folder lives in `runs/` and stays on that laptop.

## The cycle

Brief, gate 0, pass 1 Stage A, direction review, gate 1, pass 1 Stage B, concept review, gate 2, pass 2, pass 3, gate 3. The plugin's `pipeline.md` holds the table and the nine numbered steps; follow it rather than this summary. Each pass and review is a fresh agent, and each run's `STATE.md` records the stage it's at and what it waits on.

## When a run fails

There is no diagnostic skill, because there is no scheduled job to diagnose. The run's `STATE.md` is the diagnostic: it says where the run stopped and the next action, so a stopped run picks up from there. A review loop that hasn't passed after three rounds is a question for the run owner, not a failure.
