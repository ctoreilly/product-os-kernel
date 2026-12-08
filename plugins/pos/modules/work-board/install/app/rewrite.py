"""Write each waiting item so it reads on its own, and judge from later
reports in the same chain whether it is still open.

One call per item through the Claude command line in safe mode: no hooks,
plugins, tools or MCP servers, and no transcript saved, so the call never shows
as a session in the Claude app and adds nothing to one. Results are cached
in $POS_DATA/projects/work-board/live/rewrites-v4.json, keyed by the item and a
hash of its inputs, so an item is rewritten only when its question, its report
or its chain changes. Customer names reach the cache, which is why it lives
under POS_DATA. The person the items are written to, and their role, come from
their config.json (config.py).
"""
import datetime
import hashlib
import json
import os
import subprocess
import threading
import time

import config

HOME = config.HOME
LIVE = config.LIVE
# The cache starts from the old file, whose entries show until each item's rewrite under the current version lands.
CACHE = os.path.join(LIVE, "rewrites-v4.json")
OLD_CACHE = os.path.join(LIVE, "rewrites.json")
LOG = os.path.join(LIVE, "rewrite-log.jsonl")
WORKDIR = os.path.join(LIVE, "rewrite")
MODEL = os.environ.get("WORK_BOARD_REWRITE_MODEL", "sonnet")
TIMEOUT_S = 150
WORKERS = 3
MAX_CALLS_PER_HOUR = 80
RETRY_AFTER_S = 600
MAX_TRIES = 3


def find_claude():
    return config.find_tool("claude") or next(
        (c for c in (os.path.join(HOME, ".claude", "local", "claude"),) if os.path.isfile(c)), None)


NO_CLAUDE = "the claude command isn't on this Mac, so each waiting item shows the session's own words"


# Bump when SYSTEM or SCHEMA changes, so every item is written again under the new instructions. Not bumped for
# changes that leave the instructions saying the same thing.
PROMPT_VERSION = 4

