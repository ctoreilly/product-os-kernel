"""The demo's scenario as data: Wednesday 14 October 2026, 08:40, on the board of Maren Kettleby, Head of
Product at Tallyfold, a fictional company (plugins/pos/examples/tallyfold/). SCENARIO.md beside the fixture
folder is the outline this follows. Everything here is made up.

Times are written as (day, "HH:MM"), the day counted from the scenario's Wednesday (0) backwards, so moving
NOW moves the whole week. generate.py reads nothing else to build the fake home folder and starter repo.
"""

NOW = "2026-10-14 08:40:00"     # the scenario moment, as the fake board's local time (generate.py builds in UTC)

OWNER = {
    "name": "Maren",
    "role": "the Head of Product",
    "company": "Tallyfold, which sells inventory and ordering software to independent restaurants",
    "words": {"waol": "WAOL", "crateworth": "Crateworth", "ordervane": "Ordervane", "tallyfold": "Tallyfold"},
}

GIT_USER = ("Maren Kettleby", "maren@tallyfold.example")
REMOTE = "https://github.com/tallyfold/product-os.git"
REPO_SLUG = "tallyfold/product-os"

# ---------------------------------------------------------------- the repo's work: Projects/, Operations/, Deliverables/
PROJECTS = [
    {"slug": "suggested-pars", "stage": "Active, rollout week 3",
     "purpose": "Pars that follow sales: suggested pars from 310 to 1,200 locations by December, so kitchens run out less during service.",
     "state": "Week 3 of the rollout: 640 locations on suggested pars. Next: decide on Monday's widening to 940.",
     "changed": (-1, "16:20")},
    {"slug": "group-edition", "stage": "Active, building",
     "purpose": "Central order guides and transfers for groups of 5 to 30 locations, shipping on 28 October, to lift the group win rate from 22%.",
     "state": "Spec for central order guides in progress; transfers prototype half built.",
     "changed": (0, "08:31")},
    {"slug": "supplier-hub-onboarding", "stage": "Active, planning",
     "purpose": "Bring the suppliers who serve five or more Tallyfold customers into the Supplier hub, from 112 to 150 by December.",
     "state": "Call list and onboarding emails drafted; Tomasz starts calling on Monday 19 October.",
     "changed": (-1, "14:35")},
    {"slug": "spot-count", "stage": "Discovery",
     "purpose": "A 20-item spot count that fits between lunch and dinner, for kitchens that skip the full count on busy weeks.",
     "state": "Nine interviews synthesised. Next: size the opportunity against the 86 log.",
     "changed": (0, "07:58")},
    {"slug": "weekly-food-cost", "stage": "Paused",
     "purpose": "The owner sees last week's food cost on Monday morning instead of at month end.",
     "state": "Paused on 22 September until the Group edition ships.",
     "changed": (-22, "11:05")},
]

OPERATIONS = {
    "weekly-deal-review": {
        "runbook": "The weekly deal review scores every open group deal against Tallyfold's buying method each Tuesday night and posts a summary to the sales leadership channel. It runs from `run.sh`, which reports each stage to the work board through `System/work-board/tools/run_status.py`.",
        "job": "tallyfold.weekly-deal-review",
        "calendar": {"Weekday": 2, "Hour": 22, "Minute": 0},
        "program": "Operations/weekly-deal-review/run.sh",
    },
    "renewal-board": {
        "runbook": "The renewal board scores each account renewing in the next 120 days every Sunday morning and builds the page customer success reads on Monday. Its job writes a log the board reads through `board_runs.py`, a copy of the work board's example reader.",
        "job": "tallyfold.renewal-board.weekly",
        "calendar": {"Weekday": 0, "Hour": 6, "Minute": 0},
        "program": "Operations/renewal-board/run.sh",
    },
    "design-pipeline": {
        "runbook": "The design pipeline takes a feature from a brief to engineering-ready screens in three passes, stopping at four gates for the run owner. Each run's files live in `runs/<date>-<feature>/`, which stays on this laptop.",
    },
}

# The weekly deal review's own record, as run_status.py writes it. Its Tuesday run failed at the first stage.
DEAL_REVIEW_STAGES = [("pull", "Pull the CRM export"), ("calls", "Pull the week's call notes"),
                      ("score", "Score each deal"), ("post", "Post the summary")]
