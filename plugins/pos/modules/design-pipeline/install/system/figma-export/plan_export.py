"""Turn a measured screen into Figma build batches and a count of how each element will land.
Usage: python3 -I plan_export.py <measure.json> <out-dir> [frame-name]
Writes <out-dir>/batch-NN.js (each one use_figma call, under 45k characters) and <out-dir>/plan.json (the counts)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from name_map import classify, norm, settings, _label, is_icon, ICON_CODE, DATA

HERE = os.path.dirname(os.path.abspath(__file__))
RUNTIME = open(os.path.join(HERE, 'figma_build.js')).read()
LIMIT = 45000

def rgba(css):
    m = re.match(r'rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)', css or '')
    if not m: return None
    a = float(m.group(4)) if m.group(4) is not None else 1.0
    if a == 0: return None
    return [round(float(m.group(i)) / 255, 4) for i in (1, 2, 3)] + [a]

def border(css):
    parts = (css or '').split(' ', 2)
    if len(parts) < 3 or parts[1] == 'none': return None, 0
    w = float(parts[0].replace('px', '') or 0)
    return (rgba(parts[2]), w) if w > 0 else (None, 0)

def plan(data, frame_name):
    items = data['items']; by_id = {i['id']: i for i in items}
    kids = {}
    for i in items: kids.setdefault(i['parent'], []).append(i['id'])
    state = {}   # id -> dict(kind, created, counted)
    counts = {}; detail = []; nodes = []
    def bump(cat, i, fig=None):
        counts[cat] = counts.get(cat, 0) + 1
        detail.append({'id': i['id'], 'code': norm(i['code']), 'figma': fig, 'count_as': cat, 'unmapped': match == 'unmapped' and cat == 'no library component'})
    for i in items:
        p = state.get(i['parent']) if i['parent'] is not None else None
        if not i['visible'] or (p and p['skip'] and not p.get('inside')):
            state[i['id']] = {'skip': True, 'host': None, 'new': False}; continue
        glyph = i['text'] if is_icon(i['code']) and norm(i['code']) == ICON_CODE else ''
        kind, fig, entry, match, rule = classify(i['code'], glyph)
        in_new = bool(p and p['new']) or kind == 'new'
        if kind == 'excluded' and not (p and p.get('inside')):
            state[i['id']] = {'skip': True, 'host': None, 'new': False}; continue
        if p and p['inside']:
            # inside a placed instance: nothing to build
            state[i['id']] = {'skip': True, 'host': None, 'new': in_new, 'inside': True, 'confirmed': p.get('confirmed')}
            bump('new (named, not counted)' if in_new else 'inside a confirmed component' if p.get('confirmed') else 'inside an unconfirmed component', i); continue
        host = p['host'] if p else None
        parent_box = by_id[host] if host is not None else None
        ox, oy = (parent_box['x'], parent_box['y']) if parent_box else (0, 0)
        geo = [round(i['x'] - ox, 1), round(i['y'] - oy, 1), round(i['w'], 1), round(i['h'], 1)]
        has_kids = bool(kids.get(i['id']))
        text = (i['own'] if has_kids else i['text']).strip()
        if ICON_CODE and norm(i['code']) == ICON_CODE: text = ''  # an icon with no Figma match is an empty named frame, never its glyph name as text
        st = {'skip': False, 'host': i['id'], 'new': in_new, 'inside': False}
        if kind == 'component':
            v = settings(rule, i, descendants(i['id'], kids, by_id))
            spec = (rule or {}).get('settings') or {}
            if spec.get('tabs_from'):
                v['tabs'] = [_label(t, [by_id[k] for k in kids.get(t['id'], [])]) for t in descendants(i['id'], kids, by_id) if norm(t['code']) == spec['tabs_from']]
            if spec.get('split_columns'):
                cols = header_columns(i, items, kids, by_id, spec['split_columns'])
                for n_, (cx, cw, lab, al) in enumerate(cols):
                    vv = dict(v, label=lab, props=dict(v.get('props', {}), **({'Alignment': al} if al else {})))
                    nodes.append([i['id'] * 1000 + n_, host, 'I', fig, round(cx - ox, 1), geo[1], round(cw, 1), geo[3], {'key': entry['key'], 'set': entry['kind'] == 'SET', 'v': vv}])
            else:
                nodes.append([i['id'], host, 'I', fig, *geo, {'key': entry['key'], 'set': entry['kind'] == 'SET', 'v': v}])
            st.update(inside=True, host=None, confirmed=(match == 'same'))
            bump('new (named, not counted)' if in_new else 'component, ' + ('same' if match == 'same' else 'by role (needs a look)'), i, fig)
        elif kind == 'text' and not has_kids:
            nodes.append([i['id'], host, 'T', norm(i['code']), *geo, text_props(i, text)])
            st['host'] = host
            bump('new (named, not counted)' if in_new else 'text with a library style', i)
        else:
            name = norm(i['code'])
            if in_new and kind == 'new': name = 'NEW: ' + re.sub(r'^NEW:?\s*', '', i['code'])[:60]
            elif kind == 'none' and not in_new: name = 'NO MATCH: ' + (fig or name)
            fill = rgba(i['bg']); stroke, sw = border(i['border'])
            r = float((i['radius'] or '0').replace('px', '').split(' ')[0] or 0)
            props = {'fill': fill, 'stroke': stroke, 'sw': sw, 'r': r}
            if text:
                props['text'] = text_props(i, text)
                lead = [by_id[k] for k in kids.get(i['id'], []) if by_id[k]['visible'] and by_id[k]['x'] - i['x'] < 8]
                if lead: props['text']['dx'] = round(max(k['x'] + k['w'] for k in lead) - i['x'] + 4, 1)
            nodes.append([i['id'], host, 'F', name, *geo, props])
            if in_new: bump('new (named, not counted)', i)
            elif kind in ('layout', 'text'): bump('layout frame' if kind == 'layout' else 'text with a library style', i)
            elif kind == 'absorbed': bump('inside a confirmed component' if p and p.get('confirmed') else 'inside an unconfirmed component', i)
            else: bump('no library component', i, fig)
        state[i['id']] = st
    return nodes, counts, detail


def descendants(root_id, kids, by_id):
    out, stack = [], list(kids.get(root_id, []))
    while stack:
        k = stack.pop(0); out.append(by_id[k]); stack[0:0] = kids.get(k, [])
    return out

def header_columns(row, items, kids, by_id, cfg):
    """Split a header row's tab-separated labels into cells aligned with the first body row's cells.
    cfg: {"body_row": data-component of a body row, "cell": data-component of one of its cells}."""
    labels = [l.strip() for l in row['text'].split('\n')[0].split('\t')]
    body = next((x for x in items if x['parent'] == row['parent'] and norm(x['code']) == cfg['body_row']), None)
    cells = [by_id[k] for k in kids.get(body['id'], [])] if body else []
    cells = [c for c in cells if norm(c['code']) == cfg['cell']]
    if len(cells) < len(labels):
        w = row['w'] / max(1, len(labels)); return [(row['x'] + n * w, w, l, None) for n, l in enumerate(labels)]
    def align(c):
        sub = [by_id[k] for k in kids.get(c['id'], [])] + [c]
        a = next((s.get('align') for s in sub if s.get('align') in ('right', 'end', 'center')), None)
        return {'end': 'right'}.get(a, a)
    return [(c['x'], c['w'], labels[n] if n < len(labels) else '', align(c)) for n, c in enumerate(cells)]

def text_props(i, text):
    lh = i['lineHeight']
    return {'s': text[:600], 'size': float(i['size'].replace('px', '')), 'w': int(i['weight']),
            'c': rgba(i['color']) or [0, 0, 0, 1], 'lh': float(lh.replace('px', '')) if lh.endswith('px') else None,
            'fam': (i['font'].split(',')[0].strip(' "\'') or 'Inter')}

def batches(nodes, frame_name, width, height):
    out, cur, size = [], [], 0
    for n in nodes:
        s = len(json.dumps(n, separators=(',', ':')))
        if cur and size + s > LIMIT - len(RUNTIME) - 400:
            out.append(cur); cur, size = [], 0
        cur.append(n); size += s
    if cur: out.append(cur)
    files = []
    for k, b in enumerate(out):
        head = (f'const FRAME_NAME = {json.dumps(frame_name)};\nconst FRAME_W = {width}, FRAME_H = {height};\n'
                f'const FIRST = {str(k == 0).lower()}, LAST = {str(k == len(out) - 1).lower()};\n'
                f'const NODES = {json.dumps(b, separators=(",", ":"))};\n')
        files.append(head + RUNTIME)
    return files

if __name__ == '__main__':
    data = json.load(open(sys.argv[1])); outdir = sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else 'Exported screen'
    os.makedirs(outdir, exist_ok=True)
    nodes, counts, detail = plan(data, name)
    files = batches(nodes, name, data['width'], data['height'])
    for k, f in enumerate(files):
        open(os.path.join(outdir, f'batch-{k + 1:02d}.js'), 'w').write(f)
    counted = {k: v for k, v in counts.items() if not k.startswith('new')}
    unmapped = sorted({d['code'] for d in detail if d['unmapped']})
    json.dump({'counts': counts, 'counted_total': sum(counted.values()), 'unmapped': unmapped, 'detail': detail}, open(os.path.join(outdir, 'plan.json'), 'w'), indent=1)
    print(len(nodes), 'nodes in', len(files), 'batches'); print(json.dumps(counts, indent=1))
    if not DATA.get('rules'): print('note: name-map.json has no rules yet, so every element lands as NO MATCH; fill it as README.md describes')
    if unmapped: print('components with no row in name-map.json:', ', '.join(unmapped))
