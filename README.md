# Product OS kernel

The Claude Code plugin behind the [Product OS starter](https://github.com/ctoreilly/product-os). It holds the parts of the system that run: twelve agents for product, design, and marketing work, seventeen skills, the writing-standard hooks, and optional modules. Your company's context, templates, and writing standard live in your copy of the starter, so updating this plugin never touches your files.

New to it? [Start here](docs/index.md) walks from cloning the starter to a running system, and [the work board demo](https://ctoreilly.github.io/product-os-kernel/work-board-demo/) shows it on a made-up team's data.

## Install

You do not need to install this directly. Clone the starter, open it in Claude Code, and accept the `pos` plugin when Claude Code offers it; the starter's `.claude/settings.json` points at this marketplace. Then run `/pos:setup`.

To install by hand:

```
/plugin marketplace add ctoreilly/product-os-kernel
/plugin install pos@product-os
```

Update with `/plugin update pos@product-os`.

## What is in it

- `plugins/pos/agents/`: strategist, prd-writer, prototyper, researcher, frontend-designer, pmm-strategist, competitive-analyst, enablement-writer, and four reviewers (customer, design, engineering, go-to-market).
- `plugins/pos/skills/`: `org-context`, `call-summary`, `writing-feedback`, `backlog-triage`, `rfp-narrative`, `brand-assets`, `new-project`, `meeting-asks`, and the maintenance skills `setup`, `doctor`, `add-module`, and `upgrade`, plus `call-sync`, `design-pipeline` and `work-board`, which run their modules once installed, and `figma-export` and `work-board-diagnose`, which work on an installed design pipeline and board.
- `plugins/pos/hooks/`: the per-turn writing card, the write gate and lint, the message gate, the context nudge, and the session check for the local customer-data store, each of which reads your repo through `CLAUDE_PROJECT_DIR` and stays silent when the file it needs is absent. Two more need no file of yours. The project guard adds whatever a build in `Projects/` is missing when a file is written into it, so every build has the STATE.md a later session starts from. The session status line has Claude open its reply with a one-line check when a session passes a day old, 40 of your messages, a compaction, or 60% of its context, so you know when a fresh session would hold the thread better. It says so once for each, not before every reply.
- `plugins/pos/modules/`: optional additions a user installs on request. `call-sync` pulls Fathom or Gong transcripts into the local data store. `design-pipeline` takes a feature from a PRD to engineering-ready screens of your product, through a brief, three design passes, two independent reviews, and four owner gates. `work-board` puts a local page and a menu bar count on a Mac showing what each Claude desktop session is waiting on you for, grouped by project, process and deliverable. `modules/README.md` is the contract a module's `MODULE.md` follows.

## Turning a hook off

Most hooks read a file in your repo, so deleting the file turns the hook off. Delete `System/writing-standard/message-gate-card.md` to stop the check on long chat messages, or `System/writing-standard/writing-guide.md` to stop the write gate and lint.

The project guard and the session status line read no file of yours, so each has a setting instead. Add the line for the one you want off to an `env` block in your repo's `.claude/settings.json`, and it's off from your next session:

```json
"env": {
  "POS_PROJECT_GUARD": "off",
  "POS_SESSION_STATUS": "off"
}
```

The status line measures context against a 1,000,000-token window, the size Claude Code's default model runs with. If your model's window is 200,000 tokens (`/context` shows it), add `"POS_CONTEXT_WINDOW": "200000"` to the same block, so the status line speaks at 120,000 tokens rather than 600,000. Without it, you still hear from the status line at your session's first compaction.

## Licence

MIT. See `LICENSE`.
