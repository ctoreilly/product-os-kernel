---
name: call-summary
description: Use after a call-sync transcript pull (Fathom or Gong), or on requests like "summarise this call," "write up the call with <account>," or "what did we learn from the call with <account>." Produces one scrubbed, structured summary per call at a fixed path and format, so later synthesis can read many of these together. Invoke explicitly as call-summary; auto-invocation is about 70% reliable.
---

# Call summary

One call, one summary, in a fixed format, so a synthesis pass can read many of these later without re-deriving structure from prose each time.

## Inputs

- A transcript: a path under `$POS_DATA/corpora/fathom/` or `$POS_DATA/corpora/gong/` (the call-sync module writes there; `POS_DATA` defaults to `~/POS-Data`), or a transcript pasted directly into the conversation.
- The account the call belongs to.

If neither a path nor a pasted transcript is available, ask; don't summarise from memory of an earlier read.

## Output path

`$POS_DATA/accounts/call-summaries/<yyyy-mm-dd>-<account-slug>-<call-type>.md`

The date is the call date, not today's. `call-type` is a short lowercase word: `discovery`, `demo`, `renewal`, `scoping`, `check-in`, or another that fits. Slug the account the way the rest of the workspace does: lowercase, hyphens, no punctuation.

The summary lives in the data store, never in the repo, because it carries customer content.

## Format

YAML frontmatter, then six sections, in this order.

```yaml
---
date: <yyyy-mm-dd>
account: <account name>
call_type: discovery
source: <POS_DATA path or call id>
participants: [<role>, <role, company>]
skill: call-summary
---
```

- **Purpose**: why the call happened, one or two sentences.
- **What we learned**: the substance, as findings, not a transcript recap.
- **Needs and problems**: one item per need, each with a short quote attributed by role ("the Head of Operations said..."), not by name.
- **Objections and risks**: anything working against the deal or the relationship, quoted the same way.
- **Commitments and next steps**: what either side agreed to do, with a date if one was given.
- **Evidence**: the `POS_DATA` path and the timestamp each quote above came from, so a claim can be checked against the source.

## Scrubbing rules, applied while writing

- No email addresses anywhere in the file, including inside a quote. Paraphrase around one if the content matters.
- No phone numbers.
- Participants appear by role and company (`VP of Operations`, `Program Lead at <account>`), never by name, unless the user asks for names in this instance.
- Company names are fine; they aren't personal data.
- Who counts as internal comes from `company.internal_email_domains` in `pos.config.json`; everyone else on the call is the customer side.
- The starter's pre-commit guard refuses a file carrying a real external address, so a leaked one blocks the commit rather than shipping. Catch it here first.

## Length

About 400 words per summary. This is a scrubbed extract for synthesis, not a transcript. A call that covered several distinct topics still gets one tight summary; a second call gets a second file.

## What to hand back

The output path, and one line naming which section came back thin or empty, since that's usually the call not covering that ground rather than a missed extraction.
