# The design pipeline

A set of Claude agents that takes a feature from a PRD to engineering-ready screens of your own product, working in the order a senior designer does: three different ideas first, then the full concept of the one you choose, then your product's look, then the components your code already ships. You decide at four gates along the way.

The pipeline is one I built and use. The example on this page is set at Tallyfold, a made-up company that sells inventory and ordering software to independent restaurants, and its feature, people and figures are invented.

## The problem

Ask an AI model to design a screen for a product that already exists and you get one of two failures. Without the product's design system, it draws a generic mockup that looks nothing like the product. With the design system, it draws something that looks right and is designed badly.

I tested the second failure before building anything. Two agents designed the same feature from the same PRD, one with the design system and one without. The design system made the screens match the product's look far more closely and changed nothing else: neither covered the requirements better, and on the quality of the design the one without it held its own. The work read like an early-career designer's: accurate, and junior. Accuracy was never the problem. The agent took its first idea, never challenged it, and then drew that idea very faithfully.

## How it works

The pipeline separates the decisions a senior designer makes, in the order they make them, and gives each to a fresh agent that sees only what its stage needs. Tallyfold's worked example is the weekly review of suggested pars: a kitchen manager looks over the week's changes to the quantities they keep on hand for each item, accepts most and overrides the few that are wrong.

1. **Brief.** An agent reads the inputs and today's product, states the problem and the test the design has to pass, and lists what only you can answer. Tallyfold's brief sets the test that simplicity survives new capability: the common review, 24 changes of which the kitchen manager accepts 22 and overrides 2, can't take more decisions or show more controls in the third release than in the first. Nothing is designed until you approve the brief.
2. **Directions.** A framer walks the existing product as its user and names three different ways to organise the feature. Three agents draw one each, in parallel, as a handful of greyscale screens of the main path only, so an idea is judged while it's still cheap to throw away. Tallyfold's design lead had already proposed a table that gains a column for each new capability, so the brief rules that model out and asks for three others.
3. **The full concept.** The direction you choose is extended into every screen, state and action, with a count of the controls and decisions at each release to prove the test holds rather than assert it.
4. **Your product's look.** The concept is translated into your product's UI, and every design principle and feedback rule is checked by name.
5. **Your components.** The screens are rebuilt on the components your code already ships, read from source. Anything new is flagged as new rather than invented quietly.

An independent reviewer judges the directions and the full concept and returns Proceed, Revise or Rethink, for up to three rounds. The reviewer is never the agent that did the work.

## Decisions that made it work

- **Ideas before fidelity.** The direction and concept stages can't see your code. Once an agent can see the components, it designs toward what's easy to build, so code only comes in at the last stage.
- **Extract what exists; never draw it from memory.** In an early rebuild, every defect sat in a part of the screen the agent had drawn from a description. Rebuilding those parts from the product's source removed them, so the last stage reads source for anything that already ships.
- **Corrections become rules with their case attached.** Every correction you make at a gate goes into a feedback log as a one-sentence rule plus the case that produced it, and every agent reads the log before it starts. The module ships five, set at Tallyfold: one came from a recipe card editor drawn with a menu open over the part the owner needed to judge, and now every key screen is drawn with nothing open first. A rule meant for every feature reaches the team's log only through a pull request.
- **People decide at four gates.** Agents propose and review. You approve the brief, choose the direction, accept the concept and sign off the build, and no stage moves on an agent's say-so.

## Result

On the first features I ran through it, the directions stage put organising ideas in front of me that the existing proposals hadn't considered, and the one I chose kept the common task as simple at the last release as at the first. The final screens are built from the product's own components, with every new one listed for engineering. Each correction I made on those runs is now a rule every later run reads, so the same mistake isn't made on the next feature.

## My role

I set the problem, designed the stages and gates, and was the run owner on the first features, which is where the feedback rules came from. Claude agents ran every stage and every review. The design system the stages read was extracted from the product's design files and code by the same agents, and I settled the values where the two disagreed.

## Build it yourself

### What you need

- Something to design from: a PRD, screenshots of today's product, a designer's proposal, or a paragraph of guidance.
- Your product's code, readable through the GitHub CLI (`gh`). The pipeline only reads it.
- Your design files, if you have the Figma tools connected to Claude. They're read only too.
- Google Chrome, for rendering each screen, and Python 3.9 or later.
- Your own copy of the Product OS starter, set up with `/pos:setup`, so the brief writer has your company overview, personas and glossary. [Start here](index.md) walks through it.
- Time to answer at the gates. Each run stops four times and waits for you.

### Setup

1. Run `/pos:add-module design-pipeline`. It adds `Operations/design-pipeline/` to your repo, with the team feedback log, the run templates and an empty `system/` folder for your product's design system.
2. Fill `system/` in the order `Operations/design-pipeline/system/CLAUDE.md` gives, tokens and the component inventory first. Ask Claude to do it, for example "fill the design pipeline's tokens from" followed by the path to your theme file. Until it's filled, runs still work, but they mark every token and component as a stand-in.
3. Read [Tallyfold's brief](https://github.com/ctoreilly/product-os-kernel/blob/main/plugins/pos/modules/design-pipeline/examples/BRIEF-suggested-pars-review.md) to see what a good brief asks for: the test, what the design must not copy, each task it has to cover from start to finish, the data to draw with, and the questions only you can answer.

### How to run it

- Put the inputs where Claude can read them and run `/pos:design-pipeline <feature>` from the repo root. Each run gets its own folder under `Operations/design-pipeline/runs/`, which stays on your laptop and is never committed.
- Answer at each gate. To pick up a stopped run, run `/pos:design-pipeline runs/<folder>`; the run's `STATE.md` says where it stopped.
- A finished run leaves the approved brief, the three directions with the review's ranking, the full concept and its reviews, the screens in your product's look with the principles check, and the final screens with a map of every component they use and a list of the new ones.
- When a correction at a gate should hold for every feature, propose it as a team rule; it reaches the shared log by pull request.
- With [the work board](work-board.md) installed, each run shows on its Processes page at the gate it's waiting on. [On the demo](work-board-demo/index.html#/card/o:design-pipeline), Tallyfold's suggested pars run waits for Maren to choose a direction.
