# Tillberry

Status: reviewed 2026-09-30

Tillberry is a restaurant POS that sells an inventory add-on to its own POS customers [S1, S2]. It meets us in more named-competitor losses than anyone (253 of 1,066 lost deals in the year to 2026-09-30), almost always in a restaurant already running Tillberry at the front of house [S5]. It is strongest when the buyer wants one vendor and one bill and treats inventory as a report on what sold [S5]. When a customer is weighing the two, position Tallyfold alongside the POS rather than against it: we read Tillberry's sales through a direct connector, and the comparison is the count, the order, and the invoice, which the add-on handles thinly [S4, internal; S6].

## Who they are

- **Company and product.** Tillberry Inc. sells a cloud POS for restaurants with hardware, payments, and add-ons including inventory, loyalty, and online ordering [S1].
- **Target customer.** Single locations and small groups; the POS is the entry point and the inventory add-on is sold to existing POS customers [S2].
- **Pricing model.** Inventory add-on at $59 per location per month on top of the POS subscription, included at no extra charge in the top POS plan since 2026-01 [S2].
- **Where they sell.** Self-serve and inside sales for the POS, with the inventory add-on switched on from the POS admin [S1, S2].
- **Recent changes.** Bundled inventory into the top plan in 2026-01, and added supplier ordering by email in 2026-05 [S3].

## Where they win

- **Already installed.** The restaurant runs Tillberry at the front of house, so the add-on is a toggle, not a new vendor [S2, S5].
- **Price.** $59 a month, or nothing on the top plan, against $149 to $289 for Tallyfold [S2].
- **Sales data is native.** No connector to set up for theoretical usage [S1].
- **One bill, one support line.** Owners of 1 to 4 locations value this more than features [S5].

## Where we win

- **The count.** Tillberry counts by item in a single list, with no count areas, no offline mode, and no multi-person counting [S4, internal]. Little Ovenbird Bakery's full count went from 2 hours 10 minutes to 55 minutes on Tallyfold (P8).
- **Supplier ordering both ways.** Tillberry emails an order [S3]; Tallyfold sends by EDI or the Supplier hub and gets confirmations and substitutions back before delivery.
- **Invoice match and variance.** Tillberry reports usage from sales; it does not match invoices or show theoretical against actual by item [S4, internal]. Brindlewood Taverns brought food cost from 33.8% to 30.9% across 12 locations (P2).
- **Groups.** No central order guide or transfers in Tillberry [S1; S4, internal].

## Objections and responses

| Objection the customer raises | Response | Proof |
|---|---|---|
| "Inventory is included in our POS." | Keep the POS. Tallyfold reads your Tillberry sales through a direct connector. The question is whether the add-on gets your count done in under an hour and turns it into an order. | P8 |
| "I don't want another vendor." | Fair. Ask how much a two-point food cost swing costs at your purchase volume, then compare that to $229 a month per location. | P2 |
| "Tillberry can send orders to suppliers now." | It emails them. Ask what happens when the delivery is short: with the Supplier hub, the kitchen knows the day before. | None |
| "We'll try the add-on first." | Reasonable. Ask them to time one full count in it, then let us run one in the trial. | P8 |

The objections are the ones recorded most often in losses to Tillberry [S5].

## Traps to set and avoid

- **Set:** ask to time a full count of the walk-in in the add-on.
- **Set:** ask how they find out about a short delivery or a price increase today.
- **Set:** for groups, ask how they would publish one order guide to every location.
- **Avoid:** do not criticise Tillberry's POS. We depend on the connector and the customer chose the POS for good reasons.
- **Avoid:** do not compete on price against the bundled plan; compete on the cost of the problem.

## Last verified

2026-09-02, Rafe Andrade, from Tillberry's public website, pricing page, and release notes.

## Sources

- [S1] Tillberry website, read 2026-09-02. https://tillberry.example
- [S2] Tillberry pricing page, read 2026-09-02. https://tillberry.example/pricing
- [S3] Tillberry release notes, January and May 2026, read 2026-09-02. https://tillberry.example/release-notes
- [S4] Internal: competitor notes from sales engineering, including a Tillberry inventory add-on demo account, dated 2026-08-28. `sales/competitor-notes-2026-08.md`
- [S5] Win and loss summary, October 2025 to September 2026, account names removed, dated 2026-09-30. `sales/win-loss-summary-2026-09.pdf`
- [S6] Tallyfold help center, POS connector articles, read 2026-09-28. https://help.tallyfold.example/integrations
