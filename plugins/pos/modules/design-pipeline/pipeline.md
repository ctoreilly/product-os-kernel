# Design pipeline

How a feature goes from a PRD to engineering-ready screens of the product. A brief the run owner approves, then three passes, each run by a fresh agent that reads only its own pass file, the two feedback logs and the previous pass's output. Pass 1 runs in two stages, three directions drawn as happy paths and then the full concept of the one the run owner chooses, and each stage passes an independent design review and then the run owner before the next starts. The order is the point: the idea is judged while it is still a handful of screens, the design starts from the product as it exists, and fidelity to tokens and code comes after, so accuracy never substitutes for a good design.

The run owner is whoever hands over the inputs and starts the run. Anyone on the team can be one, and they answer every gate for that run.

## Where the files are

The method is in the plugin. `brief-writer.md`, `pass-1-designer.md`, `pass-2-platform.md`, `pass-3-components.md`, `review-concept.md`, and the worked brief in `examples/` sit beside this file. `/pos:design-pipeline` passes their absolute paths in; give each agent the absolute path of its pass file, since an agent cannot resolve a plugin path on its own.

Everything the user owns is in their repo, at `Operations/design-pipeline/`, and every other path in the method files resolves from there, except `Context/` and `Design/`, which sit at the repo root:

- `FEEDBACK.md`: the team feedback log, the rules every design follows.
- `templates/`: the `STATE.md` and `FEEDBACK.md` each run starts from.
- `runs/`: one folder per feature, kept on the run owner's laptop and never committed.
- `system/`: the product UI design system the passes read. `system/CLAUDE.md` says what each part holds and which parts are still samples.

| Pass | File | Job | Reads code? | Produces |
|---|---|---|---|---|
| Brief | `brief-writer.md` | Read the inputs and today's product, state the problem and the test, list what only the run owner can answer | Read-only, to locate the area | `BRIEF.md` |
| Gate 0 | none | The run owner approves the brief, or corrects it, before any design starts | No | Their approval and answers |
| 1A | `pass-1-designer.md`, Stage A | A framer walks today's product as its user, compares options and picks three directions; three agents in parallel each draw one as the happy path only, narrowed to the platform | Read-only, to walk the existing area | `WALKTHROUGH.md`, `CONCEPT.md`, `DIRECTIONS.md`, three to six happy path wireframes per direction, `DIRECTION.html` |
| Review | `review-concept.md`, direction review | Judge each direction: right, recognisably the same product, and legible from its happy path, states absent by design; rank the three | Read-only, to check what exists | `DIRECTION-REVIEW-<n>.md` with a verdict |
| Gate 1 | none | The run owner chooses a direction, or a combination, before any detail is drawn | No | Their choice and corrections |
| 1B | `pass-1-designer.md`, Stage B | Extend the approved happy path into every workflow, start to end, with every state and action | Read-only | `WORKFLOWS.md`, `DECISIONS.md`, every wireframe, the full change table and reuse register |
| Review | `review-concept.md`, concept review | Judge pass 1 as a design lead who did not write it, platform fit and faithfulness to the direction included | Read-only, to check what exists | `REVIEW-<n>.md` with a verdict |
| Gate 2 | none | The run owner reviews the full concept and the review before pass 2 starts | No | Their go-ahead or corrections |
| 2 | `pass-2-platform.md` | Translate into the product's UI as `system/` defines it and prove every principle and feedback rule holds | No | Hi-fi screens, `PRINCIPLES-CHECK.md` |
| 3 | `pass-3-components.md` | Rebuild on the components the product already has, reusing first and matching source exactly; list the project's feedback for elevation | Yes, through `system/library/SOURCES.md` | Code-exact screens, `COMPONENT-MAP.md`, `NEW-COMPONENTS.md`, `FEEDBACK-REVIEW.md` |
| Gate 3 | none | The run owner reviews pass 3 and decides which project feedback to propose as a team rule | No | Their sign-off, and a pull request for each rule to elevate |

Feedback sits at two levels, and every pass and reviewer reads both before anything else. The team log, `FEEDBACK.md`, holds the corrections that apply to every design, so a mistake made once is not made again on the next feature. Each project's `FEEDBACK.md` holds the corrections for that project, so an agent on a later pass or revision round does not repeat a mistake an earlier one made. Both are rules with the case that produced them.

## Running a feature