# The person's name, role and reading notes come from their config.json (config.py), filled in below.
SYSTEM = """You write one waiting item on <<NAME>>'s work board, as the Claude session that is waiting on them.

<<WHO>> They run many Claude sessions at once, each on one piece of a larger project. When a session needs them, it ends its turn with a question. The board shows them that question between meetings on a card already labelled with the project, and they read your item instead of the session's conversation, so it must give them enough to act on without opening the session.<<ABOUT>>

Write as the session, in the first person, to <<NAME>> as your manager: an employee saying where their work stands and what they need from them. <<NAME>> isn't involved in every step and doesn't need every detail, only enough to make an informed call. Write what a person would send their manager, not notes for the next agent. <<NAME>> should find the ask without working for it.

You get the project and its purpose, the session's title, where the item came from, the question as the session wrote it, the answers it offered, its report, the end of its last message, and what happened later in the same chain of sessions or in other sessions on the same project.

Return:

subject: the line the board shows in its lists and notifications. Write it like the subject of an action-oriented email to <<NAME>>: open with the verb for what they do (Approve, Choose, Review, Merge, Sign in), then what it is about. Never open with "Decide whether" or "Decide if". At most 12 words, no question mark, no session numbers. For example "Review the revised signup flow and rerun the 20 test accounts", "Choose the launch email send date: 7 or 14 December" or "Approve pushing the two finished analyses to GitHub".

housekeeping: true when the ask is routine upkeep rather than a call about the work itself: commit or push, open or merge a pull request, rebase, schedule a check, read another session's notes, clean up branches or files. Decide this before writing the body.

body, in this order:
1. One sentence on what I've finished or am working on, naming the piece of work in plain words. Never name the project or open with "For the ... project": the card shows it. For example "I've finished building the pricing page prototype." or "With the onboarding section complete, I'm choosing the next area to build."
2. Straight after, the ask or my recommendation: "I need you to decide ...", "I need you to review ...", or "I recommend ...". Say what a yes gets them in their terms: what they'll learn, what gets built, what changes. Never describe the mechanism instead (reading notes, comparing script changes, opening files): "I can check whether the other session made the scripts cheaper" says what they get; "I can read its notes and script changes" doesn't.
3. Only the detail their answer depends on: if they would answer the same without a sentence, cut it. When there are several parallel things (the changes I'd make, what's still outstanding, how a test set splits), list them as bullets of one short line each, under 15 words. Give the reason for a recommendation in one clause at most, and only when they need it to agree.
4. When the work was meant to move a measure, such as a cost, an accuracy rate or a count, say where it started and where it is now, in one sentence.
5. When a recommendation would change something <<NAME>> decided earlier, say which decision and when, for example "This reverses your 30 November decision on the launch scope."
6. The alternative in one sentence, starting "Alternatively," or "If not,". When the session gave no recommendation, write "I don't have a recommendation" and say what each answer leads to.
7. Smaller calls the session also left for them: one bullet each, under 20 words, with what I recommend, or "no recommendation" where the session gave none. Describe each case by what matters about it, not by name.
8. For a review: what to look at, that it's on the published page when the session published one, and the specific points the session asked them to judge, one bullet each, under 15 words.
9. Last, the question, short and direct, for example "Which one do you want me to build next?"
Housekeeping: two or three sentences and at most %d words in all, one paragraph, no bullets: what is finished, with the measure from point 4 when there is one, what the action gets them, and the question.
Length: most bodies run 40 to 100 words, never more than %d.
Format: plain text. Separate paragraphs with one blank line. A bullet is a line starting with "- ". No headings, bold or numbering.

kind: "decide" when they pick between answers, including saying yes or no to something I would then do (commit, push, re-run, schedule); "review" when they must read, look at or check something before answering; "step" only when they have to do it themselves, outside Claude (sign in, merge, install, send, upload).

asked: judged from the session's own words, its report and its last message, never from the item itself: an app summary line always words what waits as an instruction. true when this session itself asks <<NAME>> a question, or asks them to do or decide something it will then act on. false when it only reports that something is ready, finished or waiting on them, including when it passes on other sessions' asks without asking anything of its own: when its last message sends them to other sessions for the answer ("X is waiting for your yes there", "answer it in X", "X asks you whether ..."), asked is false, even when it repeats their questions word for word, since those sessions count the asks themselves.

checks: what the session says it checked before asking, from its report and the end of its last message only.
- passed: each check it says it ran that passed, such as "all 8 quotes match the transcripts" or "the page renders at 1024 wide".
- failed: each check it ran that failed or found a problem.
- unchecked: each thing it says it didn't or couldn't check, test or verify.
One short line each, under 15 words, in plain words, keeping the figures (how many of how many). Building, writing or changing something is not a check: only testing, comparing, verifying, measuring or reviewing it. Never infer a check the session didn't describe. Leave all three lists empty when the session says nothing about what it checked. The same things are left out as in the body.

status: judge it only from the entries under "Later". "settled" when a later report says this was done, decided or dropped, or a later message from <<NAME>> answers it. "replaced" when a later question asks the same decision again or a newer version of it. An entry from another session on the same project settles it only when it plainly does or answers this same thing. Otherwise "open". When unsure, "open".

settledBy: when settled or replaced, one sentence saying what settled or replaced it and in which session, naming the session by its title in quotes. Empty when open.

Leave these out even when the session's message is full of them; this overrides the session's detail:
- names of accounts, customers, deals or people behind a result. Say how many and what they share ("two accounts fail"). Name a customer only when the whole item is about that one customer.
- why something went wrong or how a result came about.
- token counts, run times and costs, unless lowering them was the point of the work.
- file names, paths, ids, field, function or script names, internal codes and abbreviations, and version, rule, step, batch or session numbers unless the question turns on them. Say what a thing is rather than what it's called in the code.
Keep the figures the decision rests on, such as how many passed. Never give a percentage without its count: write "1,036 of 3,303 tickets", not "31% of tickets".

When the session uses a code, abbreviation or name you can't expand from what it says, describe the thing by what the session says about it. Never guess what a code stands for.

Plain English, contractions, no em dashes, no praise, filler or hedging. Never invent a fact, figure or recommendation the session didn't give. A recommendation counts only where the session says it recommends, suggests or would do something; an explanation of how a thing works is not one.

Two example bodies, for other projects:

I've finished the customer email announcing shift swaps, and I recommend two changes before it goes to the marketing team:
- Lead with the time a manager saves rather than the feature list.
- Drop the pricing line, since packaging isn't final until 15 January.

The second change reverses your 3 December call to mention pricing. Alternatively, I can send the draft as it is and let the marketing team edit it.

Should I make the two changes and send it on?

I've finished the onboarding checklist for new support agents. I need you to review it and tell me whether anything should change before it goes to the support team. It's on the published page, and two points need your call:
- whether the first week includes shadowing a live call
- whether to keep the product quiz

Does it pass, or do you have changes?"""

