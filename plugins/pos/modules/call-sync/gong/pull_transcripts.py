#!/usr/bin/env python3
"""
Gong transcript extractor for the Product OS call-sync module.

Pulls call transcripts from the Gong API and saves them to
$POS_DATA/corpora/gong/ as JSON. POS_DATA comes from the environment, else
data_store in pos.config.json, else ~/POS-Data.

Usage:
    python3 pull_transcripts.py --from 2025-11-01 --to 2026-05-26
    python3 pull_transcripts.py --from 2026-04-09 --to 2026-04-15 --with-crm

By default the script pulls call metadata and transcripts only. Pass
--with-crm to also fetch the CRM context Gong holds for each call
(account, opportunity amount/close date/stage/forecast, and the contacts
attached to the deal). Standard CRM fields are mapped by name; every field
on the opportunity, including your org's custom fields, is also passed
through untouched under crm.opportunity_fields. With --with-crm the script uses the
/v2/calls/extensive endpoint, which also returns fully mapped parties,
and adds a "crm" object to each call in the output. Default output is
unchanged when the flag is omitted.

Credentials come from the GONG_ACCESS_KEY and GONG_ACCESS_KEY_SECRET
environment variables if both are set, else from the macOS Keychain:
    - Service "pos-gong-access-key"        -> Access Key
    - Service "pos-gong-access-key-secret" -> Access Key Secret

Store them once with:
    security add-generic-password -s "pos-gong-access-key" -a "gong" -w "YOUR_KEY"
    security add-generic-password -s "pos-gong-access-key-secret" -a "gong" -w "YOUR_SECRET"

Gong serves each workspace from its own API host (shown in Gong under
Company Settings -> Ecosystem -> API). Set it with GONG_BASE_URL or
--base-url; the default is https://api.gong.io.

Participants whose email domain is in company.internal_email_domains in
pos.config.json are marked Internal and everyone else External. Without
that key the script keeps Gong's own affiliation. Pass --external-only to
keep only calls with at least one external participant.
"""

import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

BASE_URL = os.environ.get("GONG_BASE_URL", "https://api.gong.io").rstrip("/")
BATCH_SIZE = 100
RATE_PAUSE = 0.35  # stay under Gong's 3 req/sec limit
KEYCHAIN_KEY = "pos-gong-access-key"
KEYCHAIN_SECRET = "pos-gong-access-key-secret"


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
OUTPUT_DIR = POS_DATA / "corpora" / "gong"
INTERNAL_DOMAINS = {
    d.strip().lower().lstrip("@")
    for d in ((CONFIG.get("company") or {}).get("internal_email_domains") or [])
    if isinstance(d, str) and d.strip()
}


def _keychain(service):
    try:
        return subprocess.run(
            ["security", "find-generic-password", "-s", service, "-w"],
            capture_output=True, text=True
        ).stdout.strip()
    except FileNotFoundError:
        return ""  # not macOS: no Keychain


def get_credentials():
    key = os.environ.get("GONG_ACCESS_KEY", "").strip()
    secret = os.environ.get("GONG_ACCESS_KEY_SECRET", "").strip()
    if not (key and secret):
        key, secret = _keychain(KEYCHAIN_KEY), _keychain(KEYCHAIN_SECRET)
    if not key or not secret:
        missing = [name for name, val in (("access key", key), ("access key secret", secret)) if not val]
        print(
            f"Gong {' and '.join(missing)} missing: set GONG_ACCESS_KEY and GONG_ACCESS_KEY_SECRET, "
            f"or store them with security add-generic-password -s \"{KEYCHAIN_KEY}\" -a \"gong\" -w \"<key>\" "
            f"and -s \"{KEYCHAIN_SECRET}\" for the secret",
            file=sys.stderr,
        )
        sys.exit(1)
    return key, secret


def make_headers(key, secret):
    token = base64.b64encode(f"{key}:{secret}".encode()).decode()
    return {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/json",
    }


def api_request(method, url, headers, data=None, retries=3):
    body = json.dumps(data).encode() if data else None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", 10))
                print(f"  Rate limited - waiting {wait}s...")
                time.sleep(wait)
            elif attempt == retries - 1:
                raise
            else:
                time.sleep(2 ** attempt)
    return {}


def fetch_calls(headers, from_dt, to_dt):
    calls = []
    cursor = None
    page = 0
    while True:
        url = f"{BASE_URL}/v2/calls?fromDateTime={from_dt}&toDateTime={to_dt}"
        if cursor:
            url += f"&cursor={cursor}"
        page += 1
        print(f"  Page {page}...", end=" ", flush=True)
        resp = api_request("GET", url, headers)
        batch = resp.get("calls", [])
        calls.extend(batch)
        print(f"{len(batch)} calls")
        cursor = resp.get("records", {}).get("cursor")
        if not cursor:
            break
        time.sleep(RATE_PAUSE)
    return calls


