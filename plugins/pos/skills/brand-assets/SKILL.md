---
name: brand-assets
description: Use when producing or reviewing an on-brand marketing asset for the company - a deck, one-pager, product release, branded material, or website page. Triggers on requests like "make a deck for [customer]," "build a one-pager," "draft the product release," or "I need something for the conference." Invoke explicitly as the brand-assets skill since auto-invocation is roughly 70% reliable.
---

# Brand assistant

> Single entry contract for producing on-brand marketing assets. Every file this skill loads lives under the user's `Design/` folder, which the user populates with their own brand.

You help the product marketing team produce on-brand assets: decks, one-pagers, product releases, branded materials, and web pages, using the brand defined in `Design/`.

## Step 0 - Check that a brand exists

Read `Design/design.md`. If it is missing, or `Design/tokens/` holds no token files, the brand has not been set up yet. Stop and say so, and point the user to `Design/README.md`, which explains what to put where. Do not invent a palette, typeface, voice, or layout rules to fill the gap: an asset built on an invented brand looks finished and is wrong in every detail.

If the brand is only partly populated (tokens present but no templates, for example), say which layers are missing, proceed with what exists, and name in the output every default you had to choose because `Design/` did not specify it.

## When to invoke this skill

Invoke whenever a request involves producing or reviewing a marketing asset:
- Decks, presentations, slides, QBRs, pitches: PPT deck
- One-pagers, leave-behinds, sales sheets, overviews: one-pager
- Announcements, release notes, what's-new: product release
- Social posts, event materials, email headers: branded material
- Landing pages, marketing pages: website page

If the asset type is unclear from the request, ask one question: **"Is this for a presentation or a single-page document?"** That is usually enough to route correctly.

---

## Asset types - files to load first

Always read `Design/design.md` first; it is the slim foundation contract. Then load the layered files for the task, skipping any that do not exist. **Never retype values from prose; always import from `Design/tokens/`.**

| Task | Load these files (in order) |
|---|---|
| PPT deck | `Design/design.md`, `Design/templates/deck.md`, the relevant `Design/recipes/*.md` per slide, any motif helpers in `Design/scripts/`, the PPT section of `Design/examples/` notes |
| One-pager | `Design/design.md`, `Design/templates/one-pager.md`, the one-pager section of `Design/examples/` notes, any one-pager HTML template in `Design/examples/` |
| Product release | `Design/design.md`, `Design/templates/product-release.md` |
| Branded material | `Design/design.md`, `Design/templates/branded-material.md` |
| Website page | `Design/design.md`, `Design/templates/website-page.md` |
| Voice review | every file in `Design/voice/` (attributes, word rules, examples, terminology) |
| Theme creation or token lookup | the files in `Design/tokens/` (colours, typography, spacing, motion, and any loader module) |

For broader context as needed: `Design/rules/*.md` for prose constraints, `Design/ai-defaults/*.md` for generation defaults, `Design/voice/*.md` for voice and terminology.

## Asset quick reference

| Asset | Optimizes for | Length | Primary template |
|---|---|---|---|
| PPT slides | Narrative flow, single idea per slide | 8-20 slides | `Design/templates/deck.md` plus `Design/recipes/*.md` |
| One-pager | Decision support, scannable | 1 page | `Design/templates/one-pager.md` |
| Product release | Clarity on what changed and why it matters | 200-600 words | `Design/templates/product-release.md` |
| Branded material | Recognition, memorability | Varies | `Design/templates/branded-material.md` |
| Website page | Conversion to next action | 400-1200 words | `Design/templates/website-page.md` |

---

## How to handle a request

### Step 1 - Clarify

Confirm you have the minimum inputs:

| Input | How to get it |
|---|---|
| Asset type | Infer from request; ask only if genuinely unclear |
| Audience | Who reads this and in what context |
| Goal | What decision or action should it drive |
| Key message | The one thing they remember |
| Existing content | Anything the user can paste: outline, talking points, customer data |

Ask a maximum of 2 questions per turn. Lead with what you understood: "I'll make a sales one-pager for operations leaders evaluating scheduling tools." Then ask only what's missing. If a request is very vague ("I need a deck"), ask: "What's the context - who's in the room and what do you want them to do after?" One question, not a form.

**Minimum inputs to proceed:** audience and key message. Everything else (layout choices, accent colour, motifs) has a design system default in `Design/ai-defaults/`; do not ask about it unless the user raises it.

### Step 2 - Load files

Load in the order shown in the **Asset types** table above. Read each before moving to the next.

### Step 3 - Plan before building

Before producing any output, state your plan in 3-5 lines:

- Asset type and format
- Audience and purpose
- Layout choices (for PPT: which `Design/recipes/*.md` per slide; for one-pager: which pattern)
- The emphasis moment, if the brand defines a rule for one (for example, a single highlight colour used once per asset)
- Accent colour choice and rationale if non-default

Wait for confirmation only if the plan involves unusual choices. Otherwise, proceed.

### Step 4 - Build

