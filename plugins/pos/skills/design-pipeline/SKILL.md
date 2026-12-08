---
name: design-pipeline
description: Runs the design-pipeline module, which takes a feature from a PRD to engineering-ready screens through a brief, three design passes, two reviews and four owner gates. Starts a new run for a named feature, or continues the run in a named run folder from where its STATE.md says it stopped. Run explicitly as /pos:design-pipeline <feature or run folder>.
disable-model-invocation: true
argument-hint: "<feature or run folder>"
---

# Design pipeline

Work from the repo root (`$CLAUDE_PROJECT_DIR`). The argument is `$ARGUMENTS`.

## Where things are

- **The method** is in the plugin, at `${CLAUDE_PLUGIN_ROOT}/modules/design-pipeline/`: `pipeline.md`, `brief-writer.md`, `pass-1-designer.md`, `pass-2-platform.md`, `pass-3-components.md`, `review-concept.md`, and the worked brief in `examples/`.
- **The run** is in the user's repo, at `Operations/design-pipeline/`: the team `FEEDBACK.md`, `templates/`, `system/`, and one folder per feature under `runs/`.

## 1. Check the module is installed

The module is installed when `.pos/modules.json` has an entry under `modules` named `design-pipeline`, or `modules` in `pos.config.json` lists it, as an object with that `name` or as the bare string:

```bash
jq -e '.modules["design-pipeline"]' .pos/modules.json >/dev/null 2>&1 || jq -e '.modules[]? | select((if type == "object" then .name else . end) == "design-pipeline")' pos.config.json >/dev/null 2>&1
```

If neither holds, or `Operations/design-pipeline/` does not exist, say the module is not installed, tell the user to run `/pos:add-module design-pipeline`, and stop.

## 2. Start or continue

Read `${CLAUDE_PLUGIN_ROOT}/modules/design-pipeline/pipeline.md` in full and follow it.

- **The argument names a folder under `Operations/design-pipeline/runs/`**, by its full path or its folder name. Continue that run: read its `STATE.md`, say in one line which stage it stopped at and what it waits on, and pick up from there.
- **The argument names a feature.** Start a new run as step 1 of `pipeline.md` says, with the folder `runs/<yyyy-mm-dd>-<feature>/` using today's date and the feature as a short lowercase slug. Ask the user for the inputs if they have not named them.
- **No argument.** List the folders under `runs/` with the stage each `STATE.md` records, and ask whether to continue one or start a new run.

## 3. Give each agent absolute paths

Subagents get no path substitution, so a fresh agent cannot resolve a plugin variable. When `pipeline.md` says to run a stage as a fresh agent, give it:

- the absolute path of that stage's method file, `${CLAUDE_PLUGIN_ROOT}/modules/design-pipeline/<file>`, with the variable already resolved
- the absolute path of `Operations/design-pipeline/` in the user's repo, which the method files resolve their paths from
- the absolute paths of the run folder and anything else `pipeline.md` names for that stage

For the brief writer, also give the absolute path of `${CLAUDE_PLUGIN_ROOT}/modules/design-pipeline/examples/BRIEF-suggested-pars-review.md`.

Stop at every gate `pipeline.md` names and wait for the run owner's answer.

To put a finished screen into Figma, the user runs `/pos:figma-export`; the pipeline does not export on its own.