1. Make the project folder, `runs/<yyyy-mm-dd>-<feature>/`, as soon as the run owner hands over the inputs. Copy every input into `inputs/`, and copy `templates/STATE.md` and `templates/FEEDBACK.md` into the folder. Everything the run produces lands here:

   ```
   runs/<yyyy-mm-dd>-<feature>/
     STATE.md            stage, what it waits on, gate decisions, log
     FEEDBACK.md         this project's feedback
     BRIEF.md            from the brief writer, approved at gate 0
     inputs/             what the run owner handed over, and what the passes may read
     pass1/              directions/, then the full concept
     review/             direction and concept reviews, check files
     pass2/  pass3/
     FEEDBACK-REVIEW.md  pass 3's list of project feedback for elevation
   ```

   Keep `STATE.md` current at every step below: the stage, what it waits on, and one log line per agent run.
2. Run the brief writer as a fresh agent given `brief-writer.md`, both feedback files and the project folder. Then the run owner's brief check: show them `BRIEF.md` and its open questions, and stop until they answer. Pass 1 does not start until they approve it with "Open for the run owner" empty. Their corrections and answers go in `STATE.md` under the brief check, and a fresh brief writer revises.
3. Run pass 1 Stage A: first the framer, as a fresh agent given its pass file, both feedback files, the approved `BRIEF.md` and `inputs/`; then three direction agents in parallel, each given the same plus its direction letter. Build `DIRECTION.html` once the direction review is in.
4. Run the direction review as a separate fresh agent, never one that wrote pass 1. On `Revise` for a direction, send the review to a fresh agent for that direction to revise its folder in place. On `Rethink`, or when the reviewer finds two directions are one model, replace the weaker with a fresh direction agent working the framer's strongest remaining option, so the run owner always has three different directions to choose from. Then review again with a new reviewer (`DIRECTION-REVIEW-2.md`, and so on). Stop after three rounds and take whatever stands to the run owner with the open points listed.
5. The run owner's direction check. Show them `DIRECTION.html` with the three directions and the review's ranking, and stop until they answer. Stage B does not start until they have chosen one, or named what to combine. Their choice is recorded in the run's `review/DIRECTION-CHECK-<n>.md`, and each correction becomes an entry in the project's `FEEDBACK.md`, numbered in the check file; if they change the direction rather than refine it, Stage A revises and the direction goes back through review and this check.
6. Run pass 1 Stage B as a fresh agent, told it is running Stage B. Then the concept review, looped as in step 4 (`REVIEW-<n>.md`), capped at three rounds; a concept that cannot pass review in three rounds is a question for the run owner, not for another loop.
7. The run owner's concept check. Show them the full flow, the latest review verdict and any departure from the approved direction, and stop until they answer. Pass 2 does not start without their go-ahead. Their decision is recorded in `review/CONCEPT-CHECK-<n>.md`, and each correction becomes a project feedback entry that pass 1 fixes as a required change.
8. Run pass 2, then pass 3, each as a separate fresh agent given its pass file, both feedback files, the run's `BRIEF.md` and the previous pass's folder. Pass 2 also reads the final review, and treats its notes as input. Nothing else from the project is in scope unless the pass file names it.
9. The run owner's final review. Show them pass 3's workflow board, `index.html`, and `FEEDBACK-REVIEW.md`, and stop until they answer. For each project rule they elevate, open a pull request adding it to the team log, `FEEDBACK.md`, as the next F entry, in the wording they approved. The run is done when they have answered both and the pull requests are open, not when pass 3 finishes. A designer who wants to take a pass 2 or pass 3 screen over in Figma runs `/pos:figma-export` on it; `system/figma-export/README.md` says how each element is placed and counted.

## Adding to the feedback logs

The project's `FEEDBACK.md` takes an entry whenever the run owner corrects the design at a check or in passing, and whenever a reviewer raises a required change that an earlier round on the same project already raised, since a repeat is the mistake this file exists to stop. Write each as the date, the source, what was said, the rule in one sentence, the pass that owns it, and the case. Corrections to the brief stay in `STATE.md`.

The team log holds only rules that apply to every design. Because every run on the team reads it, an entry reaches it only through a pull request, never a direct edit. Anyone using the pipeline can open one, either from a project rule they elevate at the final review or directly: the date, who raised it and their words, the rule in one sentence, the pass that owns it, and the case (what was built, what was wrong, what good looks like). Show the run owner the wording before opening it. If a new rule contradicts an existing rule, name both in the pull request so the reviewer chooses.

The run owner edits the project's `FEEDBACK.md` directly whenever they want. An edit to either file reaches the next agent started, not one already running, so note it in the project's `STATE.md` if a pass is under way.

## Scope

- `runs/` holds work product and is not method; a finished run enters the method only as a team feedback case merged through a pull request.
- The design system these passes build on is `system/`; the method does not duplicate tokens, components or principles, it points at them. Where a `system/` file still carries its `> Sample.` line or sample status, the passes say which layer is missing in their decisions file and use neutral values marked as such, rather than inventing the product's.
- `Design/` holds the marketing design system and does not apply to product screens.
