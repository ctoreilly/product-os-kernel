---
name: release
description: Maintainer only. Publishes merged changes as a new version of the pos plugin. Scans and validates both public repos, proposes a version, writes the changelog entry, then commits and tags both repos. Invoked as /release.
disable-model-invocation: true
---

# Release

Run this after a harvest, or any other change, has been merged to `main`. It turns what is on `main` into a version users can update to. The kernel is this repo; the starter is the `product-os` folder next to it. If the starter is not there, ask where it is.

Never push without the maintainer's explicit go in this conversation. Tagging locally is not that go.

## 1. Pre-flight

In both repos:

- Be on `main` with a clean working tree. If a pull request was merged on GitHub, run `git pull --ff-only` so the merge is local.
- Find the last release tag with `git describe --tags --abbrev=0`. If there is none, this is the first release.
- List what changed since that tag (or since the first commit): `git log --oneline <tag>..HEAD` and `git diff --stat <tag>..HEAD`. If neither repo has changed, say so and stop.

## 2. Scan and validate

Run, from the kernel repo root:

```
python3 maintainer/leakscan.py . ../product-os
claude plugin validate .
claude plugin validate plugins/pos
```

Stop on any HARD, NAME, OWNER, HOME, or DASH hit, or any validation error. Say which file and line, and do not continue until it is fixed and merged. Review SOFT hits in the changed files and list any you would keep, with a reason.

## 3. Propose the version

Read the diff, not only the commit messages, and propose one bump from the current `version` in `plugins/pos/.claude-plugin/plugin.json`:

- **Patch**: fixes and wording. Nothing new for a user to learn, nothing in their repo to change.
- **Minor**: a new module, skill, agent, or hook, or a new optional config key. Nothing in a user's repo breaks.
- **Major**: a change that breaks a user's repo or needs `/pos:upgrade`. For example: a starter file the kernel reads was renamed, moved, or reshaped; a config key was renamed or removed; a skill a user calls was removed or renamed; a template users copy now has required sections it did not have.

A module's own `version` in its `MODULE.md` is set by the harvest that changed it; check each changed module's version moved, and ask if one did not.

On a first release where the current version was never tagged, propose releasing the current version as it is.

Show the maintainer, together:

- The proposed version and the one reason it is that bump.
- The changelog entry (step 4) as it will be written.

Ask in plain prose and wait for approval. Apply any change he makes to either.

## 4. The changelog entry

Add the entry at the top of `CHANGELOG.md`, under `## <version>`, newest first. Write it for a user, not for the maintainer:

- What changed for them, in plain language: what they can now do, what works differently, what was fixed. One short paragraph or a few bullets.
- Whether they need `/pos:upgrade`, and if so which of their files it will offer to update and why. If not, say "Update with `/plugin update pos@product-os`; no changes to your repo."
- Nothing about where the change came from, no internal names, no branch names.

## 5. Set the version, commit, and tag

After approval:

1. Set `version` in `plugins/pos/.claude-plugin/plugin.json`. It is the only file that carries the version.
2. Run the leak scan on `plugins/pos/.claude-plugin/plugin.json` and `CHANGELOG.md`.
3. In the kernel repo: `git add plugins/pos/.claude-plugin/plugin.json CHANGELOG.md`, then `git commit -m "Release v<version>"`.
4. In the starter: `git commit --allow-empty -m "Release v<version>, paired with the pos plugin v<version>"`, so both repos carry a matching release commit.
5. In both repos: `git tag -a v<version> -m "v<version>"`. If the tag exists already, stop and ask.

## 6. Hand over

Tell the maintainer the version, the two commits, and the two tags, and that nothing is pushed yet. Then wait.

When he gives the go, in each repo:

```
git push origin main
git push origin v<version>
```

Push the one tag by name, not every local tag. If a repo has no `origin` remote, tell him; the GitHub repository addresses are in `plugins/pos/.claude-plugin/plugin.json` (`repository` for the kernel, `homepage` for the starter), and he adds the remote himself. After the push, users get the kernel change through `/plugin update pos@product-os` and starter changes through `/pos:upgrade`.
