# Decisions

> Sample. Replace the entry below with your own, then delete this line.

Values your sources disagree on, what this system uses, and what would change its mind. Everything here is a choice rather than a measurement, so it is separated from the tokens it feeds. Pass 2 reads it in full before applying any layout number.

## Shape

Open with one line naming the sources checked: the Figma files, the code repositories, and anything else you measured. Then one section per decision:

- The heading names the value and the choice.
- The body says which sources support it and which disagree, with what they say instead.
- The last line says what would overturn it.

Keep a final section, `Unresolved`, for values no source settles yet, each with what would settle it. A value listed there is also flagged in `build-tokens.py` so nothing passes as measured.

## Sample

Sources checked: `<your design system Figma library>`, `<the design files you measured>`, `<your component library and host app repositories>`.

### Content container: 1200px

Four of five design files use 1200, and the host app hardcodes 1200, making it the only width that appears in both design and code. Against it: one report page runs fluid, and one settings page uses 1140. No theme constant exists, so nothing settles this by authority.

Overturned by design naming a canonical width, or by a theme constant appearing in code.

## Unresolved

## How to fill it

Add an entry whenever filling `tokens/` or `components/INVENTORY.md` turns up two sources that disagree. Measure each source rather than recalling it, prefer code over Figma because code ships, and say which way you went and why. A pass that hits a contested value and finds no entry here logs it in its own decisions file; copy those back here.
