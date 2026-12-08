# Run brief: suggested pars weekly review

A worked example for the fictional company in the plugin's `examples/tallyfold/`. Tallyfold sells inventory and ordering software to restaurants, and suggested pars recalculate each item's par every week from sales, recipe usage and the 86 log. This is the brief as the brief writer hands it to the run owner at the brief check, with two questions still open.

Design how a kitchen manager reviews the week's suggested par changes for one order guide, accepts most of them and overrides the few that are wrong, across all three phases, so the review that ships simple in phase 1 is still simple in phase 3 after reasons, holds and group rules have been added. The design starts from the order guide as it ships today. The design lead has already proposed one answer, and this run produces a different one that still fits the platform.

Paths resolve from `Operations/design-pipeline/`, except `Context/` and `Design/`, which sit at the repo root. This run's folder is `runs/2026-10-05-suggested-pars-review/`. The run goes through every pass and stops at each of the four gates.

## What the inputs establish

- `inputs/requirements.md` is the run owner's phase table, and the authority on what the review must do in each phase. Phase 1 reviews one order guide's changes: accept one, override one, accept the rest. Phase 2 adds the evidence behind a change with usage history beside the item, accepting a whole supplier's changes at once from the week's list of order guides, holding an item's par for the season, and undoing an accept. Phase 3 adds pars a central order guide locks, and the operations director's view of where kitchens override.
- `inputs/today/order-guide.png` and `inputs/today/suggested-par-popover.png` show Harbour Street's Northfield Produce order guide as it ships, and the popover that opens from a suggested par. They are what the kitchen manager uses today, so every control on them needs a place in the design.
- `inputs/existing-proposal/` is the design lead's answer, five files across the three phases. It is a proposal and carries no more weight than any other layout; this run must differ from it, as What exists today says.
- `inputs/pilot-notes.md` is the run owner's notes from the four-location pilot, June to August 2026, one paragraph per kitchen. It shows what goes wrong today, but with four kitchens it says nothing about how often.

The inputs don't show the operations director's side. Group view's central order guides ship in October and have no screenshot here, so that view is new and pass 1 works from the Beta help article. They also don't say how a season hold ends, or whether a kitchen manager can ask for a locked par to change; both are open below.

## The problem

On Monday morning, before the week's first order, the kitchen manager opens Northfield Produce's order guide to build the order. Today the week's suggested par changes sit among the items that didn't change: a dot marks each changed row, and accepting means ticking the row or typing over its par (`inputs/today/order-guide.png`, `/ordering/suggested-pars-how-they-are-calculated`). With 24 changes in a 38-item guide, finding them takes longer than placing the order. In the pilot, three of the four kitchen managers accepted every change unread most weeks, and the fourth overrode the same two items every week because their suggestions kept counting a weekend special that had ended (`inputs/pilot-notes.md`).

A change accepted unread is the stale par the feature exists to replace, and the kitchen manager finds out when the item is 86'd at 8pm, the pain their persona names first (`Context/customers/personas.md`). They need to see which pars moved and by how much, accept the ones that look right in one move, and stop on the two that don't, in about the minute they'd give a suggested order. Each later phase gives them more to act on, and that is the risk: a review that's quick in phase 1 and a report to study by phase 3 sends them back to accepting unread.

## The authority

`inputs/requirements.md` is the authority on what each phase must do. There is no PRD. Where the existing proposal and the phase table disagree, the phase table wins. Where either disagrees with the help center or the production screenshots about how the product behaves today, the help and the screenshots win.

## The test this design has to pass

Simplicity has to survive capability. The common review, one order guide with 24 suggested changes of which the kitchen manager accepts 22 and overrides 2, must take no more decisions and show no more controls at phase 3 than it does at phase 1. Every phase 2 and phase 3 capability has to enter the review where the kitchen manager who needs it will look, without adding anything permanent to the view of the one who does not.

Prove it, don't assert it. Each direction's `DIRECTION.md` counts its happy path, which is the common review at phase 1: the controls visible by default, and the decisions the kitchen manager makes before the order guide is updated. Stage B's `CONCEPT.md` carries the full complexity ledger: the same two counts for the common review at phases 1, 2 and 3, and for the hard review at phase 3 in workflow 6 (an order guide of 140 items with 61 changes, 4 items held for the season, 9 items locked by a central order guide, and a cut-off in two hours). If the common review's count rises between phases, the design has failed the test.

