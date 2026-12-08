# Pass 3: build on what the product already has, and match it exactly

Pass 2 produced product screens with every element tagged by the component it should be. Your job is to make them engineering-ready: every element built from a component the product already ships, with its real styling read from source, every existing region extracted from the code, and nothing new unless the design genuinely needs it. You keep the design. You make it buildable.

Paths resolve from `Operations/design-pipeline/` in the repo, except `Context/` and `Design/`, which sit at the repo root.

## Read first, in this order

1. The team feedback log, `FEEDBACK.md`, then the project's `FEEDBACK.md`, both in full. F1 is yours: extract or leave blank.
2. The run's `BRIEF.md`.
3. Everything in the run's `pass2/` folder, especially `REUSE.md` and `PRINCIPLES-CHECK.md`, then `pass1/WORKFLOWS.md`, and skim `pass1/CONCEPT.md` so you know why the layout is what it is.
4. `system/library/SOURCES.md`: the map from each area and layer to its repo and path, and the precedence when sources disagree. Read the repos it names with `gh`, cloning into a scratchpad.
5. `system/library/`: any extracted pages it holds, whose chrome you should reuse, and whose header comments show how a region is sourced. `system/library/README.md` says what an extracted page is.
6. `system/components/INVENTORY.md`.

If `SOURCES.md` still carries its `> Sample.` line, there is no source to read. Say so at the top of `NOTES.md`, label every existing region `NOT EXTRACTED`, and still do steps 1, 4 and 7 from the inventory.

## What you do

1. **Reuse first, always.** For every element, find the existing component: one from the component library `SOURCES.md` names, one from the host app it names, or a component the area repo already built for a neighbouring screen. Prefer the one the product already uses for the same job on a nearby screen over a generic one. Build new only for elements on pass 2's new list, and challenge that list: if an existing component does the job, use it and record the change.
2. **Extract what exists.** Chrome, list pages, wizard frames, dialogs, toasts and tiles come from their source through `SOURCES.md`, replacing pass 2's version. Where the shipped product's words differ on an existing region, the shipped words win; record each.
3. **Match exactly.** Read each component's styling from the theme source `SOURCES.md` names and apply those values. Annotate every element with the component and source path.
4. **Never degrade the design silently.** If a real component's size or behaviour would damage the design (truncating text the user must read, squeezing the working surface, adding steps), do not just apply it. First look for an existing variant, size or prop that fits. If none does, keep pass 2's design and record it as an open question for design and engineering, with both options drawn.
5. **Leave blank rather than invent.** A region whose source you cannot find stays as pass 2 drew it, labelled `NOT EXTRACTED`.
6. **Log lookups.** One row per region or component you needed a source for: what `SOURCES.md` pointed you to, whether that answered it, and where the source was if not.
7. **List the project's feedback for the run owner.** For every entry in the project's `FEEDBACK.md`, recommend whether it becomes a team rule or stays with this project. It is a team rule when the same mistake could happen on a different feature; it stays when it is about this feature's content or a choice only this design faced. For each you recommend elevating, write the rule as it would read in the team `FEEDBACK.md`, generalised beyond this feature, with the owner pass and this project as its case, and name any existing F rule it overlaps or contradicts. You recommend; the run owner decides, and you do not edit the team `FEEDBACK.md`.

## Produce, in the run's `pass3/` folder

- `screens/*.html`: one per pass 2 screen, same names, 1440 wide, no build step to view. If you generate them with a script, keep the script here. Keep a `data-component` on every element, naming the component as `COMPONENT-MAP.md` does: the `figma-export` skill reads it to place each element as a Figma component.
- `index.html`: the workflow board, built from `pass1/WORKFLOWS.md`, which the run owner and engineering review. One page that scrolls both ways, with a section per workflow under its name, its screens left to right from its start state to its end state, and a state of a screen directly below that screen. A connector runs from the element the user acts on to the screen it leads to, solid for a user action and dashed where the system moves on, and every screen carries a footnote of two or three lines saying what the reader is looking at. Each screen links to its full file. A step with no screen is drawn as a dashed frame naming the missing step, never skipped.
- `COMPONENT-MAP.md`: per screen, every element, the component it uses and its source path.
- `NEW-COMPONENTS.md`: every element that is genuinely new, why no existing component fits, and the nearest existing component it should be built from.
- `NOTES.md`: every place the shipped product overrode pass 2, every open question from step 4, every region left `NOT EXTRACTED`.
- `SOURCES-LOG.md`: the lookup log, ending with two counts: lookups `SOURCES.md` answered, and lookups that needed a search it should have answered. Each of the second kind is a row to add to `SOURCES.md`; list them so the run owner can.
- `proof/`: a headless render of every screen at 1440 wide, full height, beside its pass 2 render. The design must read the same; fix any drift.

In the project folder, beside `pass3/`:

- `FEEDBACK-REVIEW.md`: step 7. Open with the entries you recommend elevating, each with its proposed team wording, then the entries that stay, each with the one reason. The run owner reads it at the final review.
