# The weekly deal review

Once a week, a scheduled job reads every sales call the week brought and keeps a one-page sheet for each open deal, written from what the buyer said on those calls. This page covers why I built it, how it works and what it changed, then how to set up your own.

The job is one I built and run for a sales team. The examples are set at Tallyfold, a made-up company that sells inventory and ordering software to independent restaurants, and every deal, person and quote in them is invented.

## The problem

A weekly deal review usually runs on the CRM: a stage, a close date, a forecast category, and a next step the rep typed before the meeting. The real state of a deal lives in the calls. That's where the buyer says what they need, who else has to agree, what worries them and what they'd want to see first, and almost none of it reaches the CRM. Nobody has time to listen back to every call before the review, so the review runs on what reps remember, and the sales lead finds out a deal has stalled when its close date slips.

## How it works

The job runs on a Mac overnight once a week, with Claude Code doing the reading and the writing. Each run takes five steps:

1. Pull the CRM export of open deals and the week's call transcripts.
2. Match each call to its deal, by the buyer's email domain and the people on the call.
3. Work out what changed. A deal with a new call gets rescored, a new deal gets its first sheet, and a deal that closed has its sheet archived.
4. Score each changed deal. One Claude agent per deal reads the written method, the deal's last sheet and its calls, and rewrites the sheet.
5. Post a summary for the sales lead, and record how each step went so a failed run shows up with what to do about it.

Each sheet says where the deal stands, what's blocking it in the buyer's own words, what the rep should do next and why, which of the method's agreements the buyer has made, and a dated history of what shaped the deal.

### Decisions that made it work

- **Score against a written method.** The method lists the things a buyer has to come to agree to before they sign, each phrased as something you'd hear a buyer say. The sheet marks each one open, heard once, or agreed in the buyer's own words, so "is this deal real?" has an answer someone can check.
- **Every judgement quotes the buyer.** A blocker carries the buyer's words beneath it and the call they came from. When nobody has said something, the sheet leaves it open, and the agent never fills a gap with what the buyer probably meant.
- **An unknown is a question, not a mark against the deal.** A blank CRM field usually means nobody typed it, not that the deal is weak. Reading blanks as weakness made healthy deals look at risk, so the sheet turns each unknown into something to ask on the next call.
- **Only deals with something new get rescored.** A deal with no new call keeps last week's sheet. A quiet week costs little, and a busy deal's sheet is never more than a week old.
- **The scoring agents can read and write files and nothing else.** They can't reach the network, change the CRM or message anyone. Posting the summary is a separate step that makes no model call.
- **It runs at night.** Scoring uses a lot of model time, so it runs while nobody is working, and a run that starts too late stops instead of using up the next morning.

## What changed for the team

- Reps start the week with a current sheet for each of their deals that they didn't have to write, ending in what to do next and why.
- The review starts from what buyers said. Time goes to the deals with a blocker instead of to a round of status updates.
- A deal going quiet, or a close date that nothing the buyer said supports, shows up in the summary before the forecast call rather than after the date has slipped.
- When a sheet is wrong, the rep can see the quote it rests on and say so, and the method gets a correction it keeps.

## See it on made-up data

- [A deal sheet for Wrenfield Hospitality](examples/deal-sheet.md): an 11-location restaurant group with nine days left in its pilot with Tallyfold, as Tuesday 6 October's run left it.
- [The weekly deal review on the demo work board](work-board-demo/index.html#/card/o:weekly-deal-review): Tallyfold's job, with the run that failed on Tuesday 13 October and the step it's waiting on.

## Set up your own

### What you need

- **A CRM export of open deals.** One row per deal with its name, owner, stage, value, close date and the buyer's company domain. A saved report you export each week is enough.
- **Call recordings with transcripts.** The `call-sync` module pulls them from Fathom or Gong. Another recorder works if you can save its transcripts in the same shape.
- **A written method.** What a deal you can win looks like at each stage, and four to six things a buyer has to agree to before they sign. Only you can write it, and the sheets are only as good as it is.
- **A Mac that's awake at night**, with Claude Code signed in and Python 3. Scoring runs on your Claude plan, so a large pipeline needs a plan with room for it.

### The parts of Product OS it uses

- `call-sync`, to pull transcripts into your data store, outside the repo.
- `call-summary`, to read a handful of calls closely while you write the method.
- A sheet template in your repo, such as `PMM/templates/Deal_Sheet.md`. The Wrenfield sheet is a starting shape.
- An operation folder, `Operations/weekly-deal-review/`, with the `RUNBOOK.md` every operation carries.
- The work board's `System/work-board/tools/run_status.py`, so each run's steps show on your board's Processes page.
- Your data store. Sheets quote buyers and name customers, so they live under `POS_DATA`, never in the repo.

### Steps

1. Write the method. Read the calls from three deals you won and three you lost, and write down what the buyer had said by the point the outcome was clear. Those statements become what the sheet tracks.
2. Write the sheet template. Keep it to a page a rep would read before a call.
3. Install `call-sync` with `/pos:add-module call-sync` and pull the last month of calls.
4. Score five deals by hand. In a Claude session, give Claude the method, the template, one deal's CRM row and its calls, and ask for the sheet. Check every quote against its transcript, then show each sheet to the deal's owner and change the method wherever they say it's wrong.
5. Build the job as a project in `Projects/`. Ask Claude for a script that pulls the export and the week's calls, matches calls to deals, lists the deals with a new call, scores each one with a headless `claude -p` call limited to a fixed list of tools, and writes the summary.
6. Run it by hand for two or three weeks, and compare the sheets with what each deal's owner knows.
7. Promote it to `Operations/weekly-deal-review/` as `LIFECYCLE.md` describes, schedule it with a launch agent, and have it call `run_status.py` at each step, so your work board shows a failed run and what to do about it.
