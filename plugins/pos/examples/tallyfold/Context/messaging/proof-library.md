# Proof library

Status: reviewed 2026-09-30

There are nine Approved rows: five customer stories (P1, P2, P3, P6, P8), a review-site rating (P10), a press piece (P11), an award (P12), and an aggregate usage figure (P13). Four rows are Internal (P4, P5, P7, P14) and one is Withdrawn (P9). Running out less, count and order time, food cost, and group rollout each have an Approved customer story. Proof is thin for suggested pars, where the only result is an Internal pilot, and for catching price creep and short deliveries, where there is no Approved row at all, so customer-facing material makes those claims without a figure.

## The rule

Only rows with Status `Approved` may appear in customer-facing output: decks, one-pagers, web pages, emails, proposals, store listings, anything a customer or prospect will read. `Internal` rows may inform internal reasoning and drafts but must not reach a customer. If a claim has no Approved proof, the asset makes the claim without proof or does not make it; it never borrows an Internal row.

A row is `Approved` only when it meets the approval rule for its type below and the owner has checked it. Record who approved it and when.

## Proof types

| Type | What it is | Approved when |
|---|---|---|
| Customer story | A case study, testimonial, or quote from a named customer | The customer has agreed to publication: a published case study, or written permission on file, linked in Source |
| Third-party review or rating | A review or star rating on a public site, app store, or marketplace | Source links the public page and gives the date read; a rating also gives its score and the number of ratings behind it |
| Press | An article, broadcast, or podcast that covers the company or product | Source links the piece and gives its publication date |
| Award | A prize, ranking, or certification from a named body | Source links the award page and gives the year |
| Aggregate usage figure | A number across many customers, such as orders shipped or active users | Evidence states the count, the period, and the source system, and the owner confirms the figure may be published |
| Analyst | A report, ranking, or quote from an analyst firm | Source links the report and gives its date, and any permission the firm requires for quoting is on file |

## Rows

