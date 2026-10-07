# Backlog taxonomy

**Version:** 1.2, 2026-08-18 (1.1 merged `Unit conversion` into `Count setup`; 1.2 split `Supplier problems` into `Delivery checking` and `Price tracking`)
**Tags:** 20
**Scope:** every idea in the Tallyfold product feedback backlog (project key `TF`), and themes extracted from customer and prospect calls by the `call-summary` skill
**Owner:** Maren Kettleby approves any change to the tag list; Dev Okafor runs the retest

## How classification works

Every request is classified on two dimensions, plus one exclusion rule.

1. **Problem tags (required).** One to three tags per request, never more than three. A tag names the problem the user is trying to solve, not the feature they asked for. A request for "a CSV export of shift swaps" is about getting data into another tool, so it is tagged for that problem, not for "CSV". When a request spans several problems, apply each relevant tag up to three. When two tags compete, choose the one whose definition most precisely matches the core pain.
2. **Product area (tracked alongside, not instead).** The part of the product the request touches. It is a separate field because the same problem shows up in several areas, and reading problems across areas is the point of the taxonomy. The skill records it where the input has it and does not infer it as a substitute for a problem tag.
3. **Exclusion rule.** A request whose status means it has been absorbed into another request is not tagged; its parent is. Name that status in "Input columns" below.

Tags are grouped into families. A family is a heading for reading and reporting; requests are tagged with tags, never with a family name.

## Input columns

| Field | Column name in your export |
|---|---|
| Issue key | `Issue key` |
| Summary | `Summary` |
| Description | `Description` |
| Status or phase | `Status` |
| Excluded status value | `Merged` |
| Product area | `Module` |

## Tag index

| Tag | Family |
|---|---|
| Count accuracy | Counting stock |
| Count setup | Counting stock |
| Count speed | Counting stock |
| Cross-location visibility | Running several locations |
| Data export | Access and data |
| Delivery checking | Working with suppliers |
| Food cost reporting | Knowing what things cost |
| Offline and device use | Access and data |
| Order building | Deciding what to order |
| Par setting | Deciding what to order |
| Permissions and roles | Access and data |
| POS and accounting connections | Access and data |
| Price tracking | Working with suppliers |
| Recipe costing | Knowing what things cost |
| Standardising locations | Running several locations |
| Stockout visibility | Deciding what to order |
| Supplier catalog | Working with suppliers |
| Supplier communication | Working with suppliers |
| Transfers between locations | Running several locations |
| Waste tracking | Knowing what things cost |

## Counting stock

Problems in knowing what is on the shelf.

### Count speed

- **Definition:** The count takes too long for the person doing it, so it gets rushed or skipped.
- **Applies when:** The request is about time or effort to complete a count that is already set up correctly.
- **Not when:** The count is slow because sheets or units are wrong; that is `Count setup`.
- **Example requests:** TF-1482, TF-1557
- **Common product areas:** Counts

### Count accuracy

- **Definition:** The counted quantity is wrong or cannot be trusted, through mistakes, double counting, or unclear units.
- **Applies when:** The user doubts the number a count produced.
- **Not when:** The number is right but the order built from it is wrong; that is `Order building`.
- **Example requests:** TF-1390, TF-1611
- **Common product areas:** Counts

### Count setup

- **Definition:** Count sheets, count areas, or units of measure do not match how the kitchen stores and buys stock.
- **Applies when:** The request is about arranging, renaming, or converting before counting starts.
- **Not when:** Setup is fine and the counting itself is slow; that is `Count speed`.
- **Example requests:** TF-1203, TF-1588
- **Common product areas:** Counts, Ordering

## Deciding what to order

Problems in turning what is on hand into the right order.

### Par setting

- **Definition:** The kitchen cannot set or keep pars that fit current sales, menu, and season.
- **Applies when:** The request is about how much the kitchen should hold, including seasonal or day-of-week pars.
- **Not when:** The par is right but the order quantity is rounded or split wrongly; that is `Order building`.
- **Example requests:** TF-1644, TF-1702
- **Common product areas:** Ordering

### Order building

- **Definition:** Turning on-hand and par into an order per supplier takes too much manual adjustment.
- **Applies when:** The request is about the suggested order itself: rounding, minimums, cut-offs, splitting across suppliers.
- **Not when:** The issue is getting the finished order to the supplier; that is `Supplier communication`.
- **Example requests:** TF-1418, TF-1663
- **Common product areas:** Ordering

### Stockout visibility

- **Definition:** Nobody outside the line knows an item ran out, or which items run out repeatedly.
- **Applies when:** The request is about recording, alerting on, or reporting items 86'd.
- **Not when:** The user wants to prevent the stockout through better pars; that is `Par setting`.
- **Example requests:** TF-1521, TF-1690
- **Common product areas:** Counts, Group view

## Working with suppliers

Problems between the kitchen and the people it buys from.

### Supplier communication

- **Definition:** Orders, confirmations, and changes do not reach the supplier or come back from them reliably.
- **Applies when:** The request is about sending orders or receiving confirmations and substitutions.
- **Not when:** The problem is found at the back door on delivery; that is `Delivery checking`.
- **Example requests:** TF-1307, TF-1599
- **Common product areas:** Supplier hub, Ordering

### Delivery checking

- **Definition:** Shorts, substitutions, and damaged goods are not caught or recorded when the delivery arrives.
- **Applies when:** The request is about receiving against the order.
- **Not when:** The issue is the price on the invoice; that is `Price tracking`.
- **Example requests:** TF-1455, TF-1620
- **Common product areas:** Ordering, Supplier hub

### Price tracking

