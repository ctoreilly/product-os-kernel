# Library

This folder holds `SOURCES.md` and, once you build them, extracted pages: static HTML copies of regions your product already ships, which pass 3 reuses instead of drawing those regions again. It ships with no extracted page, because an extraction only teaches the method when it points at real source files.

## What an extracted page is

A single HTML file that renders one region of the shipped product (the app bar, a list page, a wizard shell, a dialog) with no build step, using the product's real markup structure and styling read from source. Its header comment names the source file of every region it contains, so anyone can recheck it and pass 3 can see how a region is sourced. A region whose source could not be found is left blank and labelled `NOT EXTRACTED` rather than drawn from a screenshot or from memory, because a hand-written region is where defects hide (F1 in the team `FEEDBACK.md`).

Keep shared chrome in `shell/` (for example `shell/app-bar.html`) and a page of one area in `areas/<area>-<page>/`, with any script that generated it beside it.

## How to build one

Build one the first time a run needs a region, following pass 3's method:

1. Look the region up in `SOURCES.md`, and follow the precedence there when sources disagree.
2. Read the component and its styling from source with `gh`, cloning into a scratchpad. Take values from the theme and the component, not from a screenshot.
3. Write the HTML, annotating each region with its component and source path in the header comment.
4. Render it headless at 1440 wide beside a screenshot of the shipped page, and fix any drift.
5. Add any lookup `SOURCES.md` could not answer as a new row there.

Product logos, icons, fonts and vendored stylesheets an extracted page needs go in `assets/` and `vendor/` here. They are your product's files, so check your repo's rules before committing them.
