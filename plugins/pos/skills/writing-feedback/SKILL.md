---
name: writing-feedback
description: Use when the owner corrects something Claude wrote, on requests like "/writing-feedback the lint paragraph", "this answer is too long", or when they paste their own rewrite of a passage. Turns one correction into a rule on the per-turn card and a worked pair in the writing guide. Invoke explicitly as writing-feedback.
---

# Writing feedback

One correction becomes one rule on the per-turn card, so it binds from the next
message instead of decaying into memory.

## Steps

1. Locate the target: a file path, or the passage in this session the owner names.
2. Ask for the correction if it was not given. Either the issue they are seeing,
   or their rewrite. One question, then wait.
3. Write the rule as one line, under 25 words, in the card's imperative voice.
4. Show the owner three things and stop:
   - the rule
   - the target passage rewritten with the rule applied
   - the card diff
5. On approval, edit `System/writing-standard/card.md` and append the pair to
   `## Worked pairs` in `System/writing-standard/writing-guide.md`. Each pair
   carries the date, the passage Claude wrote, the owner's correction, the rule,
   and a one-line note on what the gap was.

## Rules are added, never traded

The card is injected on every turn, and a few hundred tokens per turn is small
against a session's budget, so card space is not scarce and nothing comes out
to make room. Raise dilution only when a rule on the card visibly stops firing,
and say which one.

## Routing

- The card if the failure happens in chat. Chat loads nothing else.
- The guide as well if the rule needs rationale or an example to apply. The gate
  loads the guide before a substantial file write, never before a chat answer.
- Never memory. A writing rule saved to memory is not re-read at the moment of
  writing, so it does not hold.

## Failure mode

Extracting a rule broader than the correction. "Be concise" is not a rule, since
it names no test. "Cut every sentence that does not change what the reader does
or decides" is, because it can be applied to a specific sentence and answered
yes or no.