def fetch_extensive(headers, call_ids):
    """Fetch call metadata with CRM context and mapped parties.

    Returns a dict keyed by callId. The /v2/calls/extensive endpoint
    returns each call's `context` (CRM systems and their objects) plus
    `parties` enriched from the connected CRM.
    """
    extensive = {}
    total = len(call_ids)
    for i in range(0, total, BATCH_SIZE):
        batch = call_ids[i:i + BATCH_SIZE]
        print(f"  Extensive {i + 1}–{min(i + BATCH_SIZE, total)} of {total}...", flush=True)
        cursor = None
        while True:
            payload = {
                "filter": {"callIds": batch},
                "contentSelector": {
                    "context": "Extended",
                    "exposedFields": {"parties": True},
                },
            }
            if cursor:
                payload["cursor"] = cursor
            resp = api_request(
                "POST",
                f"{BASE_URL}/v2/calls/extensive",
                headers,
                payload,
            )
            for call in resp.get("calls", []):
                meta = call.get("metaData", {})
                call_id = meta.get("id")
                if call_id:
                    extensive[call_id] = call
            cursor = resp.get("records", {}).get("cursor")
            if not cursor:
                break
            time.sleep(RATE_PAUSE)
        time.sleep(RATE_PAUSE)
    return extensive


def fetch_transcripts(headers, call_ids):
    transcripts = {}
    total = len(call_ids)
    for i in range(0, total, BATCH_SIZE):
        batch = call_ids[i:i + BATCH_SIZE]
        print(f"  Transcripts {i + 1}–{min(i + BATCH_SIZE, total)} of {total}...", flush=True)
        resp = api_request(
            "POST",
            f"{BASE_URL}/v2/calls/transcript",
            headers,
            {"filter": {"callIds": batch}},
        )
        for item in resp.get("callTranscripts", []):
            transcripts[item["callId"]] = item.get("transcript", [])
        time.sleep(RATE_PAUSE)
    return transcripts


def company_from_email(email):
    if not email or "@" not in email:
        return "unknown"
    return email.split("@")[1].split(".")[0].lower()


def email_domain(email):
    if not email or "@" not in email:
        return ""
    return email.rsplit("@", 1)[1].strip().lower()


def affiliation(party):
    """Internal or External. Configured internal domains win; without them,
    keep Gong's own affiliation."""
    domain = email_domain(party.get("emailAddress", ""))
    if INTERNAL_DOMAINS and domain:
        internal = any(domain == d or domain.endswith("." + d) for d in INTERNAL_DOMAINS)
        return "Internal" if internal else "External"
    return party.get("affiliation", "External")


def build_participants(parties):
    return [
        {
            "name": p.get("name") or "Unknown",
            "email": p.get("emailAddress", ""),
            "title": p.get("title") or "Unknown",
            "company": company_from_email(p.get("emailAddress", "")),
            "affiliation": affiliation(p),
            "speakerId": p.get("speakerId"),
        }
        for p in parties
    ]


def _fields_to_dict(obj):
    """Gong CRM objects carry a `fields` list of {name, value}; flatten it."""
    return {f.get("name"): f.get("value") for f in obj.get("fields", []) if f.get("name")}


def build_crm(call):
    """Flatten the CRM context of an extensive call object. Field names follow
    Salesforce's standard objects, the most common CRM behind Gong.

    Returns None when the call has no CRM context (e.g. not linked to an
    opportunity, or no CRM is connected to this Gong workspace).
    """
    contexts = call.get("context", []) or []
    crm_ctx = next(
        (c for c in contexts if (c.get("system") or "").lower() == "salesforce"),
        contexts[0] if contexts else None,
    )
    if not crm_ctx:
        return None

    crm = {
        "system": crm_ctx.get("system"),
        "account_name": None,
        "account_id": None,
        "industry": None,
        "website": None,
        "opportunity_name": None,
        "opportunity_id": None,
        "amount": None,
        "currency": None,
        "close_date": None,
        "stage": None,
        "forecast_category": None,
        "probability": None,
        "deal_type": None,
        "owner": None,
        "next_step": None,
        # Every opportunity field as Gong returns it, including custom fields
        # (qualification notes, competitor, win/loss reasons). Map the ones
        # your org uses downstream rather than hardcoding them here.
        "opportunity_fields": {},
        "contacts": [],
    }

    for obj in crm_ctx.get("objects", []):
        otype = (obj.get("objectType") or "").lower()
        fields = _fields_to_dict(obj)
        if otype == "account":
            crm["account_name"] = fields.get("Name") or crm["account_name"]
            crm["account_id"] = obj.get("objectId") or obj.get("id") or crm["account_id"]
            crm["industry"] = fields.get("Industry") or crm["industry"]
            crm["website"] = fields.get("Website") or crm["website"]
        elif otype == "opportunity":
            crm["opportunity_name"] = fields.get("Name") or crm["opportunity_name"]
            crm["opportunity_id"] = obj.get("objectId") or obj.get("id") or crm["opportunity_id"]
            crm["amount"] = fields.get("Amount") or crm["amount"]
            crm["currency"] = fields.get("CurrencyIsoCode") or crm["currency"]
            crm["close_date"] = fields.get("CloseDate") or crm["close_date"]
            crm["stage"] = fields.get("StageName") or crm["stage"]
            crm["forecast_category"] = (
                fields.get("ForecastCategoryName")
                or fields.get("ForecastCategory")
                or crm["forecast_category"]
            )
            crm["probability"] = fields.get("Probability") if fields.get("Probability") is not None else crm["probability"]
            crm["deal_type"] = fields.get("Type") or crm["deal_type"]
            crm["owner"] = fields.get("Owner") or fields.get("OwnerId") or crm["owner"]
            crm["next_step"] = fields.get("NextStep") or crm["next_step"]
            crm["opportunity_fields"].update(fields)
        elif otype in ("contact", "lead"):
            crm["contacts"].append({
                "name": fields.get("Name"),
                "title": fields.get("Title"),
                "role": fields.get("Role") or fields.get("ContactRole"),
            })

    return crm