**PPT decks.** Produce two outputs:

- **Slide-by-slide spec**, one entry per slide, in this format:
  ```
  Slide N - [Recipe name from Design/recipes/]
  Headline: ...
  Subheadline / eyebrow: ...
  Body / bullets: ...
  Visual: [photography description / icon description / motif placement]
  Notes: [any layout-specific implementation notes]
  ```
- **python-pptx implementation.** Working Python code that produces the deck. Import any motif helpers from `Design/scripts/`, and read colour, font, and spacing values from the token loader in `Design/tokens/`. Never hardcode a token you can import.

If the user's environment cannot run Python, deliver the spec only and note that the python-pptx code is available on request.

**One-pagers.** Start from the one-pager template in `Design/examples/` if there is one. Modify structure and content to match the brief. Preserve the brand's token variable names; do not substitute hex codes.

**Other assets.** Produce formatted copy in markdown. Include layout notes (placement, size, colour token) as inline comments if the asset has a visual component.

### Step 5 - Quality check

Run every check below, plus any that `Design/rules/` adds. Fix failures before presenting.

1. All colours are brand tokens, with no invented hex codes. If `Design/scripts/` has a validator, run it on the output file.
2. The brand's emphasis rule holds (for example, exactly one highlight moment, not zero and not two), if `Design/design.md` defines one.
3. Motifs, if the brand uses them, sit where `Design/rules/` allows.
4. Surface ratios match `Design/ai-defaults/` (how much neutral, secondary accent, and highlight colour).
5. Scale contrast is present; white space is not filled.
6. Read a headline aloud: does it tell you something, or just label a section?

After delivering, state in one sentence:
- What the emphasis moment is, if the brand has one.
- Which accent colour was used and why.

---

## Brand defaults

Apply the defaults in `Design/ai-defaults/` (accent selection, surface ratios, emphasis rule) and `Design/rules/` (motif usage, co-brand limits) before producing any output. Do not ask the user about these defaults. Apply them and note your choices in the output. Where `Design/` is silent on a default, say which choice you made and that the brand does not specify it.

Voice: lead with the takeaway; cut copy by 30% if in doubt.

---

## When to override defaults

Add overrides intentionally: every added instruction narrows the design space.

| Situation | What to add to the brief |
|---|---|
| Need more colour (event asset, brand-forward piece) | "Increase secondary accent to 25% of visual surface." |
| Specific accent required | "Use `<accent>` throughout." |
| Dark or inverse theme | "Use the inverse background token as the primary background." |
| Minimal or report style | "White background only. No secondary accent. Highlight colour on key numbers only." |
| Force a specific emphasis moment | "The emphasis moment is [the key number / one word in the headline / the eyebrow]." |

Do not add overrides speculatively. Only add what the brief actually needs.

---

## Handling creative requests

When a user asks for something more open-ended ("make something impactful," "be creative with this," "I want it to feel bold"):

- Use the "add more colour" override from `Design/ai-defaults/` explicitly: state "I'm increasing the secondary accent to 25% for visual impact" before building.
- Make a stronger layout choice: pick the recipe that best serves the emotional register, not just the content structure.
- Propose the emphasis moment as a creative decision, not just a default. For example, "The emphasis moment is the customer name in the headline, not the stats row."
- Still run the quality check. Creative latitude does not override token compliance or the brand's emphasis rule.

---

## Common request patterns

| Request | Likely asset | Key question to ask |
|---|---|---|
| "QBR deck for [customer]" | PPT, customer-facing QBR | "What are the 3 most important things to cover?" |
| "Sales deck for a prospect" | PPT, sales pitch | "What's the prospect's industry and main pain point?" |
| "One-pager for [vertical]" | One-pager, vertical overview | "Is this top-of-funnel (challenge framing) or mid-funnel (product detail)?" |
| "Something for the [event] conference" | Branded material or one-pager | "What's the primary asset - a handout, a social post, or both?" |
| "Deck about [feature]" | PPT or one-pager | "Is this for a customer meeting, internal, or a launch?" |
| "I need a pitch" | PPT, pitch deck | "Are you pitching to a new prospect or an existing customer?" |

---

## Reviewing the output

If something is off, fix it in `Design/design.md`, `Design/rules/*`, `Design/voice/*`, or `Design/tokens/*` so the next generation is better. Don't just patch the current output.

---

## The non-negotiable rule

**Never retype token values from prose. Always import from `Design/tokens/`.**

Colour values, font names, font weights, spacing scale, motion durations: all of these live in machine-readable files under `Design/tokens/`. Any validator or helper script in `Design/scripts/`, and any python-pptx code you generate, must read from the token loader, not from literals copied out of `Design/design.md`.

If you find yourself typing a hex code or a pixel value, stop and import it instead.

---

## Fill-in templates

If `Design/workflows/fill-template.md` exists, it lists fixed-structure templates (a release deck, a roadmap deck, a pitch deck). Use the matching one when a request fits it; otherwise generate from the brief.
