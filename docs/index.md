# Product OS: start here

Product OS is a way to run a product team's work in Claude Code. You keep what you know about your company, how your team writes and works, and your projects in one repo, and Claude does the work with you from it: drafting a PRD from your own customer context, summarising a call, building an opportunity tree, designing screens of your product, or running a weekly job while you sleep. Everything is free and MIT licensed.

It comes in two parts:

- **[The starter](https://github.com/ctoreilly/product-os)**, a repo you copy and make your own. It holds your company context, your templates and workflows, your writing standard, and the folders your work lives in.
- **[The kernel](https://github.com/ctoreilly/product-os-kernel)**, the Claude Code plugin your copy installs. It carries the agents, skills, hooks and optional modules, and updates without touching your files.

## See it before you set it up

[Open the work board demo](work-board-demo/index.html). It's a Wednesday morning for Maren, Head of Product at Tallyfold, a made-up company that sells inventory and ordering software to independent restaurants. Her Claude sessions are working across five projects and three scheduled jobs, and the board shows the ten things waiting on her. The data is invented; the page is the board's own code.

Tallyfold is the example company throughout, and every page here uses it. Its whole context library, filled in the way setup fills yours, is in the kernel at [plugins/pos/examples/tallyfold](https://github.com/ctoreilly/product-os-kernel/tree/main/plugins/pos/examples/tallyfold).

## Set it up

You need Claude Code, git, `jq` and Python 3. The last step puts your copy on a private GitHub repo and needs a GitHub account and the GitHub CLI (`gh`), but you can do that later. You don't need a CRM, a call recorder or any git experience to start.

1. **Clone the starter and open it in Claude Code.**

   ```
   git clone https://github.com/ctoreilly/product-os.git my-product-os
   ```

2. **Accept the `pos` plugin** when Claude Code offers it. The starter's settings point at the kernel, so there's nothing to install by hand.
3. **Run `/pos:setup`.** It interviews you one step at a time and asks for sources rather than answers: your website, help center, strategy documents. From them it drafts your company context with every claim cited, walks you through reviewing it, offers to adapt the writing standard to your own voice, creates a local store for customer data outside the repo, and turns on the guard that keeps customer data out of your commits. You can stop at any step and come back with `/pos:setup <step>`.
4. **Add the modules you want.** `/pos:add-module` lists them and what each needs:
   - `work-board`, the page and menu bar count of what your sessions are waiting on you for, on a Mac with the Claude desktop app
   - `call-sync`, which pulls call transcripts from Fathom or Gong into your local data store
   - `design-pipeline`, which takes a feature from a PRD to engineering-ready screens of your product
5. **Open the board** with `/pos:work-board`, if you installed it. From then on it's where you start each day.
6. **Ask for the work.** "Draft a PRD for bulk reorders for kitchen managers." "Summarise my call from this morning." "Build an opportunity tree for the activation outcome." Claude loads only the context the task needs, and drafts go in `Projects/` and `Deliverables/`, which stay on your laptop.

`/pos:doctor` tells you what's still missing at any point. To stay current, `/plugin update pos@product-os` brings new agents, skills and hooks, and `/pos:upgrade` brings changes to the starter's templates on a branch you review.

## What you can build on it

Each page below shows one thing built on Product OS: what it does, how it works and what it changed, then how to set up your own.

- **[The work board](work-board.md).** A page and a menu bar count showing what each Claude session is waiting on you for, grouped by project, process and deliverable. It ships as a module.
- **[The design pipeline](design-pipeline.md).** Claude agents that design a feature the way a senior designer does, from three directions to screens built on your own components, with you deciding at four gates. It ships as a module.
- **[The weekly deal review](deal-review.md).** A weekly job that reads the week's sales calls and keeps a one-page sheet for every open deal, written from what the buyer said. A case study, with a made-up [deal sheet](examples/deal-sheet.md).
- **[The renewal board](renewal-board.md).** A weekly job that rates every upcoming renewal from what the customer said and did, and builds the page customer success reads on Monday. A case study, with a made-up [renewal board page](examples/renewal-board.html).

The two case studies are processes I run with my own team. They don't ship as code, because each is built around one team's own method, which yours won't match. Each ends with the steps to build your own from the parts that do ship.