- **Definition:** Price changes from suppliers go unnoticed or cannot be checked against what was agreed.
- **Applies when:** The request is about invoice prices, price history, or price change alerts.
- **Not when:** The user wants a dish's cost to update; that is `Recipe costing`.
- **Example requests:** TF-1512, TF-1688
- **Common product areas:** Supplier hub

### Supplier catalog

- **Definition:** Supplier items, pack sizes, or codes in Tallyfold are missing or out of date.
- **Applies when:** The request is about the supplier's item data rather than the kitchen's own setup.
- **Not when:** The kitchen's own units do not match; that is `Count setup`.
- **Example requests:** TF-1366, TF-1571
- **Common product areas:** Supplier hub, Ordering

## Knowing what things cost

Problems in seeing cost per dish and per week.

### Recipe costing

- **Definition:** The cost of a dish or prep item is wrong, out of date, or hard to build.
- **Applies when:** The request is about recipe cards, yields, or plate cost.
- **Not when:** The user wants a period total; that is `Food cost reporting`.
- **Example requests:** TF-1289, TF-1640
- **Common product areas:** Recipes and costing

### Food cost reporting

- **Definition:** The owner cannot see food cost or variance for a period in a form they can act on.
- **Applies when:** The request is about weekly or monthly food cost, variance reports, or comparisons over time.
- **Not when:** The comparison is across locations; that is `Cross-location visibility`.
- **Example requests:** TF-1433, TF-1675
- **Common product areas:** Recipes and costing

### Waste tracking

- **Definition:** Food thrown out is not recorded, so it hides inside variance.
- **Applies when:** The request is about logging waste, spoilage, or staff meals.
- **Not when:** The user wants variance explained in general; that is `Food cost reporting`.
- **Example requests:** TF-1398, TF-1652
- **Common product areas:** Counts, Recipes and costing

## Running several locations

Problems that exist only when a business has more than one kitchen.

### Cross-location visibility

- **Definition:** The operations team cannot compare locations on cost, stock, or stockouts.
- **Applies when:** The request asks to see or rank locations side by side.
- **Not when:** The user wants to change what locations do; that is `Standardising locations`.
- **Example requests:** TF-1601, TF-1697
- **Common product areas:** Group view

### Standardising locations

- **Definition:** The group cannot make every kitchen order, count, or cost the same way.
- **Applies when:** The request is about central order guides, shared recipes, or rules pushed to locations.
- **Not when:** The request only reads data across locations; that is `Cross-location visibility`.
- **Example requests:** TF-1586, TF-1704
- **Common product areas:** Group view, Ordering

### Transfers between locations

- **Definition:** Stock moved between locations is not recorded, which distorts both locations' food cost.
- **Applies when:** The request is about moving stock and its cost between sites.
- **Not when:** The stock moves from a supplier; that is `Delivery checking`.
- **Example requests:** TF-1549, TF-1683
- **Common product areas:** Group view

## Access and data

Problems getting into Tallyfold and getting data out of it.

### Permissions and roles

- **Definition:** The wrong people can see or change things, or the right people cannot.
- **Applies when:** The request is about who can count, order, approve, or see costs.
- **Not when:** The user cannot reach the app at all because of the device; that is `Offline and device use`.
- **Example requests:** TF-1342, TF-1617
- **Common product areas:** All

### Data export

- **Definition:** The user needs Tallyfold data in another tool and cannot get it there in a usable form.
- **Applies when:** The request asks for an export, a report download, or API access.
- **Not when:** A standing connection to a named system is wanted; that is `POS and accounting connections`.
- **Example requests:** TF-1377, TF-1659
- **Common product areas:** All

### POS and accounting connections

- **Definition:** Sales do not arrive from the POS, or purchases do not reach accounting, without manual work.
- **Applies when:** The request is about a connector, its reliability, or a system it does not cover.
- **Not when:** A one-off file is enough; that is `Data export`.
- **Example requests:** TF-1324, TF-1631
- **Common product areas:** Integrations

### Offline and device use

- **Definition:** The kitchen cannot use Tallyfold on the device or connection it has.
- **Applies when:** The request is about offline use, sync, screen size, or gloves and wet hands.
- **Not when:** The device works and the count is still slow; that is `Count speed`.
- **Example requests:** TF-1411, TF-1593
- **Common product areas:** Counts, Ordering

## Defining your own tags

A good taxonomy comes from your backlog, not from a product map. Build it this way:

1. **Sample.** Take 100 to 300 recent requests across all product areas. Fewer than 100 misses the long tail; a sample from one area produces area-shaped tags.
2. **Name the problem in each.** For each request, write one line naming the problem behind it, in the user's terms. Ignore the solution requested.
3. **Cluster.** Group lines that name the same problem. Each cluster is a candidate tag. Name it as a short noun phrase for the problem space (`Schedule conflicts`, `Data export`), never as a feature or a screen.
4. **Size the list.** Aim for 20 to 40 tags. Under 20 and tags are too broad to tell you anything; over 40 and two people will tag the same request differently. Merge any tag with fewer than three requests into its nearest neighbour, and split any tag holding more than a tenth of the sample.
5. **Group into families.** Five to nine families, each a stage of the user's work or a kind of need.
6. **Write the definitions.** Every tag gets all five fields above. "Not when" is the field that keeps tags apart; write it for every pair that gets confused.
7. **Test.** Have Claude tag 30 requests that were not in the sample, and tag the same 30 yourself. Where you disagree, the definition is unclear: fix it and retest. Ship when you agree on at least 25 of 30.
8. **Version it.** Change the version and date on every change to the tag list. Renaming or merging a tag means retagging the requests that carry it, or noting in the version line which tags were merged into which.

Tallyfold's list was built from 240 requests between 2025-09 and 2026-03 and passed the test at 27 of 30 on version 1.2.
