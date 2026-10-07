---
name: doctor
description: Checks whether a product-os repo is set up and reports what is missing, as one table of check, status, and fix. Covers the laptop, pos.config.json, the root CLAUDE.md slots, each Context file's status, the writing-standard files and the hooks they switch on, the customer-data guard, the account-name list, the git remote, starter updates not yet brought in, and unfinished setup steps. Read-only. Use on "/pos:doctor", "is my setup done", or "why isn't the hook firing".
---

# Doctor

Report the state of the owner's repo. Never change a file, a remote, or a git setting, and never run `System/setup/setup.sh`; this skill only reads. Run every command from the repo root (`$CLAUDE_PROJECT_DIR`).

## Checks

Run all of them, then report once.

1. **Laptop.** Run `bash System/setup/doctor.sh` (it changes nothing). Each `FIX` line is a row with status `FIX` and the fix it prints. Each `TODO` line is a row with status `TODO` and the setup step it names. Each `--` line is a row with status `optional`. Collapse its `ok` lines into one row: "doctor.sh: N checks ok". The GitHub CLI is `optional` until step 9, the only step that uses it; a missing git name or email is `FIX` with `/pos:setup 2`.

2. **`pos.config.json` keys.** Read with `jq`. Required: `owner.name`, `owner.role`, `company.name`, `company.product`, at least one entry in `company.internal_email_domains`, `data_store`, at least one entry in `context_topics`. Optional, and reported as `not set` rather than `FIX`: `help_center_url` (empty is right when the help center is exported to `Context/help-center/articles/` or there is none), `transcript_sources`, `modules`. One row per empty required key. When `transcript_sources` is set, report the call-sync module as `ok` if `modules` lists `call-sync` (an entry is `{"name", "version"}`, or a bare name in a repo set up before `/pos:add-module`), and as `optional` with the fix `/pos:setup 7` only if it does not.

3. **Root `CLAUDE.md` slots.** `grep -n '(not set' CLAUDE.md`. One row listing the unfilled slots by their label, or `ok`.

4. **Context files.** For each `.md` under `Context/`, except `Context/CLAUDE.md`, `Context/market/competitor-template.md`, and exported articles under `Context/help-center/articles/`, read the first five lines:
   - a line starting `> Template.` is `template`
   - `Status: draft` is `draft`
   - `Status: reviewed` is `reviewed`, with its date
   - `Status: skipped` is `skipped`
   - anything else is `filled, no status line`

   Also count its `Missing:` and `Conflict:` lines (`grep -c '^Missing:'`, `grep -c '^Conflict:'`). Show this as its own small table under the main one: file, status, missing count, conflict count. In the main table, one row summarising the counts, `FIX` if any file other than `Context/help-center/help-center.md` is still `template`, and one row `FIX` if any Context file holds an absolute home-folder path (`grep -nE '(/Users/|/home/)[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\'`), since the guard refuses the commit; the fix is to cite the source by title and date or by a relative path. A `template` help center is fine when `help_center_url` is empty. Note if `Context/market/` holds no competitor file beyond the landscape and the template.

5. **Writing standard.** Check each file in `System/writing-standard/` and say which hook it switches on. A missing file switches its hook off silently, so name the consequence:

   | File | Hook it drives | When the file is absent |
   |---|---|---|
   | `writing-guide.md` | the write gate and the lint (`style-guard.sh gate` and `lint`) | both are off |
   | `core.md` | the rule list the lint cites | the lint runs but cites a missing file |
   | `card.md` | the per-turn reminder (`style-guard.sh reminder`) | no reminder |
   | `message-gate-card.md` | the message gate on long replies (`message-gate.sh`) | the gate is off |

6. **Customer-data guard.** `git config core.hooksPath` must be `.githooks`, and `.githooks/pre-commit` must be executable. Fix: `bash System/setup/setup.sh`.

7. **Account-name list.** The store is `$POS_DATA`, else `data_store` from `pos.config.json` with `~` expanded, else `~/POS-Data`. Check `<store>/crm/account-names.txt` exists and is not empty, and report its line count, never its contents. Status `optional` when absent, with the fix `/pos:setup 5`.

8. **Remote.** Read the public starter's URL from `homepage` in `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json` and compare its `owner/repo` with `git remote get-url origin`. `FIX` if origin is the starter, since `Context/` holds internal strategy; the fix is `/pos:setup 9`. `optional` if there is no origin. If an `upstream` remote points at the starter, check its push URL is `no-push` (`git remote get-url --push upstream`) and report `FIX` if it is not.

9. **Code owners.** `.github/CODEOWNERS` has a line starting `*` followed by an `@` handle. `optional` if not, with the fix `/pos:setup 9`.

10. **Starter updates.** Only when an `upstream` remote exists. Read the starter's latest commit without fetching, `git ls-remote upstream refs/heads/main | cut -f1`, and the last one brought in, `upstream_commit` in `.pos/upgrade.json`, or, when that file is absent, `git merge-base HEAD upstream/main`. If they differ, one `TODO` row: "the starter has changes not yet brought in", fix `/pos:upgrade`. If `.pos/upgrade-pending.json` exists, the `TODO` row says instead that the branch it names is waiting for review and merge, fix `/pos:upgrade` once it is merged. If `ls-remote` fails (offline) or no commit can be compared, one `optional` row: "could not check the starter for updates", fix `/pos:upgrade`.

11. **Setup progress.** Read `.pos/setup-state.json`. One row per step whose status is not `done`, giving the step, its status, and its `note`. If the file is absent, one row: "setup has not run", fix `/pos:setup`.

## Report

One table, `FIX` rows first, then `TODO`, then `optional` and `not set`, then `ok`:

| Check | Status | Fix |
|---|---|---|
| pos.config.json: company.internal_email_domains | FIX | `/pos:setup 2` |

Use these statuses only: `ok`, `FIX`, `TODO`, `optional`, `not set`. `TODO` means a setup step the owner deferred, or starter updates waiting for `/pos:upgrade`. A fix is the exact command to run or the setup step that covers it: `/pos:setup 1` laptop, `2` who and where, `3` context, `4` voice, `5` guard, `6` tools, `7` modules, `8` routing test, `9` own repo.

The Context table follows the main table.

End with one line: the number of `FIX` rows, and, if there are any, an offer to run `/pos:setup` at the first step that covers them. If there are none, say the repo is set up, or, when there are `TODO` rows, that it works and which deferred steps or updates remain.
