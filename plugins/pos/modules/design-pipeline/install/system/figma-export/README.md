# Figma export

Puts a pass 2 or pass 3 screen into Figma as the components your designers already use, so a designer can take it over without swapping elements for library components. The `figma-export` skill runs it (`/pos:figma-export`); this folder holds the map and the scripts.

The Figma side comes from components your designers actually place in finished designs, not from the whole library and not from matching against production. Where finished designs and production disagree, production is the source of truth for the design, but the export uses the components designers work with.

## Files

- `name-map.json`: the rules, one per screen component, saying which Figma component to place, how sure the match is, and how to set its variants. It ships empty. Edit here.
- `NAME-MAP.md`: the rules as a table for review, written by `python3 -I build_map.py`. Never edit it.
- `build_map.py`: validates `name-map.json` and writes `NAME-MAP.md`. With `--scan <screens>` it counts the `data-component` values in your screens and marks the ones with no row.
- `import-check.md`: the last check that every key in the map imports from a published library, and the versions designers place that do not.
- `measure.py`: renders a screen in headless Chrome and records every `data-component` element's box, style and text.
- `plan_export.py`: decides what each element becomes (library instance, text, frame, or a frame named NEW or NO MATCH), counts the result, and writes the `use_figma` batches.
- `figma_build.js`: the Figma side of each batch.

## How an element is counted

The base is every visible element except the run's new designs and annotations. An element counts toward the target when it is placed as a component the map lists as the same component, or sits inside one. A match by role counts only after a side-by-side check confirms it; then its rule changes to `same`. Text with a library style and layout frames need no component. New designs are named NEW in Figma and reported separately; they never count.

## Filling the name map

The map starts empty. Until it has rows, an export still runs, but every element lands as a frame named NO MATCH. Ask Claude to do the steps below with you; each one is a short read of your own files. The steps that call Figma (the walk in step 2, the import check in step 5 and the export in step 6) haven't been run against a real Figma file yet, so check what each returns before relying on it.

