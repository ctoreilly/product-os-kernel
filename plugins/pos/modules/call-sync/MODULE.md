---
name: call-sync
version: 0.1.0
description: Pulls call transcripts from Fathom or Gong into your local data store, outside the repo.
needs:
  context: []
  integrations:
    - name: A Fathom API key, or a Gong access key and secret
      check: "[ -n \"${FATHOM_API_KEY:-}\" ] || [ -n \"${GONG_ACCESS_KEY:-}\" ] || security find-generic-password -s pos-fathom >/dev/null 2>&1 || security find-generic-password -s pos-gong-access-key >/dev/null 2>&1"
      meet: "store the key yourself as the Credentials section below shows; never paste it into the chat"
  config:
    - .data_store
  tools:
    - name: Python 3.9 or later
      check: "python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'"
      meet: "install Python 3.9 or later (macOS: xcode-select --install)"
installs: []
config:
  transcript_sources:
    default: []
    description: Lowercase names of the call recorders to pull from, for example ["fathom"], so skills that read transcripts know where to look.
owner_gates: []
---

# Call sync

## What it does

Pulls call transcripts from Fathom or Gong into your local data store, so the `call-summary` skill and any synthesis work can read them without the transcripts ever entering your repo. One script per tool, each standalone, each writing the same flat JSON shape: one record per call with title, date, duration, participants (marked Internal or External), and a timestamped transcript. Output goes to `$POS_DATA/corpora/fathom/` or `$POS_DATA/corpora/gong/`, where `POS_DATA` comes from the environment if set, else `data_store` in `pos.config.json`, else `~/POS-Data`. The directory is created if missing.

The scripts run from the plugin and use only Python's standard library, so the module installs no files into your repo.

### Credentials

The scripts read the credential from the environment or from the macOS Keychain; the environment wins when both are set.

| Tool | Environment | Keychain service |
|---|---|---|
| Fathom | `FATHOM_API_KEY` | `pos-fathom` |
| Gong | `GONG_ACCESS_KEY` and `GONG_ACCESS_KEY_SECRET` | `pos-gong-access-key` and `pos-gong-access-key-secret` |

Store a Keychain entry once, yourself:

```bash
security add-generic-password -s "pos-fathom" -a "fathom-api-key" -w "YOUR_KEY"
security add-generic-password -s "pos-gong-access-key" -a "gong" -w "YOUR_KEY"
security add-generic-password -s "pos-gong-access-key-secret" -a "gong" -w "YOUR_SECRET"
```

A Fathom key is generated under User Settings, API Access, and only reaches meetings you recorded or that were shared with you or your team. A Gong key pair needs a Gong admin, and Gong serves each workspace from its own API host: set `GONG_BASE_URL` (or pass `--base-url`) to the host shown on Gong's API settings page.

Optionally, set `company.internal_email_domains` in `pos.config.json` (for example `["example.com"]`). Participants on those domains, or their subdomains, are marked Internal and everyone else External. Without it the scripts fall back to the tool's own internal or external flag, which depends on how the tool was set up.

## How to run it

Install it with `/pos:add-module call-sync`, which adds it to `modules` in `pos.config.json` and asks which tools to list in `transcript_sources`. Then run from your repo root, so the scripts find `pos.config.json`. Ask Claude to run the module and it resolves the plugin path; inside a hook or skill the path is `${CLAUDE_PLUGIN_ROOT}`.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/modules/call-sync/fathom/pull_transcripts.py" --from 2026-01-01 --to 2026-01-31
python3 "${CLAUDE_PLUGIN_ROOT}/modules/call-sync/gong/pull_transcripts.py" --from 2026-01-01 --to 2026-01-31
```

Both dates are inclusive. The output file is `<tool>_calls_<from>_to_<to>.json` unless `--output` names another.

Useful flags:

- `--external-only` keeps only calls with at least one External participant, which drops internal meetings before anything reads them.
- `--with-crm` attaches the CRM context the tool holds for each call. For Gong this is the account, opportunity, and contacts, with standard fields mapped by name and every opportunity field (including your custom ones) under `crm.opportunity_fields`. For Fathom it is Fathom's CRM matches, passed through as returned.
- `--with-summary` (Fathom) attaches Fathom's own AI summary.
- `--nested` (Fathom) writes Fathom's raw-export shape instead of the flat shape.
- `--domains` (Fathom) asks the API to filter to meetings with an invitee from the named company domains. The filter has been seen to return nothing for accounts with many meetings, so for one account's calls, pull the window unfiltered and match on participant email locally.

## How to tell it worked

A good run ends with `Saved N meetings to <path>` (Fathom) or `Saved N calls to <path>` (Gong), and the file sits under `$POS_DATA/corpora/<tool>/`. For a first check, pull one recent week and confirm the count matches what the tool shows for that week.

- `No meetings found in date range. Nothing saved.` means the window was empty for this key; a Fathom key reaches only meetings you recorded or that were shared with you or your team.
- `Fathom API key missing`, or an authentication error from Gong, means the credential is not stored where the script looks; recheck the Credentials table.
- `Note: company.internal_email_domains is not set` means every participant was marked by the tool's own flag; set the domains and rerun if Internal and External look wrong.

## Things to know

- Fathom's pagination cursor stops honouring the date window after enough pages and starts walking back through the whole history. The script stops at the first page with no meeting in the window and drops stragglers, and it says so in its output when it does.
- Both scripts back off on rate limits (Fathom roughly 30 transcript requests a minute, Gong 3 requests a second), so a month of calls can take a few minutes.
- The output carries names and email addresses. It belongs in the data store only. Summaries written from it by `call-summary` are scrubbed to roles, and the starter's pre-commit guard refuses a file carrying an external email address.
