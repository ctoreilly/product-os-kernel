# Ideal customer profile

Status: reviewed 2026-09-30

Tallyfold's best customers are independent full-service or fast-casual restaurant businesses with 2 to 30 locations in the US or Canada, each location buying $400,000 to $1.5M of food a year from at least three suppliers, with a kitchen manager or chef at each site who places the orders [S1, S4]. A purchase usually starts with a food cost scare, a new location opening, or a run of items 86'd during service that the owner hears about from guests [S1, S3]. The clearest sign a prospect is out of profile is a central purchasing function that buys for every location, which means a chain that needs procurement software rather than a kitchen tool [S1, S5].

## Who buys

| Attribute | In profile | Out of profile |
|---|---|---|
| Business type | Independent full-service, fast-casual, bakery-cafe, multi-concept groups | Franchise units bound to a franchisor's back office, bars where liquor is most of purchases, ghost-kitchen platforms |
| Locations | 2 to 30 | 31 or more; single locations are served by self-serve but not targeted |
| Food purchases per location | $400,000 to $1.5M a year | Under $250,000 a year (the saving does not cover the price) |
| Suppliers | Three or more, at least one broadline distributor | One supplier for nearly everything |
| Region | US and Canada | Elsewhere; the supplier catalog and tax handling cover only these two |
| Ordering | Each kitchen orders for itself, or a group sets the order guide and kitchens order | A central buyer places every order |
| Buying roles | Owner-operator for 1 to 4 locations; group operations director for 5 to 30, with kitchen managers consulted | A procurement or finance team that buys without the kitchen |

The attributes come from the win and loss summary and the sales playbook [S1, S4].

## Situation and trigger

A prospect is ready to buy when the owner can no longer see what is happening in the kitchen from the dining room or the office [S3]. That point usually arrives with one of these events [S1, S3]:

- **Food cost moves and nobody can say why.** The accountant's month-end number jumps two or three points and the owner wants it explained before the next month closes.
- **A new location opens.** The way the first kitchen ordered (one chef, a clipboard, a text to the rep) does not survive being copied.
- **The kitchen manager leaves.** The order lived in that person's head, and the replacement over-orders for a month.
- **Service breaks.** Two or three busy nights with a signature item 86'd by 8pm, and guest reviews mention it.
- **A supplier price increase lands unnoticed.** The owner finds it on an invoice weeks after it started.

## What the customer needs

In buyers' words from the July and August 2026 discovery interviews, unattributed [S3]:

- "I need my kitchen manager to do the count in under an hour, or it won't get done on a Friday."
- "Tell me what to order. Don't give me a report."
- "I want to know my food cost every week, not when the accountant gets to it."
- "Every location should order off the same guide, but the chef still needs to adjust."
- "It has to work with my suppliers the way they work now. I'm not switching distributors for software."

## Signs of fit

Checked in this order, per the sales playbook [S4]:

1. **Locations and growth.** Two to 30 now, and whether a new location is planned in the next 12 months.
2. **Who orders.** A named kitchen manager or chef per location places orders. If a central buyer does it, stop and check the signs of poor fit.
3. **Suppliers.** Three or more, and whether their main distributor is one of the 14 that already receive Tallyfold orders electronically.
4. **POS.** Whether their POS is one of the six with a direct sales connector. Without one, suggested pars and theoretical food cost run on a nightly CSV import, which works but adds a step.
5. **The trigger.** Which of the five triggers above is in play, and who felt it.
6. **Device in the kitchen.** A phone or tablet the kitchen manager can count on. Counts work offline, but someone has to sync at least daily.

## Signs of poor fit

- **Central purchasing for all locations.** The kitchen manager, our primary user, does not order, so the product's main value is absent. 21% of customers that buy centrally churned in the year to 2026-09-30, three times the 7% rate for in-profile customers of 2 to 30 locations [S2, S5].
- **31 or more locations.** They need commissary production, contract pricing, and franchise reporting, which we have chosen not to build (see `Context/company/strategy.md`) [S6].
- **Liquor is most of what they buy.** Counts measure by unit and case, not by bottle weight, and bar managers expect weighing [S1].
- **Franchise units.** The franchisor's back office usually mandates inventory and ordering, so the unit cannot choose us even if it wants to [S1].
- **Under $250,000 of food a year per location.** At $149 to $289 a month per location, the saving from fewer over-orders does not cover the subscription [S4].

## Evidence

Built from 1,678 closed opportunities between 2025-10-01 and 2026-09-30 (612 won, 1,066 lost) [S1], the churn reasons on 203 customers who cancelled in the same period [S5], and 24 discovery interviews run in July and August 2026 [S3]. Account names stay in the local data store; only the patterns are recorded here. Logo churn by size over the same twelve months: 19% for single locations, 7% for 2 to 30 locations, 5% for Group edition customers [S2]. Win rate: 577 of 1,518 (38%) for 1 to 4 locations, 35 of 160 (22%) for 5 to 30 [S1].

## Sources

- [S1] Win and loss summary, October 2025 to September 2026, account names removed, dated 2026-09-30. `sales/win-loss-summary-2026-09.pdf`
- [S2] Q3 2026 company metrics pack, dated 2026-09-30. `finance/2026-q3-metrics.xlsx`
- [S3] Discovery interview synthesis, 24 interviews, July and August 2026, dated 2026-09-02. `research/discovery-synthesis-2026-08.pdf`
- [S4] Sales and onboarding playbook, March 2026. `sales/sales-playbook-2026-03.pdf`
- [S5] Churn reasons summary, 203 cancellations, October 2025 to September 2026, account names removed, dated 2026-09-30. `cs/churn-reasons-2026-09.pdf`
- [S6] H2 2026 product strategy, dated 2026-06-24. `strategy/h2-2026-product-strategy.pdf`
