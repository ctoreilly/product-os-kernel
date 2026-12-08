# The renewal board

Every week, a scheduled job reads what each customer coming up for renewal has said and done, rates the risk on the customer success team's own scale, and builds a page the team reads on Monday. For each renewal it says what's happening, what you need to know and what to do next, with the customer's own words as the evidence. This page covers why I built it, how it works and what it changed, then how to set up your own.

The job is one I built and run for a customer success team. The examples are set at Tallyfold, a made-up company that sells inventory and ordering software to independent restaurants, and every customer, person and quote in them is invented.

## The problem

Renewal risk usually lives in two places: the CSM's own rating and a health score. The CSM's rating comes from the relationship, which makes it valuable and also slow to move while the relationship feels fine. A health score built from usage tells you something changed but not why. The evidence that explains a renewal is spread across calls, CRM notes, support tickets and product usage, and nobody reads all of it for every account every week. So a renewal at risk is often found when the customer gives notice, or after the date to give notice has passed.

## How it works

The job runs on a Mac each weekend, with Claude Code doing the reading. Each run takes six steps:

1. Pull the CRM export of renewals in the window, with each contract's renewal terms, along with the week's calls, CRM notes and product usage.
2. Match each call and note to the renewal it's about. A customer with two products has two renewals, and a problem with one doesn't count against the other.
3. Grade what's new. Claude reads each new call and note once and pulls out warning signs and positive signs, each with the customer's words and a date.
4. Rate each renewal on the team's own risk levels from its signs, and rewrite its story only where the evidence changed.
5. Build the pages: every renewal in the window, a page per account, and what changed since last week. Check every quote and link, publish, and keep last week's pages to roll back to.
6. Send a summary of the week's changes.

### Decisions that made it work

- **Only the customer's words and actions count.** Something one of our own people said on a call is never a sign, and neither is the CSM's own rating.
- **The CSM's rating sits beside the board's, never inside it.** The board is a check on the team's read, so it has to be formed without it. Where the two disagree is where the renewal conversation should start.
- **A warning comes down only when the customer says it's fixed.** A closed support ticket isn't enough.
- **A thin record says so.** A renewal with nothing from the customer on record reads "not enough evidence", never low risk.
- **Each renewal stands on its own.** A problem in one part of a customer's business counts against another only when it's company-wide, like a spending freeze or layoffs.
- **Usage and the contract sit beside the story.** How much the customer used the product last week, whether the contract renews on its own and when notice is due often change what to do next more than any single quote.
- **Each call is read once, and a story changes only when its evidence does.** The weekly run costs what the week's new calls cost, and a story that reads the same as last week means nothing new happened.

## What changed for the team

- CSMs start the week with each renewal's issue, context and next step in one place, with the quotes behind them, instead of rebuilding the picture from calls and tickets.
- Every week shows where the board and the CSM disagree, and the renewal review spends its time there.
- Risk shows up while there's still time to act, before the notice date on a contract that renews on its own.
- Leaders see what moved since last week and why, not only where things stand.

## See it on made-up data

- [Tallyfold's renewal board](examples/renewal-board.html): six renewals as the run on Sunday 11 October 2026 built the page, including one the CSM rates lower than the board does and one with too little on record to rate.
- [The renewal board on the demo work board](work-board-demo/index.html#/card/o:renewal-board): Tallyfold's weekly job, with the run that failed on 27 September and the session that fixed it the next day.

## Set up your own

### What you need

- **A CRM export of upcoming renewals.** One row per renewal with the account, renewal date, value, owner, the contract's renewal terms (does it renew on its own, and how much notice the customer must give) and the CSM's own risk rating if your team keeps one.
- **Call recordings with transcripts, and your CRM notes.** The `call-sync` module pulls transcripts from Fathom or Gong. Support tickets help too, if you can export them.
- **One usage number per account per week** that says the customer is getting what they pay for. Tallyfold counts the locations that ordered from a count that week.
- **Your team's risk levels, written down.** What each level means, what counts as a warning sign or a positive sign, and what makes a renewal imminent.
- **A Mac that's awake at night**, with Claude Code signed in and Python 3.

### The parts of Product OS it uses

- `call-sync`, to pull transcripts into your data store, outside the repo.
- `call-summary`, to read a handful of calls closely while you write the risk levels and signs.
- An operation folder, `Operations/renewal-board/`, with the `RUNBOOK.md` every operation carries.
- The work board's `System/work-board/tools/run_status.py`, or a reader like the module's `examples/board_runs.py`, which is how Tallyfold's job reports to the demo board.
- Your data store. The pages quote customers and name accounts, so they live under `POS_DATA`, never in the repo.

### Steps

1. Write down your risk levels and the signs that move a renewal between them. Read the calls from five accounts that renewed and five that left, and note what each customer said in the months before.
2. Install `call-sync` with `/pos:add-module call-sync` and pull the calls for next quarter's renewals.
3. Rate ten renewals by hand. In a Claude session, give Claude your levels and signs, a renewal's CRM row, its calls and notes, and ask for the rating, the signs with quotes and dates, and what to do next. Go through each one with its CSM. Where you disagree, find out who missed something, and change the rules only when the rating did.
4. Build the job as a project in `Projects/`. Ask Claude for a script that pulls the exports, matches calls and notes to renewals, grades only the items it hasn't seen before, keeps every grade, rates each renewal and builds the page from a template. Keep the CSM's rating out of what the grader reads.
5. Add a check before anything publishes: every quote on the page must appear word for word in a call or note, and every link must open. Keep last week's pages so a bad week can be rolled back.
6. Run it by hand for a few weeks while the team reads along.
7. Promote it to `Operations/renewal-board/` as `LIFECYCLE.md` describes, schedule it with a launch agent, and report each step with `run_status.py`, so your work board shows a failed run and what to do about it.
