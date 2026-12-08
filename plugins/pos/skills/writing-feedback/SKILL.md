---
name: writing-feedback
description: Use when the owner corrects something Claude wrote, on requests like "/writing-feedback the lint paragraph", "this answer is too long", or when they paste their own rewrite of a passage. Turns one correction into a rule on the per-turn card, replacing or merging with the rule it overlaps, and a worked pair in the writing guide. Invoke explicitly as writing-feedback.
---

# Writing feedback

One correction becomes one rule on the per-turn card, so it binds from the next
message instead of decaying into memory.

## Steps

1. Locate the target: a file path, or the passage in this session the owner names.
2. Ask for the correction if it was not given. Either the issue they are seeing,
   or their rewrite. One question, then wait.
3. Write the rule as one line, under 25 words, in the card's imperative voice.
4. Read the whole card and find the rule it overlaps: same failure, same test,
   or a narrower or broader version of it. Then pick one:
   - replace the old line, when the new rule is the better test of the same failure
   - merge the two into one line, when each catches something the other misses
   - add a line only when no rule on the card covers the failure
5. Show the owner four things and stop:
   - the rule
   - the card line it replaces or merges with, or "new line" and why none fits
   - the target passage rewritten with the rule applied
   - the card diff, with the card's word count before and after
6. On approval, edit `System/writing-standard/card.md` and append the pair to
   `## Worked pairs` in `System/writing-standard/writing-guide.md`. Each pair
   carries the date, the passage Claude wrote, the owner's correction, the rule,
   and a one-line note on what the gap was. For customer-facing copy, follow the
   copy route under Routing instead.

## Rules are merged, not stacked

Every line on the card is read on every turn, so each added line makes every
earlier one a smaller share of what Claude reads. A correction usually sharpens
a rule already there; write it into that rule. The card stays at or under 600
words: when an addition would take it over, propose which line comes out, and
prefer a line the lint in the plugin's `style-guard.sh` hook already blocks.

## Routing

- The card if the failure happens in chat. Chat loads nothing else.
- The guide as well if the rule needs rationale or an example to apply. The gate
  loads the guide before a substantial file write, never before a chat answer.
- `System/copy-guide.md` instead of the writing guide when the correction is to
  customer-facing copy. Append the pair to its `# Worked pairs` section, and add
  a check to its "Before showing copy to the owner" list only when the
  correction names a test. Copy
  corrections never go on the per-turn card, which governs chat and documents.
- Never memory. A writing rule saved to memory is not re-read at the moment of
  writing, so it does not hold.

## Failure mode

Extracting a rule broader than the correction. "Be concise" is not a rule, since
it names no test. "Cut every sentence that does not change what the reader does
or decides" is, because it can be applied to a specific sentence and answered
yes or no.
