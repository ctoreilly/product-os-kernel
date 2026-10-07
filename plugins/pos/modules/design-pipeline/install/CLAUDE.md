# Design pipeline

The pipeline that takes a feature from its inputs to engineering-ready screens of the product, with the design system it builds on. It was installed by `/pos:add-module design-pipeline`; the method itself runs from the `pos` plugin, and `RUNBOOK.md` says who runs it and how.

- `FEEDBACK.md`: the team feedback log, the rules every design follows. It changes only through a pull request.
- `templates/`: the `STATE.md` and `FEEDBACK.md` each run starts from.
- `runs/`: one project folder per feature, kept on each laptop and never committed.
- `system/`: the product UI design system the passes read. Tokens, component inventory, principles, decisions, Figma screen index, and `library/` with `SOURCES.md` and any extracted pages pass 3 reuses. It ships as samples; `system/CLAUDE.md` says how to fill each part from your own code and Figma file.

Paths in every file resolve from this folder, except `Context/` and `Design/`, which sit at the repository root.

## Load for

- Running a feature: `/pos:design-pipeline <feature>`, or `/pos:design-pipeline runs/<folder>` to continue a run. The skill reads the pipeline's `pipeline.md` from the plugin and gives each stage's agent the path of its method file.
- Building or reviewing a mockup outside the pipeline: `system/CLAUDE.md`.