DEAL_REVIEW_RUNS = [   # newest first
    {"started": (-1, "22:00:02"), "finished": (-1, "22:01:15"), "outcome": "failed",
     "stages": {"pull": ("failed", "The export had no close date column."), "calls": ("skipped", ""),
                "score": ("skipped", ""), "post": ("skipped", "")},
     "step": "Re-export the CRM report with the close date column, then rerun the review.",
     "meant": "No deal sheets were updated this week and the summary wasn't posted."},
    {"started": (-8, "22:00:01"), "finished": (-8, "22:06:40"), "outcome": "ok", "stages": {}},
    {"started": (-15, "22:00:03"), "finished": (-15, "22:07:12"), "outcome": "ok", "stages": {}},
    {"started": (-22, "22:00:02"), "finished": (-22, "22:09:55"), "outcome": "partial",
     "stages": {"calls": ("failed", "The call recorder hadn't synced two calls.")}},
]

# The renewal board's log, one line per event, in the example reader's format. Oldest first.
RENEWAL_LOG = [
    ((-24, "06:00:01"), "start"), ((-24, "06:00:05"), "stage pull ok"), ((-24, "06:03:52"), "stage score ok"),
    ((-24, "06:04:20"), "stage page ok"), ((-24, "06:04:21"), "finish ok"),
    ((-17, "06:00:02"), "start"), ((-17, "06:00:06"), "stage pull ok"), ((-17, "06:04:10"), "stage score ok"),
    ((-17, "06:04:31"), "stage page failed the export had no renewal dates"), ((-17, "06:04:32"), "finish failed"),
    ((-10, "06:00:01"), "start"), ((-10, "06:00:04"), "stage pull ok"), ((-10, "06:03:40"), "stage score ok"),
    ((-10, "06:04:02"), "stage page ok"), ((-10, "06:04:03"), "finish ok"),
    ((-3, "06:00:02"), "start"), ((-3, "06:00:05"), "stage pull ok"), ((-3, "06:03:58"), "stage score ok"),
    ((-3, "06:04:25"), "stage page ok"), ((-3, "06:04:26"), "finish ok"),
]

# Squash-merged pull requests on main: number, day, time, title. Pull request 40 is the one-pager session's.
MERGED = [(35, -40, "16:00", "Context: add the Ordervane competitor file"),
          (36, -21, "16:00", "PM/templates: add the OST template from discovery"),
          (37, -14, "16:00", "Context: H2 strategy reviewed on 30 September"),
          (38, -7, "16:00", "System: install the work board module"),
          (40, -2, "10:58", "Context: approve the two Group edition proof rows")]

PIPELINE_RUN = "2026-10-05-suggested-pars-review"
PIPELINE_STATE = """# Suggested pars weekly review: state

Stage: Direction check. Waiting on: the run owner, to choose a direction after reading `pass1/DIRECTION-REVIEW.md`.

Next action: the run owner picks one of the three directions in `pass1/DIRECTIONS.md`; pass 1B then draws it in full.

## Gates

### Brief check

2026-10-06: approved with two corrections: the common review is one order guide with 24 changes, not 30, and holds are a phase 2 capability. Recorded in `checks/brief-check.md`.

### Direction check

### Concept check

### Final review

## Log

- 2026-10-13: direction review written, `pass1/DIRECTION-REVIEW.md`. Verdict: direction B carries the phase 3 test with the fewest controls.
- 2026-10-13: pass 1A drew three directions as happy paths, `pass1/DIRECTIONS.md`.
- 2026-10-06: brief check answered; brief revised.
- 2026-10-05: brief written from the phase table and the design lead's proposal, `BRIEF.md`.
"""

DELIVERABLES = [
    {"name": "2026-10-release-notes.md",
     "note": "The October release notes for customers: central order guides, transfers and the suggested pars review.",
     "changed": (-2, "15:20")},
    {"name": "group-edition-one-pager.html",
     "note": "The Group edition one-pager sales sends to groups of 5 to 30 locations.",
     "changed": (-2, "11:05")},
]

