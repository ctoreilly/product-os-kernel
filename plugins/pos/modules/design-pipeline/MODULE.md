---
name: design-pipeline
version: 0.2.0
description: Takes a feature from a PRD to engineering-ready screens of your product through a brief, three design passes, two independent reviews and four owner gates, and can place the finished screens in Figma as the components your designers use.
entry_skill: design-pipeline
needs:
  context:
    - Context/company/overview.md
    - Context/customers/personas.md
    - Context/product/glossary.md
    - path: Context/help-center/help-center.md
      optional: true
      fallback: "The brief writer uses Context/product/platform-overview.md instead and says the help was not available."
  integrations: []
  config: []
  tools:
    - name: Google Chrome, for headless renders of each screen
      check: "test -x '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' || command -v google-chrome >/dev/null 2>&1 || command -v chromium >/dev/null 2>&1 || command -v chromium-browser >/dev/null 2>&1"
      meet: "on macOS, install Google Chrome in /Applications; on Linux, install google-chrome or chromium so it is on your PATH"
    - name: The GitHub CLI, signed in, for read-only access to your product's code
      check: "gh auth status >/dev/null 2>&1"
      meet: "install gh (brew install gh) and run gh auth login with read access to your product's repositories"
    - name: Python 3.9 or later, for the token generator and the Figma export scripts
      check: "python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'"
      meet: "install Python 3.9 or later (macOS: xcode-select --install)"
installs:
  - from: install/CLAUDE.md
    to: Operations/design-pipeline/CLAUDE.md
  - from: install/RUNBOOK.md
    to: Operations/design-pipeline/RUNBOOK.md
  - from: install/FEEDBACK.md
    to: Operations/design-pipeline/FEEDBACK.md
  - from: install/templates/STATE.md
    to: Operations/design-pipeline/templates/STATE.md
  - from: install/templates/FEEDBACK.md
    to: Operations/design-pipeline/templates/FEEDBACK.md
  - from: install/runs/.gitignore
    to: Operations/design-pipeline/runs/.gitignore
  - from: install/system/CLAUDE.md
    to: Operations/design-pipeline/system/CLAUDE.md
  - from: install/system/PRINCIPLES.md
    to: Operations/design-pipeline/system/PRINCIPLES.md
  - from: install/system/DECISIONS.md
    to: Operations/design-pipeline/system/DECISIONS.md
  - from: install/system/components/INVENTORY.md
    to: Operations/design-pipeline/system/components/INVENTORY.md
  - from: install/system/reference/SCREENS.md
    to: Operations/design-pipeline/system/reference/SCREENS.md
  - from: install/system/library/SOURCES.md
    to: Operations/design-pipeline/system/library/SOURCES.md
  - from: install/system/library/README.md
    to: Operations/design-pipeline/system/library/README.md
  - from: install/system/scripts/build-tokens.py
    to: Operations/design-pipeline/system/scripts/build-tokens.py
  - from: install/system/figma-export/README.md
    to: Operations/design-pipeline/system/figma-export/README.md
  - from: install/system/figma-export/NAME-MAP.md
    to: Operations/design-pipeline/system/figma-export/NAME-MAP.md
  - from: install/system/figma-export/import-check.md
    to: Operations/design-pipeline/system/figma-export/import-check.md
  - from: install/system/figma-export/name-map.json
    to: Operations/design-pipeline/system/figma-export/name-map.json
  - from: install/system/figma-export/name_map.py
    to: Operations/design-pipeline/system/figma-export/name_map.py
  - from: install/system/figma-export/build_map.py
    to: Operations/design-pipeline/system/figma-export/build_map.py
  - from: install/system/figma-export/measure.py
    to: Operations/design-pipeline/system/figma-export/measure.py
  - from: install/system/figma-export/plan_export.py
    to: Operations/design-pipeline/system/figma-export/plan_export.py
  - from: install/system/figma-export/figma_build.js
    to: Operations/design-pipeline/system/figma-export/figma_build.js
  - from: install/system/tokens/colors.json
    to: Operations/design-pipeline/system/tokens/colors.json
  - from: install/system/tokens/typography.json
    to: Operations/design-pipeline/system/tokens/typography.json
  - from: install/system/tokens/layout.json
    to: Operations/design-pipeline/system/tokens/layout.json
  - from: install/system/tokens/product.css
    to: Operations/design-pipeline/system/tokens/product.css
config: {}
owner_gates:
  - The run owner approves the brief, with every open question answered, before any design starts.
  - The run owner chooses one of three directions, or names a combination, before the full concept is drawn.
  - The run owner approves the full concept and its review before pass 2 starts.
  - The run owner signs off pass 3 and decides which project feedback to propose as a team rule.
