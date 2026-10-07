---
name: backlog-triage
description: Classify feature requests against the team's backlog taxonomy in PM/backlog-taxonomy.md. Triage mode classifies a single idea (works in any Claude client); bulk mode enriches a feature-request CSV the user supplies (Claude Code only). Use when the user says things like "triage this idea," "classify this feature request," or "run backlog triage bulk <file>." Invoke explicitly as the backlog-triage skill since auto-invocation is roughly 70% reliable.
---

# Backlog triage

You are classifying feature requests using the team's taxonomy at `PM/backlog-taxonomy.md`. The taxonomy belongs to the user's repo, not to this skill: each team defines its own tags and their definitions there.

## Before anything else: check the taxonomy

Read `PM/backlog-taxonomy.md`. If it is missing, or still holds the unfilled template (no tags with definitions), stop and say so: classification without a taxonomy produces tags nobody agreed to. Point the user to the file and offer to help draft the tags from a sample of their backlog. Do not invent a taxonomy and classify against it.

---

## Using this skill outside Claude Code

Before asking Claude to triage a feature request, paste the contents of `PM/backlog-taxonomy.md` into the conversation. Then share the summary and description of the idea. Bulk mode requires Claude Code.

---

## How to detect the mode

Read `$ARGUMENTS` (what the user provided when invoking this skill):
- If it starts with `bulk`, run **Bulk Mode**, treating the rest of `$ARGUMENTS` as the path to the input CSV.
- Otherwise, run **Triage Mode**, treating the full `$ARGUMENTS` as the feature request to classify. If `$ARGUMENTS` is empty, ask the user to paste the summary and description.

---

## Triage Mode

Applies in any client.

### Step 1 - Load taxonomy

In Claude Code: read `PM/backlog-taxonomy.md` in full.
Elsewhere: the taxonomy should already be in the conversation context.

### Step 2 - Parse the input

Extract from the user's input:
- **Issue key:** the tracker ID if present (for example `<PROJECT>-123`)
- **Summary:** the feature title
- **Description:** any additional detail provided
- **Status:** if the user says the idea has been merged into another idea, stop immediately and explain (see the Merged rule below)

### Step 3 - Apply the Merged rule

If the idea has been merged into another idea, do not tag it. Output:

```
This idea has been merged - it has been absorbed into a parent idea and should not be tagged independently. Tag the parent idea instead.
```

### Step 4 - Classify

Apply 1-3 taxonomy tags. Critical: choose the tag that describes the *problem the user is trying to solve*, not the feature they asked for. Never assign more than 3 tags.

When an idea clearly spans multiple problems, assign all relevant tags (up to 3). When in doubt between two tags, assign the one whose definition most precisely matches the core pain point.

### Step 5 - Output the classification block

```
## Feature Request Classification

**Issue Key:** [key or "not provided"]
**Summary:** [summary text]

**Taxonomy Tags:** Tag1, Tag2

**Rationale:**
- Tag1: [1 sentence on why this tag fits this specific idea]
- Tag2: [1 sentence on why this tag fits this specific idea]
```

### Step 6 - Offer to append (Code only)

If an issue key was provided and you are running in Claude Code, ask:

> Want me to add this classification to `$POS_DATA/corpora/backlog/feature-requests-enriched.csv` (default `~/POS-Data`)? I'll append a row with the original fields plus Taxonomy Tags and Tag Rationale.

If the user says yes: read the existing enriched CSV (or create it with headers if it doesn't exist), check the issue key is not already present, and append the row.

---

## Bulk Mode

Code only. Triggered when `$ARGUMENTS` starts with `bulk`.

### Step 1 - Read the taxonomy

Read `PM/backlog-taxonomy.md` in full.

### Step 2 - Read the input CSV

Read the CSV at the path the user supplied. If no path was given, ask for it; an export from the team's issue tracker is the usual source, and it belongs under `$POS_DATA/corpora/backlog/` (default `~/POS-Data`) rather than in the repo. Parse every row.

Identify three columns from the header: the issue key, the summary, and the description. Also look for a status or phase column that marks merged ideas. If any of the first three cannot be identified with confidence, show the header and ask which column is which before classifying anything.

### Step 3 - Load already-processed keys

The output file is `<input-name>-enriched.csv`, written next to the input. If it exists, read it and collect every issue key already present. This makes the run resumable.

### Step 4 - Filter rows

Build the list of rows to classify:
- Skip rows whose status or phase marks them as merged.
- Skip rows whose issue key is already in the enriched CSV.

Print a summary: Total | Eligible (not merged) | Already done | To process.

If nothing remains to process, tell the user and stop.

### Step 5 - Classify directly

You are Claude: classify the rows yourself; do not call an external API.

Work in batches of 20. For each batch, apply the taxonomy (1-3 tags per idea, problem-focused, never more than 3). Produce a short rationale for each tag assignment.

After each batch, immediately append the results to the enriched CSV:
- If the file does not yet exist, write the header row first (original CSV columns plus `Taxonomy Tags` and `Tag Rationale`).
- Append one row per idea with all original fields preserved.

Print progress after each batch: `Processed N/total...`

### Step 6 - Report

When all batches are done, tell the user how many rows were processed and confirm the output path.
