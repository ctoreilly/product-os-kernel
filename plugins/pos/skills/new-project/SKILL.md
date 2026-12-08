---
name: new-project
description: Use before creating any folder or file under Projects/, on requests like "start a project for X", "let's build X", "set up a project", or when work will clearly span more than one session; also to finish a project the project guard set up. Decides project versus one-off deliverable, interviews the owner into SPEC.md, then scaffolds or repairs the spine LIFECYCLE.md requires. Invoke explicitly as /pos:new-project; auto-invocation is about 70% reliable, and the project-guard hook adds any missing spine files with "Not yet" text for this skill to fill.
---

# New project

Every project is set up the same way, so any session can resume it from `STATE.md` alone and build it from `SPEC.md` alone. The rules are in `LIFECYCLE.md`; this skill applies them.

## 1. Project or deliverable

- A project is work that changes across sessions: drafts, scripts, open decisions. Go to step 2.
- A deliverable is a one-off request, finished when written. It goes to `Deliverables/` with no spine, unless the topic matches an existing project, in which case it lives in that project's folder.
- Ask the owner only when neither reading is clear from the request, or when the topic matches an existing project and it is unclear whether this is new work or part of that one. Read `Projects/CLAUDE.md` to check.

## 2. Placement

- Slug: lowercase, hyphens, named for the output, not the method.
- If the work hands output to, or takes it from, an existing project serving the same user, it is a child at `Projects/<parent>/initiatives/<slug>/` per `LIFECYCLE.md`. Otherwise `Projects/<slug>/`.

## 3. Spec

The spec settles what the owner wants before any work starts, so the build is checked against something written rather than against a guess. Copy `PM/templates/SPEC.md` to the project root and fill it in this order:

1. Fill every section you can from the request, the files and examples the owner gave, the repo, and `Context/`. Record each input in Inputs with what it is for, and mark an example as an example of what, never as the scope.
2. Interview the owner on what is left: short multiple-choice questions, a few at a time, each with your recommended answer first. Keep asking until a build session would not have to guess anything. Never ask what the request or the repo already answers.
3. Anything the owner leaves open stays in Open questions as `[NEEDS CLARIFICATION: ...]`.
4. Show the owner the spec and stop. On their approval, date the header.

The spec holds what and why. How the work runs, including where the first sample stops for the owner's review, goes in the first plan under `plans/`. Name that first unit (one card, one account view, one section) in the plan, and stop the build there until the owner has seen it.

After approval, tell the owner to start the build in a new session from `SPEC.md`, so the discussion that produced the spec is not in the build's context.

## 4. Scaffold, in this order

1. `STATE.md`, with these sections: Status (one line, with date), Goal, `## Grounding`, Decisions (dated), Open, Resume instruction.
   - Grounding names two to four files a session needs to reason about the work, each with one line saying what it answers. Route through `Context/CLAUDE.md` for company topics; method, Operations, or System files count when the work is about them. Never leave Grounding empty: propose the list and let the owner correct it.
2. `CLAUDE.md`, under 300 words: what the folder is, one line per file, what to load for which task, what not to load by default.
3. `plans/`, where any plan is saved whole.
4. A row in the Projects table in `Projects/CLAUDE.md`, in the form ``| `<slug>` | <stage> | <one-sentence purpose> |``, with a stage such as `Active, setup`. The work board, when installed, reads each project's stage and purpose from this row. A child is named in its parent's row, not given its own.

Write the files before any other work in the folder, and `SPEC.md` before any plan or build work. If any are missing when another file is written, the project guard creates them with "Not yet" text and lets the write through; replace that text before the turn ends.

## Repair mode

When the guard has set up a project, or a project is found missing parts, add only what is missing and replace any "Not yet" text. A project started before specs existed gets a `SPEC.md` when its next piece of build work starts, written from its `STATE.md` and plans and shown to the owner for approval. Read the existing `STATE.md` and files first, so the Grounding and index describe the project as it is. Move a plan sitting at the project root into `plans/` and update references to it. Do not rewrite sections that exist.

## What to hand back

The project path, the spec for the owner's approval, the Grounding list with one line on why each file, and the single next action from `STATE.md`.