## What exists today

The order guide is the production screen the review starts from (`inputs/today/order-guide.png`). Its header carries the supplier, the cut-off, the order minimum and Build order. Each row has the item and pack size, Par, Suggested par, a dot when the suggestion changed this week, a tick to accept it and the par field to override it, beside the controls the review must leave working: pack size override, drag to reorder and hide. Selecting a suggested par opens the popover in `inputs/today/suggested-par-popover.png`, with last week's par, the new one, Accept and Keep mine. Pass 1's change table gives each of these a place and says where it went (F4).

`inputs/existing-proposal/` holds the design lead's work. Look at every image before designing.

- `phase-1-review-table.png`: a full-page table, one row per item, with columns for current par, suggested par, change and an Accept checkbox, and an "Accept all" button at the foot.
- `phase-2-why-row.png`: a "Why" link on each row expands it to show the sales and 86 log figures behind the change.
- `phase-2-history-drawer.png` and `phase-2-history-drawer.html`: selecting an item opens a drawer down the right side with twelve weeks of usage as a chart. Open the HTML and read its sections in full; the screenshot shows only the closed state.
- `phase-3-locked-column.png`: a Locked column and a lock icon on items a central order guide controls.

All three phases share one organising model: a table of every item, gaining a column or an expanding row for each new capability, with detail in a side drawer. Each phase adds to the row, which is the simplicity risk this run exists to answer. None of the three directions may use that model as its organising idea or be a restyle of it. A table may appear as a component where it is the right one, but the answer to "where does a new capability go" cannot be "a new column". Say in `CONCEPT.md` what model the chosen direction uses instead and why it holds as capability grows.

The phase table names two phase 2 placements: "usage history beside the item" and "accept a whole supplier at once". Treat these as capabilities the design must deliver, the evidence behind a change and accepting in bulk, not as layouts it must copy. F2 in the team `FEEDBACK.md` applies to the history.

## It must fit the platform

A kitchen manager who builds orders in Tallyfold today should recognise the review as part of the same product.

- Help: read `/ordering/suggested-pars-how-they-are-calculated`, `/ordering/building-an-order-guide` and, for phase 3, `/group-view/publishing-a-central-order-guide`, as `Context/help-center/help-center.md` says, with `curl -sL`. The Group view article carries a Beta label, so what it says about locks may change.
- Code: the Order guide row under Ordering in `system/library/SOURCES.md`, which pass 1 walks read only.
- Figma: the frames `system/reference/SCREENS.md` lists under List page and Drawer, pulled through the Figma tools, read only.
- The shell is the one in the production screenshots: the app bar with the location switcher, the module nav, and the order guide header. Mark it as an approximated region.
- Keep the product's vocabulary: par, suggested par, order guide, central order guide, pack size, 86 log, count, location, supplier. Check terms in `Context/product/glossary.md`, which says to avoid "smart par". Where the existing label is a backend term (`par_source = SUGGESTED_LOCKED`), write the plain-language label and record the change in `DECISIONS.md`.
- `system/` is the design system. Pass 1 works in greyscale and approximates, as its pass file says.

## Users

The primary user is a kitchen manager reviewing pars on Monday morning before the week's first order, who knows their walk-in and their suppliers and wants the order right without studying a report; the persona is in `Context/customers/personas.md`, routed from `Context/CLAUDE.md`. The secondary user is a group operations director, who never reviews a single kitchen's pars but decides which items a central order guide locks.

## Workflows

The first is the main scenario, which Stage A draws as each direction's happy path. Each workflow names its phase, and its errors and edges sit where the user meets them.

