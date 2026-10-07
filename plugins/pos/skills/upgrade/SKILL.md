---
name: upgrade
description: Brings changes from the public product-os starter into the owner's repo on a new branch, without overwriting their content. Takes upstream files the owner never edited, three-way merges files both sides changed, and for the owner's own content (filled Context, config, voice, filled Design, edited module files) only offers the upstream structural change. Also offers newer versions of installed modules. Never touches main and never pushes. Run explicitly as /pos:upgrade.
disable-model-invocation: true
---

# Upgrade

Work from the repo root (`$CLAUDE_PROJECT_DIR`). The plugin and the starter update separately, and this skill covers the starter. If the owner has not used git before (`answers.git_experience` in `.pos/setup-state.json`), say what each git command does in one plain sentence before running it.

In the commands below, `<main>` is the owner's main branch (`main`, or `master` if the repo uses that), `<date>` is today as `YYYY-MM-DD`, and `.pos/` is gitignored, so nothing written there is committed.

## 0. Update the plugin first

Say first: "New agents, skills, hooks, and module versions come with the plugin, through `/plugin update pos@product-os`. Your files are never touched by it." Offer it, and if the owner wants it, ask them to type `/plugin update pos@product-os` and restart Claude Code if it says to, then run `/pos:upgrade` again, since the module step below compares against the plugin's current modules. If they decline, continue.

## 1. Check the starting point

1. **An earlier upgrade.** If `.pos/upgrade-pending.json` exists, it names a branch and the upstream commit it brought in. The branch is merged when `git merge-base --is-ancestor <branch> <main>` succeeds, or when `git log <main> --format=%B` holds the line `Pos-Upstream-Commit: <commit>` (a squash merge). If merged, finish it as in step 9 and carry on. If the branch exists and is not merged, say an upgrade is waiting for review, show the review commands from step 8, and stop unless the owner asks to discard it; on a yes, `git branch -D <branch>`, delete the pending file, and carry on. If the branch is gone and was not merged, delete the pending file and carry on.
2. **A clean tree.** `git status --porcelain` must print nothing. If it lists files, show them and ask the owner to commit them first; commit for them only on a yes.
3. **The upstream remote.** `git remote get-url upstream` should give the starter's URL, which is `homepage` in `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json`. Setup step 9 sets this. If it is absent, add it read-only, with push disabled:
   ```bash
   git remote add upstream "<homepage>.git"
   git remote set-url --push upstream no-push
   ```
   In plain words: "This links your repo to the public starter so you can pull its updates, and makes any push to it fail." If `upstream` exists but its push URL (`git remote get-url --push upstream`) is not `no-push`, set it.
4. **Fetch.** `git fetch upstream`. The starter's branch is `upstream/main`.
5. **The base.** The base is the last upstream commit already brought in: `upstream_commit` in `.pos/upgrade.json`. On the first run there is no such file, so the base is `git merge-base HEAD upstream/main`. If the recorded commit is not known locally (`git cat-file -e "<commit>^{commit}"` fails), use the merge base and say why. If there is no merge base, the repo was not cloned from the starter's history: propose the last upstream commit before the repo's first commit, `git log upstream/main -1 --format=%H --before="$(git log --reverse --format=%cI | head -n 1)"`, and ask the owner to confirm it before going on.
6. **Anything new?** If the base is `upstream/main`, say the starter has nothing new, run step 6 for modules, and stop.

## 2. Make the branch

```bash
git checkout -b pos-upgrade-<date>
```

If a branch of that name exists, add `-2`, `-3`, and so on. Every change below is made on this branch. Never commit to `<main>`, never merge into it, and never push.

Clear the work folder: `rm -rf .pos/upgrade-work && mkdir -p .pos/upgrade-work`.

## 3. List what upstream changed

```bash
git diff --name-status -M "<base>" upstream/main
```

