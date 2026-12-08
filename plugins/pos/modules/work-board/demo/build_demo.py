#!/usr/bin/env python3
"""Build the work board demo page, which opens from its folder with no server.

    python3 build_demo.py [--model FILE] [--out DIR]

Without --model it first runs fixture/generate.py, which builds Tallyfold's made-up world and the model the
real board reads from it (fixture/out/model.json). Then it writes, under DIR (default: docs/work-board-demo/
at the top of this repository):

    index.html      the board's own index.html, with the intro panel, demo.css and the two demo scripts added
    pages/          the board's page files from install/app/pages/, copied as they are
    demo-data.js    the model and the scenario's moment, inline, so the page opens by double-click
    demo-shim.js    answers the page's requests in place of the board's server (from page/ beside this script)
    demo.css        the intro panel's look (from page/)
    icon.svg        the board's icon

It fails if anything it wrote holds a path under /Users/, this machine's user name, a temporary folder's path,
or a term the leak scan blocks.
"""
import argparse
import ast
import datetime
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
APP = os.path.join(MODULE, "install", "app")
PAGE = os.path.join(HERE, "page")
FIXTURE = os.path.join(HERE, "fixture")
KERNEL = os.path.abspath(os.path.join(MODULE, "..", "..", "..", ".."))
MARK = ".work-board-demo"
INSTALL = "https://github.com/ctoreilly/product-os-kernel/blob/main/plugins/pos/modules/work-board/MODULE.md#how-to-run-it"
WORDS = "no one two three four five six seven eight nine ten eleven twelve".split()

sys.path.insert(0, FIXTURE)
import generate  # noqa: E402  (the fixture's leak check)


def number(n, capital=False):
    w = WORDS[n] if 0 <= n < len(WORDS) else str(n)
    return w[:1].upper() + w[1:] if capital else w


def icon():
    """The board's icon, read from board_server.py's ICON without importing the server."""
    tree = ast.parse(open(os.path.join(APP, "board_server.py"), encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "ICON" for t in node.targets):
            return ast.literal_eval(node.value)
    sys.exit("board_server.py has no ICON.")


def page_files():
    """The page files the server lists at /api/pages: every pages/*.js but the two index.html loads itself."""
    pages = os.path.join(APP, "pages")
    return sorted(f for f in os.listdir(pages) if f.endswith(".js") and f not in ("shared.js", "shell.js") and not f.startswith("."))


def swap(text, old, new):
    if text.count(old) != 1:
        sys.exit("index.html changed shape: expected one %r." % old)
    return text.replace(old, new)


def intro(m):
    """The intro panel, with the scenario's moment and counts filled in from the model."""
    c, units = m.get("counts") or {}, m.get("units") or {}
    if not all(c.get(k) for k in ("decide", "review", "step")) or c.get("stalled") != 1:
        sys.exit("The intro says the waiting items are decisions, reviews, steps and one stalled session; the model "
                 "has %s. Change page/intro.html to match." % {k: c.get(k) for k in ("decide", "review", "step", "stalled")})
    when = datetime.datetime.fromtimestamp(m["asOf"] / 1000, datetime.timezone.utc)
    moment = "%s on %s %d %s %d" % (when.strftime("%H:%M"), when.strftime("%A"), when.day, when.strftime("%B"), when.year)
    fill = {"moment": moment, "waiting": number(c.get("waiting", 0), True), "install": INSTALL,
            "projects": number(sum(1 for u in units.values() if u.get("kind") == "project" and not u.get("parent"))),
            "processes": number(sum(1 for u in units.values() if u.get("kind") == "operation" and not u.get("parent")))}
    html = open(os.path.join(PAGE, "intro.html"), encoding="utf-8").read()
    for k, v in fill.items():
        html = html.replace("{{%s}}" % k, v)
    if "{{" in html:
        sys.exit("page/intro.html has a placeholder build_demo.py doesn't fill.")
    return html


def index(m):
    text = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
    text = swap(text, '<link rel="manifest" href="manifest.webmanifest">\n', "")
    text = swap(text, "<title>Work board</title>", "<title>Work board demo</title>")
    text = swap(text, "</style>\n", '</style>\n<link rel="stylesheet" href="demo.css">\n')
    text = swap(text, "<body>\n", "<body>\n" + intro(m))
    text = swap(text, '<script src="pages/shared.js"></script>',
                '<script src="demo-data.js"></script>\n<script src="demo-shim.js"></script>\n<script src="pages/shared.js"></script>')
    return text


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb" if isinstance(data, bytes) else "w", **({} if isinstance(data, bytes) else {"encoding": "utf-8"})) as fh:
        fh.write(data)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--model", help="a model.json generate.py already wrote; without it, generate.py runs first")
    ap.add_argument("--out", default=os.path.join(KERNEL, "docs", "work-board-demo"))
    o = ap.parse_args(argv)
    if not o.model:
        r = subprocess.run([sys.executable, os.path.join(FIXTURE, "generate.py")])
        if r.returncode:
            sys.exit("generate.py failed, so there's no model to build from.")
        o.model = os.path.join(FIXTURE, "out", "model.json")
    m = json.load(open(o.model, encoding="utf-8"))
    out = os.path.realpath(o.out)
    if os.path.exists(out):
        if not os.path.exists(os.path.join(out, MARK)):
            sys.exit("%s exists and wasn't made by this script; choose another --out." % out)
        shutil.rmtree(out)
    write(os.path.join(out, MARK), "Made by plugins/pos/modules/work-board/demo/build_demo.py; it clears this folder on its next run.\n")
    write(os.path.join(out, "index.html"), index(m))
    os.makedirs(os.path.join(out, "pages"))
    for f in ("shared.js", "shell.js") + tuple(page_files()):
        shutil.copyfile(os.path.join(APP, "pages", f), os.path.join(out, "pages", f))
    for f in ("demo-shim.js", "demo.css"):
        shutil.copyfile(os.path.join(PAGE, f), os.path.join(out, f))
    data = {"now": m["asOf"], "pages": page_files(), "model": m}
    write(os.path.join(out, "demo-data.js"),
          "// The work board demo's data: Tallyfold's made-up sessions, projects and processes, as the real board's\n"
          "// model.py read them at the scenario's moment. Built by plugins/pos/modules/work-board/demo/build_demo.py.\n"
          "window.WB_DEMO = " + json.dumps(data, sort_keys=True, separators=(",", ":")) + ";\n")
    write(os.path.join(out, "icon.svg"), icon())
    bad = []
    for dirpath, _, files in os.walk(out):
        for f in files:
            if f != MARK:
                p = os.path.join(dirpath, f)
                bad += ["%s: %s" % (os.path.relpath(p, out), b) for b in generate.leak_check(p, os.path.dirname(os.path.realpath(o.model)))]
    if bad:
        sys.exit("The demo failed the leak check:\n  " + "\n  ".join(bad))
    print("Built the demo in %s; open index.html there." % out)


if __name__ == "__main__":
    main(sys.argv[1:])