MAX_WORDS, MAX_WORDS_HOUSEKEEPING = 120, 65
SYSTEM = SYSTEM.replace("at most %d words in all", "at most %d words in all" % MAX_WORDS_HOUSEKEEPING).replace(
    "never more than %d.", "never more than %d." % MAX_WORDS)


def company_words():
    """The company the board's owner works at, as the rewrites' first line names it: config.json's `company`
    ("Acme, a payroll software company"), else the starter's pos.config.json company name and product, else ''."""
    if config.COMPANY:
        return config.COMPANY
    try:
        with open(os.path.join(config.REPO, "pos.config.json"), encoding="utf-8") as f:
            pc = json.load(f).get("company") or {}
        name, product = str(pc.get("name") or "").strip(), str(pc.get("product") or "").strip()
    except (OSError, ValueError, AttributeError):
        return ""
    if name and product and product.lower() != name.lower():
        return "%s, which makes %s" % (name, product)
    return name


def who_line(name, role, company=None):
    """'Sam is a product designer at Acme, a payroll software company.' With no company known, it names none."""
    company = company_words() if company is None else company
    if role:
        return "%s is %s%s." % (name, role, (" at %s" % company) if company else "")
    return ("%s works at %s." % (name, company)) if company else "%s owns this work board." % name


SYSTEM = SYSTEM.replace("<<WHO>>", who_line(config.NAME, config.ROLE)).replace(
    "<<ABOUT>>", (" " + config.ABOUT) if config.ABOUT else "").replace("<<NAME>>", config.NAME)

SCHEMA = {
    "type": "object",
    "properties": {
        "housekeeping": {"type": "boolean"},
        "kind": {"type": "string", "enum": ["decide", "review", "step"]},
        "subject": {"type": "string"},
        "body": {"type": "string"},
        "status": {"type": "string", "enum": ["open", "settled", "replaced"]},
        "settledBy": {"type": "string"},
        "asked": {"type": "boolean"},
        "checks": {"type": "object",
                   "properties": {"passed": {"type": "array", "items": {"type": "string"}},
                                  "failed": {"type": "array", "items": {"type": "string"}},
                                  "unchecked": {"type": "array", "items": {"type": "string"}}},
                   "required": ["passed", "failed", "unchecked"]},
    },
    "required": ["housekeeping", "kind", "subject", "body", "status", "settledBy", "asked", "checks"],
}


def when(ms):
    if not ms:
        return "at an unknown time"
    return datetime.datetime.fromtimestamp(ms / 1000).strftime("%a %d %b %H:%M")


SOURCES = {"question": "a question dialog open in the session", "wrap": "the question the session ended its turn with",
           "summary": "the Claude app's one-line summary of the session's last report, not a question the session put",
           "pr": "the board: the session opened a pull request and its report says it waits on them"}