Each line is `M` (modified), `A` (added), `D` (deleted), or `R<score>` (renamed, old path then new path). For a rename, the owner's file and the base are at the old path and upstream's is at the new path. Sort every path into exactly one of the three groups in step 4, checking user-owned first.

## 4. Sort each file

### User-owned content

Upstream must never overwrite these:

- `pos.config.json`.
- `System/writing-standard/card.md`.
- Any file under `Context/` that is not at template status, meaning it exists and none of its first five lines starts with `> Template.`. `Context/CLAUDE.md` (the routing table) and `Context/market/competitor-template.md` are method, not content.
- Any file under `Design/` the owner filled, meaning `git diff --quiet "<base>" -- "<path>"` fails.
- Any file listed in `.pos/modules.json` whose sha256 no longer matches the recorded one.
- Two files are part user-owned and part method, handled in step 5: the filled slots in the root `CLAUDE.md`, and the `# Worked pairs` section of `System/writing-standard/writing-guide.md`.

### Method the owner has not edited

The file is method and `git diff --quiet "<base>" -- "<path>"` succeeds: the owner's copy is the same as the base. For an added file, the file must also be absent from the owner's repo.

### Method both sides changed

The file is method and that diff is not empty.

## 5. Act on each group

### Take: method the owner has not edited

```bash
git checkout upstream/main -- "<path>"   # M or A
git rm -q "<path>"                       # D
git rm -q "<old>" && git checkout upstream/main -- "<new>"   # R
```

List these at the end without asking about each; the owner reviews them on the branch.

### Merge: method both sides changed

Three-way merge each one with the base, upstream's version, and the owner's:

```bash
W=.pos/upgrade-work; mkdir -p "$W/$(dirname "<path>")"
git show "<base>:<path>" > "$W/<path>.base" 2>/dev/null || : > "$W/<path>.base"
git show "upstream/main:<path>" > "$W/<path>.theirs"
cp "<path>" "$W/<path>.ours"
git merge-file -p --diff3 -L yours -L base -L upstream "$W/<path>.ours" "$W/<path>.base" "$W/<path>.theirs" > "$W/<path>.merged"; echo "conflicts: $?"
```

An empty base means upstream added a file the owner already had. A merge with no conflicts goes straight in (`cp "$W/<path>.merged" "<path>"`) and is listed at the end. For each conflict, tell the owner in plain words what they changed, what upstream changed, and what the line said before either, then propose a resolution that keeps both intents where it can. Apply only after they agree, and check no markers are left (`grep -nE '^(<<<<<<<|\|\|\|\|\|\|\||=======|>>>>>>>)' "<path>"` prints nothing).

