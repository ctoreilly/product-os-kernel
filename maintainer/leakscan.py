#!/usr/bin/env python3
"""Leak scan for the public Product OS repos.

Usage: leakscan.py <dir-or-file>...

Prints one line per hit: KIND, path:line, the match, and the line.

Kinds that block (exit 1):
  HARD   a term from hard-terms.txt (company, people, product, competitor names)
  NAME   a customer name from account-names.txt (whole word, case-sensitive)
  OWNER  the author's name outside plugin.json, marketplace.json, and LICENSE
  HOME   an absolute home-directory path
  DASH   an em dash
Kind printed for review only:
  SOFT   a term from soft-terms.txt (domain vocabulary)

The term lists are private and never live in this repo. They are read from
$POS_LEAKSCAN_DIR, else $POS_DATA/pos-kernel/, else ~/POS-Data/pos-kernel/.
Without them, only the OWNER, HOME, and DASH checks run.

allow.txt in the same folder lists reviewed false positives, one per line as
path:line-substring. A hit is skipped when the file's path ends with that path
and the line contains that substring. allow-public.txt next to this script
holds the same kind of entries for hits that are safe to list in public.

The author's name and GitHub handle come from this repo's plugin.json. The
handle is allowed anywhere; the name only in the files listed in AUTHOR_OK.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_JSON = os.path.join(HERE, '..', 'plugins', 'pos', '.claude-plugin', 'plugin.json')
AUTHOR_OK = {'plugin.json', 'marketplace.json', 'LICENSE'}
BLOCKING = ('HARD', 'NAME', 'OWNER', 'HOME', 'DASH')
SKIP_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.ico', '.pdf', '.pptx', '.docx', '.xlsx', '.svg', '.woff', '.woff2', '.ttf', '.otf', '.zip')
SKIP_DIRS = {'.git', '__pycache__', 'node_modules'}
SKIP_FILES = {'.DS_Store'}

# Ordinary words that appear in customer lists and would flood the NAME check.
COMMON = set(w.lower() for w in (
    "Apple Target Amazon Google Meta Microsoft General Global National International United American "
    "Canada Group Health Energy Bank Insurance Services Solutions Media Digital Research Partners Systems "
    "Foods Brands Consulting Capital Financial Network Technologies Labs Studio Design Marketing Agency Company"
).split())

HOME = re.compile(r"/(?:Users|home)/[A-Za-z0-9][A-Za-z0-9._-]*|[A-Za-z]:\\Users\\[A-Za-z0-9][A-Za-z0-9._-]*")
DASH = re.compile("\u2014")


def term_dir():
    if os.environ.get('POS_LEAKSCAN_DIR'):
        return os.path.expanduser(os.environ['POS_LEAKSCAN_DIR'])
    data = os.path.expanduser(os.environ.get('POS_DATA', '~/POS-Data'))
    return os.path.join(data, 'pos-kernel')


def read_lines(path):
    if not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.strip() and not line.lstrip().startswith('#'):
            out.append(line.strip())
    return out


def compile_terms(path):
    terms = read_lines(path)
    return re.compile('|'.join('(?:%s)' % t for t in terms), re.I) if terms else None


def compile_names(path):
    names = [re.escape(n) for n in read_lines(path) if len(n) >= 5 and n.lower() not in COMMON]
    return re.compile(r"\b(" + "|".join(names) + r")\b") if names else None


def author():
    """Return (owner regex, handle regex) built from plugin.json."""
    try:
        meta = json.load(open(PLUGIN_JSON, encoding='utf-8'))
    except Exception:
        return None, None
    parts = [p for p in re.split(r"\s+", meta.get('author', {}).get('name', '')) if len(p) >= 3]
    owner = None
    if parts:
        alts = [re.escape(p).replace("'", "['\u2019]?") for p in parts]
        owner = re.compile('|'.join(alts), re.I)
    handle = None
    m = re.search(r"github\.com/([A-Za-z0-9-]+)", meta.get('repository', '') or meta.get('homepage', ''))
    if m:
        handle = re.compile(re.escape(m.group(1)), re.I)
    return owner, handle


def load_allow(path):
    allow = []
    for line in read_lines(path):
        if ':' in line:
            p, sub = line.split(':', 1)
            allow.append((os.path.normpath(p), sub))
    return allow


TDIR = term_dir()
HARD = compile_terms(os.path.join(TDIR, 'hard-terms.txt'))
SOFT = compile_terms(os.path.join(TDIR, 'soft-terms.txt'))
NAME = compile_names(os.path.join(TDIR, 'account-names.txt'))
ALLOW = load_allow(os.path.join(TDIR, 'allow.txt')) + load_allow(os.path.join(HERE, 'allow-public.txt'))
OWNER, HANDLE = author()
counts = {}


def allowed(path, line):
    real = os.path.normpath(os.path.abspath(path))
    return any((real == p or real.endswith(os.sep + p)) and sub in line for p, sub in ALLOW)


def scan(path):
    base = os.path.basename(path)
    if base in SKIP_FILES or path.lower().endswith(SKIP_EXT):
        return
    try:
        raw = open(path, 'rb').read()
    except Exception:
        return
    if b'\0' in raw[:4096]:
        return
    owner = None if base in AUTHOR_OK else OWNER
    for i, line in enumerate(raw.decode('utf-8', errors='ignore').splitlines(), 1):
        owner_line = HANDLE.sub(' ', line) if HANDLE else line
        for kind, rx, text in (('HARD', HARD, line), ('OWNER', owner, owner_line), ('NAME', NAME, line),
                               ('HOME', HOME, line), ('DASH', DASH, line), ('SOFT', SOFT, line)):
            if rx is None:
                continue
            m = rx.search(text)
            if m and not allowed(path, line):
                counts[kind] = counts.get(kind, 0) + 1
                print(f"{kind}\t{path}:{i}\t{m.group(0)}\t{line.strip()[:110]}")


def main(args):
    if not args:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    if HARD is None and NAME is None:
        print(f"note: no private term lists in {TDIR}; checking author name, home paths, and em dashes only",
              file=sys.stderr)
    for a in args:
        if os.path.isfile(a):
            scan(a)
            continue
        for root, ds, fs in os.walk(a):
            ds[:] = [d for d in ds if d not in SKIP_DIRS]
            for f in fs:
                scan(os.path.join(root, f))
    summary = ' '.join(f"{k} {counts.get(k, 0)}" for k in BLOCKING + ('SOFT',))
    print(f"summary: {summary}", file=sys.stderr)
    return 1 if any(counts.get(k) for k in BLOCKING) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
