# Import check

> Sample. Replace the row below with the results of your own check, then delete this line.

The exporter places a component by importing its key, and only a component published in a library can be imported. This file records the last check of every key in `name-map.json`, so a key that does not import is never left in the map.

## How to run it

Ask Claude to import every key in `name-map.json` (each `rules[].key` and each `icons.components[].key`) into a scratch Figma file you name, with `importComponentSetByKeyAsync` for a `SET` and `importComponentByKeyAsync` for a `COMPONENT`, through a `use_figma` call that touches nothing outside that scratch file. Then write the date, the scratch file's key and the count of keys that imported at the top of this file. Re-run it whenever the map changes or a Figma page is added to your evidence.

## Versions that cannot be placed

Designers often use a version of a component that sits in their own file and is in no published library. The exporter cannot place it, so the map uses a published version instead, and the row records both. Add one row for each such component you find while building the map.

| Component | Unpublished key | Pages using it | Placeable version the map uses instead |
|---|---|---|---|
| Order status chip | `a1b2c3d4e5f6` | 6 | `0f1e2d3c4b5a` (2 pages) |