1. **Get this week's pars right before ordering** (phase 1). Starts on Harbour Street's Northfield Produce order guide on Monday morning, showing that 24 suggested pars changed this week. The kitchen manager opens the review, accepts a change, overrides Roma tomatoes and flat-leaf parsley with typed pars, and accepts the rest. Ends on the order guide with the new pars in place and the suggested order rebuilt from them, ready to send. Errors and edges: the review loading, and failing to load; lemons, whose suggestion comes from count history alone because they have no recipe card; a suggested par that isn't a whole number of packs; an item name over 60 characters; a typed par of zero, or one that isn't a number.
2. **Check why a par changed before accepting it** (phase 2). Starts in the review on whole milk, suggested up from 12 packs to 20. The kitchen manager looks at what's behind it: sales, recipe usage, the two times it was 86'd last week, and twelve weeks of usage beside the item. Ends back in the review with the change accepted or overridden.
3. **Accept one supplier's changes without opening them** (phase 2). Starts on the week's list of order guides with changes, where Coast Dairy has 6. The kitchen manager accepts all six from the list. Ends with Coast Dairy's order guide updated and marked done on the list.
4. **Keep an item's par for the season** (phase 2). Starts in the review on pie pumpkins, suggested down from 6 cases to 2 on summer sales, though the autumn menu has just started. The kitchen manager holds the par at 6. Ends on the order guide with pie pumpkins marked held and left out of next week's suggestions. How the hold ends is open below.
5. **Take back an accept before the order goes** (phase 2). Starts on the updated order guide just after accepting the rest, when the kitchen manager sees a par they meant to override. They undo that one accept. Ends with the change back in the review and the suggested order rebuilt. Edge: the order already sent, where the accept can't be undone and the screen says why.
6. **Review a guide where the group sets some pars** (phase 3). Starts on the hard review: Harbour Street's Larkmoor Provisions order guide, 140 items with 61 changes, 4 held, 9 locked by the group's central order guide, and a cut-off in two hours. The kitchen manager works through the changes they can act on before the cut-off. Ends on the order guide with their changes in place and the locked items as the group set them, each saying why the kitchen can't change it. What a kitchen manager can do about a locked par is open below.
7. **See where kitchens override the suggestions** (phase 3, the operations director). Starts in Group view on the central order guide for Northfield Produce. The director sees which locations overrode which suggested pars, and how often: four of the six overrode Roma tomatoes in each of the last three weeks. Ends with Roma tomatoes' par locked in the central order guide.

Fourteen to twenty screens is the right size for these seven workflows, counting each screen once however many workflows pass through it. More than twenty-four means states are being drawn as screens when they belong inside one. Screens are 1440 wide.

## Data

Synthetic only. Harbour Street is one of six locations in the made-up Fenwick Lane Group. Its order guides are Northfield Produce (38 items, 24 changes this week), Coast Dairy (24 items, 6 changes) and Larkmoor Provisions (140 items, 61 changes). Items include Roma tomatoes in 10 kg cases, flat-leaf parsley in cases of 30 bunches, lemons in 115-count cases, pie pumpkins by the case, whole milk in 4 x 4 L packs, and, for the long name, "Microgreens, mixed, living tray, 10 x 10 in, Northfield Farms Organic".

## Out of bounds for every pass

- Inside `Operations/design-pipeline/`, read only the team `FEEDBACK.md`, `templates/`, `system/` and this run folder, not other runs in `runs/`. Pass 1 reads `system/library/SOURCES.md` to route its read-only walk of the shipped order guide code, as its pass file says. In the plugin, read only the pass files. Outside both, read only `Context/`.
- Figma is read only, and only for the files named here and in `SCREENS.md`.
- Send nothing to any external service. Read-only `curl` of the public help center is fine.
- Keep render scripts and temporary files inside this run folder, not a shared scratchpad.

## Open for the run owner

1. **How does a hold for the season end?** The phase table says only "hold for the season", and no help article covers holds yet. A hold that ends on a date the kitchen manager picks needs a date in the hold step and a reminder when it ends; one that lasts until they release it needs a place to see and release holds. Blocks: Workflows, 4, its end state.
2. **At phase 3, can a kitchen manager ask for a locked par to change, or only see why it's locked?** The phase table says a locked item can't be changed by the location and says nothing about asking, and the Group view article is Beta. Asking adds a request step for the kitchen manager and somewhere for the director to answer it. Blocks: Workflows, 6 and 7.
