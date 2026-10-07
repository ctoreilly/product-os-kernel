# Opportunity Solution Tree

> **What this is:** A living Opportunity Solution Tree following Teresa Torres' Continuous Discovery framework. This document visualizes the path from a desired outcome to validated solutions, grounded in customer evidence. Update it after every discovery cycle: interviews, test results, new synthesis.
>
> **Where it lives:** `PM/osts/reduce-stockouts.md`, registered in `PM/osts/CLAUDE.md`. Referenced by the `suggested-pars` project through `ost_ref` in its STATE.md.
>
> **How to read it:** Start with the Outcome (the "why"), then the User's World (the "who"). Scan the Tree Structure for the landscape of user problems. The Target Opportunity is where active work is focused. Solutions and assumption tests live below the target.
>
> **Writing principle:** Everything here is written from the user's perspective. If a sentence wouldn't make sense to the person it's about, it needs rewriting.
>
> **Workflow:** `PM/workflows/insights-to-ost.md`

---

## Outcome: Kitchens have what they need when service starts

**User in Focus:** Kitchen managers at independent restaurants and groups of 2 to 30 locations, who count stock and place orders with three to eight suppliers each week.

**Core User Need:** "I need to know that what I ordered on Monday gets me through Saturday night without running out of anything that matters."

**Strategic Theme Alignment:** H2 2026 objective "Kitchens run out less during service" and the strategic bet "Pars that follow sales" in `Context/company/strategy.md`. Key result: items 86'd per location per week, from 2.6 to 2.0 at locations using suggested pars.

**Date Generated:** 2026-05-12 (last updated 2026-09-29)

---

## The User's World

**Who they are:** A kitchen manager or head chef who came up on the line and still works it most nights. They know the walk-in by heart but have never been taught to set a par; they inherited most of the ones they use.

**What pressures they face:** Supplier cut-offs on different days, a menu that changes with the season, staff who quit mid-week, and an owner watching food cost. Over-ordering wastes money the owner will see; under-ordering runs out in front of guests, which everyone sees.

**What success looks like to them:** "A Saturday where nobody comes to the pass and tells me we're out." Counting and ordering done on Monday in under two hours, and not thinking about it again until the next count.

**What keeps them up at night:** Running out of a signature dish on the busiest night and hearing about it from the owner the next morning, or from a review. Being blamed for a food cost jump they cannot explain.

---

## Tree Structure

Evidence for every node: 24 discovery interviews in July and August 2026 (14 kitchen managers, 6 owner-operators, 4 group operations directors), product data on 4,420 weekly active ordering locations at 2026-09-01, and the four-location suggested pars pilot from June to August 2026.

```
OUTCOME: Kitchens have what they need when service starts
├── OPPORTUNITY 1: Kitchen managers skip the count on busy weeks and guess the order
│   ├── Solution 1.1: A count that fits between lunch and dinner through a 20-item spot count
│   └── Solution 1.2: A good-enough order without a count through last-week-plus-sales estimates
│
├── 🎯 OPPORTUNITY 2: Kitchen managers order to pars that stopped fitting the menu months ago
│   ├── Solution 2.1: Pars that keep up with what sells through weekly suggested pars
│   ├── Solution 2.2: Pars that catch up with a menu change through a par check when a dish changes
│   ├── Solution 2.3: Pars that learn from a bad night through an 86 that prompts a par increase
│   └── Solution 2.4: Pars for each season through switchable par sets
│
├── OPPORTUNITY 3: Kitchen managers find out a delivery is short only when the truck arrives
│   ├── Solution 3.1: Time to reorder through supplier confirmation the day before
│   └── Solution 3.2: A backup plan through a second-supplier suggestion on a short line
│
├── OPPORTUNITY 4: Kitchen managers can't see that a sister location has what they've run out of
│   └── Solution 4.1: Borrowing instead of running out through a "who has it" lookup and transfer
│
└── OPPORTUNITY 5: Owners hear about items 86'd only after service, so the pattern never gets fixed
    └── Solution 5.1: Seeing repeat outs through a weekly 86 summary by item
```

---

## Detailed Breakdown

### Opportunity 1: Kitchen managers skip the count on busy weeks and guess the order

**The User's Experience:**
> "If we did 300 covers Friday and Saturday, nobody's counting Sunday night. I just order what I ordered last week and add a bit."
> - Kitchen manager, three-location full-service group (discovery interview, 2026-07)

**What this costs the user:**
- **Time:** None saved in the end; the guessed order is corrected with midweek top-up orders.
- **Credibility:** Running out after a guessed order is hard to defend to the owner.
- **Stress:** The guess is made tired, late on Sunday.
- **Outcome:** 1,890 of 6,310 live locations did not order from a count in the week ending 2026-09-27.

**Frequency:** 11 of 14 kitchen managers interviewed skipped at least one full count in the previous month.

**Which users feel this most:**
- [x] Kitchen manager: they do the count and own the guess.
- [ ] Owner-operator: sees the top-up orders and the waste later.

