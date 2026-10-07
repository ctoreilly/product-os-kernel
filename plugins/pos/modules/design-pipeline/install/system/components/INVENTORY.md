# Component inventory

> Sample. Replace the row below with your own components, then delete this line.

What your product's UI is built from. Use a component from this list or say why none fits; never invent one. Pass 1 draws each control in the shape of its inventory component, pass 2 names it in a `data-component` attribute, and pass 3 builds from it.

## Shape

Open with the library: its package name, the repository it is published from, and how a component is imported, with one example import line. Then a table per group below.

### Mapped to Figma

Components whose Figma component and code component are linked, for example by Figma Code Connect.

| Component | Figma node | Import path |
|---|---|---|
| Button | `1234:5678` | `elements/buttons/Button` |

### The rest of the library

Published and usable, but not linked to Figma.

| Group | Components | Import prefix |
|---|---|---|

### Icons

Categories, counts and a few example names per category, and where the full list lives in code. Note where Figma and code name icons differently; code is the shippable set.

### Illustrations

The illustrations a pass should use for an empty or error state rather than drawing one.

### Variant matrices

For any component a mockup gets wrong often, its full variant list (type, size, state) and which size shipped screens actually use.

### House rules

The rules the library's own repository sets for using it, such as how styles are passed or what the library deliberately does not own.

## How to fill it

- **From code.** List the library's exports. A barrel file (`index.ts`) or the package's `exports` field gives the full set; `grep -rh "^export" src/` over the library's source is a fallback. Group them as the library's folders do, and write the import path a consumer uses.
- **From Figma.** If you use Code Connect, each mapping file names a Figma node for a code component; copy those into the first table. Otherwise, take the node id of each component set in your design system library file.
- **Icons and illustrations** come from the library's icon and illustration folders; count them per category rather than listing every name.
- When code and Figma disagree on what exists, code wins, and the disagreement goes in `DECISIONS.md`.
