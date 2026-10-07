---
name: harvest
description: Maintainer only. Turns a folder the maintainer built in his private, company-specific copy of the system into a public kernel module or kernel change, plus any starter files, on a review branch. Invoked as /harvest <absolute path in the private repo>.
argument-hint: <absolute path in the private repo> [module name]
disable-model-invocation: true
---

# Harvest

The maintainer runs a private copy of this system that names his company, its customers, and his colleagues. When something he built there is worth sharing, this skill makes a generic copy of it in the public repos, on a branch he reviews before anything is pushed. The private copy is the source and is never changed.

The two public repos:

- **Kernel**: this repo. Method that runs lives in `plugins/pos/`: `agents/`, `skills/`, `hooks/`, and `modules/<name>/`.
- **Starter**: the `product-os` folder next to this repo, the repo a user clones and owns. If it is not there, ask the maintainer where it is.

The argument is an absolute path to a folder or file in the private repo. The module name is the second argument if given, otherwise the source folder's name. Call it `<name>` below.

## Hard rules

- Never write, move, delete, or run a git command that changes anything under the source path or anywhere in the private repo. Reading, `git log`, `git status`, and `git diff` there are fine.
- Nothing is written to either public repo before the maintainer approves the classification.
- Provenance stays private. Nothing in either public repo names the source path, the private repo, or the company.
- Never push, and never open a pull request, without the maintainer's explicit go in this conversation. A finished harvest is not that go.
- Any blocking leak scan hit stops the harvest until it is fixed.

## 1. Pre-flight

Check these and stop with a plain explanation if any fails:

- The kernel repo and the starter are each on `main`, with a clean working tree, and `main` has at least one commit. A branch cut from a repo with no commits has nothing to compare against; ask the maintainer to make the first commit on `main` himself.
- The private term lists exist: `hard-terms.txt` and `account-names.txt` in `$POS_LEAKSCAN_DIR`, else `$POS_DATA/pos-kernel/`, else `~/POS-Data/pos-kernel/`. Without them the leak scan cannot see company names, so a harvest is unsafe.
- Read the module contract at `plugins/pos/modules/README.md` and one existing module's `MODULE.md` (for example `plugins/pos/modules/call-sync/MODULE.md`) so the new module matches them.
- Read the starter's `System/writing-standard/writing-guide.md` in full. It governs the voice of everything you write.

## 2. First harvest or update

Look for `$POS_DATA/pos-kernel/harvests/<name>.json` (`POS_DATA` defaults to `~/POS-Data`).

- **No record**: a first harvest. Every source file is in scope.
- **Record exists**: an update. Compute the sha256 of every current source file and compare with the record:
  - **Changed**: the hash differs. Show the maintainer the source diff for each, from the snapshot the record points to: `diff -u <snapshot>/<file> <source>/<file>`.
  - **New**: not in the record. Classify it as in a first harvest.
  - **Deleted**: in the record, gone from the source. Propose removing or keeping its public destination.
  - **Unchanged**: same hash. Leave it and its public copy alone.

  If the record's source path differs from the argument, ask which one is right before going further.

## 3. Read the source

Read every text file in scope in full, not a sample. For binary files (images, fonts, PDFs), list each with its type and size; they are classified by name and place. Skip `.DS_Store`, `__pycache__/`, and anything the source repo's `.gitignore` excludes, and say what you skipped. Run outputs and work product (for example a `runs/` folder) are excluded.

## 4. Classify, then stop for approval

One rule decides where each file goes:

- **Kernel**: method that runs. Agents, skills, hooks, and a module's method files (its stage instructions, scripts, review criteria). These go to `plugins/pos/agents/`, `plugins/pos/skills/<skill>/`, `plugins/pos/hooks/`, or `plugins/pos/modules/<name>/`.
- **Starter or installs**: files a user will edit as their own. Templates, `CLAUDE.md` routers, schemas, and empty slots. If the file belongs to a module, it lives in the module folder and is listed in the module's `installs` with `from` and `to`, so `/pos:add-module` copies it into the user's repo. If it belongs to the core system, it goes to the same path in the starter.
- **Neither**: anything naming the company, a customer, a colleague, internal figures or dates, or holding company-specific design system content (its tokens, components, screens, logos, icons, vendor styles). If the method needs what such a file provides, the module gets an empty slot in its place (step 6).

Present one table: source file, class, public destination, and the reason in a few words. Under it, list the empty slots you will create, and any file where the method depended on company specifics and you had to choose. Then stop. Ask for approval in plain prose and wait; do not offer clickable options that move past this point. Write nothing until the maintainer approves, and apply any change he makes to the table.

## 5. Branch

In the kernel repo, from `main`: `git switch -c harvest/<name>-<yyyy-mm-dd>` with today's date. If that branch exists, add `-2`, `-3`, and so on. Do the same in the starter only if a file goes there.

## 6. Generalise each file

Write each approved file to its destination by these rules. The goal is the same method with the company removed, not a simpler method.

