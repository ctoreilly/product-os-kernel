"""Validate name-map.json and write NAME-MAP.md from it; or list the components a set of screens uses.
Usage:
  python3 -I build_map.py                      validate the map and rewrite NAME-MAP.md
  python3 -I build_map.py --scan <path>...     count each data-component in the screen files (or folders of them)
                                               and mark the ones the map has no row for"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from name_map import DATA, RULES, MATCHES, PLACED, HERE, rule_for, norm

LABEL = {'same': 'Same component', 'judged': 'Matched by role, needs a look', 'text': 'Text, no component',
         'layout': 'Layout frame, no component', 'none': 'No library component', 'new': 'New design',
         'excluded': 'Not product UI', 'absorbed': 'Inside another component'}


def validate(rules):
    errs, seen = [], set()
    for n, r in enumerate(rules, 1):
        where = 'rule %d (%s)' % (n, r.get('code', '?'))
        if not r.get('code'): errs.append(where + ': no code')
        elif r['code'] in seen: errs.append(where + ': code listed twice')
        seen.add(r.get('code'))
        if r.get('match') not in MATCHES: errs.append(where + ': match must be one of ' + ', '.join(MATCHES))
        if r.get('match') in PLACED:
            if not r.get('figma'): errs.append(where + ': a placed rule needs the Figma component name')
            if not r.get('key'): errs.append(where + ': a placed rule needs the published component key')
            if r.get('kind') not in ('SET', 'COMPONENT'): errs.append(where + ': kind must be SET (a component set) or COMPONENT')
        elif r.get('key'): errs.append(where + ': only same and judged rules carry a key')
    return errs


def write_md():
    rules = DATA.get('rules') or []
    out = ['# Name map: screen components to Figma components', '']
    if not rules: out += ['> Sample. The map has no rows yet. Fill `name-map.json` as `README.md` describes, then run `python3 -I build_map.py`; this line goes away once the map has rows.', '']
    out += ['Each row says which Figma component the exporter places for a component the pipeline\'s screens use. It is written by `build_map.py` from `name-map.json`; edit the JSON, never this table. A row marked "needs a look" is matched by role and does not count toward the target until a side-by-side check confirms it; when it passes, change its match to `same` in `name-map.json` and rebuild.', '',
            '| Screen component | Figma component | Key | Match | Note |', '|---|---|---|---|---|']
    for r in rules:
        key = '`' + r['key'][:12] + '`' if r.get('key') else ''
        out.append('| %s | %s | %s | %s | %s |' % (r['code'], r.get('figma') or '', key, LABEL[r['match']], (r.get('note') or '').replace('|', '/')))
    ic = DATA.get('icons') or {}
    out += ['', 'Icons: an element whose `data-component` is `%s` maps by its glyph name to the library icon `%s<glyph>`, for example `close` to `%sclose`, using the %d icons listed under `icons.components`. A glyph with no icon in the list stays a plain layer and is reported.' % (ic.get('code', 'Icon'), ic.get('figma_prefix', 'ic_'), ic.get('figma_prefix', 'ic_'), len(ic.get('components') or []))]
    open(os.path.join(HERE, 'NAME-MAP.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')


def scan(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in os.walk(p): files += [os.path.join(root, n) for n in names if n.endswith('.html')]
        else: files.append(p)
    counts = {}
    for f in files:
        for c in re.findall(r'data-component="([^"]*)"', open(f, encoding='utf-8', errors='replace').read()):
            counts[norm(c)] = counts.get(norm(c), 0) + 1
    print('%d files, %d distinct components' % (len(files), len(counts)))
    for c, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print('%6d  %-9s %s' % (n, 'mapped' if rule_for(c) or c == (DATA.get('icons') or {}).get('code', 'Icon') else 'NO ROW', c))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--scan':
        if len(sys.argv) < 3: sys.exit('build_map: --scan needs at least one file or folder')
        scan(sys.argv[2:])
    else:
        errs = validate(DATA.get('rules') or [])
        if errs: sys.exit('name-map.json has problems:\n- ' + '\n- '.join(errs))
        write_md()
        print(len(DATA.get('rules') or []), 'rows written to NAME-MAP.md')