# Files the sessions wrote, with short content, so each project and deliverable has real working files.
FILES = {
    "Projects/suggested-pars/analysis/week-3-acceptance.md":
        "# Suggested pars, week 3\n\nKitchen managers at 640 locations accepted 1,840 of 2,610 suggested par changes in week 3. "
        "At the first 310 locations, items 86'd per week fell from 2.6 to 2.3 since September.\n",
    "Projects/suggested-pars/analysis/86-log-before-after.md":
        "# 86 log before and after suggested pars\n\nWork in progress: weekly 86 counts per item, eight weeks before and after, for the first 310 locations.\n",
    "Projects/suggested-pars/help/reviewing-suggested-pars.md":
        "# Reviewing your suggested pars\n\nEvery Monday, Tallyfold suggests a new par for each item whose sales have moved. "
        "This article walks you through the weekly review: accepting most changes, overriding the few that are wrong, and holding an item at its current par.\n",
    "Projects/group-edition/spec/central-order-guides.md":
        "# Central order guides\n\nA group's operations director keeps one order guide that every location orders from. "
        "This spec covers who can change the guide, how a location sees it, and what happens to a location's own items.\n",
    "Projects/group-edition/research/group-interviews.md":
        "# Group operator interviews, September\n\nFourteen operations directors and location managers at groups of 5 to 30 locations. "
        "Nine of the fourteen asked for central control with a way for kitchens to suggest items.\n",
    "Projects/group-edition/prototype/transfers.html":
        "<!doctype html><title>Transfers between locations</title><h1>Transfers between locations</h1><p>A prototype of moving stock from one location to another.</p>\n",
    "Projects/supplier-hub-onboarding/call-list.md":
        "# Supplier call list\n\nThirty-eight suppliers who serve five or more Tallyfold customers and aren't in the Supplier hub yet.\n",
    "Projects/supplier-hub-onboarding/emails/sequence.md":
        "# Supplier hub onboarding emails\n\nThree emails: an invitation, a reminder a week later, and a last note from Tomasz.\n",
    "Projects/spot-count/research/findings.md":
        "# Spot count interview findings\n\nSeven of nine kitchen managers skip the full count in weeks with a large event. "
        "All seven would count 20 items if it took under ten minutes.\n",
    "Projects/weekly-food-cost/notes.md":
        "# Weekly food cost\n\nPaused on 22 September until the Group edition ships.\n",
    "Deliverables/2026-10-release-notes.md":
        "# What's new in Tallyfold, October 2026\n\nCentral order guides and transfers for groups, and a faster weekly review for suggested pars.\n",
    "Deliverables/group-edition-one-pager.html":
        "<!doctype html><title>Group edition one-pager</title><h1>One order guide for every location</h1><p>One order guide for every location, with transfers between them.</p>\n",
    "PM/templates/pricing-page-brief.md":
        "# Pricing page brief\n\nA template for briefing a pricing page change: the audience, the packaging decision, and the proof each claim needs.\n",
}

