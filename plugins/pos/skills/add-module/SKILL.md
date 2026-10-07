---
name: add-module
description: Lists the optional modules the pos plugin ships, or installs one into the owner's repo. With no name, shows each module's description and needs and which are installed. With a name, checks its needs, copies its files without overwriting the owner's, adds its config keys, and records what was installed so /pos:upgrade can tell later whether a file was edited. Run explicitly as /pos:add-module [name].
disable-model-invocation: true
argument-hint: "[module name]"
---

# Add a module

Work from the repo root (`$CLAUDE_PROJECT_DIR`). Modules live in the plugin at `${CLAUDE_PLUGIN_ROOT}/modules/<name>/`, and each one's `MODULE.md` opens with YAML frontmatter in the shape `${CLAUDE_PLUGIN_ROOT}/modules/README.md` defines: `name`, `version`, `description`, `needs`, `installs`, `config`, and optionally `entry_skill` and `owner_gates`. Read the frontmatter directly; it sits between the first two `---` lines.

If the owner has not used git before (`answers.git_experience` in `.pos/setup-state.json`), say what each git command does in one plain sentence before running it.

## What is installed

Read the installed list from `pos.config.json`:

```bash
jq -r '.modules[]? | if type == "object" then "\(.name) \(.version)" else "\(.) unknown" end' pos.config.json
```

An entry that is a bare string was added by hand or before this skill existed; treat it as installed at an unknown version, and show it as `installed (version unknown)` wherever a version would go. Offer to record the plugin's current version for it: if the owner says the installed files are that version, replace the bare string with `{"name": "<name>", "version": "<version>"}` using the jq in step 4; otherwise leave it, and a later run treats it as an update. The install record is `.pos/modules.json`:

```json
{
  "modules": {
    "<name>": {
      "version": "<version>",
      "installed": "<YYYY-MM-DD>",
      "files": [
        { "path": "<to path>", "from": "<from path>", "sha256": "<hash of the module's file>", "kept_existing": false }
      ]
    }
  }
}
```

Compare two versions with:

```bash
python3 -c 'import sys; a, b = [tuple(int(x) for x in v.split("-")[0].split(".")) for v in sys.argv[1:]]; print("newer" if b > a else "same" if a == b else "older")' "<installed>" "<plugin>"
```

## With no name

List every `${CLAUDE_PLUGIN_ROOT}/modules/*/MODULE.md` as one table, then stop:

| Module | What it does | Needs | Installed |
|---|---|---|---|
| call-sync | Pulls call transcripts from Fathom or Gong into your local data store, outside the repo. | Python 3.9 or later; a Fathom or Gong credential; `data_store` set | 0.1.0 |

- **Needs** names each item under `needs.tools`, `needs.integrations`, `needs.context`, and `needs.config`, in plain words, with `(optional)` after an optional one. Do not run the checks here.
- **Installed** is the installed version, `no`, `installed (version unknown)` for a bare name, or `0.1.0, 0.2.0 available` when the plugin's version is newer.

Close with one line: run `/pos:add-module <name>` to install one, or to update one marked as having a newer version.

## With a name

If no `${CLAUDE_PLUGIN_ROOT}/modules/<name>/MODULE.md` exists, list the module names and stop. If the module is installed at the plugin's version, say so, offer to recheck its needs, and stop. If it is installed at an older or unknown version, go to "Updating an installed module" below.

### 1. Check its needs

Run each check from the repo root and report one line per need, `met` or `not met`. A need is an item in one of the four lists; a context or config item is either a plain string or an object with `path` or `key`, and any item may carry `optional: true` and a `fallback` sentence.

- `needs.tools` and `needs.integrations`: run the item's `check` with Bash. Exit 0 is met. For one not met, give its `meet` line.
- `needs.context`: met only when the file exists and is not at template status, meaning none of its first five lines starts with `> Template.`. A file that exists but is still the template is `not met (still the template)`. For one not met, the fix is `/pos:setup 3`.
- `needs.config`: the key is set and not empty, `jq -e '<path> | if type == "array" or type == "string" then length > 0 else . != null end' pos.config.json`. For one not met, say which setup step or answer sets it.

An optional need that is not met is a note, not a blocker: report it as `not met (optional)` with its `fallback` sentence, and do not count it when deciding whether to ask the question below.

Never ask for a credential in the chat. If a required need is not met, ask whether to install now and meet it before the first run, or stop here.

### 2. Copy its files

For each `installs` entry, `from` is relative to `${CLAUDE_PLUGIN_ROOT}/modules/<name>/` and `to` is relative to the repo root. When `from` is a folder, each file in it maps to the same relative path under `to`. Refuse any `to` that is absolute, contains `..`, or sits under `.git/` or `.pos/`, and tell the owner the manifest is wrong.

For each file:

