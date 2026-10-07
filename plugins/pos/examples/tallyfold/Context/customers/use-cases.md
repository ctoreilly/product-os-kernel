# Use cases

Status: reviewed 2026-09-30

Customers hire Tallyfold for five problems. Running out during service and not knowing food cost until month end start most purchases: one or the other was the stated trigger in 431 of the 612 deals won between 2025-10-01 and 2026-09-30 [S1]. Cutting count and order time is what keeps kitchen managers using the product after the first month, running every location the same way drives Group edition deals, and catching price creep is usually discovered after purchase rather than bought for [S1, S2].

## Overview

| # | Use case | Problem it solves | Primary persona | Product areas | Proof |
|---|---|---|---|---|---|
| 1 | Stop running out during service | Items 86'd mid-service because the order was guessed or the par is stale | Kitchen manager | Counts, Ordering, suggested pars | P1, P4 |
| 2 | Know food cost every week | Food cost arrives from the accountant weeks late and cannot be explained | Owner-operator | Recipes and costing, invoice match, POS sales import | P2, P5 |
| 3 | Count and order in less time | A full count and the week's orders take a kitchen manager most of a shift | Kitchen manager | Counts, Ordering, Supplier hub | P3, P8 |
| 4 | Run every location the same way | Each kitchen orders differently and nobody can compare locations | Group operations director | Group view, central order guides, transfers | P6 |
| 5 | Catch price creep and short deliveries | Supplier price changes and short lines go unnoticed until month end | Owner-operator | Supplier hub, invoice match | P7 |

## 1. Stop running out during service

### The problem

"We ran out of short rib at 7:40 on a Saturday." The kitchen manager guessed the order because the count was skipped, or counted and ordered to a par set a year ago for a different menu. The cost is lost covers on the item, comped dishes, servers apologising, and an owner who hears about it from a review [S2].

### How the product solves it

Per the help center workflow articles [S3]:

1. The kitchen manager counts in Counts, area by area, on a phone.
2. Ordering builds a suggested order per supplier: par minus on hand, rounded to the supplier's pack size, with the supplier's cut-off shown.
3. With suggested pars switched on (Kitchen and Group editions), each par is recalculated weekly from POS sales and recipe usage, and the kitchen manager accepts or overrides each change.
4. Staff log an item 86'd with one tap in Counts during service, so the next suggested par accounts for it.

### Outcome

Harrow & Fig cut items 86'd during dinner service from 14 to 4 a week across its three locations (P1). The suggested pars pilot result in P4 is Internal and may not be quoted to customers.

### How to spot it

What the prospect says in a sales conversation [S2]:

- "We 86'd it again."
- "My chef orders off the top of his head."
- "Pars? We set those when we opened."
- A recent menu change or seasonal switch.

## 2. Know food cost every week

### The problem

The owner sees food cost once a month from the accountant, three to five weeks late. When it jumps two points, nobody can say whether it was waste, theft, a price increase, or a portioning change, and by then the next month is half over [S2].

### How the product solves it

Per the help center workflow articles [S3]:

1. Recipes and costing holds each menu item's recipe card, priced from the latest invoice cost of each ingredient.
2. POS sales import tells Tallyfold what sold, so it can calculate theoretical usage.
3. Weekly counts give actual usage. The gap between theoretical and actual is variance, shown by item.
4. Invoice match keeps ingredient prices current, so plate cost moves when supplier prices move.

### Outcome

Brindlewood Taverns brought food cost from 33.8% to 30.9% of food sales across 12 locations over its first two quarters on Tallyfold (P2).

### How to spot it

What the prospect says in a sales conversation [S2]:

- "My food cost went up and I don't know why."
- "I get the P&L in the third week of the next month."
- "I don't know what that dish costs me now."

## 3. Count and order in less time

### The problem

A full clipboard count takes two to three hours per location, then the kitchen manager types it into a spreadsheet and phones or texts each supplier. On a busy week the count is skipped, which feeds use case 1 [S2].

### How the product solves it

Per the help center workflow articles [S3]:

1. Count sheets follow the physical layout of each count area, so the counter walks the walk-in once.
2. Counts work offline and sync when the device reconnects.
3. Ordering turns the count into one order per supplier, and the Supplier hub or EDI delivers it without a phone call.

### Outcome

Little Ovenbird Bakery cut its full count from 2 hours 10 minutes to 55 minutes per location (P8). Saltmarsh Noodle Co. cut weekly ordering time from about 3 hours to 50 minutes per location across five locations (P3).

### How to spot it

What the prospect says in a sales conversation [S2]:

- "Counting takes all of Sunday night."
- "I text my rep the order."
- Turnover in the kitchen manager role.

## 4. Run every location the same way

### The problem

In a group, each kitchen builds its own order guide, some order off-contract from a supplier the group did not negotiate with, and food cost arrives per location in formats nobody can compare [S2].

### How the product solves it

Per the help center workflow articles [S3]:

1. The operations director publishes a central order guide from Group view, with the agreed suppliers and items, and sets which items a kitchen may add.
2. Each kitchen orders from it as in use case 1.
3. Transfers record stock moved between locations at cost.
4. Group view shows food cost, variance, and items 86'd for every location in one weekly screen.

### Outcome

Juniper Yard Group rolled out one central order guide to all 22 of its locations in six weeks (P6).

### How to spot it

What the prospect says in a sales conversation [S2]:

- "Every kitchen does it differently."
- "We negotiated pricing, but half the kitchens don't use it."
- A new location opening in the next two quarters.

## 5. Catch price creep and short deliveries

### The problem

A supplier raises prices on a dozen lines by a few percent, or a delivery arrives two cases short, and nobody compares the invoice to the order. The owner finds it at month end, or never [S2].

### How the product solves it

Per the help center workflow articles [S3]:

1. Invoice match compares each invoice line to the order and the last price paid, and flags changes over a threshold the owner sets.
2. Suppliers who confirm in the Supplier hub send shorts and substitutions before the truck leaves.
3. Flagged lines go to a weekly review list for the owner or kitchen manager.

### Outcome

No Approved proof yet. P7 is Internal; customer-facing material makes this claim without a figure.

### How to spot it

What the prospect says in a sales conversation [S2]:

- "Our rep raised prices and didn't tell us."
- "We never check invoices against the order."
- A recent dispute with a distributor.

## Sources

- [S1] Win and loss summary, October 2025 to September 2026, account names removed, dated 2026-09-30. `sales/win-loss-summary-2026-09.pdf`
- [S2] Discovery interview synthesis, 24 interviews, July and August 2026, dated 2026-09-02. `research/discovery-synthesis-2026-08.pdf`
- [S3] Tallyfold help center, read 2026-09-28. https://help.tallyfold.example

Outcome figures cite rows in `Context/messaging/proof-library.md` by ID.