# ---------------------------------------------------------------- sessions
# Each session: key, title, turns, and what the app's record adds. A turn is
#   {"start": (day, time), "end": (day, time), "human": text, "steps": [...], "text": final words, "close": ...}
# Steps, in order: ("plan", [items]) ("advance",) ("read", path) ("write", path) ("edit", path)
#   ("bash", description) ("agent", description, agent id) ("publish", title, key)
# Closes: ("wrap", recap, ask, labels, blocked)   the turn ends with wrap_up
#         ("ask", question, header, [(label, description)])   AskUserQuestion, still open
#         ("busy",)            the last tool call hasn't returned: the session is working
#         ("crash", message)   the turn ended on an error, such as the usage limit
# "seen": False puts the session among the app's unread marks.
SESSIONS = [
    {"key": "pars-week3", "title": "Suggested pars: week 3 acceptance read",
     "turns": [{"start": (-1, "15:05"), "end": (-1, "16:20"),
                "human": "Read week 3 of the suggested pars rollout.",
                "steps": [("plan", ["Pull week 3 suggestions and acceptances", "Compare 86 counts at the first 310 locations",
                                    "Check against the halfway acceptance line", "Write up the read"]),
                          ("bash", "Count accepted and overridden suggestions for week 3"), ("advance",),
                          ("bash", "Compare weekly 86 counts at the first 310 locations"), ("advance",), ("advance",),
                          ("write", "Projects/suggested-pars/analysis/week-3-acceptance.md")],
                "text": "Week 3 is read and written up in the project's analysis folder.",
                "close": ("wrap", "The week 3 read is written: 1,840 of 2,610 suggestions accepted across 640 locations.",
                          "", [], False)},
               {"start": (0, "08:25"), "end": (0, "08:34"),
                "human": "Do we widen it on Monday or hold? Give me your call.",
                "steps": [("read", "Projects/suggested-pars/analysis/week-3-acceptance.md"), ("read", "Context/company/strategy.md")],
                "text": "Across the 640 locations now on suggested pars, kitchen managers accepted 1,840 of 2,610 suggestions "
                        "(70%), above the halfway line in the strategy where we'd change course. At the first 310 locations, "
                        "items 86'd per week fell from 2.6 to 2.3 since September.\n\nI recommend widening the rollout to the "
                        "next 300 locations on Monday, which takes us to 940 of the 1,200 we want by December. If you'd rather "
                        "hold a week, I'll read week 4 first.",
                "close": ("wrap", "Week 3: 1,840 of 2,610 suggestions accepted across 640 locations, and items 86'd at the first "
                                  "310 fell from 2.6 to 2.3 a week. Nothing in the rollout has changed yet.",
                          "Widen the rollout to the next 300 locations on Monday?", ["Widen it", "Hold a week"], False)}],
     "rewrite": {"subject": "Approve widening suggested pars to 300 more locations on Monday",
                 "body": "I've finished reading week 3 of the suggested pars rollout. I recommend widening it to the next 300 "
                         "locations on Monday, which takes us to 940 of the 1,200 we want by December.\n\n"
                         "- Kitchen managers accepted 1,840 of 2,610 suggestions, above the halfway line where we'd change course\n"
                         "- Items 86'd at the first 310 locations fell from 2.6 to 2.3 a week since September\n\n"
                         "If not, we hold for a week and I read week 4 first.\n\nShall I widen it on Monday?",
                 "kind": "decide", "checks": {"passed": ["1,840 of 2,610 suggestions accepted across 640 locations"]}}},

    {"key": "pars-help", "title": "Suggested pars: help article for the weekly review",
     "turns": [{"start": (-1, "10:30"), "end": (-1, "11:48"),
                "human": "Draft the help center article on reviewing suggested pars each week, for kitchen managers. "
                         "Publish it as a page so I can read it on my phone.",
                "steps": [("read", "Context/help-center/help-center.md"), ("read", "Context/product/platform-overview.md"),
                          ("write", "Projects/suggested-pars/help/reviewing-suggested-pars.md"),
                          ("publish", "Reviewing your suggested pars", "pars-help-page")],
                "text": "The draft is published as a page, Reviewing your suggested pars. It walks a kitchen manager through the "
                        "Monday review in five steps, with a section on overriding a suggestion and holding an item at its "
                        "current par.\n\nTwo things need your call: whether the override section is clear without screenshots, "
                        "and whether to call it the 86 log or the run-out log, which is what two of the four pilot kitchens "
                        "called it. It hasn't gone to Bea yet.",
                "close": ("wrap", "Drafted the help article on the weekly suggested par review and published it as a page. "
                                  "It hasn't gone to Bea yet.",
                          "Review the draft article: is the override section clear enough for a kitchen manager?",
                          ["Looks good", "I'll mark it up"], False)}],
     "rewrite": {"subject": "Review the draft help article on the weekly par review",
                 "body": "I've drafted the help center article that walks a kitchen manager through the weekly suggested par "
                         "review. I need you to review it before it goes to Bea. It's on the published page, and two points "
                         "need your call:\n- whether the override section is clear without screenshots\n"
                         "- whether to call it the 86 log or the run-out log, as two pilot kitchens did\n\n"
                         "Does it pass, or do you have changes?",
                 "kind": "review"}},

    {"key": "pars-86", "title": "Suggested pars: 86 log before and after",
     "turns": [{"start": (0, "08:21"), "end": (0, "08:38"),
                "human": "Compare the 86 log before and after suggested pars for the first 310 locations, item by item. "
                         "I want to know which items still run out.",
                "steps": [("plan", ["Pull the 86 log for the 310 locations", "Match each item to its par history",
                                    "Compare weekly 86 counts before and after", "Check the 20 highest-volume items",
                                    "Write up which items still run out"]),
                          ("bash", "Pull eight weeks of 86 log entries before and after for the 310 locations"), ("advance",),
                          ("bash", "Join each 86 entry to the item's par history"), ("advance",),
                          ("write", "Projects/suggested-pars/analysis/86-log-before-after.md"),
                          ("bash", "Compare weekly 86 counts per item, eight weeks before and after")],
                "close": ("busy",)}],
     "mtime": (0, "08:39")},

    {"key": "group-perms", "title": "Group edition: central order guide permissions",
     "turns": [{"start": (0, "08:02"), "end": (0, "08:31"),
                "human": "Write the permissions section of the central order guide spec. Use the interview notes in research.",
                "steps": [("read", "Projects/group-edition/research/group-interviews.md"),
                          ("read", "Projects/group-edition/spec/central-order-guides.md"),
                          ("edit", "Projects/group-edition/spec/central-order-guides.md")],
                "text": "The section on how a location sees the guide is written. Before I write the permission rules I need "
                        "one call from you: 9 of the 14 group operators Amara interviewed in September asked for central "
                        "control with a way for kitchens to suggest items.",
                "close": ("ask", "Who can add an item to a group's central order guide?", "Permissions",
                          [("Managers add, director approves",
                            "Location managers propose items and the operations director approves each one. 9 of the 14 operators interviewed asked for this."),
                           ("Director only", "Only the operations director edits the guide. Simplest, but every kitchen waits on one person."),
                           ("Managers add freely", "Any location manager adds items. Fastest, but the director loses central control.")])}],
     "rewrite": {"subject": "Choose who can add items to a group's central order guide",
                 "body": "I'm writing the permissions section of the central order guide spec, and I can't finish it until you "
                         "choose who can add an item to a group's guide.\n\nI recommend letting location managers add items with "
                         "the operations director approving each one, since 9 of the 14 group operators Amara interviewed asked "
                         "for central control with a way for kitchens to suggest.\n\n"
                         "- Director only is simplest, but every kitchen waits on one person\n"
                         "- Managers adding freely is fastest, but the director loses the control groups buy the edition for\n\n"
                         "Which should the spec say?",
                 "kind": "decide"}},

    {"key": "group-transfers", "title": "Group edition: transfers prototype", "seen": False,
     "turns": [{"start": (-1, "14:10"), "end": (-1, "17:40"),
                "human": "Build a clickable prototype of moving stock between two locations, from the location manager's side.",
                "steps": [("plan", ["Read the transfers requirements", "Lay out the request and accept screens",
                                    "Build the prototype page", "Check it at phone width"]),
                          ("read", "Projects/group-edition/spec/central-order-guides.md"), ("advance",), ("advance",),
                          ("write", "Projects/group-edition/prototype/transfers.html")],
                "text": "The request screen is built. The accept screen is next.",
                "close": ("wrap", "Built the transfer request screen of the prototype; the accept screen is next.", "", [], False)},
               {"start": (0, "08:15"), "end": (0, "08:28"),
                "human": "Carry on with the accept screen.",
                "steps": [("edit", "Projects/group-edition/prototype/transfers.html"),
                          ("edit", "Projects/group-edition/prototype/transfers.html")],
                "close": ("crash", "API Error: 529 Overloaded. Try again in a moment.")}]},

    {"key": "group-competitors", "title": "Group edition: how competitors handle central ordering",
     "turns": [{"start": (0, "07:50"), "end": (0, "07:54"),
                "human": "Have a subagent read Crateworth's and Ordervane's help pages on central ordering and tell me what a "
                         "group can and can't control in each.",
                "steps": [("read", "Context/market/crateworth.md"), ("read", "Context/market/ordervane.md"),
                          ("agent", "Read competitors' central ordering help pages", "a7c2e91d4f0b3e58")],
                "text": "The subagent is reading both help centers now. When it reports I'll write the comparison into the "
                        "project's research folder.",
                "close": ("plain",)}],
     "subagent": {"id": "a7c2e91d4f0b3e58", "task": "Read competitors' central ordering help pages",
                  "start": (0, "07:53"), "last": (0, "08:37")}},

    {"key": "supplier-emails", "title": "Supplier hub: onboarding email sequence",
     "turns": [{"start": (-1, "13:00"), "end": (-1, "14:35"),
                "human": "Write the three onboarding emails for suppliers who serve five or more of our customers. Start "
                         "with the suppliers who serve the most of our customers, as we said on Friday.",
                "steps": [("read", "Context/messaging/messaging-framework.md"), ("read", "Projects/supplier-hub-onboarding/call-list.md"),
                          ("write", "Projects/supplier-hub-onboarding/emails/sequence.md"),
                          ("publish", "Supplier hub onboarding emails", "supplier-emails-page")],
                "text": "The three emails are written and published as a page: an invitation, a reminder a week later that "
                        "quotes 0.4 short lines per delivery for confirmed orders against 1.7 by email, and a last note from "
                        "Tomasz. Each has two subject lines to choose from.\n\nI'd like your review before Tomasz sends the first "
                        "on Monday: which subject lines to keep, and whether the reminder should quote the short-lines figure. "
                        "Nothing has been sent.",
                "close": ("wrap", "Wrote the three supplier onboarding emails and published them as a page. Nothing has been sent.",
                          "Review the three emails: which subject lines do we keep?", [], False)}],
     "rewrite": {"subject": "Review the three supplier onboarding emails and pick subject lines",
                 "body": "I've written the three emails that invite suppliers who serve five or more of our customers to "
                         "confirm orders in the Supplier hub. I need you to review them before Tomasz sends the first one on "
                         "Monday. They're on the published page, and two points need your call:\n"
                         "- which of the two subject lines to keep for each email\n"
                         "- whether the reminder should quote 0.4 short lines per delivery against 1.7 by email\n\n"
                         "Do they pass, or do you have changes?",
                 "kind": "review"}},

    {"key": "supplier-calls", "title": "Supplier hub: call list order",
     "turns": [{"start": (-5, "10:00"), "end": (-5, "11:20"),
                "human": "Build Tomasz's call list: the suppliers not yet in the hub who serve five or more of our customers.",
                "steps": [("bash", "List suppliers with five or more Tallyfold customers who aren't in the hub"),
                          ("write", "Projects/supplier-hub-onboarding/call-list.md")],
                "text": "The call list has 38 suppliers who serve five or more of our customers and aren't in the hub yet.",
                "close": ("wrap", "The call list has 38 suppliers who serve five or more customers and aren't in the hub yet.",
                          "Should Tomasz call them in order of how many of our customers each serves, or by region?",
                          ["By customers served", "By region"], False)}],
     "rewrite": {"subject": "Choose the order Tomasz calls the 38 suppliers in",
                 "body": "I've built Tomasz's call list: 38 suppliers who serve five or more of our customers and aren't in the "
                         "hub yet. I need you to decide the order he calls them in. I don't have a recommendation: by customers "
                         "served reaches the most kitchens first, by region lets him batch visits.\n\nWhich order should he use?",
                 "kind": "decide", "status": "settled",
                 "settledBy": "Maren answered it in “Supplier hub: onboarding email sequence” on Tuesday: start with the "
                              "suppliers who serve the most customers."}},

    {"key": "spot-synthesis", "title": "Spot count: interview synthesis", "seen": False,
     "turns": [{"start": (-1, "16:40"), "end": (-1, "17:30"),
                "human": "Synthesise the spot count interviews into findings, using the insights template.",
                "steps": [("bash", "List the interview notes"), ("write", "Projects/spot-count/research/findings.md")],
                "text": "First pass done on seven interviews.",
                "close": ("wrap", "First pass of the spot count findings, from seven interviews.", "", [], False)},
               {"start": (0, "07:31"), "end": (0, "07:58"),
                "human": "Add the two interviews Kit did last week and finish it.",
                "steps": [("edit", "Projects/spot-count/research/findings.md")],
                "text": "The findings now cover all nine interviews. Seven of nine kitchen managers skip the full count in weeks "
                        "with a large event, and all seven would count 20 items if it took under ten minutes.",
                "close": ("wrap", "Synthesised the nine spot count interviews: seven of nine kitchen managers skip the full count "
                                  "in weeks with a large event, and all seven would count 20 items if it took under ten minutes.",
                          "", [], False)}]},

    {"key": "spot-ost", "title": "Spot count: update the opportunity tree",
     "turns": [{"start": (-13, "14:00"), "end": (-13, "15:10"),
                "human": "Add the spot count evidence to the reduce-stockouts opportunity tree.",
                "steps": [("read", "PM/osts/reduce-stockouts.md"), ("edit", "PM/osts/reduce-stockouts.md"),
                          ("write", "Projects/spot-count/STATE.md")],
                "text": "The spot count evidence is under opportunity 1 in the tree.",
                "close": ("wrap", "Added the spot count evidence under opportunity 1 in the reduce-stockouts tree.", "", [], False)}]},

    {"key": "renewal-fix", "title": "Renewal board: fix the page stage",
     "turns": [{"start": (-16, "09:10"), "end": (-16, "10:05"),
                "human": "Sunday's renewal board run failed at the page stage. Find out why and fix it.",
                "steps": [("read", "Operations/renewal-board/RUNBOOK.md"), ("bash", "Read the renewal board log for Sunday's run"),
                          ("edit", "Operations/renewal-board/run.sh"), ("edit", "Operations/renewal-board/RUNBOOK.md")],
                "text": "The page stage stopped on an account with no renewal date. It now lists those accounts at the foot "
                        "of the page instead of stopping.",
                "close": ("wrap", "Fixed the renewal board's page stage: an account with no renewal date is listed at the foot "
                          "of the page instead of stopping the run. Sunday's run will show it holds.", "", [], False)}]},

    {"key": "deal-review-partial", "title": "Weekly deal review: why the 22 September run was partial",
     "turns": [{"start": (-21, "09:20"), "end": (-21, "10:10"),
                "human": "Last night's deal review only scored some deals. Why?",
                "steps": [("read", "Operations/weekly-deal-review/RUNBOOK.md"), ("bash", "Read last night's run record"),
                          ("edit", "Operations/weekly-deal-review/RUNBOOK.md")],
                "text": "Two deals had no owner in the CRM export, so the scoring stage skipped them. The summary now names "
                        "any deal it skips and why.",
                "close": ("wrap", "The 22 September deal review skipped two deals with no owner in the CRM export. The summary now "
                          "names any deal it skips, so a partial run says what it left out.", "", [], False)}]},

    {"key": "food-cost-pause", "title": "Weekly food cost: pause the build",
     "turns": [{"start": (-22, "10:20"), "end": (-22, "11:05"),
                "human": "Write a pause note for the weekly food cost project; we pick it up after the Group edition ships.",
                "steps": [("write", "Projects/weekly-food-cost/notes.md"), ("write", "Projects/weekly-food-cost/STATE.md")],
                "text": "The project is paused, with what's done and where to restart in its notes.",
                "close": ("wrap", "Paused the weekly food cost project until the Group edition ships.", "", [], False)}]},

    {"key": "release-notes", "title": "October release notes",
     "turns": [{"start": (-2, "14:00"), "end": (-2, "15:25"),
                "human": "Write the October release notes for customers: central order guides, transfers, and the suggested "
                         "pars review.",
                "steps": [("read", "Context/product/platform-overview.md"), ("write", "Deliverables/2026-10-release-notes.md")],
                "text": "The October release notes are written and ready for Bea to put in the help center.",
                "close": ("wrap", "Wrote the October release notes covering central order guides, transfers and the suggested "
                                  "pars review.", "", [], False)}],
     "summary": {"status_category": "complete", "status_detail": "Release notes written",
                 "needs_action": "Bea can publish the October release notes to the help center"},
     "rewrite": {"subject": "Pass the October release notes to Bea for the help center",
                 "body": "I've finished the October release notes, covering central order guides, transfers and the suggested "
                         "pars review. They're ready for Bea to publish in the help center.",
                 "kind": "step", "asked": False, "housekeeping": True}},

    {"key": "one-pager", "title": "Group edition one-pager",
     "turns": [{"start": (-2, "09:30"), "end": (-2, "11:10"),
                "human": "Build the Group edition one-pager for sales as a page.",
                "steps": [("read", "Context/messaging/messaging-framework.md"), ("read", "Context/messaging/proof-library.md"),
                          ("edit", "Context/messaging/proof-library.md"), ("bash", "Open pull request 40 for the proof rows"),
                          ("write", "Deliverables/group-edition-one-pager.html")],
                "text": "The one-pager is in Deliverables, built from the approved proof rows only. Two rows it needed were "
                        "still drafts, so pull request 40 marks them approved in the proof library; you merged it at 10:58.",
                "close": ("wrap", "Built the Group edition one-pager for sales, and merged pull request 40 approving its two proof rows.",
                          "", [], False)}],
     "prs": [{"number": 40, "branch": "context/group-edition-proof", "state": "MERGED", "merged": (-2, "10:58")}]},

    {"key": "pipeline", "title": "Design pipeline: suggested pars review",
     "turns": [{"start": (-9, "09:00"), "end": (-9, "10:15"),
                "human": "Start a design pipeline run on the suggested pars weekly review, from the phase table and Ines's proposal.",
                "steps": [("write", "Operations/design-pipeline/runs/%s/BRIEF.md" % PIPELINE_RUN),
                          ("write", "Operations/design-pipeline/runs/%s/STATE.md" % PIPELINE_RUN)],
                "text": "The brief is written and the run is at the brief check.",
                "close": ("wrap", "Wrote the run's brief; the run is at the brief check.", "", [], False)},
               {"start": (-1, "15:40"), "end": (-1, "17:30"),
                "human": "Brief approved with my two corrections. Run pass 1A.",
                "steps": [("write", "Operations/design-pipeline/runs/%s/pass1/DIRECTIONS.md" % PIPELINE_RUN),
                          ("write", "Operations/design-pipeline/runs/%s/pass1/DIRECTION-REVIEW.md" % PIPELINE_RUN),
                          ("edit", "Operations/design-pipeline/runs/%s/STATE.md" % PIPELINE_RUN)],
                "text": "Pass 1A drew three directions and the direction review is written. The run is at the direction check.",
                "close": ("wrap", "Pass 1A drew three directions and the direction review is written. The run is at the "
                                  "direction check.", "", [], False)}]},

    {"key": "all-hands", "title": "Draft notes for Thursday's all-hands",
     "turns": [{"start": (0, "07:40"), "end": (0, "08:05"),
                "human": "Help me draft five minutes of notes for Thursday's all-hands on where we are with the H2 bets.",
                "steps": [("read", "Context/company/strategy.md")],
                "text": "Here's a draft in five short sections, one per bet plus the north star. I'd lead with the weekly "
                        "ordering chart: 4,420 of 6,310 locations ordered from a count at the last read, against 4,900 by "
                        "December. The alternative is to lead with the Group edition launch on 28 October, which is the news "
                        "the team hasn't heard yet.",
                "close": ("wrap", "Drafted five minutes of all-hands notes on the H2 bets.",
                          "Lead Thursday's notes with the WAOL chart, or with the Group edition launch?",
                          ["WAOL chart first", "Launch first"], False)}],
     "rewrite": {"subject": "Choose what leads Thursday's all-hands notes: WAOL or the launch",
                 "body": "I've drafted five minutes of notes for Thursday's all-hands on where the three H2 bets stand. I "
                         "recommend leading with the weekly ordering chart, 4,420 of 6,310 locations against 4,900 by December, "
                         "since it's the number every bet moves.\n\nAlternatively, we lead with the Group edition launch on 28 "
                         "October, which is the news the team hasn't heard yet.\n\nWhich do you want first?",
                 "kind": "decide"}},

    {"key": "pricing-archive", "title": "Archive the spring pricing experiments",
     "turns": [{"start": (-9, "15:30"), "end": (-9, "16:10"),
                "human": "Which of the old pricing experiment folders can go?",
                "steps": [("bash", "List pricing experiment folders and when each last changed")],
                "text": "Three folders from the spring pricing tests haven't changed since May, and nothing links to them.",
                "close": ("wrap", "Three spring pricing experiment folders haven't changed since May and nothing links to them.",
                          "Should I archive the three spring pricing experiment folders?", ["Archive them", "Keep them"], False)}],
     "rewrite": {"subject": "Approve archiving the three spring pricing experiment folders",
                 "body": "I've checked the old pricing experiment folders: three from the spring tests haven't changed since May "
                         "and nothing links to them. Archiving them clears them out of your search results. Shall I archive "
                         "all three?",
                 "kind": "decide", "housekeeping": True}},

    {"key": "pricing-template", "title": "Pricing page brief template",
     "turns": [{"start": (-1, "10:50"), "end": (-1, "11:25"),
                "human": "Add a pricing page brief template to PM/templates and open a pull request.",
                "steps": [("read", "PM/templates/PRD.md"), ("write", "PM/templates/pricing-page-brief.md"),
                          ("bash", "Commit the template on a branch and open a pull request")],
                "text": "The template is in PM/templates and pull request 41 is open. Its checks pass; it's ready to merge.",
                "close": ("wrap", "Added a pricing page brief template and opened pull request 41. It's ready to merge; its "
                                  "checks pass.", "", [], False)}],
     "prs": [{"number": 41, "branch": "pm/pricing-page-brief", "state": "OPEN"}],
     "rewrite": {"subject": "Merge pull request 41, the pricing page brief template",
                 "body": "I've added a pricing page brief template and opened pull request 41; its checks pass. Merging it puts "
                         "the template in front of the team. Will you merge it?",
                 "kind": "step", "housekeeping": True}},

    {"key": "hub-names", "title": "Names for the Supplier hub", "archived": True,
     "turns": [{"start": (-30, "09:00"), "end": (-30, "09:40"), "human": "Give me ten names for the Supplier hub.",
                "steps": [], "text": "Ten names, with the two I'd shortlist.",
                "close": ("wrap", "Ten names for the Supplier hub, two shortlisted.", "", [], False)}]},
]

# ---------------------------------------------------------------- GitHub: what the pull request reader last read
PULLS = [
    {"number": 41, "title": "PM/templates: add a pricing page brief template", "mine": True, "reviewRequested": False,
     "draft": False, "checks": {"state": "pass", "failed": [], "total": 2}, "additions": 48, "deletions": 0, "files": 2,
     "opened": (-1, "11:24"), "session": "pricing-template"},
    {"number": 42, "title": "Context: refresh the strategy file for Q4", "mine": True, "reviewRequested": False,
     "draft": True, "checks": {"state": "pending", "failed": [], "total": 2}, "additions": 86, "deletions": 31, "files": 1,
     "opened": (0, "07:15"), "session": None},
    {"number": 39, "title": "Context: update the Crateworth file after their October release", "mine": False,
     "reviewRequested": True, "draft": False, "checks": {"state": "pass", "failed": [], "total": 2}, "additions": 112,
     "deletions": 40, "files": 3, "opened": (-2, "15:02"), "session": None},
]
