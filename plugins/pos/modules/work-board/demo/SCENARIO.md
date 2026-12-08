# The demo's scenario: Wednesday morning at Tallyfold

The demo shows the work board as Maren Kettleby, Tallyfold's Head of Product, sees it at 08:40 on Wednesday 14 October 2026. Tallyfold is a fictional company: the inventory and ordering software for independent restaurants in `plugins/pos/examples/tallyfold/`. Every session, project, run and pull request below is made up, and the demo says so. The board itself is real: the page is the module's own code, and the model it shows was built by the module's own `model.py` from a fake home folder, so each mark means what it means on your own board.

`fixture/scenario.py` holds this scenario as data and `fixture/generate.py` turns it into the fake home folder and starter repo. To change the demo, change the scenario there and run both scripts again, as `README.md` beside this file says.

## The moment

It's mid-October, three weeks into the suggested pars rollout and two weeks before central order guides ship in the Group edition. Maren has run twenty Claude sessions since mid-September, one of them now archived, two scheduled jobs have run since Sunday, and a design pipeline run has waited on her since Tuesday. The page's clock starts at Wednesday 08:40 and runs from there, because the board writes day words like "since Tuesday" that today's date would contradict. It reads every time in UTC, the zone the model was built in, so every visitor sees the same times.

## Her work

Five projects in `Projects/CLAUDE.md`, drawn from Tallyfold's strategy and its reduce-stockouts opportunity tree:

| Project | Stage | What it's for |
|---|---|---|
| Suggested pars | Rollout, week 3 | Pars that follow sales, from 310 to 1,200 locations by December |
| Group edition | Building | Central order guides and transfers for groups of 5 to 30 locations |
| Supplier hub onboarding | Planning | Suppliers who serve five or more customers, from 112 to 150 |
| Spot count | Discovery | A 20-item count that fits between lunch and dinner |
| Weekly food cost | Paused | Last week's food cost on Monday morning; quiet since September |

Three processes in `Operations/`, one for each way a run reports to the board:

- **Weekly deal review**, every Tuesday at 22:00, reports through `tools/run_status.py`. Tuesday's run failed at its first stage because the CRM export had no close dates. A session on 23 September made the summary name any deal a run skips.
- **Renewal board**, every Sunday at 06:00, reports through its own reader, a copy of `examples/board_runs.py`. Sunday's run went through; the one on 27 September failed at its page stage, and a session the next day fixed it.
- **Design pipeline**, started by hand: a run on the suggested pars weekly review, at the direction check since Tuesday.

Two deliverables: the October release notes and the Group edition one-pager. The one-pager's session merged pull request 40, which approves the two proof rows the page uses.

## Needs you: ten items waiting

| Where | What waits | Kind |
|---|---|---|
| Suggested pars | Approve widening the rollout to 300 more locations on Monday | Decide |
| Suggested pars | Review the draft help article on the weekly par review, shown under the week 3 session as still open from Tuesday, since that newer session moved the project on | Review |
| Group edition | Choose who can add items to a central order guide; the session has a question open and can't go on | Decide, stops work |
| Group edition | The transfers prototype stopped on an error at 08:28, when the API was overloaded | Stalled |
| Supplier hub onboarding | Review the three supplier onboarding emails and pick subject lines | Review |
| Weekly deal review | Re-export the CRM report with close dates, then rerun | Your step |
| Suggested pars review run | Choose a direction for the suggested pars review | Your step |
| Outside a project | Choose what leads Thursday's all-hands notes | Decide |
| Outside a project | Merge pull request 41, a 48-line template | Your step, Quick yes |
| Teammates' pull requests | Review a teammate's pull request 39, an update to the Crateworth competitor file; the board doesn't name its author | Review |

Two sessions are working: one comparing the 86 log before and after suggested pars, at step 3 of 5, and one waiting on a subagent reading competitors' help pages on central ordering.

Folded below the list, so each shows once:

- **Finished, not seen:** the spot count interview synthesis, which finished at 07:58.
- **Moved past:** Friday's question on the order to call suppliers in, settled when Maren answered it in Tuesday's email session.
- **Reports, not asks:** the release notes session says the notes are ready for the documentation lead, without asking anything.
- **Waited over a week:** a question from Monday 5 October about archiving three spring pricing experiments.

## The other pages

- **Projects:** the four projects that moved this week as cards, and weekly food cost under Quiet. Each project's card has its sessions, working files and published pages.
- **Processes:** the deal review's failed run with Maren's step, the pipeline run at its direction check across its passes, and the renewal board's last run. Each process's card has the session that last worked on it; the design pipeline's is on its run's card, which the process card lists under Parts.
- **Deliverables:** the release notes, whose report joins the count on Monday 19 October, and the one-pager with its page and pull request 40.
- **Outside:** the all-hands notes, the pricing page brief template with pull request 41, and the question about archiving the spring pricing experiments, which has waited over a week.
- **Pull requests:** Maren's pull request 41, ready to merge, and a teammate's pull request 39 asking her review. Her draft, 42, stays off the list until it's marked ready.
- **Find:** every project, process, deliverable and session by name.

## What the demo can't do

An intro opens first, saying what the viewer sees and linking to the install steps; About this demo, at the bottom right, opens it again. Open session, the published page links and the pull request links show a note on what they open on your own board, since none of it exists. Done for now and Undo work in memory and reset when you reload. The notification offer is hidden.