**Solutions:**

| Solution | User Benefit | How It Helps | User Impact |
|----------|--------------|--------------|-------------|
| 1.1 Spot count | A count that fits a busy week | Count the 20 items that drive 70% of spend in 15 minutes | Med |
| 1.2 Estimated order | An order that is better than a guess | Last week's order adjusted by this week's sales | Low |

**User Validation Question:** "Think about the last week you didn't do a full count. How did you decide what to order?"

### Opportunity 2: Kitchen managers order to pars that stopped fitting the menu months ago

**The User's Experience:**
> "The pars are whatever the last chef left. I know the short rib one is wrong because we run out every Saturday, but I haven't had time to work out what it should be."
> - Kitchen manager, five-location fast-casual group (discovery interview, 2026-07)

> "I'd change the pars if something told me which ones were off. I'm not going to go through 180 items."
> - Voice of the kitchen manager (synthetic, from 9 interviews with the same theme)

**What this costs the user:**
- **Time:** Midweek emergency orders and runs to a cash-and-carry; 8 of 14 kitchen managers made one in the previous month.
- **Credibility:** The same item runs out on the same night every week, which looks like carelessness.
- **Stress:** They know which pars are wrong but not what they should be.
- **Outcome:** Over-ordering on slow items and running out on fast ones at the same time.

**Frequency:** 17 of 24 interviewees said pars were set at onboarding or by a previous chef and not revisited. In product data, 2,696 of 4,420 ordering locations (61%) had not edited a par in 180 days.

**Which users feel this most:**
- [x] Kitchen manager: orders to the par every week and runs out in front of the team.
- [x] Group operations director: sees the same item 86'd at several locations.

**Solutions:**

| Solution | User Benefit | How It Helps | User Impact |
|----------|--------------|--------------|-------------|
| 2.1 Suggested pars | Pars that keep up with what sells | Each par recalculated weekly from POS sales and recipe usage; the kitchen manager accepts or overrides | High |
| 2.2 Par check on menu change | Pars that catch up with a menu change | When a recipe card changes, list the pars it affects | Med |
| 2.3 86 prompts a par | Pars that learn from a bad night | An item 86'd twice in a week prompts a par increase | Med |
| 2.4 Seasonal par sets | Pars for each season | Switch the whole set between summer and winter | Low |

**User Validation Question:** "Which of your pars do you know are wrong right now, and what stops you changing them?"

### Opportunity 3: Kitchen managers find out a delivery is short only when the truck arrives

**The User's Experience:**
> "The invoice says two cases of cream, the truck has one, and it's 3pm. What am I supposed to do with that?"
> - Kitchen manager, two-location bakery-cafe (discovery interview, 2026-08)

**What this costs the user:**
- **Time:** A run to a cash-and-carry or a call to a second supplier during prep.
- **Credibility:** The menu changes on the fly.
- **Stress:** The problem arrives when there is no time to fix it.
- **Outcome:** Orders sent by email averaged 1.7 short lines per delivery in Q2 2026, against 0.4 for orders confirmed in the Supplier hub.

**Frequency:** 9 of 14 kitchen managers had a short delivery cause an item to be 86'd in the previous month.

**Which users feel this most:**
- [x] Kitchen manager: receives the delivery.

**Solutions:**

| Solution | User Benefit | How It Helps | User Impact |
|----------|--------------|--------------|-------------|
| 3.1 Supplier confirmation | Time to reorder | The supplier confirms or shorts each line the day before | High |
| 3.2 Second-supplier suggestion | A backup plan | A shorted line suggests the same item from another supplier in the order guide | Med |

**User Validation Question:** "When did you last find out about a short at the back door, and what did you do about it?"

Opportunities 4 and 5 are mapped but not broken down: 4 came from all 4 group directors and only 3 of 14 kitchen managers, and 5 from 5 of 6 owner-operators, and both depend on the 86 log being used reliably, which Solution 2.3 tests first.

---

## User Impact Summary

| Opportunity | What Users Said | Best Solution for User | Expected User Outcome |
|-------------|-----------------|------------------------|----------------------|
| 1. Skipped counts | "Nobody's counting Sunday night." | 1.1 Spot count | An order based on a count even on a busy week |
| 2. Stale pars | "The pars are whatever the last chef left." | 2.1 Suggested pars | Fewer items 86'd on the highest-volume items |
| 3. Shorts at the back door | "It's 3pm. What am I supposed to do with that?" | 3.1 Supplier confirmation | A day's warning to reorder |
| 4. Stock at a sister location | "Two miles away they had six cases." | 4.1 "Who has it" lookup | Borrow instead of running out |
| 5. Outs found after service | "I hear about it the next morning." | 5.1 Weekly 86 summary | Repeat outs fixed at the par |

---

## Target Opportunity

**Selected:** Kitchen managers order to pars that stopped fitting the menu months ago.

