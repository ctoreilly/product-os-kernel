# Messaging framework

Status: reviewed 2026-09-30

## Quick reference

- **Positioning:** For independent restaurants and groups of 2 to 30 locations, Tallyfold is inventory and ordering software that turns the week's count into the next order, so kitchens run out less and owners know food cost every week [S1].
- **Value proposition:** Count in under an hour, order from the count, and see what every plate costs, without a spreadsheet [S1, S2].
- **Pillars:**
  - **Order from the count.** The order comes from what is on the shelf and the par, not from memory.
  - **Food cost every week.** Plate cost and food cost follow invoices weekly, not a month late.
  - **Every kitchen, one way.** Groups publish one order guide and compare every location weekly.

## Positioning

- **For whom:** independent full-service and fast-casual restaurants and groups with 2 to 30 locations, where a kitchen manager at each site orders from several suppliers.
- **Category:** restaurant inventory and ordering software. We do not call it back-office software, which buyers associate with chain suites, or a procurement platform [S1].
- **Key difference:** the count and the order are one workflow a kitchen manager runs on a phone in under an hour, and costing reads from the same data. POS add-ons treat inventory as a report on sales; chain suites take months to implement and are built for a central buyer [S1].
- **Reason to believe:** Harrow & Fig cut items 86'd from 14 to 4 a week (P1); Little Ovenbird Bakery cut its full count from 2 hours 10 minutes to 55 minutes (P8); Kitchenstack Reviews rates Tallyfold 4.7 from 312 ratings (P10); onboarding includes the first count, done with the kitchen manager [S3].

## Message pillars

The pillars and claims come from the positioning document [S1].

### Order from the count

- **Claim:** Tallyfold turns this week's count into a suggested order per supplier, so the kitchen orders what it needs and runs out less.
- **Why it matters to the customer:** An item 86'd during service is lost sales and a visible failure for the kitchen manager. Ordering from a guess is the usual cause.
- **Proof:** P1, P8, P13 (Approved); P4 (Internal, for internal reasoning only)
- **Product areas:** Counts, Ordering, suggested pars, Supplier hub

### Food cost every week

- **Claim:** Recipes and costing reprices every plate from the latest invoices and shows food cost and variance by the week.
- **Why it matters to the customer:** A two-point food cost swing on $1M of food a year is $20,000. Knowing in week one rather than week five is the difference between fixing it and explaining it.
- **Proof:** P2 (Approved); P5, P7 (Internal)
- **Product areas:** Recipes and costing, invoice match, POS sales import

### Every kitchen, one way

- **Claim:** Groups publish one order guide to every location, let each kitchen adjust within limits, and compare food cost across locations every week.
- **Why it matters to the customer:** Contract pricing only pays off if every kitchen orders from the agreed suppliers, and a director cannot fix a location they cannot see.
- **Proof:** P6, P2, P11 (Approved)
- **Product areas:** Group view, central order guides, transfers

## By persona

One section per persona in `Context/customers/personas.md` [S4], numbered so other files can cite it.

### 1. Owner-operator

- **What they care about:** food cost they can act on, and a kitchen that does not depend on one person.
- **Lead message:** Know your food cost every week, while you can still do something about it.
- **Supporting points:**
  - Plate cost moves when your supplier's prices move, and invoice match flags the change.
  - Fewer over-orders and fewer items 86'd pay for the subscription.
  - The order guide and pars stay when your kitchen manager leaves.
- **Words to use and avoid:**
  - Use: food cost, plate cost, your chef, your rep, dollars per week.
  - Avoid: platform, enterprise, transformation, ROI without a figure.

### 2. Kitchen manager

- **What they care about:** having what they need for service, and getting home.
- **Lead message:** Count in under an hour and order from the count.
- **Supporting points:**
  - Count sheets follow your shelves, work offline, and two people can count at once.
  - The order is built for you per supplier, rounded to the case, with the cut-off showing.
  - You hear about a short delivery the day before, not at the back door.
- **Words to use and avoid:**
  - Use: count, par, order guide, 86'd, walk-in, cut-off.
  - Avoid: SKU, procurement, optimise, analytics, AI-powered, automation.

### 3. Group operations director

- **What they care about:** consistent ordering and comparable food cost across locations.
- **Lead message:** One order guide for every kitchen, and every location's food cost on one screen each week.
- **Supporting points:**
  - Publish central order guides and set what each kitchen may change.
  - See food cost, variance, and items 86'd by location every week in Group view.
  - New locations order from day one; Juniper Yard Group rolled out to 22 locations in six weeks (P6).
- **Words to use and avoid:**
  - Use: standards, contract pricing, variance, rollout, by location.
  - Avoid: easy, simple, small restaurants, plug and play.

## Narrative

The order a seller, the home page, and the pitch deck tell the story in [S1, S3].

1. **The shift.** Food prices change monthly now, kitchen managers change jobs often, and the POS knows what sold but not what is on the shelf.
2. **The problem it creates.** Orders are guessed from memory, items run out during service, and the owner learns about food cost a month late, with no way to explain it.
3. **The approach.** Start from the count. If the count is fast enough to happen every week, the order, the food cost, and the variance can all come from it.
4. **The product.** Counts on a phone in under an hour, Ordering builds the order per supplier, the Supplier hub brings confirmations and invoices back, and Recipes and costing turns it all into weekly food cost. Groups add Group view.
5. **The proof.** P1 for running out less, P2 for food cost, P8 for count time, P6 for groups, P12 for the award. Use only Approved rows.
6. **The ask.** A 14-day trial, or a two-location pilot for groups, in which the kitchen manager does one full count and sends one real order during the first week [S3].

## Sources

- [S1] Positioning document, May 2026. `marketing/positioning-2026-05.pdf`
- [S2] Tallyfold website: home page, read 2026-09-14. https://tallyfold.example
- [S3] Sales and onboarding playbook, March 2026. `sales/sales-playbook-2026-03.pdf`
- [S4] Personas, `Context/customers/personas.md`, reviewed 2026-09-30.

Proof is cited by ID from `Context/messaging/proof-library.md`.
