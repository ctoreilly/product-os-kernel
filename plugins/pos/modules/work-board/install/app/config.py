"""Where this work board runs and whom it serves, worked out once for every part of it.

Nothing here belongs to one person's Mac. The repo is found from this file's own place, the data
store from POS_DATA, and what only one person's board knows (their name, role and company, the names
they give their projects, folders outside the repo, extra words to capitalise) comes from their own
config.json under POS_DATA, never from the repo. `config.example.json` beside the app shows its layout.

    REPO      the repo root, found from this file's place (System/work-board/app/config.py). Any other
              route to the same folder, such as a symlink left in ~/Documents, resolves to it (norm_path).
    POS_DATA  $POS_DATA, else ~/POS-Data: the person's customer-data store
    DATA      POS_DATA/projects/work-board: the board's own folder
    LIVE      DATA/live: everything the board writes
    CONFIG    DATA/config.json, read once at start

Three overrides exist to test a change beside the live board, never for everyday use (RUNBOOK.md,
Testing a change): WORK_BOARD_REPO reads another checkout's Projects, Operations and Deliverables,
WORK_BOARD_DATA keeps the board's own files in another folder, and WORK_BOARD_READERS loads each
operation's run reader (Operations/<slug>/board_runs.py) from another checkout, such as a worktree,
while everything else still comes from REPO.
"""
import json
import os
import shutil
import subprocess

HOME = os.path.expanduser("~")
APP = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.realpath(os.environ.get("WORK_BOARD_REPO") or os.path.join(APP, "..", "..", ".."))
READERS = os.path.realpath(os.environ.get("WORK_BOARD_READERS") or REPO)
POS_DATA = os.path.abspath(os.path.expanduser(os.environ.get("POS_DATA") or os.path.join(HOME, "POS-Data")))
DATA = os.path.abspath(os.path.expanduser(os.environ.get("WORK_BOARD_DATA") or os.path.join(POS_DATA, "projects", "work-board")))
LIVE = os.path.join(DATA, "live")
CONFIG_PATH = os.path.join(DATA, "config.json")
LAUNCH_AGENTS = os.path.join(HOME, "Library", "LaunchAgents")


def _load():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            c = json.load(f)
    except FileNotFoundError:
        return {}, "The board has no config.json yet, so it doesn't know your name. Run install.sh to write one."
    except (OSError, ValueError):
        return {}, "The board couldn't read its config.json, so it doesn't know your name."
    return (c, None) if isinstance(c, dict) else ({}, "The board's config.json isn't laid out as expected.")


CONFIG, CONFIG_PROBLEM = _load()


def _git_first_name():
    try:
        r = subprocess.run(["git", "-C", REPO, "config", "user.name"], capture_output=True, text=True, timeout=5)
        return (r.stdout.strip().split() or [""])[0]
    except (OSError, subprocess.SubprocessError):
        return ""


NAME = str(CONFIG.get("name") or "").strip() or _git_first_name() or "the board's owner"
ROLE = str(CONFIG.get("role") or "").strip()      # a job title, as it would follow "Sam is": "a product designer"
ABOUT = str(CONFIG.get("about") or "").strip()    # anything the rewrites should know about how they read
NAMES = {str(k): str(v) for k, v in (CONFIG.get("names") or {}).items()}                 # unit key -> name
DATA_FOLDERS = {str(k).strip("/"): str(v) for k, v in (CONFIG.get("dataFolders") or {}).items()}   # under POS_DATA -> unit key
PERSONAL_FOLDERS = [os.path.abspath(os.path.expanduser(str(p))) for p in (CONFIG.get("personalFolders") or [])]
WORDS = {str(k).lower(): str(v) for k, v in (CONFIG.get("words") or {}).items()}          # extra words to capitalise
GENERIC_WORDS = {str(w).lower() for w in (CONFIG.get("genericWords") or [])}             # words too common to place an artifact by
COMPANY = str(CONFIG.get("company") or "").strip()    # "Acme, a payroll software company", for the rewrites' first line


# ---------------------------------------------------------------- the same folder by another route
_TAIL = "/" + os.path.basename(REPO)
_ROUTES = {}


def norm_path(p):
    """A path into this repo by any route (a symlink of the same name, such as ~/Documents/<repo>)
    as the path under REPO. Each route is resolved once."""
    if not p or p == REPO or p.startswith(REPO + "/"):
        return p
    i = p.find(_TAIL + "/")
    if i < 0:
        if not p.endswith(_TAIL):
            return p
        i = len(p) - len(_TAIL)
    end = i + len(_TAIL)
    route = p[:end]
    real = _ROUTES.get(route)
    if real is None:
        real = _ROUTES[route] = os.path.realpath(route)
    return REPO + p[end:] if real == REPO else p


# ---------------------------------------------------------------- tools the board runs
TOOL_PLACES = ("/opt/homebrew/bin", "/usr/local/bin", os.path.join(HOME, ".local", "bin"))


def find_tool(name):
    """A command on the system path, else in Homebrew's usual places or the installers' ~/.local/bin."""
    for c in [shutil.which(name)] + [os.path.join(d, name) for d in TOOL_PLACES]:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


# ---------------------------------------------------------------- scheduled jobs on this Mac
def job_here(label):
    """True when launch agent `label` is installed on this Mac and runs a program from this repo folder.
    A run shows on Processes only then, so a teammate's board shows no one else's schedule."""
    import plistlib
    try:
        with open(os.path.join(LAUNCH_AGENTS, label + ".plist"), "rb") as f:
            pl = plistlib.load(f)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return False
    # Only the repo's real path counts: a login job can't read a route through ~/Documents anyway.
    args = [str(a) for a in (pl.get("ProgramArguments") or [])] + [str(pl.get("Program") or "")]
    return any(REPO + "/" in a for a in args)