---

# Design pipeline

## What it does

Takes a feature from whatever you have to hand (a PRD, screenshots, a designer's proposal, a paragraph of guidance) to engineering-ready screens of your own product. A brief writer turns the inputs into a brief. Pass 1 walks today's product as its user and draws three happy-path directions, then the full concept of the one you pick. Pass 2 applies your product's UI tokens and components and checks every design principle and feedback rule by name. Pass 3 rebuilds the screens on the components your code already ships, read from source. An independent design review sits after each pass 1 stage, and four gates stop the run until the run owner answers. Every pass reads a team feedback log and a per-run feedback log, so a correction made once holds on the next feature. Each run's output lands in `Operations/design-pipeline/runs/<yyyy-mm-dd>-<feature>/`, which stays on your laptop and is never committed. Figma export is a separate step after a run: `/pos:figma-export` builds a pass 2 or pass 3 screen in a Figma file of yours, placing each element as the Figma component your designers already use and reporting how every element landed.

The method runs from the plugin. Your repo gets `Operations/design-pipeline/` with the team feedback log, the run templates, a git-ignored `runs/` folder, and `system/`, your product UI design system. `system/` ships as samples: each file holds one invented entry to show its shape and a guide to filling it from your own code and Figma file. Until you fill it, the passes still run, but they mark every token and component as a neutral stand-in and pass 3 leaves every existing region `NOT EXTRACTED`. The same goes for `system/figma-export/`, whose `name-map.json` ships empty: an export runs, but every element lands as a frame named NO MATCH until you add the rows that pair your screen components with your Figma components.

## How to run it

Install it with `/pos:add-module design-pipeline`. Then, before the first run, fill `system/` in the order `Operations/design-pipeline/system/CLAUDE.md` gives; the tokens and the component inventory matter most. Ask Claude to fill them, for example "fill the design pipeline's tokens from `<path to your theme file>`".

To start a run, put the inputs where Claude can read them and run, from the repo root:

```
/pos:design-pipeline <feature>
```

Claude asks for the inputs if you have not named them, reads `pipeline.md` beside this file, makes the run folder, and runs each stage as a fresh agent. It stops at each gate and waits for your answer. To pick up a stopped run, run `/pos:design-pipeline runs/<folder>`; the run's `STATE.md` says where it stopped.

To put a finished screen in Figma, fill `system/figma-export/name-map.json` once, following `system/figma-export/README.md` (ask Claude to do it with you), then run:

```
/pos:figma-export <screen file> <Figma file URL>
```

`examples/BRIEF-suggested-pars-review.md`, beside this file, is a worked brief for the fictional company in the plugin's `examples/`.

## How to tell it worked

A finished run leaves, in its folder: an approved `BRIEF.md`; `pass1/DIRECTION.html` with three directions and the review's ranking; the full concept in `pass1/` with every review in `review/`; pass 2's screens and `PRINCIPLES-CHECK.md`; pass 3's `index.html`, `COMPONENT-MAP.md`, `NEW-COMPONENTS.md` and `SOURCES-LOG.md`; and `FEEDBACK-REVIEW.md`. `STATE.md` records each gate's decision and one log line per agent. A Figma export leaves a frame on the `Exports` page of your Figma file and a count of how each element landed.

- If a review has looped three rounds without passing, the run stops and asks you; that is the design, not a fault.
- If pass 2's `DECISIONS.md` lists a sample layer, that part of `system/` is still unfilled.
- If `SOURCES-LOG.md` shows many lookups `SOURCES.md` should have answered, add those rows before the next run.

## Things to know

- The headless renders call Chrome's binary directly: the macOS app in `/Applications`, or `google-chrome`, `chromium` or `chromium-browser` on Linux.
- Passes 1 and 3 read your product's code with read-only `gh` calls through `system/library/SOURCES.md`, and the Figma reads go through the Figma tools when you have them connected. Neither writes anywhere.
- The team `FEEDBACK.md` ships with five rules, F1 to F5, whose cases are invented. The pass files cite them by number, so reword them freely but keep the numbers. New team rules arrive by pull request, as `pipeline.md` describes.
- The Figma export reads and writes through the Figma tools, so connect them first. It writes only a frame on the `Exports` page of the file you name, replacing a frame of the same name, and never creates a file unasked. Its scripts need Chrome and Python 3.9 or later, as above.
- `system/` is for your product's own interface. Your marketing design system stays in `Design/`, and the passes never read it for a product screen.
