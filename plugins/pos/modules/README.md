# Modules

A module is an optional piece of the system that a user installs on request, with `/pos:add-module <name>`. It lives in this plugin at `modules/<name>/`, and its `MODULE.md` is both the manifest the skills read and the page the user reads to run it. `/pos:add-module` with no name lists every module here; `/pos:upgrade` uses the same manifest to tell whether an installed module has a newer version.

## The manifest

`MODULE.md` opens with YAML frontmatter. Every key below is required unless it says optional.

```yaml
---
name: call-sync                # the folder name under modules/
version: 0.1.0                 # semver; bump it whenever installs, config, or behaviour change
description: One line saying what the module does for the user.
entry_skill: <skill name>      # optional: the plugin skill that runs the module, invoked as /pos:<entry_skill>
needs:
  context:                     # Context files that must be past template status, as repo paths
    - Context/company/overview.md
    - path: Context/help-center/help-center.md   # the object form, for an optional need
      optional: true
      fallback: "One sentence saying what the module does without it."
  integrations:                # outside services; each says how to check it and how to meet it
    - name: A Fathom or Gong API credential
      check: "<shell command that exits 0 when the need is met>"
      meet: "<one line telling the user how to meet it>"
  config: []                   # pos.config.json keys that must be non-empty, as jq paths
  tools:                       # programs on the laptop, same shape as integrations
    - name: Python 3.9 or later
      check: "python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'"
      meet: "install Python 3.9 or later (macOS: xcode-select --install)"
installs:                      # files copied into the user's repo; [] when the module runs from the plugin
  - from: templates/RUNBOOK.md # a path inside the module folder, a file or a folder
    to: Operations/<name>/RUNBOOK.md   # a path in the user's repo, from the repo root
config:                        # keys added to pos.config.json when absent, never overwritten
  transcript_sources:
    default: []
    description: Lowercase names of the call recorders to pull from.
owner_gates:                   # optional: decisions the owner makes during a run
  - The owner approves the brief before any screen is drawn.
---
```

Any need, under any of the four keys, can be marked `optional: true` with a `fallback` sentence saying what the module does without it. A context or config need written as a plain string is required; to mark one optional, write it as an object with `path` (context) or `key` (config) beside `optional` and `fallback`. A tool or integration takes the two keys alongside `name`, `check` and `meet`. `/pos:add-module` reports an unmet optional need as a note with its fallback, not as a blocker.

A module that runs through a skill names it in `entry_skill`, and the skill ships in this plugin at `skills/<entry_skill>/SKILL.md`. Files a module installs, and every method file it reads from the plugin, are ordinary files, where `${CLAUDE_PLUGIN_ROOT}` is never substituted; only a skill's `SKILL.md` can use it, so the entry skill is where plugin paths are resolved and handed to agents.

Rules that hold for every module:

- A `to` path is the user's file once installed. `/pos:add-module` never overwrites one without showing the difference and asking, and `/pos:upgrade` never replaces one the user has edited.
- A `check` command only reads. It runs from the user's repo root and must not change a file, a setting, or a credential.
- `config` keys are added with their default when absent. A key the user has already set keeps its value.
- A module carries everything it runs. It may read the user's `Context/` and `pos.config.json`, but it does not depend on another module or on a kernel file it does not name in `needs`.
- No customer data, company names, or people's names in a module. Examples use the fictional company in `examples/`.

## The body

Below the frontmatter, the body is written for the user and has three parts, in this order:

1. **What it does.** One paragraph: what the module produces, from what, and where the output goes.
2. **How to run it.** The exact commands or the request to make, from the repo root, with the flags a user will want. Any credential is stored by the user, never pasted into a chat.
3. **How to tell it worked.** What a good run leaves behind (files, counts, messages) and the first thing to check when it does not.

A section for things to know (limits, quirks of an outside service) can follow the three.

## What the skills record

`/pos:add-module` appends `{"name": "<name>", "version": "<version>"}` to `modules` in `pos.config.json`, and records in `.pos/modules.json` each installed path with the sha256 of what was copied. It keeps a copy of each installed file under `.pos/module-base/<name>/`, so a later upgrade can show exactly what changed in the module's version of a file the user has edited. `.pos/` is gitignored, so none of this reaches the repo.

## Versions

Bump the patch number for a fix that changes no installed file and no config key, the minor number for a new installed file, config key, or flag, and the major number when an installed file's structure changes in a way a user's edited copy has to be reworked to follow.
