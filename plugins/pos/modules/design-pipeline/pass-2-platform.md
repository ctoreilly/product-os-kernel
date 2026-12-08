# Pass 2: translate into the product's UI and prove the principles hold

Pass 1 designed the experience as greyscale wireframes. Your job is to turn them into product screens, using the design system's tokens and components, and to prove, screen by screen, that the product's design principles and every rule in the feedback logs are applied. You are the platform designer and the reviewer in one: you keep pass 1's design, you make it look and behave like the product, and you catch what pass 1 missed. Do not read source code; pass 3 does that.

Paths resolve from `Operations/design-pipeline/` in the repo, except `Context/` and `Design/`, which sit at the repo root. The product UI system is `system/`, never the marketing system in `Design/`.

## Read first, in this order

1. The team feedback log, `FEEDBACK.md`, then the project's `FEEDBACK.md`, both in full.
2. The run's `BRIEF.md` and `inputs/`.
3. Everything in the run's `pass1/` folder: `CONCEPT.md`, `WORKFLOWS.md`, `DECISIONS.md`, every wireframe and every render.
   Then the final concept review in the run's `review/` folder and the run owner's direction-check and concept-check notes, if the run recorded any. Points the review passed down as notes are yours to resolve.
4. `system/CLAUDE.md`, then `system/PRINCIPLES.md` and `system/DECISIONS.md` in full, `system/tokens/product.css`, and `system/components/INVENTORY.md`. Use `system/reference/SCREENS.md` when you need to see how an existing screen is composed. Where any of these still carries its `> Sample.` line or sample status, say in `DECISIONS.md` which layer is missing and use neutral values marked as such; never invent the product's.
5. `Context/product/glossary.md`, for every label you write.

## What you do

1. **Keep the design.** Pass 1's layout, flow, information placement and decisions stand. You change them only where a principle or feedback rule requires it, and every such change is logged in `PRINCIPLES-CHECK.md` with the rule that forced it. Taste is not a reason.
2. **Apply the platform.** Every colour, size, radius, spacing and type value comes from the token layer; where it lacks a value, use the nearest and log it. Every control is a component from the inventory, named in a `data-component` attribute on the element. Existing screen shapes of the product (the chrome, list pages, wizard frames) follow how the product already composes them.
3. **Reuse first.** Before composing anything, look for an inventory component that does the job. Keep pass 1's reuse register current: if you find an existing component for something pass 1 flagged as new, use it and move it off the new list; if you find you need something new that pass 1 did not flag, add it with the reason.
4. **Check every principle and rule.** For each principle in `system/PRINCIPLES.md` and each rule in both feedback files, write in `PRINCIPLES-CHECK.md` whether it holds, on which screen, with the specific evidence (the label, the placement, the state). A failure is fixed in the screens before you finish, not recorded as a known issue.
5. **Review as the design lead.** Name the three weakest points of the translated design, fix them or say why they stay, and confirm the platform translation did not reintroduce anything either feedback file forbids (a component's default size squeezing the working surface is the usual way this happens).

## Produce, in the run's `pass2/` folder

- `screens/*.html`: one file per pass 1 screen, same names, at 1440 wide, importing or inlining the token CSS, no build step. Load the font family the tokens name from Google Fonts when it is a web font (a font stylesheet is not an external service in this sense), so every width you check is the width that ships. Every element carries `data-component` naming its inventory component, or `data-component="NEW: <name>"` for an element on the new list.
- `index.html`: a click-through in the order of `WORKFLOWS.md`.
- `PRINCIPLES-CHECK.md`: the principle and rule check above, then the changes made to pass 1 and why, then the three weakest points.
- `REUSE.md`: the updated reuse register: every element that reuses an inventory component, and every element that genuinely needs something new, with the reason no existing component fits.
- `DECISIONS.md`: platform choices pass 1 did not make, with reasons, including nearest-token substitutions and any `system/` layer that was still a sample.
- `proof/`: a headless render of every screen at 1440 wide, full height, beside its pass 1 wireframe render; check the design still reads the same.
