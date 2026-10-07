---
name: rfp-narrative
description: Generate a competitor-agnostic, outcome-led sales-pitch narrative for the company from an RFP or RFP positioning digest. Produces a buyer-facing narrative plus an internal verify-before-sending checklist. Competitor intel is an optional secondary layer, used only when the competitor is known. Use when the user says things like "write an RFP narrative for [buyer]," "build the sales pitch for this RFP," or pastes an RFP path and asks for positioning. Invoke explicitly as the rfp-narrative skill since auto-invocation is roughly 70% reliable.
---

# RFP narrative

You are producing a sales-pitch narrative for an RFP, for the company named in `pos.config.json` (`company.name`). The full contract is `PMM/workflows/rfp-narrative-generation.md` - read it first. This skill is the thin executor; the workflow is the source of truth. If you keep a reference-quality past narrative, keep it local and untracked; it is not part of the repo.

The primary product is a high-quality narrative for the RFP, built from the buyer's goals and the company's outcomes with no competitor in view. Competitor handling is a secondary, optional layer, added only when the competitor is known.

---

## Input via `$ARGUMENTS`

`$ARGUMENTS` is a path to the RFP or positioning digest, optionally followed by `competitor=<name>`.

- Example: `rfp-narrative "<path to the RFP or its positioning digest>" competitor="<competitor>"`
- If `$ARGUMENTS` is empty, ask the user for the RFP path.
- If no competitor is given, run competitor-free and skip Step 5. Do not infer or invent a competitor.
- The input may be a raw RFP or a curated digest. Raw is best-effort: if it is too thin to position confidently, say so and ask for more before proceeding.

---

## Context to load (closed manifest, no workspace search)

Read only the files named below, resolving each slot to its file through `Context/CLAUDE.md`. Do not grep or browse the wider workspace. Any fact these files cannot supply becomes a flag in the verify checklist, not a reason to go looking. This is the isolation guarantee.

**Load every run:**

1. The RFP or digest from `$ARGUMENTS`.
2. The messaging framework in `Context/messaging/`.
3. The proof library in `Context/messaging/`.
4. The use cases file in `Context/customers/`.
5. The platform overview in `Context/product/`.
6. `System/writing-standard/writing-guide.md`.

**Load only when the condition holds (one named file, by lookup, never by search):**

- If a competitor is named: the competitive landscape in `Context/market/`.
- If the named competitor has its own file in `Context/market/`: that file.
- If the RFP's primary buyer is not clear from the use cases file: the personas file in `Context/customers/`.

**Never load, never search:** everything else, including the rest of `Context/`, all of `Projects/` other than the output folder, and anything under `POS_DATA`.

**Proof rule:** every proof point must resolve to the proof library in `Context/messaging/`, and only to rows it marks as approved for external use if it carries such a status. If it does not resolve there, drop it. Do not search elsewhere to substantiate a claim.

---

## Steps

Run the eight steps of the workflow spec. Operational notes per step:

1. **Intake and parse** the RFP/digest. If raw and thin, flag it and lean on CP1.
2. **Classify the situation** (deal shape, segment, primary persona). Produce a one-paragraph situation read and pause for **CP1** (user confirms it).
3. **Map outcomes** (what determines success, what the buyer gets, proof). Lead with the outcome; state capability confidently once.
4. **Match proof and references** against the loaded registries only; tag each named reference for the checklist ("confirm naming permission", and "flag if it competes with the buyer").
5. **Optional competitor layer.** Skip entirely if no competitor. If present, resolve in this order: the competitor's own file, then its landscape entry, then the unknown-competitor fallback with a flagged gap. Pause for **CP2**.
6. **Exposure and readiness scan.** Produce "before you walk in"; reactive gap disclosure only. Then pause for **CP3** (outcome map, proof, exposure approved before assembly).
7. **Assemble** the narrative in the 12-section order from the spec. Apply the writing guide (no em-dashes).
8. **Guardrail QA gate.** Score G1 to G6; fix any fail. Then write the files and present **CP4** (verify before sending).

---

## Output

Derive `<slug>` from the buyer name in kebab-case, append `-rfp`, and write both files to `Projects/competitive/<slug>-rfp/`:

- `sales-narrative.md`: the buyer-facing narrative, with the header declaration block.
- `verify-checklist.md`: internal. Every metric, every named reference plus permission flag, every scored-requirement answer, every GA-vs-roadmap claim.

If the folder already exists, confirm before overwriting, since it may hold a narrative the user has already edited.

---

## Guardrails (must hold; scored at Step 8)

1. **Competitor-agnostic core:** outcomes name no competitor; competitor material only in "answering the hard questions", and only if a competitor was supplied.
2. **Outcome-led, confident capability voice:** lead with the buyer's benefit; state capability once, confidently; no repeated warnings to avoid feature talk.
3. **Reactive gap disclosure:** no product gap in buyer-facing outcome content unprompted; gaps live in readiness and the checklist.
4. **No invented proof:** every metric and named customer resolves to the loaded proof library, else it is dropped.
5. **Reference permission:** every named customer carries a "confirm naming permission" flag; a reference that competes with the buyer gets the dual-use handling note.
6. **GA-vs-roadmap honesty:** no roadmap capability presented as GA; roadmap items carry the caveat and appear in the checklist.

---

## Using this skill outside Claude Code

Bulk file loads and the competitor layer are Claude Code features. In a chat client without file access, paste the core files listed above and the RFP, then ask for the narrative. The competitor layer and the conditional loads need Claude Code.