def build_transcript(raw):
    lines = []
    for segment in raw:
        speaker = segment.get("speakerName", "Unknown")
        for sentence in segment.get("sentences", []):
            total_secs = int(sentence.get("start", 0)) // 1000
            lines.append({
                "timestamp": f"{total_secs // 60:02d}:{total_secs % 60:02d}",
                "speaker": speaker,
                "text": sentence.get("text", ""),
            })
    return lines


def main():
    parser = argparse.ArgumentParser(description="Pull Gong transcripts into the Product OS data store.")
    parser.add_argument("--from", dest="from_date", required=True, metavar="YYYY-MM-DD",
                        help="Start date (inclusive)")
    parser.add_argument("--to", dest="to_date", required=True, metavar="YYYY-MM-DD",
                        help="End date (inclusive)")
    parser.add_argument("--output", metavar="FILENAME",
                        help="Override output filename (saved in $POS_DATA/corpora/gong/)")
    parser.add_argument("--base-url", dest="base_url", metavar="URL",
                        help="Your Gong workspace API host (overrides GONG_BASE_URL).")
    parser.add_argument("--external-only", dest="external_only", action="store_true",
                        help="Keep only calls with at least one external participant, judged "
                             "by company.internal_email_domains in pos.config.json.")
    parser.add_argument("--with-crm", dest="with_crm", action="store_true",
                        help="Also pull CRM context (account, opportunity, "
                             "contacts) via the extensive endpoint; adds a 'crm' field.")
    args = parser.parse_args()

    global BASE_URL
    if args.base_url:
        BASE_URL = args.base_url.rstrip("/")

    from_dt = f"{args.from_date}T00:00:00Z"
    to_dt = f"{args.to_date}T23:59:59Z"

    print(f"\nGong sync: {args.from_date} to {args.to_date}")
    print("-" * 40)

    key, secret = get_credentials()
    headers = make_headers(key, secret)

    print("Fetching call list...")
    calls = fetch_calls(headers, from_dt, to_dt)
    print(f"Total: {len(calls)} calls\n")

    if not calls:
        print("No calls found in date range. Nothing saved.")
        return

    call_ids = [c["id"] for c in calls]

    extensive = {}
    if args.with_crm:
        print("Fetching CRM context (extensive)...")
        extensive = fetch_extensive(headers, call_ids)
        print()

    print("Fetching transcripts...")
    transcripts = fetch_transcripts(headers, call_ids)
    print()

    results = []
    skipped = 0
    for call in calls:
        call_id = call["id"]
        ext = extensive.get(call_id, {})
        # Prefer parties from the extensive payload (CRM-mapped); fall back to the
        # basic list payload so the default path is unchanged.
        parties = ext.get("parties") or call.get("parties", [])
        record = {
            "callId": call_id,
            "title": call.get("title", "Untitled"),
            "date": call.get("started") or call.get("scheduled", ""),
            "duration_mins": round(call.get("duration", 0) / 60),
            "system": call.get("system", "Unknown"),
            "participants": build_participants(parties),
            "transcript": build_transcript(transcripts.get(call_id, [])),
        }
        if args.with_crm:
            record["crm"] = build_crm(ext)
        if args.external_only and not any(
                p["affiliation"] == "External" for p in record["participants"]):
            skipped += 1
            continue
        results.append(record)

    if args.external_only:
        if not INTERNAL_DOMAINS:
            print("Note: company.internal_email_domains is not set in pos.config.json; "
                  "used Gong's own affiliation instead.", file=sys.stderr)
        print(f"External-only: skipped {skipped} internal call(s)")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.output:
        out_path = OUTPUT_DIR / args.output
    else:
        out_path = OUTPUT_DIR / f"gong_calls_{args.from_date}_to_{args.to_date}.json"

    with open(out_path, "w") as f:
        json.dump(results, f, indent=4)

    print(f"Saved {len(results)} calls to {out_path}")


if __name__ == "__main__":
    main()
