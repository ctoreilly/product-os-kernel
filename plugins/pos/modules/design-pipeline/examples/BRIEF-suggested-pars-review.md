# Run brief: suggested pars weekly review

A worked example for the fictional company in `${CLAUDE_PLUGIN_ROOT}/examples/tallyfold/`. Tallyfold sells inventory and ordering software to restaurants, and suggested pars recalculate each item's par every week from sales, recipe usage and the 86 log.

Design how a kitchen manager reviews the week's suggested par changes for one order guide, accepts most of them and overrides the few that are wrong, across all three phases, so the review that ships simple in phase 1 is still simple in phase 3 after reasons, holds and group rules have been added. The design lead has already proposed one answer. This run produces a different one that still fits the platform.

Paths resolve from `Operations/design-pipeline/` unless they start with `Context/`, which sits at the repository root. This run's folder is `runs/2026-10-05-suggested-pars-review/`. The run goes through every pass and stops at each of the four gates.

## The authority

`inputs/requirements.md` is the run owner's phase table and the authority on what each phase must do. There is no PRD.

## The test this design has to pass

Simplicity has to survive capability. The common review, one order guide with 24 suggested changes of which the kitchen manager accepts 22 and overrides 2, must take no more decisions and show no more controls at phase 3 than it does at phase 1. Every phase 2 and phase 3 capability has to enter the review where the kitchen manager who needs it will look, without adding anything permanent to the view of the one who does not.

Prove it, don't assert it. `CONCEPT.md` carries a complexity ledger: for the common review at phases 1, 2 and 3, the number of controls visible by default and the number of decisions the kitchen manager must make before the order guide is updated. The same count for a hard review at phase 3 (an order guide of 140 items with 61 changes, 4 items held for the season, 9 items locked by a central order guide, and one supplier whose cut-off is in two hours). If the common review's count rises between phases, the design has failed the test.

## The existing proposal, and how this one must differ

`inputs/existing-proposal/` holds the design lead's work. Look at every image before designing.

- `phase-1-review-table.png`: a full-page table, one row per item, with columns for current par, suggested par, change and an Accept checkbox, and an "Accept all" button at the foot.
- `phase-2-why-row.png`: a "Why" link on each row expands it to show the sales and 86 log figures behind the change.
- `phase-2-history-drawer.png` and `phase-2-history-drawer.html`: selecting an item opens a drawer down the right side with twelve weeks of usage as a chart. Open the HTML and read its sections in full; the screenshot shows only the closed state.
- `phase-3-locked-column.png`: a Locked column and a lock icon on items a central order guide controls.

All three share one organising model: a table of every item, gaining a column or an expanding row for each new capability, with detail in a side drawer. Each phase adds to the row, which is the simplicity risk this run exists to answer. Your design must not use that model as its organising idea. A table may appear as a component where it is the right one, but the answer to "where does a new capability go" cannot be "a new column". Say in `CONCEPT.md` what model you chose instead and why it holds as capability grows. Your three layout options for the working surface must each be a different model, and none may be a restyle of the existing proposal.

The phase table names two phase 2 placements: "usage history beside the item" and "accept a whole supplier at once". Treat these as capabilities the design must deliver, the evidence behind a change and accepting in bulk, not as layouts it must copy. F2 in the team `FEEDBACK.md` applies to the history.

## It must fit the platform

A kitchen manager who builds orders in Tallyfold today should recognise the review as part of the same product.

- Ordering already shows suggested pars on the order guide. Read `/ordering/suggested-pars-how-they-are-calculated` and `/ordering/building-an-order-guide` as `Context/help-center/help-center.md` says, with `curl -sL`, and pull the frames `system/reference/SCREENS.md` lists under List page and Drawer through the Figma tools, read only.
- The shell is the one in the existing proposal: the app bar with the location switcher, the module nav, and the order guide header with its supplier and cut-off. Mark it as an approximated region.
- Keep the product's vocabulary: par, suggested par, order guide, pack size, 86 log, count, location, supplier. Check terms in `Context/product/glossary.md`, which says to avoid "smart par". Where the existing label is a backend term (`par_source = SUGGESTED_LOCKED`), write the plain-language label and record the change in `DECISIONS.md`.
- `system/` is the design system. Pass 1 works in greyscale and approximates, as its pass file says.

## Users

The primary user is a kitchen manager reviewing pars on Monday morning before the week's first order, who knows their walk-in and their suppliers and wants the order right without studying a report; the persona section is routed from `Context/CLAUDE.md`. The secondary user is a group operations director, who never reviews a single kitchen's pars but sets which items a central order guide locks.

## Required states

Wherever they belong in the flow:

- Phase 1: opening the week's review from the order guide; accepting a change; overriding one with a typed par; accepting the rest; seeing the updated order guide.
- Phase 2: the evidence behind one change (sales, recipe usage, the 86 log); accepting every change for one supplier at once; holding an item's par for the season so it is left out of future suggestions; undoing an accept before the order is sent.
- Phase 3: an item a central order guide locks, shown so the kitchen manager knows why they cannot change it; the operations director's view of which locations overrode a locked item's suggestion.
- Errors and edges: a location with fewer than eight weeks of sales, where suggestions fall back to count history; a suggested par that is not a whole number of packs; item names over 60 characters; an order guide of 140 items; a supplier whose cut-off is in two hours; the review loading and failing to load.

Twelve to sixteen screens is the right size, since three phases are drawn. More than eighteen means states are being drawn that belong inside one screen. Screens are 1440 wide.

## Data

Synthetic only. Use the Harbour Street location, its order guides for Northfield Produce (38 items) and Coast Dairy (24 items), and items such as Roma tomatoes in 10 kg cases and whole milk in 4 x 4 L packs.

## Out of bounds for every pass

- Inside `Operations/design-pipeline/`, read only the team `FEEDBACK.md`, `system/` and this run folder, not other runs in `runs/`. Pass 1 reads `system/library/SOURCES.md` to route its read-only walk of the shipped order guide code, as its pass file says. In the plugin, read only the pass files.
- Figma is read only, and only for the files named here and in `SCREENS.md`.
- Send nothing to any external service. Read-only `curl` of the public help center is fine.
- Keep render scripts and temporary files inside this run folder, not a shared scratchpad.
