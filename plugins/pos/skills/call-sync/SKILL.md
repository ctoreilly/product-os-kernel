---
name: call-sync
description: Pulls call transcripts from Fathom or Gong into the local data store for a date range, outside the repo. Run explicitly as /pos:call-sync <tool> <from> <to>.
disable-model-invocation: true
---

# Call sync

Run the call-sync module's script for the tool and date range the user names. The scripts live at `${CLAUDE_PLUGIN_ROOT}/modules/call-sync/`, and `${CLAUDE_PLUGIN_ROOT}/modules/call-sync/MODULE.md` describes credentials and flags.

1. Check the module is installed: `call-sync` appears in `modules` in `pos.config.json`. If not, point to `/pos:add-module call-sync` and stop.
2. Settle the tool (`fathom` or `gong`) and the dates (`--from` and `--to`, both `YYYY-MM-DD`, both inclusive). If the user gave neither, ask for them in one question. Default to `--external-only` unless the user asks for internal meetings.
3. Run from the repo root, so the script finds `pos.config.json`:

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/modules/call-sync/<tool>/pull_transcripts.py" --from <from> --to <to> --external-only
   ```

4. If the script reports a missing key, relay its one-line instruction and stop. Never ask the user to paste a key into the chat.
5. Report the count and the output path under `$POS_DATA/corpora/<tool>/`, and offer the `call-summary` skill for any of the calls. Never copy transcript text into the repo.
