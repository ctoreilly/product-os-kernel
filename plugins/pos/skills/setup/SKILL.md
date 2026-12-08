---
name: setup
description: The first-run setup interview for a new clone of the product-os starter. Walks the owner through nine steps (laptop, who and where, context library, voice, customer-data guard, tools, modules, a routing test, and their own private repo), writing each answer to the file it belongs in, and resumes where it stopped. Run explicitly as /pos:setup, optionally with a step number or name to jump to.
disable-model-invocation: true
argument-hint: "[step number or name]"
---

# Setup

You are interviewing the owner of a fresh clone of the product-os starter, to turn the templates into their system. Work from the repo root (`$CLAUDE_PROJECT_DIR`). Every answer goes into a named file; nothing is kept only in the conversation.

## How to run the interview

- **One step at a time.** Open each step by saying what it does and which files it writes, in two sentences at most. Ask at most two or three related questions in one message, then wait.
- **Ask only what cannot be derived.** Before asking anything, check `pos.config.json`, the root `CLAUDE.md`, `.pos/setup-state.json`, `git config user.name`, `git config user.email`, `gh api user -q .login`, and the sources the owner has already given. Propose what you derived and ask the owner to confirm or correct it, rather than asking an open question.
- **Ask for sources, not answers.** Where a document, a website, or a tool already holds the answer, ask where it is and read it.
- **"skip" skips.** If the owner says "skip" at any point, mark the step `skipped`, say they can return with `/pos:setup <step>`, and move to the next step.
- **Never invent a fact.** If a source does not support it, it does not go in a file. A blocked or unreadable source is reported and waited on, never worked around.
- **Customer names never enter this repo,** including `.pos/setup-state.json`. They go only to `$POS_DATA/crm/account-names.txt` in step 5.
- **Reference example.** When the owner asks what a finished file looks like, or a draft comes back thin, list `${CLAUDE_PLUGIN_ROOT}/examples/` and show the matching file from the fictional company there. It shows the shape of a finished file, not content to copy: none of its facts belong in the owner's files. The example company sells to businesses, so a consumer, marketplace, or internal-platform company follows the variant lines in each template rather than the example's B2B content.
- **Plain git for a first-time user.** If the owner has not used git or GitHub before (asked in step 1), say what each git or gh command does in one plain sentence before running it, for example "This records your name on each change you save in this folder." Never run one without that sentence.

## Progress file

