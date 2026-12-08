---
name: meeting-asks
description: Use on a meeting transcript where someone spoke to the AI, by name, by a wake word the team set in pos.config.json, or by giving it a direct instruction, or when asked "what did we ask the AI to do?" Finds every ask, drafts the work, and presents all of it for approval before acting. Not for summarising a call, which is call-summary. Invoke explicitly as /pos:meeting-asks; auto-invocation is about 70% reliable.
---

# Meeting asks

Some teams talk to the AI during a meeting: they say its name or a wake word they agreed on, then give it a direct instruction to act on, such as drafting, building, adding, updating, or looking something up. The job is to find every one, work out exactly what was asked, draft the result, and hold everything for the owner's approval before anything is written.

## When to use

- Someone in a meeting transcript, meeting-notes export, or call notes spoke to the AI, by name, by wake word, or by direct instruction.
- A transcript being summarised with `call-summary` turns out to contain an ask to the AI.
- The owner asks "did anyone ask the AI for something?" or "what did we ask the AI to do?"

## Wake words

Read `meeting_wake_words` from `pos.config.json` at the repo root: the phrases this team says to address the AI. Tallyfold's product team, the fictional company in the plugin's examples, would set `"meeting_wake_words": ["hey tally"]`. The list may be empty; the AI's own name and direct instructions still count. If the owner names a wake word the list doesn't hold, offer to add it.

## What counts as an ask

Look for:

- A wake word from the list, including transcription variants. For "hey tally" those could be "hey Tally", "hey tali", "hate tally", or "hey Talley". Read the context to decide whether a garbled phrase is really the wake word.
- The AI's name, "Claude", and its common mistranscriptions, such as "Clyde", "cloud", or "quad", when the speaker is clearly addressing the AI with a request.
- Any other direct instruction to the AI mid-meeting, even without a name or wake word. At Tallyfold that might be "add a user problem to the reduce-stockouts tree for kitchen managers who count on paper", "I've got the flow called out, go build it", or "have the AI draft the release note".

Do not count these:

- Jokes or references to the wake word that make no request.
- Discussion about the AI that is not directed at it.

List these separately as near-misses so the owner can overrule you.

## Workflow

### 1. Read the whole transcript first

Use targeted reads, or an index if the file is large. Do not stop at the first hit. A later ask can change, cancel, or build on an earlier one.

### 2. Extract every ask

For each one, capture:

- Timestamp, or the nearest position marker.
- Speaker.
- The verbatim quote.
- Enough surrounding context, a few lines before and after, to understand what "this" or "that" refers to.
- Your interpretation of the ask, in one sentence.

Watch for these cases:

- Multi-part asks. Split them into separate items.
- Retractions or revisions later in the meeting ("actually, skip that"). Mark the earlier item as superseded.
- Vague asks. Flag them and do not guess.
- Two asks that conflict with each other.

### 3. Finish the analysis before presenting

Do not present partial results while still scanning. Present only once the full pass is done.

### 4. Draft the work for each item

Produce the actual content, not a note that it's still to do. Write it in the target document's own format. Examples: the opportunity, solution, or problem-statement text for a tree; a decision-log entry; a Jira-ready draft; a summary.

Draft in the chat response only. **Do not write to any canonical file, Jira, Confluence, Slack, or anything else outside the chat until the owner approves.**

### 5. Present everything together for approval

Use one numbered list. Each item has:

- **#, timestamp, speaker.**
- **Verbatim quote.**
- **Interpreted ask.**
- **Proposed action and the full draft.**
- **Destination.** Which file, doc, or ticket it would go to.
- **Flags**, where they apply:
  - Reopens something already marked locked or complete. Say so explicitly. Never reopen silently.
  - Ambiguous wording or transcription.
  - Conflicts with or supersedes an earlier decision.
  - Missing information needed to finish.

After the list, add:

- **Near-misses.** Moments that might have been asks but were not counted.
- **Open questions.** A separate section at the end. Phrase each as the actual question to take back to the relevant team or person. Do not add these as a column in the main list.

Then ask for a decision on each item: approve, modify, or reject. Accept "approve all" or a mix.

### 6. Stop and wait

Do nothing further until the owner replies. Do not carry on with other intake steps that would write files or call external services.

### 7. Execute only what was approved

- Apply approved items exactly as drafted, plus any edits the owner requested.
- If the owner asked for modifications, re-present the revised draft before writing, unless they said to go ahead.
- Skip rejected items and leave them out of the files.
- Save the full approval list next to the transcript it came from, with each item's outcome (approved, modified, rejected, or unclear), plus the near-misses and open questions. Name it after the transcript with `-ai-asks.md` added. The list quotes people by name, so it stays under `POS_DATA` and never goes in the repo.
- After writing, report briefly: what was written, where, and what was skipped.

## Edge cases

- **No asks found.** Say so plainly, list any near-misses, and stop.
- **Several transcripts.** Process them in meeting-date order. When two meetings address the same topic, the later meeting date wins. Cite the source and date, and call out items that supersede earlier ones.
- **Destinations.** Find each item's destination by looking it up, not by guessing. If the lookup doesn't name a file, set Destination to "unclear" and ask in the approval list.

  | Ask lands in | Where to find the file | Writes after approval? |
  |---|---|---|
  | The owner's own project or deliverable | That project's `CLAUDE.md` and `STATE.md` | Yes |
  | Customer data | The skill that owns it (`call-summary`, `backlog-triage`) | Yes |
  | Shared folders: Context, PM, PMM, Design, System, Operations | That folder's `CLAUDE.md` | No, drafted in chat only |
  | Jira, Slack, email | The tool's notes in `System/Integrations/` | No, each send needs its own yes |
