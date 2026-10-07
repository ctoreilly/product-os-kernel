#!/usr/bin/env python3
"""
Fathom transcript extractor for the Product OS call-sync module.

Pulls meeting transcripts from the Fathom API and saves them to
$POS_DATA/corpora/fathom/ in a shape that mirrors the Gong sync output,
so downstream analysis can treat both sources alike. POS_DATA comes from
the environment, else data_store in pos.config.json, else ~/POS-Data.

Usage:
    python3 pull_transcripts.py --from 2026-06-01 --to 2026-07-13
    python3 pull_transcripts.py --from 2026-07-01 --to 2026-07-13 --with-crm --with-summary

The /meetings endpoint returns transcripts inline when include_transcript
is set, so a single paginated call covers the whole date range. Pass
--with-crm to also attach Fathom's CRM matches (contacts, companies,
deals) and --with-summary to attach the default AI summary.

Authentication uses a Fathom API key (X-Api-Key header), read from the
FATHOM_API_KEY environment variable if set, else from the macOS Keychain:
    - Service "pos-fathom" -> your API key

Store it once with:
    security add-generic-password -s "pos-fathom" -a "fathom-api-key" -w "YOUR_KEY"

Participants whose email domain is in company.internal_email_domains in
pos.config.json are marked Internal and everyone else External. Without
that key the script falls back to Fathom's own is_external flag. Pass
--external-only to keep only meetings with at least one external participant.

Generate the key in Fathom -> User Settings -> API Access. Keys are
scoped to the user who creates them: your key can only reach meetings
you recorded or that were shared with you or your team.
"""

import argparse
import json
import os
import sys
import subprocess
import time
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

BASE_URL = "https://api.fathom.ai/external/v1"
RATE_PAUSE = 2.0  # heavy endpoint (transcripts) is throttled to ~30 req/60s
REQUEST_TIMEOUT = 60  # client-side socket timeout (seconds); the API documents none
KEYCHAIN_SERVICE = "pos-fathom"


def load_config():
    """Read pos.config.json from POS_CONFIG, $CLAUDE_PROJECT_DIR, or the
    current directory. Returns {} when none is found or it does not parse."""
    candidates = [os.environ.get("POS_CONFIG")]
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        candidates.append(os.path.join(os.environ["CLAUDE_PROJECT_DIR"], "pos.config.json"))
    candidates.append(os.path.join(os.getcwd(), "pos.config.json"))
    for path in candidates:
        if path and os.path.isfile(path):
            try:
                with open(path) as f:
                    return json.load(f) or {}
            except (OSError, ValueError):
                return {}
    return {}


CONFIG = load_config()
POS_DATA = Path(os.path.expanduser(
    os.environ.get("POS_DATA") or CONFIG.get("data_store") or "~/POS-Data"))
OUTPUT_DIR = POS_DATA / "corpora" / "fathom"
INTERNAL_DOMAINS = {
    d.strip().lower().lstrip("@")
    for d in ((CONFIG.get("company") or {}).get("internal_email_domains") or [])
    if isinstance(d, str) and d.strip()
}


