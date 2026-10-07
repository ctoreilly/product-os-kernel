# Reference screens

> Sample. Replace the rows below with frames from your own Figma files, then delete this line.

Frames in your product's design files worth measuring against, by what they demonstrate. Pull one before building the matching pattern. The brief writer names the area's frames from here, pass 1 reads it for how neighbouring screens are composed, and the concept review checks pass 1's picture of today's product against it.

## Files

| File | Key | Best for |
|---|---|---|
| `<design file name>` | `<file key>` | List pages, dialogs, empty states |

## By pattern

One heading per pattern, each with the frames that show it best: node id, file, and one line on what the frame demonstrates. Prefer frames that are fully vector, so the Figma tools return real geometry rather than a picture.

### App shell

What every screen carries: the bars, their heights, and where a left nav appears.

### List page

- `1234:5678` `<design file name>`, sortable table with status pills, a filter row and pagination

### Dialog

### Form and validation

### Wizard

### Empty and error

## Known gaps

Patterns with no reference frame, and what to build them from instead (usually the component in code).

## Cautions

Frames that look usable but are not: image captures with no geometry, near-duplicate permutations, deprecated component sets left in the library, and any deliberate second surface (a customer-branded portal, for example) that must not be averaged into the main patterns.

## How to fill it

- List the design files your product team works in and their keys (the part of the Figma URL after `/design/`).
- For each pattern heading, open the files that use it and take the one or two frames that show it most completely. Use the Figma tools' metadata call to confirm a frame is vector before listing it.
- Write what each frame demonstrates in a line, so a pass can choose without opening every one.