def prompt_for(p):
    """The item as plain text for the call. p is the payload model.py builds."""
    lines = ["Work: %s (%s)%s" % (p["work"], p["workKind"], (": " + p["purpose"]) if p.get("purpose") else ""),
             'Session: "%s"' % p["session"], "Asked: %s" % when(p["asked"]),
             "Where this item came from: %s" % SOURCES.get(p.get("source"), "the session"), "",
             "Question as the session wrote it:", p["question"].strip() or "(none)", "",
             "Answers the session offered: %s" % (" | ".join(p["options"]) if p["options"] else "none"), "",
             "The session's report with the question:", (p.get("report") or "(none)").strip(), "",
             "End of the session's last message:", (p.get("context") or "(not available)").strip(), "",
             "Later, in the same chain of sessions or another session on the same project, oldest first:"]
    later = p.get("later") or []
    if later:
        lines += ["- " + x for x in later]
    else:
        lines.append("Nothing later.")
    return "\n".join(lines)


class Rewriter:
    def __init__(self, enabled=True, on_change=None):
        # Why rewrites are off, in words the page shows, or None while they're on.
        self.off_reason = None if not enabled or find_claude() else NO_CLAUDE
        self.enabled = enabled and self.off_reason is None
        self.on_change = on_change
        self.lock = threading.Lock()
        self.pending = {}
        self.running = set()
        self.fails = {}
        self.calls = []
        self.threads = 0
        self.payloads = {}   # the last inputs seen for each item, for a one-off call from the shell
        self.cache = {}
        for path in (CACHE, OLD_CACHE):
            try:
                self.cache = json.load(open(path))
                break
            except (OSError, ValueError):
                continue

    @staticmethod
    def digest(payload):
        keep = {k: payload.get(k) for k in ("question", "options", "report", "later", "work", "session", "source")}
        # An app-summary item is written again under the narrower asked rule.
        keep["v"] = PROMPT_VERSION if payload.get("source") != "summary" else "%d.2" % PROMPT_VERSION
        return hashlib.sha1(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:16]

    def lookup(self, wid, payload):
        """The newest rewrite for this item, and whether it matches the current inputs.
        Queues a fresh call when the inputs have changed since the last one."""
        h = self.digest(payload)
        with self.lock:
            self.payloads[wid] = payload
            e = self.cache.get(wid)
        if e and e.get("hash") == h:
            return e["out"], True
        if self.enabled:
            self._queue(wid, h, payload)
        return (e["out"] if e else None), False

    def busy(self):
        with self.lock:
            return len(self.pending) + len(self.running)

    def _queue(self, wid, h, payload):
        with self.lock:
            if wid in self.running or (wid in self.pending and self.pending[wid][0] == h):
                return
            n, last = self.fails.get((wid, h), (0, 0))
            if n >= MAX_TRIES or (n and time.time() - last < RETRY_AFTER_S):
                return
            self.pending[wid] = (h, payload)
            if self.threads < WORKERS:
                self.threads += 1
                threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        while True:
            with self.lock:
                if not self.pending:
                    self.threads -= 1
                    return
                # newest question first: what the owner is most likely to look at
                wid = max(self.pending, key=lambda k: self.pending[k][1].get("asked") or 0)
                h, payload = self.pending.pop(wid)
                self.running.add(wid)
                self.calls = [t for t in self.calls if time.time() - t < 3600]
                over = len(self.calls) >= MAX_CALLS_PER_HOUR
                if not over:
                    self.calls.append(time.time())
            try:
                if over:
                    self._record(wid, h, None, "skipped: more than %d rewrites in the last hour" % MAX_CALLS_PER_HOUR, 0, 0)
                    continue
                out, err, secs, cost = self._call(payload)
                self._record(wid, h, out, err, secs, cost)
            finally:
                with self.lock:
                    self.running.discard(wid)

    def _call(self, payload, _prompt=None, _shortened=False):
        t0 = time.time()
        claude = find_claude()
        if not claude:   # removed since the board started: say so instead of failing the worker
            self.off_reason = NO_CLAUDE
            return None, NO_CLAUDE, 0, 0
        os.makedirs(WORKDIR, exist_ok=True)
        cmd = [claude, "-p", "--safe-mode", "--no-session-persistence", "--tools", "", "--strict-mcp-config",
               "--model", MODEL, "--output-format", "json", "--system-prompt", SYSTEM,
               "--json-schema", json.dumps(SCHEMA), _prompt or prompt_for(payload)]
        try:
            r = subprocess.run(cmd, cwd=WORKDIR, capture_output=True, text=True, timeout=TIMEOUT_S,
                               stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return None, "timed out after %d s" % TIMEOUT_S, time.time() - t0, 0
        except OSError as e:
            return None, "could not start: %s" % e, time.time() - t0, 0
        secs = time.time() - t0
        try:
            d = json.loads(r.stdout)
        except ValueError:
            return None, "unreadable reply (exit %s): %s" % (r.returncode, (r.stderr or r.stdout)[-300:]), secs, 0
        out = d.get("structured_output")
        if not out and d.get("result"):
            try:
                out = json.loads(d["result"])
            except ValueError:
                out = None
        cost = d.get("total_cost_usd") or 0
        if d.get("is_error") or not isinstance(out, dict) or not out.get("subject") or not out.get("body"):
            return None, "no usable answer: %s" % str(d.get("result") or d.get("subtype"))[:300], secs, cost
        limit = MAX_WORDS_HOUSEKEEPING if out.get("housekeeping") else MAX_WORDS
        n = len(out["body"].split())
        if n > limit and not _shortened:
            # Cut from the first answer alone: going back to the session's words brings its account names back.
            ask = ("Here is a waiting item you wrote. Its body is %d words, over the limit of %d. Write it again with the body "
                   "in at most %d words. Keep the opening, the ask, what I recommend, the alternative, the bullets' substance, any "
                   "before-and-after measure and the question; cut reasons, background and figures their answer doesn't depend on. "
                   "Add nothing that isn't in it. Keep the other fields as they are.\n\n%s"
                   % (n, limit, int(limit * 0.7), json.dumps(out)))   # aim well under: the model overshoots a word target
            out2, err2, secs2, cost2 = self._call(payload, _prompt=ask, _shortened=True)
            if out2 and len(out2["body"].split()) < n:
                return out2, None, secs + secs2, cost + cost2
            return out, None, secs + secs2, cost + cost2
        return out, None, secs, cost

    def _record(self, wid, h, out, err, secs, cost):
        with self.lock:
            if out:
                self.cache[wid] = {"hash": h, "out": out, "at": int(time.time() * 1000), "v": PROMPT_VERSION}
                self.fails.pop((wid, h), None)
                self._save()
            else:
                n, _ = self.fails.get((wid, h), (0, 0))
                self.fails[(wid, h)] = (n + 1, time.time())
        try:
            with open(LOG, "a") as fh:
                fh.write(json.dumps({"at": int(time.time() * 1000), "item": wid, "ok": bool(out), "error": err,
                                     "seconds": round(secs, 1), "costUsd": cost}) + "\n")
        except OSError:
            pass
        if out and self.on_change:
            try:
                self.on_change()
            except Exception:
                pass

    def _save(self):
        os.makedirs(LIVE, exist_ok=True)
        # Another process (a one-off build from the shell) may have written newer entries: keep the newest of each.
        try:
            disk = json.load(open(CACHE))
        except (OSError, ValueError):
            disk = {}
        for k, v in disk.items():
            if (v.get("at") or 0) > (self.cache.get(k, {}).get("at") or 0):
                self.cache[k] = v
        # keep the cache from growing without end: drop entries untouched for 30 days
        cutoff = (time.time() - 30 * 86400) * 1000
        self.cache = {k: v for k, v in self.cache.items() if (v.get("at") or 0) > cutoff}
        tmp = CACHE + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(self.cache, fh)
        os.replace(tmp, CACHE)

    def drain(self, timeout=600):
        """Wait for queued calls to finish (for a one-off build from the shell)."""
        end = time.time() + timeout
        while self.busy() and time.time() < end:
            time.sleep(1)
