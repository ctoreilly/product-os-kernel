---
name: work-board
description: Opens the work board, the local page that shows what each of the owner's Claude desktop sessions is waiting on them for, and installs its two login jobs on first use after the owner's yes. Also rebuilds the menu bar count or takes the board off on request. Use for "open my work board", "set up the board", "the menu bar count is missing", or run explicitly as /pos:work-board.
---

# Work board

The board's code is in the owner's repo at `System/work-board/`, copied there by `/pos:add-module work-board`. `System/work-board/RUNBOOK.md` is the full account; `${CLAUDE_PLUGIN_ROOT}/modules/work-board/MODULE.md` says what it needs. Work from the repo root.

If the owner has not used a terminal before (`answers.git_experience` in `.pos/setup-state.json`), say what each command does in one plain sentence before running it.

## 1. Check it is installed

`System/work-board/install.sh` exists. If not, say the module isn't installed yet, offer `/pos:add-module work-board`, and stop.

## 2. Open it if it is already running

```bash
curl -s -m 2 http://127.0.0.1:8795/health
```

An answer of `{"ok": true}` means the board runs. Unless the owner asked to reinstall, rebuild the count or remove the board, open it with `open http://127.0.0.1:8795`, say so in one line, and stop.

## 3. Install it, on the owner's yes

When the board isn't running:

1. Run `System/work-board/install.sh --dry-run`. It checks the Mac and lists what it would write without writing anything.
2. If it stops on a check, relay its message and the fix it names, and stop. The common ones: the customer-data store doesn't exist yet (`bash System/setup/setup.sh` makes it), the repo sits under `~/Documents`, `~/Desktop` or `~/Downloads` (macOS stops login jobs reading those folders; move the repo to the home folder), or the Claude desktop app has no Code session yet.
3. Tell the owner, in plain words, what it will do: add two login jobs to their Mac, one serving the board at `http://127.0.0.1:8795` and one showing the count in the menu bar, both starting at every login; write their board settings to `$POS_DATA/projects/work-board/config.json` with their name and role; and spend their own Claude usage on short rewrite calls, at most 80 an hour, and one gallery read an hour. Ask whether to go ahead.
4. Only on a yes, run `System/work-board/install.sh --yes`. Never run it without one.
5. Check `curl -s -m 5 http://127.0.0.1:8795/health` answers, then `open http://127.0.0.1:8795`.

Then say:

- where their settings are, and that `System/work-board/config.example.json` lists the rest (names for folders that read badly, words to capitalise, their company for the rewrites)
- that a brand-new repo shows mostly empty pages until sessions work in `Projects/`, `Operations/` or `Deliverables/`
- that `System/work-board/install.sh --remove` takes both jobs off and keeps their data

## Menu bar count

The installer builds the count when Apple's `swiftc` is present on macOS 14 or later. If the count is missing:

- without `swiftc`, say `xcode-select --install` adds it, which only the owner can run, then rerun the installer as in step 3;
- with it, on the owner's yes, rerun `System/work-board/install.sh --yes`, which rebuilds the count and reloads both jobs.

## Remove

On the owner's yes, `System/work-board/install.sh --remove`. It takes both login jobs off and leaves `$POS_DATA/projects/work-board/` in place. Say so, and that the module's files stay in the repo.

## When something is wrong

If the board was installed and doesn't answer, or shows the wrong thing, follow `${CLAUDE_PLUGIN_ROOT}/skills/work-board-diagnose/SKILL.md` instead of reinstalling.