| ID | Type | Claim it supports | Evidence | Customer or source | Source | Status | Approved by, date | Review by |
|---|---|---|---|---|---|---|---|---|
| P1 | Customer story | Order from the count; use case 1 | Items 86'd during dinner service fell from 14 to 4 a week across 3 locations, comparing March to May 2025 with September to November 2025 | Harrow & Fig | Published case study, 2025-12-04. https://tallyfold.example/customers/harrow-and-fig | Approved | Rafe Andrade, 2026-01-12 | 2027-01-12 |
| P2 | Customer story | Food cost every week; use case 2 | Food cost fell from 33.8% to 30.9% of food sales across 12 locations from Q3 2025, the quarter before going live, to Q1 2026, the second full quarter on Tallyfold | Brindlewood Taverns | Published case study, 2026-04-22. https://tallyfold.example/customers/brindlewood-taverns | Approved | Rafe Andrade, 2026-04-30 | 2027-04-30 |
| P3 | Customer story | Order from the count; use case 3 | Weekly ordering time per location fell from about 3 hours to 50 minutes across 5 locations after moving 6 suppliers to the Supplier hub, measured over 8 weeks in mid 2025 | Saltmarsh Noodle Co. | Published case study, 2025-09-30. https://tallyfold.example/customers/saltmarsh-noodle-co | Approved | Rafe Andrade, 2025-10-06 | 2026-10-06 |
| P4 | Customer story | Order from the count; suggested pars | Items 86'd among the 20 highest-volume items fell from 9 to 3 a week per location after suggested pars were switched on, 4 locations, June to August 2026; 412 of 580 suggestions accepted | Four-location fast-casual group, US Midwest | Suggested pars pilot report, 2026-09-04. `research/suggested-pars-pilot-report.pdf` | Internal | Not approved: no permission to publish | 2026-12-01 |
| P5 | Aggregate usage figure | Food cost every week; invoice match | Median variance between theoretical and actual food cost was 2.1 points for 412 Kitchen-edition locations matching at least 90% of invoices, against 4.6 points for 388 locations matching under 50%, Q2 2026 | Kitchen-edition locations, product analytics | Product analytics export, Q2 2026, read 2026-07-15. `analytics/q2-2026-invoice-match-variance.csv` | Internal | Not approved: the owner has not confirmed it for publication | 2026-12-31 |
| P6 | Customer story | Every kitchen, one way; use case 4 | Rolled out one central order guide to all 22 locations in 6 weeks. "Every kitchen orders off the same guide now, and I can see on Monday which one drifted." Dana Whitcombe, Director of Operations | Juniper Yard Group | Published case study, 2026-07-14. https://tallyfold.example/customers/juniper-yard-group | Approved | Rafe Andrade, 2026-07-21 | 2027-07-21 |
| P7 | Customer story | Use case 5, price creep | Invoice match flagged $3,900 in price increases not agreed with the supplier across 11 months | Two-location bistro, Pacific Northwest | Customer success notes, account name removed, 2026-06. `cs/price-creep-notes-2026-06.md` | Internal | Not approved: no permission to publish | 2026-12-01 |
| P8 | Customer story | Order from the count; use case 3 | A full count fell from 2 hours 10 minutes to 55 minutes per location across 2 locations, measured over the first 6 weeks. "The count used to eat my whole Sunday night. Now it's done before family meal." Theo Pardalis, chef-owner | Little Ovenbird Bakery | Published case study, 2026-02-10. https://tallyfold.example/customers/little-ovenbird-bakery | Approved | Rafe Andrade, 2026-02-18 | 2027-02-18 |
| P9 | Customer story | Food cost every week | Plate cost on the top 10 dishes reviewed weekly; food cost down 1.8 points over one quarter, 8 locations | Quince Street Kitchens | Case study unpublished at the customer's request, 2026-07-09 | Withdrawn | Was Rafe Andrade, 2025-11-03 | None |
| P10 | Third-party review or rating | Count and order in less time; positioning | 4.7 out of 5 from 312 ratings | Kitchenstack Reviews | Tallyfold listing, read 2026-09-15. https://kitchenstack.example/products/tallyfold | Approved | Rafe Andrade, 2026-09-16 | 2027-03-16 |
| P11 | Press | Every kitchen, one way | Feature on independent groups replacing clipboard ordering, covering the Group edition launch | Back of House Weekly | "Groups ditch the clipboard", published 2025-03-04. https://backofhouseweekly.example/2025/03/groups-ditch-the-clipboard | Approved | Rafe Andrade, 2025-03-10 | 2027-03-10 |
| P12 | Award | Positioning; restaurant inventory and ordering software | Best Inventory and Ordering Tool, 2026 Independent Kitchen Tech Awards | Independent Restaurateurs Guild | Award page, 2026. https://restaurateursguild.example/awards/2026 | Approved | Rafe Andrade, 2026-06-20 | 2027-06-20 |
| P13 | Aggregate usage figure | Order from the count | 1.4 million orders built from a count and sent through Tallyfold in the 12 months to 2026-09-30, across all live locations | All customers, product analytics | Product analytics, orders table, read 2026-09-30. `analytics/orders-12m-2026-09-30.csv` | Approved | Maren Kettleby, 2026-09-30 | 2027-03-31 |
| P14 | Analyst | Positioning; restaurant inventory and ordering software | Tallyfold named among 9 restaurant inventory vendors for independents and groups under 50 locations | Forkline Research | "Market guide: restaurant inventory software", 2026-07. https://forkline.example/research/restaurant-inventory-2026 | Internal | Not approved: Forkline's quoting permission requested 2026-08-03, not yet on file | 2026-11-01 |

P3 is due for review on 2026-10-06. Rafe Andrade confirms with the customer that the case study stays published and its figures still stand, or moves the row to Withdrawn.

## Writing a row

- One result, quote, or rating per row, so a row can be approved or withdrawn on its own.
- Every figure carries its base and period ("cut weekly scheduling time from 6 hours to 2 across 40 managers over one quarter", not "67% faster"). A rating carries its count and date ("4.6 from 1,200 ratings, read on <date>").
- A customer is named only from a published source, using only the published facts. An Internal row describes the customer without naming them.
- Quotes attributed to a named person appear only in Approved Customer story rows, word for word from the published source. A review is credited to its site and date, never to the reviewer's name.
- No deal amounts, contract values, order records, or anything from a private conversation. Those belong in the local data store, not here.
- Other files cite proof by ID. When a row is withdrawn, change its Status to `Withdrawn` rather than deleting it, so the IDs that cite it can be found and fixed.

## Sources

Each row cites its own source in the Source column, by title or link and date. The summary paragraph is counted from the rows.
