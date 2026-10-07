# Product Operating System

<!--
Setup slots. /pos:setup fills the fields below from its interview and pos.config.json.
Claude: if any field below still reads "(not set)", tell the owner the system is not set up yet and offer to run /pos:setup before doing other work.
-->

The working system for Tallyfold's product function. The owner is Maren Kettleby, Head of Product, and owns product management, product design, product marketing, and documentation. The company is Tallyfold, which sells inventory and ordering software to independent restaurants and small restaurant groups of 2 to 30 locations in the US and Canada. Assume strong domain knowledge. Every folder carries a `CLAUDE.md` saying what it holds and what to load. Start there and load only what the task needs.

## Team and channels

<!-- Filled by /pos:setup. One line per person: name, role, what they own. Then the channels where product work is discussed. -->

- Team:
  - Maren Kettleby (`@maren`), Head of Product: product strategy, roadmap, the context library.
  - Dev Okafor (`@dev.okafor`), Senior Product Manager: Counts and Ordering, including suggested pars.
  - Amara Quist (`@amara`), Product Manager: Recipes and costing, Group view.
  - Tomasz Weller (`@tomasz`), Product Manager: Supplier hub, POS and accounting connections.
  - Ines Halvorsen (`@ines`), Design Lead: product design across all modules, the design system.
  - Kit Moreland (`@kit`), Product Designer: Counts and Ordering mobile flows.
  - Rafe Andrade (`@rafe`), Product Marketing Manager: messaging, launches, the proof library.
  - Bea Lindqvist (`@bea`), Documentation Lead: the help center and release notes.
- Key channels: `#product` for roadmap and decisions, `#product-feedback` for requests from sales and customer success, `#launches` for release coordination, `#cs-escalations` for customer issues that need product.

## Terminology

<!-- Filled by /pos:setup. Every document holds to these definitions. -->

- **We / our**: Tallyfold, the company, its product, and its team.
- **Customer**: the restaurant business that pays for Tallyfold, whether a single owner-run restaurant or a group of up to 30 locations.
- **User**: the person who uses Tallyfold day to day: a kitchen manager, chef, or owner-operator counting stock, building orders, and costing recipes.

## What is where

- `Context/` answers questions about the company: product, customers, market, strategy, messaging, glossary. Read `Context/CLAUDE.md` first and load at most three files. Never describe product behaviour from assumption; when `Context/help-center/` is set up, fetch the article it points to.
- `PM/`, `PMM/`, `Design/` hold each function's method: templates, workflows, worked examples, the design system. A request to produce work (draft a PRD, build an opportunity tree, write a launch plan) loads its template from `PM/templates/` or its workflow from `PM/workflows/` (or the `PMM/` or `Design/` equivalent) first, then only the Context sections it needs.
- `Projects/` holds active builds, spine `STATE.md`. `Operations/` holds scheduled processes, spine `RUNBOOK.md`. `Deliverables/` holds finished outputs. `LIFECYCLE.md` says how work moves.
- `System/` holds setup, the customer-data definitions, and the writing standard in `System/writing-standard/`.
- The agents, skills, and hooks come from the `pos` plugin. Invoke skills by name, as `/pos:<skill>`; auto-invocation is about 70% reliable.
- `pos.config.json` holds the owner's settings: company, internal email domains, data store location, transcript sources, help center URL, and enabled modules.

## Conventions

- Customer data never lives in this tree. A deal amount, stage, close date, owning rep, transcript text, or a quote attributed to a named person belongs under `POS_DATA` (default `~/POS-Data`), as does, for a consumer product, an order record, a support email, a reviewer's name, or a user ID. Internal facts about a named account (win or loss reasons, churn causes, call content) stay only as a pattern with the account removed. A customer may be named only from a published case study, with its published facts.
- The repo holds Context, Method, and Operations. Work product is untracked, so `Projects/` and `Deliverables/` are workspaces; a finished document enters only when a method names it as its example. Both rules in full in `System/definitions.md`, enforced by the customer-data guard.
- The writing standard is enforced by hook. Read `System/writing-standard/writing-guide.md` in full when the gate asks; `System/writing-standard/core.md` is the rule list the lint cites, not a substitute for the read.
- Delegate to subagents freely; deep research only on request.
- If an answer only the owner can give would change what you produce, including which reading of the request is meant, ask that question alone and stop. Do not draft around a default. When the question needs your reasoning to make sense, give the reasoning first and the question last.
- When a session runs long, update the project's `STATE.md` and end with a one-line resume instruction.
