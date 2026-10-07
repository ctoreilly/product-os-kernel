# Platform overview

Status: reviewed 2026-09-30

Tallyfold is one web and mobile product for restaurant inventory and ordering, made of five modules [S2]. Counts records what is on the shelf, Ordering turns that count into an order per supplier, Recipes and costing prices each dish from current invoice costs, Supplier hub carries orders, confirmations, and invoices between the kitchen and its suppliers, and Group view lets a group's operations team set standards and compare locations. A customer's week runs count, order, receive, match the invoice, and review food cost, and each module feeds the next [S2, S3]. Tallyfold deliberately does not take payments, run a POS, schedule staff, or handle bar inventory by bottle weight [S1].

## How the parts fit

A count in Counts sets on-hand quantity for every item. Ordering subtracts on-hand from par, rounds to each supplier's pack size, and builds one draft order per supplier. Sent orders go through the Supplier hub (or EDI, or email as a PDF), and the supplier's confirmation, substitutions, and invoice come back the same way. Invoice match updates each item's last price paid, which reprices every recipe in Recipes and costing. POS sales import supplies what sold, which, set against counts, gives theoretical and actual usage and the variance between them. Suggested pars use the same sales and usage history to recalculate pars weekly. Group view reads all of this across locations and pushes central order guides down to each kitchen [S1, S3].

## Counts

### What it does

Lets kitchen staff count stock on a phone or tablet, walking each storage area in the order the shelves are laid out. Records items 86'd during service [S1].

### Key capabilities

- Count sheets per count area (walk-in, freezer, dry store, line), ordered to match the shelves [S1].
- Full counts and spot counts of selected items [S1].
- Counting by case, pack, and each, converted to the item's base unit [S1].
- Offline counting with sync when the device reconnects [S1].
- Two people counting different areas at once, merged into one count [S1].
- One-tap 86 log during service [S1].

### Limits

- No barcode or scale input; quantities are typed or stepped [S1].
- No bottle weighing for liquor [S1].
- A count is a point in time. Tallyfold does not track stock continuously between counts, and customers who expect perpetual inventory are often disappointed [S1].

### Help center

- `/counts/setting-up-count-areas`
- `/counts/counting-offline`
- `/counts/logging-an-86`

## Ordering

### What it does

Turns the latest count into a suggested order for each supplier, which the kitchen manager adjusts and sends [S1].

### Key capabilities

- Order guides per supplier, with pack sizes, cut-off times, and order minimums [S1].
- Suggested quantities from par minus on-hand [S1].
- Suggested pars (Kitchen and Group editions): pars recalculated weekly from POS sales, recipe usage, and the 86 log, each change accepted or overridden by the kitchen manager [S1].
- Sending by Supplier hub, EDI, or PDF by email [S1].
- Receiving against the order, line by line, with shorts and substitutions recorded [S1].

### Limits

- Suggested pars need at least eight weeks of POS sales and recipe cards for the items they cover; without recipes, they fall back to count history alone [S1].
- No automatic sending. A person always reviews and sends each order [S1].
- Does not compare prices across suppliers or recommend a cheaper supplier [S1].

### Help center

- `/ordering/building-an-order-guide`
- `/ordering/suggested-pars-how-they-are-calculated`
- `/ordering/receiving-a-delivery`

## Recipes and costing

### What it does

Holds recipe cards for menu items and prep items, priced from the last price paid for each ingredient, and reports plate cost, food cost percentage, and variance [S1].

### Key capabilities

- Recipe cards with prep items nested inside menu items [S1].
- Plate cost updated whenever an invoice changes an ingredient's price [S1].
- Theoretical versus actual usage and variance by item, weekly [S1].
- Food cost percentage per location per week, from counts, purchases, and POS sales [S1].

### Limits

- Theoretical usage needs POS sales import; without it, only actual usage is shown [S1].
- Yield and trim are set per ingredient by the customer; Tallyfold does not supply yield data [S1].
- Not a menu engineering tool. It does not recommend prices [S1].

### Help center

- `/recipes/building-a-recipe-card`
- `/recipes/reading-the-variance-report`

## Supplier hub

### What it does

A free portal where suppliers receive orders, confirm lines, propose substitutions, and send invoices to their Tallyfold customers [S1].

### Key capabilities

- Order confirmation with shorts and substitutions before delivery [S1].
- Invoice upload or EDI invoices, matched line by line to the order (invoice match, Kitchen and Group editions) [S1].
- Price change flags against the last price paid, at a threshold the customer sets [S1].
- Supplier catalog updates for pack size and price [S1].

### Limits

- A supplier who will not join the hub still receives orders by email PDF, but nothing comes back electronically [S1].
- Tallyfold does not process payments to suppliers [S1].
- Invoice match reads EDI and structured PDFs; photographed paper invoices need manual entry [S1].

### Help center

- `/supplier-hub/inviting-a-supplier`
- `/supplier-hub/how-invoice-match-works`

## Group view

### What it does

Gives a group's operations team one weekly view of every location and lets it publish central order guides that each kitchen orders from [S1].

### Key capabilities

- Food cost, variance, and 86 log by location, weekly [S1].
- Central order guides with items a kitchen may or may not change [S1].
- Transfers between locations recorded at cost (beta until October 2026) [S1].
- Roles that limit a kitchen manager to their own location [S1].

### Limits

- Group edition only, minimum five locations [S1].
- No commissary production planning or central warehouse stock [S1].
- No franchise royalty or franchisee reporting [S1].

### Help center

- `/group-view/publishing-a-central-order-guide`
- `/group-view/transfers-between-locations`

## Integrations

- **POS sales, inbound.** Direct connectors to six POS systems pull item-level sales nightly; any other POS can send a nightly CSV in Tallyfold's template [S1, S2].
- **Suppliers, both ways.** EDI orders out and invoices in with 14 distributors; every other supplier through the Supplier hub or email [S1, S2].
- **Accounting, outbound.** Purchases and inventory value export to two accounting packages by connector and to any other as a general ledger CSV [S1, S2].
- **API.** A read-only REST API for counts, orders, and recipe costs on the Group edition [S1, S2].

## Editions and packaging

| Capability | Essentials, $149 | Kitchen, $229 | Group, $289 |
|---|---|---|---|
| Counts, Ordering, Supplier hub | Yes | Yes | Yes |
| Recipes and costing, invoice match, POS sales import, suggested pars | No | Yes | Yes |
| Group view, central order guides, transfers, API | No | No | Yes, minimum 5 locations |

Prices are per live location per month, billed annually [S2].

## Sources

- [S1] Tallyfold help center, read 2026-09-28. https://help.tallyfold.example
- [S2] Tallyfold website: product and pricing pages, read 2026-09-14. https://tallyfold.example/product, https://tallyfold.example/pricing
- [S3] Product demo script, Q3 2026, dated 2026-07-08. `sales/demo-script-2026-q3.pdf`
