# Ordervane

Status: reviewed 2026-09-30

Ordervane is a free ordering app for restaurants, paid for by the suppliers who list their catalogs in it [S1, S3]. It sells to the same independents we do, and it is strongest with single locations and owner-operators who want to stop phoning orders in and see no reason to pay for software [S2, S6]. When a customer is weighing the two, do not argue price; ask how the kitchen decides how much to order, and show a count turning into a suggested order, because Ordervane has a catalog and a cart but no count or par behind them [S4, S5].

## Who they are

- **Company and product.** Ordervane Inc. sells a mobile and web ordering app with a multi-supplier catalog [S1].
- **Target customer.** Independent restaurants, cafes, and bars of any size; their site leads with single locations [S2].
- **Pricing model.** Free to restaurants. Suppliers pay a listing fee and a featured-placement fee to appear higher in search and in "reorder suggestions" [S3].
- **Where they sell.** Self-serve sign-up from the website and app stores, and through distributors' sales reps, who recommend it to their accounts [S1; S5, internal].
- **Recent changes.** Added a basic inventory screen in 2026-02 that records quantities on hand per item [S4]. It does not use the count to suggest orders, per a Tallyfold product manager's test account in 2026-08 [S5, internal]; unverified against Ordervane's help center.

Missing: the year Ordervane was founded. Its website gives none; a company registry entry or a funding announcement would answer it.

## Where they win

- **Free.** For an owner who sees ordering as the problem and counting as fine, free beats $149 a month [S3, S6].
- **Catalog size.** Thousands of suppliers' items already loaded, so a new user can order on day one without building an order guide [S1].
- **Speed to start.** Sign up, pick suppliers, order. No onboarding call [S1].
- **Supplier pull.** Some distributors' reps recommend Ordervane to their accounts because the distributor pays for it [S5, internal; S6].

## Where we win

- **The order comes from a count.** Tallyfold builds the order from what is on the shelf against par; Ordervane fills a cart from memory or last week's order [S5, internal]. Harrow & Fig cut items 86'd from 14 to 4 a week across three locations (P1).
- **No one pays to be suggested.** We do not take money from suppliers for placement (see `Context/company/strategy.md`), so a suggested order serves the kitchen. Ordervane's reorder suggestions include paid placement [S3].
- **Costing.** Recipes and costing and weekly food cost have no equivalent in Ordervane, and they are what an owner-operator buys for (P2) [S1].
- **Groups.** Ordervane has no central order guide or cross-location view [S1].

## Objections and responses

| Objection the customer raises | Response | Proof |
|---|---|---|
| "Ordervane is free." | It is free to you because suppliers pay for placement. Ask whether the suggested items come from your pars or from who paid to appear. | None |
| "My rep set us up on Ordervane." | That is your rep's distributor paying for your ordering. Tallyfold sends orders to the same distributor, by EDI or the Supplier hub, and adds the count and the par. | None |
| "We just need to send orders, not count." | Ask how often an item ran out last month. If the answer is more than once, the problem is how much is ordered, not how it is sent. | P1 |
| "Ordervane has inventory now." | It records what is on hand. It does not turn that into the order or tell you the food cost. Ask to see a count become an order in their demo. | None |

The objections are the ones recorded most often in losses to Ordervane [S6].

## Traps to set and avoid

- **Set:** ask how they decide quantities today and how often an item is 86'd.
- **Set:** ask the owner what food cost was last month and when they found out.
- **Avoid:** do not compete on catalog breadth or on time to first order; Ordervane is faster to start.
- **Avoid:** do not disparage the distributor relationship. The kitchen keeps its rep either way.

## Last verified

2026-08-20, Rafe Andrade, from Ordervane's public website, supplier page, and blog.

## Sources

- [S1] Ordervane product and catalog pages, read 2026-08-20. https://ordervane.example/product
- [S2] Ordervane home page, read 2026-08-20. https://ordervane.example
- [S3] Ordervane "For suppliers" page, read 2026-08-20. https://ordervane.example/suppliers
- [S4] Ordervane blog post announcing inventory, February 2026, read 2026-08-20. https://ordervane.example/blog/inventory
- [S5] Internal: competitor notes from sales engineering and product, including an Ordervane test account, dated 2026-08-28. `sales/competitor-notes-2026-08.md`
- [S6] Win and loss summary, October 2025 to September 2026, account names removed, dated 2026-09-30. `sales/win-loss-summary-2026-09.pdf`