- **`to` does not exist.** `mkdir -p "$(dirname "<to>")" && cp "<from>" "<to>"`.
- **`to` exists and is identical** (`cmp -s "<from>" "<to>"`). Leave it.
- **`to` exists and differs.** Show `diff -u "<to>" "<from>"`, say in plain words what the module's version adds or changes, and ask whether to keep the owner's file, take the module's, or merge the two; for a merge, propose the merged text and write it only on approval. Never overwrite without a yes. Record `kept_existing: true` when the owner's file stays.

Then keep a copy of the module's file as shipped, so a later upgrade can show what changed in it:

```bash
mkdir -p ".pos/module-base/<name>/$(dirname "<to>")" && cp "<from>" ".pos/module-base/<name>/<to>"
```

Hash the module's file, which is what was copied:

```bash
python3 -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "<from>"
```

The hash is always of the module's file, even when the owner kept their own, so a kept file never matches and is never replaced later without asking.

A module with `installs: []` runs from the plugin and copies nothing; say so in one line and go on.

### 3. Add its config keys

For each key under `config`, add it with its default only when absent. A dotted key such as `company.x` is the path `["company", "x"]`:

```bash
jq --argjson v '<default as JSON>' 'if getpath(["<key>"]) == null then setpath(["<key>"]; $v) else . end' pos.config.json > pos.config.json.tmp && mv pos.config.json.tmp pos.config.json
```

Then, for each key whose value is still empty, ask the owner for it, using the key's `description`, and propose a value from what is already known: `System/Integrations/`, `answers` in `.pos/setup-state.json`, or the root `CLAUDE.md`. For call-sync, propose `transcript_sources` from the call recorders named in step 6 of setup. Write it on confirmation. If `transcript_sources` changed, run `bash System/setup/setup.sh` so the folders exist under `$POS_DATA/corpora/`.

### 4. Record it

Add the module to `modules` in `pos.config.json`, replacing any earlier entry with the same name:

```bash
jq --arg n "<name>" --arg v "<version>" '.modules = ([.modules[]? | select((if type == "object" then .name else . end) != $n)] + [{name: $n, version: $v}])' pos.config.json > pos.config.json.tmp && mv pos.config.json.tmp pos.config.json
```

Write its entry in `.pos/modules.json`, creating the file as `{"modules": {}}` if absent, with today's date, the version, and one `files` row per installed file (`path`, `from`, `sha256`, `kept_existing`). Write it with `jq` to a temporary file and move it into place, as above.

### 5. Say how to run it

End with:

- what was installed, as a list of paths, or "nothing copied; it runs from the plugin"
- any required need still not met, with its `meet` line, and any optional need not met, as a note with its `fallback`
- each `owner_gates` item, as a decision the owner will make during a run
- how to run it, from the module's "How to run it" section, with `${CLAUDE_PLUGIN_ROOT}` resolved to the real path; when the manifest names an `entry_skill`, lead with it: run `/pos:<entry_skill>`
- how to tell it worked, from the module's "How to tell it worked" section

Offer a first run when every required need is met, over a short window for a module that pulls data; for a module with an `entry_skill`, the first run is that skill. Say that the changed files are not yet committed: `git status` lists them, and a commit saves them after the customer-data guard checks it.

## Updating an installed module

Use this when the plugin's version is newer than the installed one, or the installed version is unknown. `/pos:upgrade` uses these same steps.

1. Recheck needs, as in step 1. A new need is called out as new, and a need that has become optional or required says so.
2. Read the module's entry in `.pos/modules.json`. If it has none, there is no record of what was copied, so treat every existing `to` file as edited by the owner.
3. For each file in the new `installs`:
   - **Not in the record.** Install it as in step 2.
   - **In the record, and the owner's file hashes to the recorded `sha256`.** The owner has not edited it. If the module's new file differs, list these files together and replace them on one yes.
   - **In the record, and the hash differs.** The owner has edited it, so it is theirs. Show what changed in the module's version, `diff -u ".pos/module-base/<name>/<to>" "<new from>"`, and describe it in plain words: new headings, renamed sections, new rules, removed steps. Offer to apply that structural change to the owner's file while keeping their content; `git merge-file -p "<to>" ".pos/module-base/<name>/<to>" "<new from>"` gives a starting point, and each conflict is shown and resolved with the owner. Write only on approval.
   - **In the record, but the file is gone.** The owner removed it. Ask whether to restore it.
4. For each file in the record that the new manifest no longer installs, tell the owner the module no longer uses it and leave it, since it is theirs.
5. Add any new `config` keys, as in step 3.
6. Update the version in `modules`, the module's entry in `.pos/modules.json` (the new `sha256` of each module file, and the new version), and the copies under `.pos/module-base/<name>/`.
7. Say what changed, as in step 5.