1. **List what your screens use.** Run `python3 -I Operations/design-pipeline/system/figma-export/build_map.py --scan Operations/design-pipeline/runs` from the repo root. It prints each `data-component` value in every run's screens with a count, most used first, and marks the ones with no row. Start from the top. The names come from `system/components/INVENTORY.md` plus `NEW:` for the run's new designs.
2. **Find what your designers place.** Name one or more Figma pages that hold finished designs, the ones designers hand to engineering, in preference to the library file itself. Ask Claude to run a read-only `use_figma` call that walks the instances on those pages and returns, for each distinct main component, its name, its key, whether it belongs to a component set (then the set's name and key are the ones to use), and the pages it appears on. If you have no finished pages, list the component sets in your library file with their keys instead, and expect to confirm more rows by eye. Keys come from a published library; a component that lives only in a working file has no key the exporter can import.
3. **Write one row per screen component.** Pair each name from step 1 with a Figma component from step 2, and choose the match:
   - `same`: the same component under the same or the obvious name.
   - `judged`: matched by role only. It places, and it does not count until step 6 confirms it.
   - `text` or `layout`: a plain layer that needs no component, such as a typography wrapper or a container.
   - `none`: nothing in the library fits. The element lands as NO MATCH.
   - `absorbed`: it sits inside another component and needs nothing of its own.
   Prefer the version designers use most. When the most-used version is unpublished, record it in `import-check.md` and map the published one.
4. **Add icons.** List each icon your designers place under `icons.components`. A screen element whose `data-component` is the `icons.code` value and whose text is a glyph name maps to the icon named `figma_prefix` plus the glyph, or to the name `alias` gives.
5. **Validate.** Run `python3 -I Operations/design-pipeline/system/figma-export/build_map.py`. It rejects a row with no key, a bad match value or a repeated code, then rewrites `NAME-MAP.md`. Then run the import check and fill `import-check.md`.
6. **Confirm by eye.** Export one screen, put the Figma frame beside the screen, and for each `judged` row decide whether the designers would accept the component. Change the ones that pass to `same`; the rest stay `judged` or become `none`.
7. **Add settings where the default variant is wrong.** A component with no `settings` lands in its default variant with its first text layer set to the element's text. Add a `settings` object to the rule when an export shows a variant that needs changing.

A map built this way has no machine-read count of how many finished pages use each component. Step 2 gives you that evidence once; keep the page names with the rows you wrote from it, in `note`, so the next person can see why each match was made.

## The shape of name-map.json

```json
{
  "rules": [
    {
      "code": "Button",
      "figma": "Button",
      "key": "0123456789abcdef0123456789abcdef01234567",
      "kind": "SET",
      "match": "same",
      "note": "Sample row. From the Order review and Order sent pages.",
      "settings": {
        "props": {"Type": "Secondary", "Size": "Medium", "State": "Default"},
        "variants": [
          {"when": {"max_height": 32}, "props": {"Size": "Small"}},
          {"when": {"has_label": false}, "props": {"Type": "Icon Only"}}
        ],
        "text_property": "Button Label",
        "icon_side_props": {"left": "Has Icon Left", "right": "Has Icon Right"},
        "swap_icon": true
      }
    },
    {"code": "Section", "figma": null, "key": null, "kind": null, "match": "layout", "note": "Container frame."}
  ],
  "icons": {
    "code": "Icon",
    "figma_prefix": "ic_",
    "alias": {"warning_amber": "ic_warning"},
    "components": [{"name": "ic_close", "key": "<40-character key>", "kind": "SET"}]
  }
}
```

The example is a sample from the fictional Tallyfold. The file itself ships with `"rules": []`.

A rule's `code` matches a screen element's `data-component` exactly, or as a prefix followed by a space, `/`, `:` or `,`, so one row for `Button` also covers `Button / contained`. `kind` is `SET` for a component set and `COMPONENT` for a single component. `NEW` and `Annotation` are built in; do not add them.

A rule's `settings` object is optional and uses these keys:

- `props`: variant and boolean properties set on every placed instance.
- `variants`: a list of `{"when": {...}, "props": {...}}`, applied in order over `props`. A `when` can test `code_contains`, `text_contains`, `max_height`, `min_height`, `has_label`, `has_icon`, `icon_side` (`left` or `right`) and `align` (`left`, `center` or `right`); all its tests must hold.
- `props_from_text`: `{"prop": "Type", "options": ["Draft", "Sent"]}` sets `prop` to the first option the element's text or code contains, for a status chip.
- `text_property`: the component's text property that receives the element's label. Without it the label goes into the first text layer. `"label": false` sets no text, and `max_label` caps its length.
- `icon_side_props`: the two boolean properties that show an icon on the left or the right of the label.
- `swap_icon`: swap the component's icon slot for the icon the screen shows, sized to the screen's icon. `icons.slot_pattern` is the regular expression for the slot layer's name, `^ic_` by default.
- `hide_other_text`: hide the component's other text layers.
- `hide`: names of layers to hide, such as a sample chart in a bubble.
- `replace`: `{"from": "to"}` text replacements, for a label that is an override.
- `borders`: `{"top": 0, "right": 0, "bottom": 1, "left": 0}` stroke weights, for a table cell that draws only row lines.
- `tabs_from`: the `data-component` of the tabs inside a tab bar, so each tab gets its label.
- `labels_from`: the `data-component` of the buttons inside a segmented control, so each segment gets its label.
- `split_columns`: `{"body_row": "<code>", "cell": "<code>"}` splits a header row's tab-separated labels into one component per column, aligned to the first body row's cells.

## Keeping the map current

- When a team ships a new finished page that uses components the map lacks, repeat steps 2 and 3 for it, then rerun `build_map.py`.
- After changing a rule's key, re-run the import check and update `import-check.md`. A key that does not import is never left in the map.
- When the export reports components with no row in the map, add the rows and export again.

## Limits

- Layers are positioned absolutely, not in auto-layout, and colours and type are raw values rather than library variables and text styles.
- Elements with no matching component are drawn by hand as plain frames named NO MATCH, and need rebuilding by the designer.
- A component with no `settings` lands in its default variant.