**Rationale:** It is the most widespread cause of running out we found (17 of 24 interviews, 61% of ordering locations), it sits upstream of opportunities 1 and 5, and it is the one we can change without waiting on suppliers, unlike opportunity 3. It moves to Validated only after the rollout to 1,200 locations meets the acceptance threshold below.

**Status:** Testing assumptions

### Assessment (at time of selection, 2026-07-02)

| Factor | Score | Notes |
|--------|-------|-------|
| Opportunity sizing | H | 2,696 of 4,420 ordering locations with no par edit in 180 days; affects every edition |
| Market factors | H | Neither Tillberry's add-on nor Ordervane recalculates pars; a visible difference in a demo |
| Company factors | H | Directly serves the H2 objective and the "pars that follow sales" bet |
| Customer factors | H | High importance (running out is the most-cited pain) and low satisfaction (pars are set once and left) |

---

## Solutions

| # | Solution | Status | Notes |
|---|----------|--------|-------|
| 1 | Pars that keep up with what sells (weekly suggested pars) | testing | Pilot validated desirability; rollout to 1,200 locations under way, 310 live at 2026-09-30 |
| 2 | Pars that catch up with a menu change (par check when a dish changes) | brainstormed | Depends on recipe cards being kept current, true for about half of Kitchen-edition locations |
| 3 | Pars that learn from a bad night (an 86 prompts a par increase) | testing | Blocked on whether staff log 86s reliably |
| 4 | Pars for each season (switchable par sets) | invalidated | 3 of 8 kitchen managers in a concept test said they would maintain two sets; solution 1 already follows the season |

---

## Assumption Map

| Solution | Assumption | Category | Risk | Test method | Result |
|----------|------------|----------|------|-------------|--------|
| 1 | Kitchen managers trust a calculated par enough to accept it | Desirability | High | Four-location pilot, acceptance rate over 12 weeks | Validated: 412 of 580 suggestions accepted (71%) |
| 1 | Accepted suggestions cut stockouts without shifting the cost into over-ordering | Viability | High | Pilot, items 86'd and purchases on the 20 highest-volume items | Validated: 86'd fell from 9 to 3 a week per location; purchases of those items rose 2% against sales up 3% |
| 1 | Kitchen managers review suggestions every week without a reminder | Usability | Med | Pilot, weekly review rate | Invalidated: 2 of 4 locations stopped reviewing in weeks 5 to 8 |
| 1 | Eight weeks of POS sales is enough history for a stable par | Feasibility | Med | Backtest on 60 locations, suggested against actual usage | Pending |
| 3 | Kitchen staff log an item 86'd during service, not afterwards | Usability | High | 86 log entries timestamped during service, 40 locations | Pending |

---

## Learning Log

| Date | What we tested | How | What we learned | Decision | Next action |
|------|---------------|-----|-----------------|----------|-------------|
| 2026-07-02 | Whether stale pars are common enough to target | Par edit history across 4,420 ordering locations, plus 24 interviews | 61% of locations had not edited a par in 180 days; 17 of 24 interviewees described inherited pars | Shift: target moved from opportunity 1 to opportunity 2 | Select opportunity 2 and start the pilot write-up |
| 2026-08-04 | Kitchen managers review suggestions weekly unprompted | Pilot review rate, weeks 1 to 8 | Review dropped at 2 of 4 locations after week 4, each during a menu change | Pivot: add a Monday prompt after the count | Prompt shipped to the pilot on 2026-08-11; review recovered at both locations |
| 2026-08-29 | Seasonal par sets are wanted | Concept test with 8 kitchen managers | 3 of 8 would keep two sets; 6 of 8 preferred pars that adjust themselves | Reframe: drop solution 4 | Fold seasonality into solution 1's calculation |
| 2026-09-01 | Suggested pars cut stockouts without over-ordering | Pilot results, June to August | 9 to 3 items 86'd a week per location; acceptance 71% | Pursue: roll out to Kitchen and Group editions | Rollout target 1,200 locations by 2026-12-31 |

---

## Change History

| Date | Change | Reason |
|------|--------|--------|
| 2026-05-12 | Created initial tree from discovery synthesis | Bootstrap |
| 2026-07-02 | Target moved from opportunity 1 to opportunity 2 | Par edit data showed stale pars upstream of skipped counts |
| 2026-08-29 | Solution 2.4 marked invalidated | Concept test, 3 of 8 |
| 2026-09-29 | Added opportunity 5 from owner-operator interviews | 5 of 6 owners heard about outs only after service |

---

## Next Steps: User Validation

1. "Walk me through the last time something ran out during service. When did you find out, and what happened next?"
2. "Which of your pars do you know are wrong right now, and what stops you changing them?"
3. "When you're not sure how much to order, what do you do instead?"
4. "If your pars were right, what would be different about your Saturday night?"
5. "If Tallyfold suggested a new par, what would you need to see before you accepted it?"

---

*This is a living document. The tree is always growing. Update after every discovery cycle.*