Keep progress in `.pos/setup-state.json` (the starter's `.gitignore` already excludes `.pos/`). Create it on first run:

```json
{
  "updated": "<ISO date>",
  "steps": {
    "1-laptop":   { "status": "pending", "note": "" },
    "2-who":      { "status": "pending", "note": "" },
    "3-context":  { "status": "pending", "note": "", "files": {} },
    "4-voice":    { "status": "pending", "note": "" },
    "5-guard":    { "status": "pending", "note": "" },
    "6-tools":    { "status": "pending", "note": "" },
    "7-modules":  { "status": "pending", "note": "" },
    "8-prove":    { "status": "pending", "note": "" },
    "9-repo":     { "status": "pending", "note": "" }
  },
  "answers": {}
}
```

- `status` is one of `pending`, `in_progress`, `done`, `skipped`. `note` says in one line what is left when a step is not `done`.
- `answers` holds what the owner gave that is not yet written to its destination file, and the sources they named (URLs and paths), so a resumed session does not ask again. Never put a customer name, a credential, or a transcript in it.
- `steps.3-context.files` maps each Context file to `draft`, `reviewed`, or `skipped`.
- Write the file after every answer, not at the end of a step.

**On start.** If an argument names a step (`3`, `context`, `voice`), go to it. Otherwise read the progress file. If it exists, say in one line which steps are done and skipped, then "Resuming at step N, <name>", and continue there. If it does not exist, create it, say setup has nine steps that can be stopped and resumed at any point, and start at step 1. If a requested step is already `done`, say what it wrote and ask whether to redo it. On start or resume, also check `answers` for every answer a later step needs (for example `answers.git_experience` from step 1, or the website URL from step 2) and ask any that is absent, since an earlier run may predate that question.

## Step 1. Laptop check

Run `bash System/setup/doctor.sh`. Relay each `FIX` line with its fix command, one per line, and offer to run each fix that is a single command. Items marked `--` are optional; mention them only if the owner asks, apart from the GitHub CLI below. Items the later steps fix (git's name and email in step 2, the data store, the guard, the account-name list, `origin`) are left for those steps: say so rather than fixing them here. Mark the step `done` when no `FIX` line remains outside those.

The GitHub CLI (`gh`) is needed only at step 9, so a missing install or sign-in never holds up this step. Say in one line that step 9 puts the repo on a private GitHub repo, needs a GitHub account and `gh`, and can be done later. `gh auth login` asks questions and opens a browser, so Claude cannot run it: at step 9 the owner types `! gh auth login` in the Claude Code prompt, which runs it in their own session.

Ask whether the owner has used git and GitHub before, and record the answer in `answers.git_experience`. If not, follow the plain-git rule above for every git and gh command in the rest of setup.

## Step 2. Who and where

Writes the setup slots in the root `CLAUDE.md` (every field reading `(not set...)`), `owner` and `company` in `pos.config.json`, and the repo's git name and email when none is set.

1. Derive the owner's name from `git config user.name` and the internal email domain from `git config user.email`; propose both. Ask for the owner's role and the functions they own (for example PM, design, product marketing, documentation).
2. Git identity. If `git config user.name` or `git config user.email` is empty, ask for the name and work email to sign changes with, and set them for this repo only (no `--global`):
   ```bash
   git config user.name "<name>"
   git config user.email "<email>"
   ```
   In plain words: "This records your name and email on each change you save in this folder; nothing else on your laptop changes."
3. Company and product: ask for the company website. Draft the one-line description of what the company sells and to whom from its home page, and the company and product names from the site; ask the owner to confirm. `company.product` is one short product name the owner would type in a question, such as the brand or the main product, not a list or a tagline. When the company sells several products, the others go in `context_topics` in step 3. Keep the website URL in `answers` for step 3.
4. Team roster: ask for the people on the product team, each with role, what they own, and their chat handle. Accept a pasted list or a path to an org chart. Write one line per person under "Team and channels".
5. Key channels: ask which channels product work is discussed in. Write them on the "Key channels" line.
6. Internal email domains: confirm the derived domain and ask for any others (a second brand, a former company domain). Write all to `company.internal_email_domains`. These are what the customer-data guard treats as internal.
7. Terminology: propose definitions of "we", customer, user, and end user from the website, and ask the owner to correct them. Remove the end user line if the product does not serve the user's own customers or audience.

Write `pos.config.json` with `jq` so its other keys survive, for example:

```bash
jq --arg n "<name>" --arg r "<role>" '.owner.name=$n | .owner.role=$r' pos.config.json > .pos/cfg.tmp && mv .pos/cfg.tmp pos.config.json
```

Edit the root `CLAUDE.md` slots in place. Keep the HTML comments; replace only the `(not set...)` text. Show the finished "Team and channels" and "Terminology" sections and mark the step `done`.

## Step 3. Context library

Writes every file under `Context/` except `Context/CLAUDE.md`, plus `help_center_url` and `context_topics` in `pos.config.json`.

### Gather sources

Ask for these, in one message, and say any can be skipped:

- the company website (already held from step 2)
- the public help center, documentation site, or FAQ page URL, if there is one. If the help center sits behind a login, ask the owner to export or paste the key articles (getting started, the main workflows, plans and pricing, troubleshooting) into `Context/help-center/articles/`, one file per article starting with its URL and the export date. That folder is then the help center source, and `help_center_url` stays empty.
- anything else customers read about you: an app store listing, a marketplace listing, review pages, an FAQ
- a folder of strategy documents, planning decks, pitch decks, PRDs, or positioning documents
- evidence of who buys and why, if any, with customer names removed: win and loss notes and case studies for a business; for a consumer product, return reasons, review exports, churn figures, and support ticket summaries. Raw exports stay in `$POS_DATA`, not the repo.
- the three to five competitors met most often, each with its website URL, since a subagent cannot reliably find a company from its name alone, and any internal competitor notes (battle cards, sales notes, comparison sheets)

Record each in `answers.sources`. When resuming this step, ask only for the sources missing from `answers.sources`. Check every path and URL is readable before fanning out (`ls` for folders, `curl -sIL` for URLs). If one is not, say which and ask the owner to fix access or drop it; do not start drafting around it.

### Draft

When resuming this step, record every Context file already at `Status: draft` as `draft` in `steps.3-context.files`, and do not redraft it unless its headings differ from the current template; draft only the files that are missing or still the template.

Launch the company, product, customers, and market subagents (`general-purpose`) with the Agent tool, in one message so they run together. Launch the messaging subagent when the customers subagent has returned, since the messaging framework is written per persona and reads the personas draft.

Give every group every source; each reads what bears on its files, starting from the sources in the third column.

| Group | Files it writes | Starts from |
|---|---|---|
| company | `Context/company/overview.md`, `Context/company/strategy.md` | website home and about pages, company or investor decks, strategy documents |
| product | `Context/product/platform-overview.md`, `Context/product/glossary.md`, and, when there is a help center, FAQ page, or exported articles, `Context/help-center/help-center.md`, plus `Context/help-center/index.md` built from the sitemap of a full public help center | product pages, help center or FAQ, exported articles, store and marketplace listings, PRDs |
| customers | `Context/customers/icp.md`, `Context/customers/personas.md`, `Context/customers/use-cases.md` | case studies, win and loss notes, review pages, return and churn evidence, support ticket summaries, strategy documents |
| market | `Context/market/competitive-landscape.md`, and one `Context/market/<competitor>.md` per named competitor, copied from `Context/market/competitor-template.md` (file name lowercase, hyphenated) | the competitor URLs, internal competitor notes, review pages that compare products |
| messaging | `Context/messaging/messaging-framework.md`, `Context/messaging/proof-library.md` | website, pitch deck, positioning documents, published case studies, review pages, press, and the customers group's `personas.md` draft |

Every subagent prompt carries these rules, word for word:

1. Read `System/writing-standard/writing-guide.md` in full before writing anything; a hook blocks writes until you have.
2. Read each template file first. Keep its headings and order. Where a template line gives variants (for a business, for consumers, for a marketplace, for an internal platform), write the one that fits the company and drop the others; if more than one fits, as for a company selling to both businesses and consumers, write each. Replace the opening `> Template.` note with the line `Status: draft`.
3. Every claim cites its source as `[S1]`, `[S2]`, and so on. Numbering is per file: each file ends with a `## Sources` section that defines that file's numbers, so `[S1]` in two files may be two different sources. List each source by title and the date read, with its public URL or, for a document, its path relative to the source folder the owner named (for example `strategy/annual-plan.pdf`), or, for a single file the owner gave, its file name alone (for example `annual-plan.pdf`). Never write an absolute path such as `/Users/<name>/...` or `C:\Users\...`: it names the owner's laptop, and the customer-data guard refuses the commit. The root `CLAUDE.md` and `pos.config.json` are cited like any other source when a claim comes from them.
4. Never write a fact the sources do not support. Do not fill from general knowledge. Where a section has no support, leave the heading and one line: `Missing: <what no source covered, and the source that would answer it>.` Where a section is partly supported, write what the sources support, then add a `Missing:` line for the rest.
5. Where two sources disagree, write neither as fact. Add one line, `Conflict: [S1] says <x>; [S2] says <y>.`, naming both sources, and return it as a question for the owner.
6. Never name a customer except from a published case study, with only its published facts. No deal amounts, pipeline stages, close dates, owning reps, transcript text, or quotes attributed to a named person; for a consumer product, no order records, support emails, reviewer names, or user IDs. Internal facts about an account or a customer stay only as a pattern with the name removed.
7. Never infer, estimate, or back out a figure that is not stated.
8. Return: the files written, each section left `Missing`, each `Conflict`, and the questions only the owner can answer, one line each.

Group-specific additions:

- **product:** also return the product and feature names that belong in `context_topics`. Write `help-center.md` from the documentation's real structure, using the method that fits (an index, the search, the sitemap, a single FAQ page, or the folder of exported articles), and test that method with `curl -sL` or, for exported articles, `grep` before writing it down.
- **customers:** when the company sells to consumers, use returns and return reasons, reviews and ratings, subscription churn, and support tickets as the evidence a business would get from win and loss notes. Say in `personas.md` when the buyer and the user are the same person.
- **market:** research each competitor from the URL the owner gave, its pricing page, and recent announcements, with dated sources. Internal competitor notes the owner gave are a valid source: cite them like any other, mark the citation `internal` (`[S3, internal]`), and say so in `## Sources`. A competitor with no public site is drafted from those notes alone, and its summary says so. Mark a claim with no source as unverified. Return the competitor names as spelled by each company.
- **messaging:** read the customers group's `personas.md` draft before writing the persona sections. Give every proof-library row its Type and Status `Internal`, with its link and date; it becomes `Approved` only when the owner approves it in review and it meets its type's rule in the template. A review or rating is credited to its site and date, never to the reviewer's name.

### Review with the owner

When all five return, write each file's status to `steps.3-context.files`. Then merge the owner questions from all five reports into one list: a question raised by several files is asked once, and its answer is applied to every file it touches. Ask these first, two or three at a time, saying which files each answer changes.

Then walk the owner through one file at a time, in this order: company overview, strategy, platform overview, glossary, ICP, personas, use cases, competitive landscape, each competitor file, messaging framework, proof library, help center.

For each file:

1. Show the summary paragraph and every `Missing:` and `Conflict:` line. If the file is thin, show the matching file under `${CLAUDE_PLUGIN_ROOT}/examples/` beside it, per the reference example rule above.
2. Ask only the questions still open for that file after the merged list. Do not ask what the sources already answered.
3. Apply the owner's corrections and answers, and resolve each `Conflict:` line to the source the owner confirms. For an answer given in conversation, cite it in `## Sources` as "the owner, <date>".
4. For the proof library, ask the owner to approve each row against its type's rule: the customer's permission for a customer story; a link and date for a review, rating, press piece, or award; the count, period, and source for an aggregate figure. Set approved rows to `Approved` with their name and date.
5. On the owner's approval, change `Status: draft` to `Status: reviewed <date>` and record `reviewed`. If they say "skip", change it to `Status: skipped`, keep the draft content, and record `skipped`.

### Config

- If a public help center or FAQ page exists, set `help_center_url` in `pos.config.json`. If the articles were exported to `Context/help-center/articles/`, leave it empty; `help-center.md` points to the folder. If there is neither, leave `Context/help-center/help-center.md` as the template.
- Build `context_topics` from the product and feature names in the glossary and the feature names on the roadmap (in `Context/company/strategy.md` or the strategy documents the owner gave) that are distinctive enough to mean the company (not ordinary words such as "reports" or "settings"), any product names beyond `company.product`, and the competitor names. Generic topics such as ICP, persona, and competitor are matched by the context nudge already. Do not repeat `company.name` or `company.product`; the context hook adds those. Show the list and write it on approval.

Mark the step `done` when every file is `reviewed` or `skipped`, and say which are `skipped`.

## Step 4. Voice

Writes `System/writing-standard/writing-guide.md`, only if the owner opts in.

Say that the shipped standard works as it is, and offer to adapt it to the owner's voice from pieces they wrote (a strategy memo, a PRD, a long message to their team). Three to five give the best read, but one is enough to start: use what there is, and say the owner can add more later, since each correction given through `/pos:writing-feedback` adds a worked pair to the guide. Default is to keep it. If they want to adapt it:

1. Read the samples. If a sample cannot be read, say so and wait.
2. For each principle under `# Voice` (Show up in the writing, Reason in the order the reader needs, Show the arithmetic, Acknowledge what you're skipping, Specific over abstract, Hedging is specific), find one to three short excerpts that show it. Excerpts carry no customer names, deal figures, or anything Tier A or B in `System/definitions.md`; cut or generalise any such detail.
3. Draft three to five lines in the owner's own words for `## Voice calibration`, taken from the samples.
4. Show the proposed replacements as a diff. A principle no sample shows keeps its shipped quote. Write only on approval.
5. Then check the `Missing:` lines in `Context/`. Where a sample answers one, offer to fill it, citing the sample by file name, and write only on approval.

Mark the step `done` either way, with the note "kept as shipped" or "adapted".

## Step 5. Customer-data guard

Writes `data_store` in `pos.config.json`, the local store, and `$POS_DATA/crm/account-names.txt`.

1. Explain the guard in two sentences: "The guard checks every commit, and every pull request on GitHub, for customer data: deal or order records, external email addresses, transcript text, quotes attributed to a named person, and a customer name next to a dollar amount. Your customer names are kept outside the repo, on this laptop, so the guard can spot them without the repo ever holding the list." Then say in one line what customer data means for this company: for a business seller, deal records, named contacts, and call content; for a consumer company, support emails, reviewer names, order records, and user IDs. All of it stays in the local store.
2. Confirm the data store location. The default is `~/POS-Data`; if the owner wants another, set `data_store` in `pos.config.json` first.
3. Run `bash System/setup/setup.sh`. Tell the owner it added `POS_DATA` to their shell profile and turned on the guard (`core.hooksPath` set to `.githooks`). Relay any `FIX` lines from the doctor output it ends with.
4. Build the account-name list from one of:
   - **A CRM export.** Ask for the path to a CSV of accounts. Run `python3 System/setup/build-account-names.py --csv "<file>" --column "<account name column>"`. If the export sits inside the repo, move it to `$POS_DATA/crm/` first.
   - **Salesforce with the `sf` CLI signed in.** Run `python3 System/setup/build-account-names.py --from-sf`.
   - **A support or order export.** With no CRM, export a CSV from the support desk or the order system and run the same `--csv` command with the column that holds the customer or company name. Move the export to `$POS_DATA/crm/` first.
   - **Names the owner types.** Write them, with a header line `Account Name`, to `$POS_DATA/crm/typed-accounts.csv` using a Bash heredoc, then run `python3 System/setup/build-account-names.py --csv "$POS_DATA/crm/typed-accounts.csv" --merge`.
5. Report the count the script printed, never the names. Do not write any name to a repo file, to `.pos/setup-state.json`, or into a summary.

If the owner has no customer data yet, or sells to many individual consumers and would rather not keep a name list, skip item 4 and note it. The guard stays on and runs every other check without the list: external email addresses, transcript markers, attributed quotes, absolute home-folder paths, and exported deal or order records.

## Step 6. Tools

Writes the "Your setup" section of the matching note in `System/Integrations/`, and `transcript_sources` in `pos.config.json`.

Ask which they use: task tracking (Jira, Linear), design (Figma), CRM (Salesforce, HubSpot), call recording (Fathom, Gong), chat (Slack), support desk, online store, product or app analytics, and app-store reviews. For each one named:

| Tool | Note | Connect with |
|---|---|---|
| Jira | `System/Integrations/jira.md` | The Atlassian claude.ai connector, or Atlassian's remote MCP server |
| Linear | Create `System/Integrations/linear.md` in the shape of `jira.md` (connecting, workflows all `DISABLED`, "Your setup" table of workspace, team key, issue types, labels) and add its row to `System/Integrations/README.md` | The Linear claude.ai connector, or Linear's MCP server |
| Figma | `System/Integrations/figma.md` | The Figma claude.ai connector, or Figma's MCP server |
| Salesforce or HubSpot | Create `System/Integrations/crm.md` in the same shape, as `System/Integrations/README.md` describes | The Salesforce or HubSpot claude.ai connector; for Salesforce, the `sf` CLI also feeds `build-account-names.py --from-sf` |
| Fathom or Gong | Create `System/Integrations/call-recording.md` in the same shape, recording the tool, where its credential is kept, and how far back to pull | The call-sync module (step 7), with an API key stored as `${CLAUDE_PLUGIN_ROOT}/modules/call-sync/MODULE.md` describes |
| Slack | `System/Integrations/slack.md` | The Slack claude.ai connector, or a Slack MCP server |
| Support desk | Create `System/Integrations/support.md` in the same shape, recording the tool and where its exports go | The tool's claude.ai connector or MCP server if it has one; otherwise exports to `$POS_DATA` |
| Online store | Create `System/Integrations/store.md` in the same shape, recording the platform and where order exports go | The platform's connector or MCP server if it has one; otherwise exports to `$POS_DATA` |
| Product or app analytics | Create `System/Integrations/analytics.md` in the same shape, recording the tool and the main events or reports | The tool's claude.ai connector or MCP server if it has one |
| App-store reviews | Create `System/Integrations/app-reviews.md` in the same shape, recording each store listing URL and how reviews are exported | The listing URLs, read directly, or review exports kept in `$POS_DATA` |

For each tool:

1. Tell the owner which connector or server to authorise and how: claude.ai under Settings, Connectors, or `claude mcp add` per the vendor's documentation, then `/mcp` in a session to confirm.
2. If the connection is live, fill "Your setup" from the tool itself (the Atlassian site from `getAccessibleAtlassianResources`, channel IDs from `slack_search_channels`, reusing the channels from step 2) and ask only for what the tool cannot tell you, such as which project key is primary. If it is not live yet, fill what the owner knows and note the rest in the step's `note`.
3. Leave every workflow in the note `DISABLED`. Say the owner switches them on one at a time.
4. Never ask for an API key or token in the chat. Give the owner the command to store it themselves.

Record these four in `answers.tools` as well. They are evidence for step 3 (support summaries, return reasons, ratings, and usage feed `icp.md`, `personas.md`, and the competitor files) and they set the data rules in step 5: support emails, order records, reviewer names, and user IDs stay in `$POS_DATA`, and a support or order export can build the account-name list. If step 3 or 5 is already done, offer to rerun the part each one affects.

Set `transcript_sources` to the lowercase names of the call-recording tools they use, for example `["fathom"]`, and rerun `bash System/setup/setup.sh` so their folders exist under `$POS_DATA/corpora/`.

## Step 7. Modules

Writes `modules` in `pos.config.json`, each chosen module's files and config keys, and `.pos/modules.json`.

The installing is done by the `add-module` skill. It is invoked by the owner only, so read `${CLAUDE_PLUGIN_ROOT}/skills/add-module/SKILL.md` and follow it here rather than invoking it.

1. Follow its "With no name" section to list the modules, with what each needs and which are installed.
2. Recommend the ones that match step 6 (call-sync when the owner named a call recorder), and work-board for an owner on a Mac with the Claude desktop app, since it becomes where they start each day. Ask which to install.
3. For each chosen module, follow its "With a name" section from step 1 to step 5. Credentials are stored by the owner, as in step 6.
4. Where every need is met, run the module once over a short window and report the result against its "How to tell it worked" section. For work-board, the first run is `${CLAUDE_PLUGIN_ROOT}/skills/work-board/SKILL.md`, which asks before it adds the login jobs.

Tell the owner that `/pos:add-module` lists and installs modules at any time after setup.

## Step 8. Prove it works

Writes nothing unless a test fails. Run three questions, each through the `org-context` skill (invoke `pos:org-context`), and after each answer show the Context files and sections it loaded:

| Question | Should load |
|---|---|
| "Who is our ideal customer?" | `Context/customers/icp.md` |
| "How do we compare to <top competitor>?" | `Context/market/competitive-landscape.md` and `Context/market/<competitor>.md` |
| "Draft a PRD outline for <feature the owner names>." | `PM/templates/PRD.md`, `Context/product/platform-overview.md`, and the persona section of `Context/customers/personas.md` |

Ask the owner for the competitor and the feature; propose the first competitor in the landscape table.

A test passes when the answer loads the right files, and draws only on filled content, never on a template or a `Missing:` line. Also check that the competitor question triggered the context nudge; if it did not, the competitor name is missing from `context_topics`.

If a test fails, find the cause and fix it, then rerun that test:

- Wrong file loaded: fix the "Load for" line in `Context/CLAUDE.md`.
- Right file, but the answer is not in it: fix the file, citing its source, or mark the gap `Missing:` and tell the owner what source would fill it.

Mark the step `done` when all three pass.

## Step 9. Their own repo

Writes the git remotes and `.github/CODEOWNERS`.

The clone's `origin` points at the public starter, and `Context/` now holds internal strategy, so it must not go there. Before each git or gh command below, say in one plain sentence what it does; a suggested sentence follows each.

Offer to do this step later. Item 1 needs no GitHub account and keeps the repo from reaching the starter, so do it now either way; items 2 to 4 can wait. If the owner wants to wait, mark the step `skipped` with the note "repo is on this laptop only; /pos:setup 9 puts it on GitHub", and say that until then the work exists only on this laptop.

1. Read the starter's URL from `homepage` in `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json` and compare it with `git remote get-url origin`. If origin is the starter:
   ```bash
   git remote rename origin upstream
   git remote set-url --push upstream no-push
   ```
   In plain words: "The first renames the link to the public starter, so your work is never sent there by default, and keeps it for pulling template updates later. The second makes any push to the starter fail."
2. Sign in. If `gh auth status` fails, the owner needs a GitHub account (free at github.com), then types `! gh auth login` in the Claude Code prompt; it asks a few questions and opens a browser to confirm. In plain words: "This connects the GitHub tool on your laptop to your account." Claude never runs it, since it waits for answers. When the owner says it is done, check `gh auth status`.
3. Offer to create a private GitHub repo, proposing a name such as `<company>-product-os`. On yes, show `git status`, commit the setup changes (the guard checks the commit), then:
   ```bash
   gh repo create <name> --private --source . --remote origin --push
   ```
   In plain words, one before each: `git status`, "This lists the files setup changed"; the commit, "This saves a snapshot of those changes, after the guard checks it for customer data"; `gh repo create`, "This makes a private copy on GitHub that only you and people you invite can see, and uploads your work to it." If the owner prefers another host or an existing repo, add it as `origin` and push there instead.
4. Propose the owner's GitHub handle from `gh api user -q .login` and, on confirmation, add `* @<handle>` below the comments in `.github/CODEOWNERS`. In plain words: "This names you as the person who reviews changes to this repo." Commit and push it.

Never push to the starter, and never run `gh repo create` without `--private` unless the owner asks for a public repo in so many words.

## Finish

When every step is `done` or `skipped`, give a short summary:

- **Set up:** one line per done step, naming what it wrote.
- **Skipped:** each skipped step or `draft` Context file, with `/pos:setup <step>` to return to it.
- **Try first:**
  - Ask a fit question about a real customer, prospect, or segment, for example "Does <a prospect or segment> fit our ICP?"
  - Ask for a PRD for something on the roadmap, for example "Draft a PRD for <feature>."
  - When Claude writes something you would not have, run `/pos:writing-feedback` with your correction.

Mention once that `Design/` (see `Design/README.md`) and `PM/backlog-taxonomy.md` are still templates and fill from the owner's own material when needed, and that `/pos:doctor` checks the setup at any time.
