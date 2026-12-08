---
name: figma-export
description: Use when a designer wants a design pipeline screen in Figma to take over, on requests like "export screen 04 to Figma," "pull this pass 3 screen into Figma," or "put the pass 2 screens in my Figma file." Runs only when the design-pipeline module is installed; otherwise points to /pos:add-module design-pipeline. Places each element as the Figma component the user's designers already use, as recorded in the module's name map, names anything without one as new, and reports how every element landed. Run explicitly as /pos:figma-export; auto-invocation is about 70% reliable.
argument-hint: "<screen html file(s)> [Figma file URL]"
---

# Figma export

Takes a pass 2 or pass 3 screen from a design pipeline run and builds it in a Figma file, so a designer can pick it up without swapping elements for library components. Every component it places is one the user's designers place in finished designs, through the name map in `Operations/design-pipeline/system/figma-export/`. Work from the repo root (`$CLAUDE_PROJECT_DIR`). The argument is `$ARGUMENTS`.

## 1. Check the module is installed

The module is installed when `.pos/modules.json` has an entry under `modules` named `design-pipeline`, or `modules` in `pos.config.json` lists it, as an object with that `name` or as the bare string:

```bash
jq -e '.modules["design-pipeline"]' .pos/modules.json >/dev/null 2>&1 || jq -e '.modules[]? | select((if type == "object" then .name else . end) == "design-pipeline")' pos.config.json >/dev/null 2>&1
```

If neither holds, or `Operations/design-pipeline/system/figma-export/` does not exist, say the module is not installed, tell the user to run `/pos:add-module design-pipeline`, and stop. If the folder exists but lacks `name_map.py`, the install predates the export; tell the user to run `/pos:upgrade` and stop.

## 2. Check the name map

Read `Operations/design-pipeline/system/figma-export/README.md` once. Then count the rules: `jq '.rules | length' Operations/design-pipeline/system/figma-export/name-map.json`.

If it is 0, the map is an empty slot: an export would land every element as a frame named NO MATCH. Say so and offer to fill the map with the user first, following "Filling the name map" in that README. Export anyway only if the user says to.

## 3. Inputs

- One or more screen HTML files from a run's `pass2/screens/` or `pass3/screens/`. Every element the exporter places needs a `data-component` attribute, which both passes already write.
- The target Figma file, as a URL or file key. If the user gives none, ask; don't create a file unasked.

## 4. Steps

Run the scripts from the repo root with `python3 -I`, and keep their output in a scratch folder outside the repo.

1. Load the Figma `figma-use` skill, and `figma-generate-design` if it is available. Their rules apply to every `use_figma` call below. If the Figma tools are not connected, say so and stop.
2. Measure each screen: `python3 -I Operations/design-pipeline/system/figma-export/measure.py <screen.html> <scratch>/<name>.json`.
3. Plan it: `python3 -I Operations/design-pipeline/system/figma-export/plan_export.py <scratch>/<name>.json <scratch>/<name>/ "<frame name>"`. This writes `batch-NN.js` files and `plan.json` with the counts, and names any screen component the map has no row for.
4. Send each `batch-NN.js`, in order and unchanged, as one `use_figma` call on the target file. Batch 01 creates the frame on a page named Exports, replacing a frame with the same name; later batches add to it. If a batch fails, rerun from batch 01.
5. If a call returns `failedImports`, stop and say which components failed. Don't substitute a different component; the map changes only in `name-map.json`, then is rebuilt with `build_map.py` and re-checked as `import-check.md` describes.
6. Take one screenshot of the frame and compare it with the screen. Report visible defects as they are.

## 5. Report

Lead with the frame link and how the elements landed, using `plan.json`. The base is every visible element except the run's new designs:

- placed as a component the map lists as the same component
- placed as a component matched by role, which doesn't count until a side-by-side check confirms it
- inside a placed component
- text with a library style, and layout frames
- no library component, named "NO MATCH" in Figma

Give the new design's elements, named "NEW" in Figma, as a separate count. They never count toward the target. List the components `plan.json` reports with no row in the map, so the user can add them.

## Limits

- A component with no `settings` in its rule lands in its default variant with its first text set, so a designer may need to change its variant, though not swap it. Add `settings` to the rule when an export shows one.
- Layers are positioned absolutely, not in auto-layout, and colours and type are raw values rather than library variables and text styles.