Two cases are asked, never decided: upstream deleted a file the owner edited (keep it, or delete it), and the owner deleted a file upstream changed (restore upstream's version, or leave it deleted).

### Offer: user-owned content

Show what changed in upstream's template, `git diff "<base>" upstream/main -- "<path>"`, and say in plain words what kind of change it is: a new heading, a renamed section, a new rule, a new slot, a new config key, a reworded instruction. Then propose the owner's file with that structural change applied and their content kept, show it as `diff -u "<path>" "$W/<path>.proposed"`, and write it only on a yes. Never copy upstream wording over the owner's.

- **A Context file.** A new section goes in under the template's heading with a `Missing:` line in place of the template's guidance, so the owner fills it later. A renamed heading is renamed and its content kept. A changed template note (the `> Template.` text) changes nothing, since the owner's file no longer carries it.
- **`pos.config.json`.** New keys are added with upstream's default and every value the owner set is kept: `jq -s '.[0] * .[1]' "$W/pos.config.json.theirs" pos.config.json > "$W/pos.config.json.proposed"`, after `git show upstream/main:pos.config.json > "$W/pos.config.json.theirs"`. A renamed or removed key is described and asked about.
- **`card.md`.** A new rule upstream added is offered as an addition. The owner's rules stay.
- **A filled Design file, or an edited module file.** As for a Context file.
- **A user-owned file the owner never changed** (the same as the base): offer to take upstream's version whole.

### The two part-owned files

- **Root `CLAUDE.md`.** A slot line is any line that reads `(not set` in the base version. Merge the file as method both sides changed, then check every filled slot line in the owner's file is unchanged in the result; where the merge touched one, put the owner's line back. If upstream changed a slot itself (a new slot, a renamed label), that is an offer: keep the owner's filled text, apply the label change on a yes, and add a new slot as `(not set: ...)` for `/pos:setup` to fill.
- **`System/writing-standard/writing-guide.md`.** Split each version at the `# Worked pairs` heading: `sed '/^# Worked pairs/,$d'` gives the principles, `sed -n '/^# Worked pairs/,$p'` gives the pairs. The principles are method: take or merge them as above. The pairs are the owner's: keep them as they are, and offer only a change upstream made to that section's opening paragraph. Join the two parts back into the owner's file.

## 6. Installed modules

Read `.pos/modules.json` and `modules` in `pos.config.json`. For each installed module, compare its version with `version` in `${CLAUDE_PLUGIN_ROOT}/modules/<name>/MODULE.md`, using the comparison in `${CLAUDE_PLUGIN_ROOT}/skills/add-module/SKILL.md`. For each one with a newer version, say what the new version is and offer to update it. `/pos:add-module` is invoked by the owner only, so on a yes read that skill and follow its "Updating an installed module" steps here, on this branch, with two changes: write the new copies of shipped module files to `.pos/upgrade-work/module-base/<name>/` instead of `.pos/module-base/<name>/`, and hold the new `.pos/modules.json` entry in `.pos/upgrade-pending.json` under `modules`, since both apply only once the branch is merged.

## 7. Commit on the branch

If nothing changed (every offer declined, no file taken or merged), say so, return to `<main>`, delete the branch, and ask whether to record the upstream commit as seen so the same offers are not made again; record it in `.pos/upgrade.json` only on a yes.

Otherwise write the message to `.pos/upgrade-work/message.txt`, listing every file by what happened to it, then commit:

```
Upgrade from the product-os starter to <short upstream commit>

Taken from upstream, unedited here:
- <path>
Merged, both sides changed:
- <path>: clean
- <path>: <n> conflicts, resolved as agreed
Offered, your content kept:
- <path>: <change>, applied
- <path>: <change>, declined
Modules:
- <name> <old version> to <new version>

Pos-Upstream-Commit: <full upstream commit>
```

```bash
git add -A && git commit -F .pos/upgrade-work/message.txt
```

The customer-data guard checks the commit. If it refuses, show what it found and stop; never bypass it. Then write `.pos/upgrade-pending.json` with the branch name, the full upstream commit, the base, and any held module entries, and switch back with `git checkout <main>`.

## 8. Tell the owner how to review and merge

End with a short summary: how many files were taken, merged, and offered (with how many offers applied), which modules were updated, and then:

- Review everything: `git diff <main>...pos-upgrade-<date>`
- Merge it: `git checkout <main> && git merge pos-upgrade-<date>`, or push the branch to your own repo yourself and open a pull request, as `LIFECYCLE.md` describes.
- Throw it away: `git branch -D pos-upgrade-<date>`

Say that the upgrade is recorded once the branch is merged, and that running `/pos:upgrade` again, or telling Claude it is merged, records it.

## 9. After the merge

Only when the branch is merged (checked as in step 1.1):

1. Write `.pos/upgrade.json`:
   ```json
   { "upstream_commit": "<full upstream commit>", "upgraded": "<date>", "branch": "pos-upgrade-<date>" }
   ```
2. Move any held module entries from `.pos/upgrade-pending.json` into `.pos/modules.json`, and move `.pos/upgrade-work/module-base/<name>/` over `.pos/module-base/<name>/`.
3. Delete `.pos/upgrade-pending.json` and `.pos/upgrade-work/`, and offer to delete the merged branch (`git branch -d pos-upgrade-<date>`).
