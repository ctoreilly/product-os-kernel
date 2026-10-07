# Glossary

Status: reviewed 2026-09-30

Product names run from the product (Tallyfold) to the module (Counts, Ordering, Recipes and costing, Supplier hub, Group view) to the feature (suggested pars, invoice match, central order guide); modules are capitalised as written here, features are not. Customers most often get two things wrong: they call the Supplier hub the "vendor portal", its name before 2024, and they use "par" and "suggested par" interchangeably when only the second is calculated by Tallyfold [S1, S3]. Retired names are listed at the end.

## Terms

| Term | Definition | Area | Also called | Do not confuse with |
|---|---|---|---|---|
| 86 log | The list of items that ran out during service, logged with one tap by kitchen staff. Feeds suggested pars and Group view. | Counts | 86'd items, outs | Short line, which is missing from a delivery, not from the line |
| Central order guide | An order guide published by a group's operations team to every location, with rules on which items a kitchen may change. | Group view | Master guide | Order guide, which a single kitchen owns |
| Count | A record of what is on hand at one location at one point in time, made of counts of each count area. | Counts | Stock take, inventory | Spot count |
| Count area | A physical storage space counted as one sheet, such as the walk-in, freezer, or dry store. Items are ordered as they sit on the shelves. | Counts | Storage area, location (avoid) | Location, which means a restaurant site |
| Food cost percentage | Cost of food used in a week divided by food sales in that week, per location. | Recipes and costing | Food cost, COGS percent | Plate cost |
| Invoice match | Line-by-line comparison of a supplier invoice to the order and the last price paid, flagging price changes and shorts. | Supplier hub | Invoice check | Receiving, which checks the delivery, not the invoice |
| Location | One restaurant site, the unit Tallyfold prices by. | All | Site, store, unit | Count area |
| Order guide | The list of items a kitchen buys from one supplier, with pack sizes, cut-off, and par. | Ordering | Guide, order sheet | Central order guide |
| Pack size | How a supplier sells an item (for example a 6 x 2.5 kg case), used to round suggested quantities. | Ordering | Case size, unit of purchase | Base unit |
| Par | The quantity of an item a kitchen wants on hand after a delivery. Set by the customer. | Ordering | Par level, build-to | Suggested par |
| Plate cost | The current cost of one serving of a menu item, from its recipe card and the last price paid for each ingredient. | Recipes and costing | Dish cost, recipe cost | Food cost percentage |
| Prep item | A recipe made in house and used inside other recipes, such as a sauce or stock. | Recipes and costing | Sub-recipe | Menu item |
| Receiving | Checking a delivery against the order at the back door and recording shorts and substitutions. | Ordering | Check-in | Invoice match |
| Recipe card | The ingredients, quantities, and yield for a menu item or prep item. | Recipes and costing | Spec, build | Order guide |
| Spot count | A count of selected items between full counts, usually high-value or fast-moving items. | Counts | Partial count | Count |
| Substitution | A supplier replacing an ordered item with another, proposed in the Supplier hub before delivery or recorded at receiving. | Supplier hub | Sub | Short line |
| Suggested par | A par Tallyfold recalculates weekly from POS sales, recipe usage, and the 86 log, which the kitchen manager accepts or overrides. | Ordering | Smart par (avoid) | Par |
| Supplier | The distributor, farm, or specialty vendor a customer orders from. Suppliers use the Supplier hub at no charge and are never called customers. | All | Vendor, distributor | Customer, which is always the restaurant business that pays |
| Supplier hub | The free portal where suppliers receive orders, confirm, propose substitutions, and send invoices. | Supplier hub | Vendor portal (old name) | Supplier catalog |
| Transfer | Stock moved from one location to another, recorded at cost so both locations' food cost stays correct. | Group view | Inter-store transfer | Substitution |
| Variance | The gap between theoretical usage (what sales say should have been used) and actual usage (what counts say was used), by item. | Recipes and costing | Shrink, TvA | Waste, which is logged separately |
| Weekly active ordering location | A live location that placed at least one order built from a count completed in the prior 72 hours, in the trailing seven days. The north star. | Company metric | WAOL | Active location, which only needs a login |

Definitions follow the help center article for each term [S1]. Keep terms alphabetical. Spell each product and feature name exactly as it appears in the product, and, if your `Design/voice/` folder has a `terminology.json` (see `Design/voice/README.md`), keep it consistent with this table.

## Internal acronyms

| Acronym | Stands for | Used by |
|---|---|---|
| CSM | Customer success manager | Customer success, sales |
| EDI | Electronic data interchange, the order and invoice feed with 14 distributors | Supplier hub squad, support |
| GL | General ledger, as in the GL export to accounting | Support, finance |
| POS | Point of sale system, the source of sales data | Everyone |
| TvA | Theoretical versus actual usage, the variance report | Costing squad, CSMs |
| WAOL | Weekly active ordering locations, the north star | Product, leadership |

Acronyms and who uses them come from the owner [S3].

## Retired names

| Old name | Current name or status | Retired |
|---|---|---|
| Tallyfold Lite | Retired; the free counting app, replaced by the Essentials edition | 2023-06 |
| Vendor portal | Supplier hub | 2024-03 |
| Menu costing | Recipes and costing | 2022-11 |
| Multi-site add-on | Group edition | 2025-02 |
| Smart pars | Suggested pars; the beta name, dropped because customers read "smart" as automatic sending | 2026-05 |

Retired names and dates come from the release notes [S2].

## Sources

- [S1] Tallyfold help center, read 2026-09-28. https://help.tallyfold.example
- [S2] Tallyfold release notes, 2022 to 2026, read 2026-09-28. https://help.tallyfold.example/release-notes
- [S3] The owner, 2026-09-30.
