# Contributing

Changes to the `pos` plugin are welcome: a fix to an agent or skill, a clearer instruction, a new module. Changes to the files a user owns (templates, `CLAUDE.md` routers, the writing standard) belong in the [starter repo](https://github.com/ctoreilly/product-os) and follow the same steps there.

## Proposing a change

1. Fork this repo and create a branch from `main`.
2. Make the change. Keep it generic: no company, customer, or colleague names, no internal figures, and examples invented for a plain product with no company name.
3. Run the leak scan on what you changed, and on the whole repo before you open the pull request:

   ```
   python3 maintainer/leakscan.py <changed files>
   python3 maintainer/leakscan.py .
   ```

4. Run `claude plugin validate plugins/pos`.
5. Open a pull request saying what changes for a user and whether their repo needs `/pos:upgrade`.

## What the leak scan checks for you

The scan's term lists (company names, customer names, domain vocabulary) are private to the maintainer and are not in this repo. Without them it checks only absolute home-directory paths (`/Users/<name>`, `/home/<name>`, `C:\Users\<name>`), em dashes, and the author's name outside the licence and the manifests. It exits 1 on any of those. The maintainer runs the full scan on every pull request before merging.

A hit that is correct as written, such as code that has to name an em dash to detect one, goes in `maintainer/allow-public.txt` as `path:line-substring`. Say why in the pull request.

## Writing

Plain words, `-` for bullets, hyphens rather than em dashes, and no placeholders like TBD in finished text. The starter's `System/writing-standard/writing-guide.md` is the full standard.

## How the maintainer adds work

The maintainer builds most new capabilities in a private copy of the system and publishes generic versions through the `harvest` skill in `.claude/skills/harvest/`, then releases them with `.claude/skills/release/`. Those skills are for his use; contributors use the steps above.
