# The system

Your product's UI design system: the tokens, components, principles and reference screens behind any mockup of the product itself. The marketing system in `Design/` covers marketing surfaces (decks, one-pagers, web pages) and does not apply here. Product screens and marketing pages usually differ in palette, type and density, and mixing the two is the most common way to get a product mockup wrong.

- `tokens/`: generated values. `colors.json`, `typography.json`, `layout.json`, and `product.css`, the custom-property layer a mockup imports.
- `scripts/build-tokens.py`: the generator. Edit values there and re-run; never hand-edit a file in `tokens/`.
- `components/INVENTORY.md`: the components your product's UI is built from, with their Figma nodes and import paths.
- `PRINCIPLES.md`: your product design principles, with worked do-and-don't pairs.
- `DECISIONS.md`: the values your sources disagree on and what this system chose. Read before treating any layout number as fact.
- `reference/SCREENS.md`: which Figma frame to measure for which pattern.
- `figma-export/`: the name map from your screen components to the Figma components your designers use, and the scripts the `figma-export` skill runs to put a pass 2 or pass 3 screen into Figma. `figma-export/README.md` says how to fill the map.
- `library/SOURCES.md`: where each layer and area of the product lives in code, and which source wins when they disagree. `library/README.md` says what an extracted page is and how to build one.

## Every file ships as a sample

Every markdown file here except this one, `library/README.md` and `figma-export/README.md` opens with a `> Sample.` line and holds one invented entry to show its shape, and the token files carry a sample status while `SAMPLE = True` in `scripts/build-tokens.py`. A file that still carries either mark has not been filled, and the passes treat it as missing: they say which layer is missing in their decisions file and use neutral values marked as such, rather than inventing your product's. Fill a file, then delete its `> Sample.` line, or for the tokens set `SAMPLE = False` and re-run the script.

The order that pays back fastest:

1. `tokens/` through `scripts/build-tokens.py`, from your product's theme or token file in code. Every mockup reads these.
2. `components/INVENTORY.md`, from your component library's exports.
3. `library/SOURCES.md`, so pass 3 can read real code.
4. `reference/SCREENS.md`, from your product's Figma files.
5. `PRINCIPLES.md` and `DECISIONS.md`, as you meet them.
6. `figma-export/name-map.json`, only when designers will take screens into Figma; its README gives the steps.

Ask Claude to fill any of them; each file's populate guide says what to read.

## Load for

- Building or reviewing a product mockup: `tokens/product.css`, `components/INVENTORY.md`, and the matching entry in `reference/SCREENS.md`.
- Checking one value: the matching file in `tokens/`, then `DECISIONS.md` if it looks contested.
- Judging whether a design serves the user: `PRINCIPLES.md`.

## Sources of truth

Where code and Figma disagree, code wins, because code is what ships. Figma is the source only for what code does not carry, such as line height or elevation when your theme leaves them out, and for what is not yet built. Record each disagreement you settle in `DECISIONS.md`.

Keep this folder self-contained: no path here should point outside `Operations/design-pipeline/` except `Context/`.
