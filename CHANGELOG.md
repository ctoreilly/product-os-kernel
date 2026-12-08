# Changelog

## 0.3.0

- New optional module, the work board, for a Mac with the Claude desktop app. It's a page at `http://127.0.0.1:8795`, and a count in your menu bar, showing what each of your Claude sessions is waiting on you for: a question to answer, a draft to review, a pull request to merge. Each item sits under the project, process or deliverable it belongs to, and one click opens the session. Install it with `/pos:add-module work-board`, then run `/pos:work-board`, which asks before it adds the board's two login jobs. If the board stops or won't load, `/pos:work-board-diagnose` names the cause and asks before it restarts anything. To see it before you install it, open [the demo](https://ctoreilly.github.io/product-os-kernel/work-board-demo/), a made-up team's Wednesday morning.
- Projects now start from a spec. `/pos:new-project` checks whether the work is a project or a one-off deliverable, interviews you into a `SPEC.md` that says what the work is for and how you'll know it's done, and sets up the files a later session picks up from. If Claude writes into `Projects/` without it, a new hook, the project guard, adds whatever the project is missing (`STATE.md`, `CLAUDE.md`, a `plans/` folder, its row in `Projects/CLAUDE.md`) and asks you to fill in each.
- Long sessions now tell you when a fresh one would serve you better. When a session passes a day old, 40 of your messages, a compaction, or 60% of its context, Claude opens its next reply with one line saying where the session stands. It says so once for each, not before every reply.
- `/pos:meeting-asks` reads a meeting transcript for every time someone spoke to the AI, by name, by a wake word your team uses, or with a direct instruction. It drafts the work for each ask and shows you all of it before it does anything. Add your wake words to `meeting_wake_words` in `pos.config.json`.
- `/pos:writing-feedback` now replaces or merges with the rule your correction overlaps, rather than adding a new line each time, so the writing card stays short. A correction to customer-facing copy goes to your copy guide instead of the writing guide.
- The design pipeline module is now 0.2.0. Pass 1 designs each workflow from start to end, the last gate shows you a board of every workflow, and `/pos:figma-export` puts a finished screen in your Figma file, built from the components your designers already use. The Figma steps haven't been run against a real Figma file yet, so check your first export closely. Update the module with `/pos:add-module design-pipeline`.
- [Start here](https://github.com/ctoreilly/product-os-kernel/blob/main/docs/index.md) now has four pages on what's built on Product OS, each ending with the steps to build your own.

The project guard and the session status line can each be turned off with a setting; "Turning a hook off" in the kernel README says how.

Update with `/plugin update pos@product-os`. Then run `/pos:upgrade`, which brings the starter's changes into your repo on a branch you review:

- `PM/templates/SPEC.md` and `PM/templates/Intent.md`, the templates `/pos:new-project` fills, and `LIFECYCLE.md`, which now asks every project for a spec
- `System/copy-guide.md`, a guide for customer-facing copy such as one-pagers, web pages and release notes. The product marketing, enablement and go-to-market review agents read it before drafting copy. Its examples are from Tallyfold, the made-up company, for you to replace with your own.
- the writing standard's card, core rules and guide, with new rules on how Claude reads your requests
- the project table in `Projects/CLAUDE.md` and the list in `Deliverables/CLAUDE.md`, in the format the work board and the project guard read
- `meeting_wake_words` in `pos.config.json`, and a work board check in `System/setup/doctor.sh`

Until you upgrade, everything you use today keeps working, but `/pos:new-project` has no spec template to copy and the agents have no copy guide to read.

## 0.2.0

- New optional module, the design pipeline. It takes a feature from a PRD to engineering-ready screens of your product: a brief you approve, three design passes, two independent reviews, and a check with you before each next stage. Install it with `/pos:add-module design-pipeline`, fill its `system/` slots with your product's tokens and components when you are ready, and start a run with `/pos:design-pipeline <feature>`.
- New skills: `/pos:add-module` installs and lists optional modules, `/pos:upgrade` brings starter template changes into your repo without overwriting your content, and `/pos:call-sync` runs the call-sync module.
- Modules can now mark a need as optional, so a missing help center no longer blocks an install.

Update with `/plugin update pos@product-os`; no changes to your repo.

## 0.1.0

First version: twelve agents, six skills, the writing-standard hooks, and the `call-sync` module.
