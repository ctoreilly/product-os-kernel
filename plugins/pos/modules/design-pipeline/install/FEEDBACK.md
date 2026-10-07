# Design feedback log

The design corrections that apply to every design, each as a rule with the case that produced it. A correction to a single project lives in that project's `FEEDBACK.md`, not here, and reaches this file only through a merged pull request, usually opened when a run owner elevates it at the project's final review. Every pass reads this file in full before starting, then the project's, and pass 2 checks each rule by name in `PRINCIPLES-CHECK.md`. A rule here outranks a pass's own judgement; if a rule seems wrong for the case in hand, follow it and say why in the pass's decisions file.

Newest first. Each entry: date, who raised it and what they said, the rule, the pass that owns it, the case.

F1 to F5 ship with the module. They are the mistakes this pipeline was built to stop, so the pass files cite them by number. Their cases are invented, set in the fictional company the plugin's examples use, and they carry no date. Keep them, reword them, or replace their cases with your own as your runs produce better ones; pass 1 cites F5 and pass 3 cites F1, so keep a rule under each of those numbers.

---

## F5. Draw the working surface clean before drawing it open

- **Raised by:** the run owner at a concept check, who could not judge the editor because a menu covered it on most screens.
- **Rule:** Every key screen shows the working surface with nothing open, so it can be judged on its own; open menus and popovers are drawn as separate states, placed where they open.
- **Owner:** pass 1 draws it; pass 2 keeps it.
- **Case:** A recipe card editor, pass 1. The ingredient list was the part the run owner wanted to judge, but most screens drew it with the ingredient picker or the yield editor open over it, so the list itself could not be read. Good looks like one clean render of the editor per key screen, with each open state beside it.

## F4. Start from what ships

- **Raised by:** the run owner, who handed over screenshots of the production screen after the design had been through review without them.
- **Rule:** When the feature already exists in production, the design starts from the production screen, gives every existing control a place, and says where each one went.
- **Owner:** pass 1.
- **Case:** Order guide editing. Pass 1 designed from the PRD and a designer's mocks and never saw the shipped order guide page, which already lets a kitchen manager override a pack size, set a cut-off, reorder items by dragging and hide an item. After three review rounds the design still had no place to hide an item, and no reviewer noticed. Good looks like the production page's controls listed with the redesign's place for each, before any layout option is drawn.

## F3. Accurate to code is not the same as well designed

- **Raised by:** the run owner, after two runs produced screens that matched the shipped code closely but read as a junior designer's first idea rather than an engineering-ready design.
- **Rule:** Judge a design first on how well it solves the user's problem; fidelity to tokens, components and code is required but never compensates for a weak design.
- **Owner:** all passes. Pass 1 exists because of this rule, and passes 2 and 3 may not trade design quality for fidelity without flagging it.
- **Case:** Two runs of a delivery receiving screen sourced nearly every region from the right files, and both repeated the layout mistake in F2. The accuracy work was real; the design underneath it was the default first idea, never challenged.

## F2. The task being done owns the width; don't squeeze it with a side panel

- **Raised by:** the run owner, who saw separate runs make the same layout choice and squeeze the working space with a preview down the side.
- **Rule:** The area where the user does the work gets the full width of the page. Supporting information (previews, summaries, help) goes where the user needs it without compressing that area: at the point of the decision it informs, or after the work, never as a permanent side column beside a dense editor.
- **Owner:** pass 1 decides layout; pass 2 checks it; pass 3 must not reintroduce it.
- **Case:** A rules editor for a central order guide, where an operations manager writes rules row by row, each row an item, a condition and a value. Most runs put a live preview of each location's guide in a panel about a quarter of the page wide down the right side. The rule editor lost that width, so item names truncated, the value column cramped, and pass 3 had to shrink the item picker to fit real components. The run the owner judged better kept the rules at full width, showed each rule's effect where the rule is edited, and put the full preview below the rules. A side panel is the default first idea for "show a live result"; treat it as a choice to argue for, not a starting point.

## F1. Extract a region that already exists; never hand-write it

- **Raised by:** the run owner, who found several defects in a rebuilt page and traced every one to a region written from a description rather than taken from source.
- **Rule:** Any region that already ships (chrome bars, list pages, wizard shells, dialogs, tiles) is extracted from its source through `system/library/SOURCES.md`, or left visibly blank and labelled. Never draw it from memory or a screenshot.
- **Owner:** pass 3. Passes 1 and 2 may approximate existing regions, and must mark them as approximations for pass 3 to replace.
- **Case:** A count sheet page, first rebuild: the count list was extracted, and the app bar, module nav, count area tabs and header were hand-written. Every defect was in a hand-written region; the second rebuild extracted them and the defects went away.