- **People.** The owner's name becomes "the owner", or "the run owner" where one person runs a process. In instructions to Claude, write "the owner, named in the root `CLAUDE.md`". "<Name> approves" becomes "the owner approves". Colleagues are removed or become a role ("the engineering lead").
- **Company, product, and platform.** Each reference becomes a lookup in the user's own Context files: `Context/company/` (overview, strategy), `Context/product/` (platform overview, glossary), `Context/customers/` (ICP, personas, use cases), `Context/market/` (competitive landscape, one file per competitor), `Context/messaging/` (messaging framework, proof library), `Context/help-center/` (how to fetch help articles). Example: "check how <product> handles report filters" becomes "check `Context/product/platform-overview.md` for how the feature behaves today".
- **Design system content.** Company tokens, components, screen indexes, and libraries become an empty slot: a folder with a `README.md` saying what goes there, the shape the method reads (file names, keys, one invented sample entry), and a populate guide telling the user how to fill it from their own code, Figma file, or brand guide. The method files keep reading the same paths.
- **Worked examples.** Replace with neutral invented ones, in a different industry from the source. Inside a module, use the fictional company in `plugins/pos/examples/`, as the module contract requires; elsewhere, a plain B2B product with no company name (for example a team-scheduling feature for operations managers). Use angle-bracket slots (`<feature>`, `<persona>`, `<competitor>`) where a slot is clearer than an example.
- **Everything else company-specific.** Customers, competitors, internal findings, figures, dates of internal events, Slack channels, and industry vocabulary used as domain terms are removed. A passage that only makes sense for the company is cut, not replaced, unless the method needs it to work.
- **Paths.** Plugin files find themselves through `${CLAUDE_PLUGIN_ROOT}` and the user's repo through `$CLAUDE_PROJECT_DIR`. Settings come only from the keys in the starter's `pos.config.json`; scripts read it with `jq` and stay silent when it or a key is missing. Customer data stays under `$POS_DATA`.
- **Voice.** Direct, first person where a position is stated, plain words, `-` for bullets, hyphens and never em dashes, no placeholders like TBD in prose.
- **Claude Code specifics stay.** Skills, agents, hooks, and subagents are how the system runs.

For a module, write `plugins/pos/modules/<name>/MODULE.md` with the frontmatter the contract defines (`name`, `version`, `description`, `needs`, `installs` with `from` and `to`, `config`, `owner_gates`) and the body the contract sets out: what it does, how to run it, how to tell it worked, then any things to know. `needs.context` lists the Context files the method reads, `config` the `pos.config.json` keys it adds, and `owner_gates` every point where the owner approves before the run goes on. Add the module to any index that lists modules, such as the kernel `README.md`.

On an update, change only the public files whose sources changed. Carry the meaning of each source diff into the public file; do not regenerate the public file from scratch, because it may hold review edits the source never had. Bump the module's `version` by the contract's rules: patch for a fix that changes no installed file or config key, minor for a new installed file, key, or flag, major when an installed file's structure changes.

## 7. Leak scan

Run the scan on every file you wrote, then on both repos whole:

```
python3 maintainer/leakscan.py <each file written>
python3 maintainer/leakscan.py . ../product-os
```

- **HARD, NAME, OWNER, HOME, DASH** block. Fix the public file and rerun until there are none. A NAME hit can be an ordinary word that matches a customer name; show it to the maintainer, and only with his agreement add it to the private `allow.txt` as `path:line-substring`. Use `maintainer/allow-public.txt` only for a hit that is safe to name in public.
- **SOFT** is for review. Each hit must be an everyday use of the word, not domain vocabulary from the private copy. Fix it or list it with a reason.

Also run `claude plugin validate plugins/pos` if you touched the plugin.

## 8. Commit

Stage only the files this harvest wrote, by name, and commit on the branch in each repo with a message like `Harvest <name>: <what a user gets, in one line>`. The message must pass the same scan: no source path, no company terms.

## 9. Record provenance, privately

Write `$POS_DATA/pos-kernel/harvests/<name>.json`:

```json
{
  "name": "<name>",
  "source": "<absolute source path>",
  "harvested": "<yyyy-mm-dd>",
  "kernel": { "branch": "harvest/<name>-<yyyy-mm-dd>", "commit": "<sha>" },
  "starter": { "branch": "<branch or null>", "commit": "<sha or null>" },
  "snapshot": "$POS_DATA/pos-kernel/harvests/<name>/snapshot/",
  "files": {
    "<path relative to source>": { "sha256": "<hash>", "class": "kernel|starter|installs|neither", "dest": "<public path or null>" }
  }
}
```

Record every source file, including those classed neither, so an update can tell new from changed. Copy each source file into the snapshot folder at the same relative path, replacing the previous snapshot, so the next update can show a diff. If the maintainer later discards the branch, ask before deleting the record.

## 10. Hand over for review

Tell the maintainer, in a few lines:

- What a user gets from this harvest, in one sentence.
- The branch in each repo, and how to review it: `git diff main...<branch>` in each repo, or open the files listed.
- How to try it: in a scratch clone of the starter, run `claude --plugin-dir <kernel>/plugins/pos` and run the module's first stage.
- The empty slots and judgement calls from step 4, and the SOFT hits you kept.

Then wait. When he gives the go, push the branch in each repo and open a pull request with `gh pr create`. After he merges, `/release` publishes it.
