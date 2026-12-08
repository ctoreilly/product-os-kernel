# Name map: screen components to Figma components

> Sample. The map has no rows yet. Fill `name-map.json` as `README.md` describes, then run `python3 -I build_map.py`; this line goes away once the map has rows.

Each row says which Figma component the exporter places for a component the pipeline's screens use. It is written by `build_map.py` from `name-map.json`; edit the JSON, never this table. A row marked "needs a look" is matched by role and does not count toward the target until a side-by-side check confirms it; when it passes, change its match to `same` in `name-map.json` and rebuild.

| Screen component | Figma component | Key | Match | Note |
|---|---|---|---|---|

Icons: an element whose `data-component` is `Icon` maps by its glyph name to the library icon `ic_<glyph>`, for example `close` to `ic_close`, using the 0 icons listed under `icons.components`. A glyph with no icon in the list stays a plain layer and is reported.