def get_api_key():
    key = os.environ.get("FATHOM_API_KEY", "").strip()
    if key:
        return key
    try:
        key = subprocess.run(
            ["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
            capture_output=True, text=True
        ).stdout.strip()
    except FileNotFoundError:
        key = ""  # not macOS: no Keychain
    if not key:
        print(
            "Fathom API key missing: set FATHOM_API_KEY, or store it with "
            f"security add-generic-password -s \"{KEYCHAIN_SERVICE}\" -a \"fathom-api-key\" -w \"<your key>\"",
            file=sys.stderr,
        )
        sys.exit(1)
    return key


def make_headers(api_key):
    return {
        "X-Api-Key": api_key,
        "Accept": "application/json",
    }


def _respect_rate_limit(resp_headers):
    """Sleep proactively when the window is nearly spent.

    Fathom returns RateLimit-Remaining and RateLimit-Reset (seconds until
    the window resets). When we're about to hit the wall, wait it out
    rather than eating a 429.
    """
    remaining = resp_headers.get("RateLimit-Remaining")
    reset = resp_headers.get("RateLimit-Reset")
    try:
        if remaining is not None and int(remaining) <= 1:
            wait = min(int(reset or 5), 60)
            print(f"  Rate window nearly spent - waiting {wait}s...", flush=True)
            time.sleep(wait)
    except (TypeError, ValueError):
        pass


def api_request(url, headers, retries=4):
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as r:
                data = json.loads(r.read())
                _respect_rate_limit(r.headers)
                return data
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After") or e.headers.get("RateLimit-Reset") or 10)
                print(f"  Rate limited - waiting {wait}s...", flush=True)
                time.sleep(wait)
            elif e.code in (500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise
        except (urllib.error.URLError, TimeoutError) as e:
            # Network hiccup or client-side timeout: back off and retry.
            if attempt < retries - 1:
                print(f"  Network error ({e}); retrying...", flush=True)
                time.sleep(2 ** attempt)
            else:
                raise
    return {}


def meeting_date(m):
    """The date the meeting actually happened, as YYYY-MM-DD ('' if unknown)."""
    stamp = m.get("recording_start_time") or m.get("scheduled_start_time") or ""
    return str(stamp)[:10]


def fetch_meetings(headers, from_dt, to_dt, with_crm, with_summary, domains=None):
    """Page through /meetings for the requested window.

    Fathom's cursor does NOT carry the created_after/created_before constraint to
    the end of the result set. Observed against the live API: a one-month request
    honours the filter for a couple of dozen pages, then a page starts returning
    meetings from before the window and pagination walks backwards through the
    whole account history. A run that trusted `next_cursor` saved years of
    meetings when only a few hundred belonged to the window. Two guards, because
    either alone is thin:

      1. Stop paging once a page carries no meeting inside the window. The API
         returns newest-first, so the first fully out-of-window page means the
         filtered set is exhausted regardless of what the cursor claims.
      2. Drop out-of-window meetings from the returned list. A partly out-of-window
         page (the first bad page usually holds both) must not leak its stragglers downstream.
    """
    params = {
        "created_after": from_dt,
        "created_before": to_dt,
        "include_transcript": "true",
    }
    if with_crm:
        params["include_crm_matches"] = "true"
    if with_summary:
        params["include_summary"] = "true"
    if domains:
        # Server-side filter: exact-match company domains, external participants.
        # Unreliable in practice: it has returned zero for accounts with many
        # meetings. Prefer pulling unfiltered and matching locally.
        # The API expects the array-style key with brackets; without them the
        # param is silently ignored and every meeting is returned.
        params["calendar_invitees_domains[]"] = list(domains)
        params["calendar_invitees_domains_type"] = "one_or_more_external"

    lo, hi = str(from_dt)[:10], str(to_dt)[:10]
    meetings = []
    dropped = 0
    cursor = None
    page = 0
    while True:
        query = dict(params)
        if cursor:
            query["cursor"] = cursor
        # doseq=True expands calendar_invitees_domains into repeated params.
        url = f"{BASE_URL}/meetings?{urllib.parse.urlencode(query, doseq=True)}"
        page += 1
        print(f"  Page {page}...", end=" ", flush=True)
        resp = api_request(url, headers)
        batch = resp.get("items", [])
        kept = [m for m in batch if lo <= meeting_date(m) <= hi]
        dropped += len(batch) - len(kept)
        meetings.extend(kept)
        note = "" if len(kept) == len(batch) else f" ({len(batch) - len(kept)} outside window, dropped)"
        print(f"{len(kept)} meetings{note}")
        if batch and not kept:
            # Guard 1: a whole page outside the window means the cursor has run
            # past the filter. Stop here instead of walking the full history.
            print(f"  Stopping at page {page}: no meetings in window "
                  f"({lo}..{hi}); Fathom's cursor no longer honours the filter.")
            break
        cursor = resp.get("next_cursor")
        if not cursor:
            break
        time.sleep(RATE_PAUSE)
    if dropped:
        print(f"  Window guard: dropped {dropped} out-of-window meeting(s) across {page} page(s).")
    return meetings


def to_nested_record(m):
    """Re-nest a Fathom /meetings object into the shape of Fathom's own raw
    export: top-level `metadata` and `transcript_data`, for tools that read it.

    The field names already match, so this is a structural move: the transcript
    goes under transcript_data.transcript, everything else under metadata, and
    metadata.transcript is set to null (the slot Fathom's export leaves empty).
    """
    meta = dict(m)
    transcript = meta.pop("transcript", None) or []
    meta["transcript"] = None  # legacy null slot
    return {"metadata": meta, "transcript_data": {"transcript": transcript}}


def company_from_email(email):
    if not email or "@" not in email:
        return "unknown"
    return email.split("@")[1].split(".")[0].lower()


def email_domain(email):
    if not email or "@" not in email:
        return ""
    return email.rsplit("@", 1)[1].strip().lower()


def is_internal(email, api_flag_external=None):
    """Internal when the email domain (or a parent of it) is one of the
    configured internal domains. Without configured domains, fall back to the
    API's own flag."""
    domain = email_domain(email)
    if INTERNAL_DOMAINS and domain:
        return any(domain == d or domain.endswith("." + d) for d in INTERNAL_DOMAINS)
    if api_flag_external is not None:
        return not api_flag_external
    return False


def build_participants(invitees):
    return [
        {
            "name": p.get("name") or "Unknown",
            "email": p.get("email", ""),
            # Fathom's calendar invitees do not carry a job title.
            "title": "Unknown",
            "company": company_from_email(p.get("email", "")),
            "affiliation": "Internal" if is_internal(p.get("email", ""), p.get("is_external")) else "External",
        }
        for p in invitees
    ]


def has_external(invitees):
    return any(not is_internal(p.get("email", ""), p.get("is_external")) for p in invitees or [])


def build_transcript(raw):
    """Fathom already returns HH:MM:SS timestamps and per-line speakers,
    so this is a light flatten to match the Gong transcript line shape."""
    lines = []
    for line in raw or []:
        speaker = (line.get("speaker") or {}).get("display_name") or "Unknown"
        lines.append({
            "timestamp": line.get("timestamp", ""),
            "speaker": speaker,
            "text": line.get("text", ""),
        })
    return lines


def _parse_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def duration_mins(meeting):
    start = _parse_dt(meeting.get("recording_start_time")) or _parse_dt(meeting.get("scheduled_start_time"))
    end = _parse_dt(meeting.get("recording_end_time")) or _parse_dt(meeting.get("scheduled_end_time"))
    if start and end and end > start:
        return round((end - start).total_seconds() / 60)
    return 0


def main():
    parser = argparse.ArgumentParser(description="Pull Fathom transcripts into the Product OS data store.")
    parser.add_argument("--from", dest="from_date", required=True, metavar="YYYY-MM-DD",
                        help="Start date (inclusive), matched against meeting created_at")
    parser.add_argument("--to", dest="to_date", required=True, metavar="YYYY-MM-DD",
                        help="End date (inclusive), matched against meeting created_at")
    parser.add_argument("--output", metavar="FILENAME",
                        help="Override output filename (saved in $POS_DATA/corpora/fathom/)")
    parser.add_argument("--with-crm", dest="with_crm", action="store_true",
                        help="Attach Fathom CRM matches (contacts, companies, deals) as a 'crm' field.")
    parser.add_argument("--with-summary", dest="with_summary", action="store_true",
                        help="Attach the default AI summary markdown as a 'summary' field.")
    parser.add_argument("--domains", nargs="+", metavar="DOMAIN",
                        help="Filter server-side to meetings with an external invitee from these "
                             "company domains (exact match). Unreliable server-side; see fetch_meetings.")
    parser.add_argument("--external-only", dest="external_only", action="store_true",
                        help="Keep only meetings with at least one external participant, judged "
                             "by company.internal_email_domains in pos.config.json.")
    parser.add_argument("--nested", action="store_true",
                        help="Emit Fathom's nested metadata/transcript_data raw-export shape "
                             "(instead of the Gong-flat shape).")
    args = parser.parse_args()

    from_dt = f"{args.from_date}T00:00:00Z"
    to_dt = f"{args.to_date}T23:59:59Z"

    print(f"\nFathom sync: {args.from_date} to {args.to_date}")
    print("-" * 40)

    headers = make_headers(get_api_key())

    print("Fetching meetings (transcripts inline)...")
    if args.domains:
        print(f"Domain filter: {', '.join(args.domains)}")
    meetings = fetch_meetings(headers, from_dt, to_dt, args.with_crm, args.with_summary, args.domains)
    if args.external_only:
        if not INTERNAL_DOMAINS:
            print("Note: company.internal_email_domains is not set in pos.config.json; "
                  "using Fathom's is_external flag instead.", file=sys.stderr)
        before = len(meetings)
        meetings = [m for m in meetings if has_external(m.get("calendar_invitees", []))]
        print(f"External-only: kept {len(meetings)} of {before} meetings")
    print(f"Total: {len(meetings)} meetings\n")

    if not meetings:
        print("No meetings found in date range. Nothing saved.")
        return

    if args.nested:
        results = [to_nested_record(m) for m in meetings]
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = OUTPUT_DIR / (args.output or f"fathom_calls_{args.from_date}_to_{args.to_date}.json")
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"Saved {len(results)} meetings (nested shape) to {out_path}")
        return

    results = []
    for m in meetings:
        record = {
            "callId": m.get("recording_id"),
            "title": m.get("meeting_title") or m.get("title") or "Untitled",
            "date": m.get("recording_start_time") or m.get("scheduled_start_time", ""),
            "duration_mins": duration_mins(m),
            "system": "Fathom",
            "url": m.get("url"),
            "share_url": m.get("share_url"),
            "recorded_by": m.get("recorded_by"),
            "participants": build_participants(m.get("calendar_invitees", [])),
            "transcript": build_transcript(m.get("transcript", [])),
        }
        if args.with_summary:
            summary = m.get("default_summary") or {}
            record["summary"] = summary.get("markdown_formatted")
        if args.with_crm:
            # Passed through raw: Fathom's crm_matches groups contacts,
            # companies, and deals; downstream code can shape as needed.
            record["crm"] = m.get("crm_matches")
        results.append(record)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.output:
        out_path = OUTPUT_DIR / args.output
    else:
        out_path = OUTPUT_DIR / f"fathom_calls_{args.from_date}_to_{args.to_date}.json"

    with open(out_path, "w") as f:
        json.dump(results, f, indent=4)

    print(f"Saved {len(results)} meetings to {out_path}")


if __name__ == "__main__":
    main()
