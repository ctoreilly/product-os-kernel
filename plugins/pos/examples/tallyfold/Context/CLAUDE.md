# Context

The shared context library for Tallyfold: what the company is and where it is going, what Tallyfold's five modules do, which restaurants buy it and why, who competes for the deal, and what we say. Every agent and skill that needs a fact about Tallyfold reads it from here through the `org-context` skill. Every file below reads `Status: reviewed`; Maren Kettleby last reviewed the library on 2026-09-30.

## Subfolders

- `company/`: what Tallyfold is (`overview.md`) and where it is going (`strategy.md`: vision, the north star of weekly active ordering locations, H2 2026 objectives).
- `product/`: what Counts, Ordering, Recipes and costing, Supplier hub, and Group view do and how work flows between them (`platform-overview.md`), and what a term such as par, order guide, or invoice match means (`glossary.md`).
- `customers/`: which restaurants are in profile and which are out (`icp.md`), the kitchen manager, owner-operator, and group operations director (`personas.md`), and the five problems customers hire Tallyfold for (`use-cases.md`).
- `market/`: who competes for a deal and how to position against each (`competitive-landscape.md`), with one file each for `crateworth.md`, `ordervane.md`, and `tillberry.md`, copied from `competitor-template.md`, which stays as the starting point for the next competitor file.
- `messaging/`: what we say and to which persona (`messaging-framework.md`), and what proof backs it (`proof-library.md`, rows P1 to P14): customer stories, a review-site rating, press, an award, an aggregate usage figure, and an analyst report.
- `help-center/`: where help.tallyfold.example lives, how to find an article through its search, and which articles describe the retired Tallyfold Lite (`help-center.md`).

## Load for

- A product term or feature name: `product/glossary.md`.
- Product behaviour: `product/platform-overview.md`; for anything not in it, the help center per `help-center/help-center.md`. Never describe product behaviour from assumption.
- What Tallyfold is, in a sentence or a paragraph: the summary atop `company/overview.md`.
- Strategy, the north star, or H2 2026 objectives: `company/strategy.md`.
- Whether a restaurant, group, or segment is in profile: the summary atop `customers/icp.md`; for a go or no-go, add its signs of fit and signs of poor fit sections.
- A persona: the matching section of `customers/personas.md`.
- A customer problem or use case: the overview table of `customers/use-cases.md`, then the one entry needed.
- Messaging copy: the quick reference atop `messaging/messaging-framework.md`, then the persona section needed.
- Proof: `messaging/proof-library.md`, by ID. Other files cite proof by its ID rather than restating it.
- Competitor positioning: `market/competitive-landscape.md`; a deal or comparison against Crateworth, Ordervane, or Tillberry adds that competitor's file, which overrides the landscape where they differ.

## Not a Context question

A request to produce work, such as a PRD, an opportunity tree, a launch plan, or a design, is method: load the template or workflow from `PM/templates/`, `PM/workflows/`, `PMM/`, or `Design/` per the root `CLAUDE.md`, then come back here only for the facts it needs (a persona section, the platform overview).

## How to load a section

- Every file opens with a summary paragraph that is enough for most tasks. Read that first and go further only if the task needs it.
- Map a file with `grep -n '^## ' <file>`, then read one range with `sed -n`. Load a section, not a file.
- Help center: follow `help-center/help-center.md`. Use `curl -sL` when fetching, since help center URLs commonly redirect and a fetch without `-L` returns nothing.

## Do not load by default

- Any whole file at once.
- More than three files for one task. If a task seems to need more, the question is probably two questions.
- `market/competitor-template.md`, unless the task is writing a new competitor file.

## When a file is still a template

A file that still opens with a "Template" note has not been filled. It is not grounding: do not describe the company, product, customers, or market from it, and do not fill the gap from general knowledge. Say which file is empty, answer from what is filled, and offer to draft the missing file from sources the owner can point to (website, pitch deck, strategy document, help center or FAQ, app store or marketplace listing, review pages). In this library only `market/competitor-template.md` is a template, by design.

A line starting `Missing:` marks a gap no source covered. Do not answer around it; say the fact is unknown and name the source the line says would fill it.

## Rules that apply to every file here

- A customer quote or a named customer result may appear in customer-facing output only when its row in `messaging/proof-library.md` reads `Approved`. Every other piece of proof is internal only.
- Customer data does not live in this folder. A deal amount, stage, close date, owning rep, transcript text, or a quote attributed to a named person belongs in the local data store (`POS_DATA`, default `~/POS-Data`); for a consumer product, so does an order record, a support email, a reviewer's name, or a user ID. A fact learned about a named account or customer (a win or loss reason, a churn cause, a return reason) is recorded here only as a pattern with the name removed.
- Never infer, estimate, or back out a figure that is not stated. If it is not written down, it is unknown.
- Sources are cited by title and date, or by a path relative to the repo or to the source folder the owner named, never by an absolute path on a laptop.
- Writing standard: `System/writing-standard/writing-guide.md`, read in full at the write gate; `System/writing-standard/core.md` is the rule list.
