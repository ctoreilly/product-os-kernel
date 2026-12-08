"""The name map reader: which Figma component the exporter places for each screen component.

The rules live in name-map.json beside this file; edit them there, then run build_map.py to
validate them and rewrite NAME-MAP.md. This module only reads the map and turns one measured
element into a decision (classify) and a set of component settings (settings).

Set FIGMA_EXPORT_NAME_MAP to read a map from another path."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAP_PATH = os.environ.get('FIGMA_EXPORT_NAME_MAP') or os.path.join(HERE, 'name-map.json')
try:
    DATA = json.load(open(MAP_PATH, encoding='utf-8'))
except (OSError, ValueError) as e:
    sys.exit('name_map: cannot read ' + MAP_PATH + ': ' + str(e))

# match: "same" = the same component under the same or the obvious name; "judged" = matched by role, needs a look;
# "text" / "layout" = a plain layer that needs no component; "none" = no component in the library;
# "absorbed" = inside another component; "new" = the run's new design; "excluded" = not product UI.
PLACED = ('same', 'judged')
MATCHES = PLACED + ('text', 'layout', 'none', 'absorbed', 'new', 'excluded')
BUILTIN = [
    {'code': 'NEW', 'figma': None, 'key': None, 'kind': None, 'match': 'new', 'note': "The pipeline's new design; named as new, not counted."},
    {'code': 'Annotation', 'figma': None, 'key': None, 'kind': None, 'match': 'excluded', 'note': 'Not product UI.'},
]
RULES = list(DATA.get('rules') or [])
for b in BUILTIN:
    if not any(r['code'] == b['code'] for r in RULES): RULES.append(b)

ICONS = DATA.get('icons') or {}
ICON_CODE = ICONS.get('code', 'Icon')          # the data-component value of an icon element whose text is the glyph name
ICON_PREFIX = ICONS.get('figma_prefix', 'ic_')  # glyph "close" becomes the library icon "ic_close"
ICON_ALIAS = ICONS.get('alias') or {}           # glyph name to library icon name, where they differ
ICON_OUTLINE = tuple(ICONS.get('outline_suffixes') or [])
ICON_OUTLINE_PROPS = ICONS.get('outline_props') or {}
ICON_SLOT = ICONS.get('slot_pattern', '^ic_')   # regex for the icon slot's layer name inside a placed component
ICON_BY_NAME = {c['name']: c for c in (ICONS.get('components') or [])}


def norm(x):
    return re.sub(r'\s*\(.*$', '', x).strip()


def is_icon(code):
    c = norm(code)
    return bool(ICON_CODE) and (c == ICON_CODE or c.startswith(ICON_CODE + ' '))


def rule_for(code):
    for r in RULES:
        if code == r['code'] or any(code.startswith(r['code'] + c) for c in ' /:,'):
            return r
    return None


def classify(code, glyph=''):
    """Return (kind, figma_name, entry, match, rule).
    kind: component, text, layout, none, new, excluded, absorbed. entry: {'key', 'kind'} for a component."""
    code = norm(code)
    if ICON_CODE and code == ICON_CODE:
        name = ICON_ALIAS.get(glyph, ICON_PREFIX + glyph)
        e = ICON_BY_NAME.get(name)
        return ('component', name, e, 'same', None) if e else ('none', name, None, 'none', None)
    r = rule_for(code)
    if not r: return ('none', None, None, 'unmapped', None)
    if r['match'] in PLACED:
        if r.get('figma') and r.get('key'):
            return ('component', r['figma'], {'key': r['key'], 'kind': r.get('kind') or 'SET'}, r['match'], r)
        return ('none', r.get('figma'), None, 'no key', r)
    return (r['match'], None, None, r['match'], r)


# Component settings, read from the rule's "settings" object and the measured screen. settings() returns
# {'props': variant and boolean values, 'text': label for the component's TEXT property, 'label': label for its first text layer,
#  'hideOtherText', 'tabs', 'labels', 'icon', 'hide', 'replace', 'borders'}. figma_build.js applies them.
def _icon_side(item, kids):
    icons = [k for k in kids if is_icon(k['code'])]
    if not icons: return None
    return 'left' if icons[0]['x'] - item['x'] < item['w'] / 2 else 'right'


def _label(item, kids):
    t = item['text']
    for k in kids:
        if is_icon(k['code']) and k['text']: t = t.replace(k['text'], '')
    t = t.replace('×', '')  # a close mark is a close button, not part of the label
    return ' '.join(l.strip() for l in t.split('\n') if l.strip())


def _align(item):
    a, j = item.get('align', 'left'), item.get('justify', '')
    return 'right' if a in ('right', 'end') or j in ('flex-end', 'end', 'right') else 'center' if a == 'center' or j == 'center' else 'left'


def _icon(kids):
    k = next((k for k in kids if ICON_CODE and norm(k['code']) == ICON_CODE), None)
    if not k: return None
    g = k['text']; e = ICON_BY_NAME.get(ICON_ALIAS.get(g, ICON_PREFIX + g))
    if not e: return None
    out = {'key': e['key'], 'set': e.get('kind', 'SET') == 'SET', 'w': round(k['w'], 1), 'h': round(k['h'], 1), 'slot': ICON_SLOT}
    if ICON_OUTLINE and g.endswith(ICON_OUTLINE) and ICON_OUTLINE_PROPS: out['props'] = dict(ICON_OUTLINE_PROPS)
    return out


def _when(w, item, kids, label, side):
    low, txt = item['code'].lower(), item['text'].lower()
    for k, v in w.items():
        if k == 'code_contains': ok = v.lower() in low
        elif k == 'text_contains': ok = v.lower() in txt
        elif k == 'max_height': ok = item['h'] <= v
        elif k == 'min_height': ok = item['h'] >= v
        elif k == 'has_label': ok = bool(label) == v
        elif k == 'has_icon': ok = any(is_icon(c['code']) for c in kids) == v
        elif k == 'icon_side': ok = side == v
        elif k == 'align': ok = _align(item) == v
        else: sys.exit('name_map: unknown "when" key ' + repr(k) + ' in ' + MAP_PATH)
        if not ok: return False
    return True


def settings(rule, item, kids):
    """kids: every descendant element of the placed component, in screen order."""
    spec = (rule or {}).get('settings') or {}
    label = _label(item, kids); side = _icon_side(item, kids)
    props = dict(spec.get('props') or {})
    for v in spec.get('variants') or []:
        if _when(v.get('when') or {}, item, kids, label, side): props.update(v.get('props') or {})
    st = spec.get('props_from_text')  # {"prop": "Type", "options": ["Draft", "Sent"]}: the first option the element's text or code names
    if st:
        hay = (label + ' ' + item['code']).lower()
        hit = next((o for o in st['options'] if o.lower() in hay), None)
        if hit: props[st['prop']] = hit
    isp = spec.get('icon_side_props')  # {"left": "Has Icon Left", "right": "Has Icon Right"}
    if isp and label: props[isp['left']] = side == 'left'; props[isp['right']] = side == 'right'
    out = {}
    if props: out['props'] = props
    tp = spec.get('text_property')
    if tp: out['text'] = {tp: label} if label else {}
    elif spec.get('label', True): out['label'] = label[:int(spec.get('max_label', 600))]
    if spec.get('hide_other_text'): out['hideOtherText'] = True
    for k in ('hide', 'replace', 'borders'):
        if k in spec: out[k] = spec[k]
    if spec.get('swap_icon'):
        ic = _icon(kids)
        if ic: out['icon'] = ic
    if spec.get('labels_from'):  # labels of the descendants with this code, for a segmented control
        out['labels'] = [_label(b, []) for b in kids if norm(b['code']) == spec['labels_from']]
    return out
