// Runtime for one export batch. plan_export.py prepends FRAME_NAME, FRAME_W, FRAME_H, FIRST, LAST and NODES.
// NODES: [id, parentId|null, type, name, x, y, w, h, props]; type I = library instance, T = text, F = frame.
// Positions are relative to the parent node. Every node is named "<name> #<id>" until the last batch strips the suffix.
const PAGE_NAME = 'Exports';
let page = figma.root.children.find(p => p.name === PAGE_NAME);
if (!page) { page = figma.createPage(); page.name = PAGE_NAME; }
await figma.setCurrentPageAsync(page);
let root = page.children.find(n => n.name === FRAME_NAME && n.type === 'FRAME');
if (FIRST) {
  if (root) root.remove();
  root = figma.createFrame(); root.name = FRAME_NAME; root.resize(FRAME_W, FRAME_H);
  let maxX = 0; for (const c of page.children) if (c !== root) maxX = Math.max(maxX, c.x + c.width);
  root.x = maxX ? maxX + 200 : 0; root.y = 0; root.clipsContent = true;
}
if (!root) throw new Error('Export frame not found; run batch-01 first');
const byId = new Map([[null, root]]);
for (const n of root.findAll(n => / #\d+$/.test(n.name))) byId.set(+n.name.match(/ #(\d+)$/)[1], n);

const STYLE = { 300: 'Light', 400: 'Regular', 500: 'Medium', 600: 'SemiBold', 700: 'Bold', 800: 'ExtraBold', 900: 'Black' };
const loaded = new Set();
async function font(fam, w) {
  let f = { family: fam, style: STYLE[w] || 'Regular' };
  const k = f.family + f.style;
  if (!loaded.has(k)) {
    try { await figma.loadFontAsync(f); } catch (e) { f = { family: 'Inter', style: STYLE[w] || 'Regular' }; await figma.loadFontAsync(f); }
    loaded.add(k);
  }
  return f;
}
const paint = c => ({ type: 'SOLID', color: { r: c[0], g: c[1], b: c[2] }, opacity: c[3] });
async function makeText(t, w) {
  const node = figma.createText();
  node.fontName = await font(t.fam, t.w);
  node.characters = t.s || ' ';
  node.fontSize = t.size;
  if (t.lh) node.lineHeight = { unit: 'PIXELS', value: t.lh };
  node.fills = [paint(t.c)];
  node.textAutoResize = 'HEIGHT'; node.resize(Math.max(1, w + 2), node.height);
  return node;
}
const warnings = [];
async function loadTexts(node) {
  for (const t of node.findAllWithCriteria({ types: ['TEXT'] })) {
    try { await Promise.all(t.getRangeAllFontNames(0, t.characters.length).map(f => figma.loadFontAsync(f))); } catch (e) {}
  }
}
function propKey(node, name) {
  return Object.keys(node.componentProperties).find(k => k === name || k.split('#')[0] === name);
}
// Set variant and boolean values, the label, tab names and text replacements the plan gives.
async function apply(node, v, name) {
  const set = {};
  for (const [k, val] of Object.entries(v.props || {})) { const key = propKey(node, k); if (key) set[key] = val; else warnings.push(name + ': no property ' + k); }
  if (Object.keys(set).length) { try { node.setProperties(set); } catch (e) { warnings.push(name + ': ' + String(e).slice(0, 80)); } }
  await loadTexts(node);
  const tset = {};
  for (const [k, val] of Object.entries(v.text || {})) { const key = propKey(node, k); if (key) tset[key] = val; }
  if (Object.keys(tset).length) { try { node.setProperties(tset); } catch (e) { warnings.push(name + ': text ' + String(e).slice(0, 60)); } }
  const texts = node.findAllWithCriteria({ types: ['TEXT'] }).filter(t => t.visible);
  if (v.label !== undefined && texts.length && !Object.keys(tset).length) {
    try { texts[0].characters = v.label || ' '; } catch (e) {}
    if (v.hideOtherText) for (const t of texts.slice(1)) t.visible = false;
  }
  for (const [from, to] of Object.entries(v.replace || {})) for (const t of texts) if (t.characters === from) { try { t.characters = to; } catch (e) {} }
  if (v.labels) v.labels.forEach((l, i) => { if (texts[i]) { try { texts[i].characters = l || ' '; } catch (e) {} } });
  for (const h of v.hide || []) for (const n of node.findAll(n => n.name === h)) n.visible = false;
  if (v.borders && 'strokeTopWeight' in node) {
    const b = v.borders;
    node.strokeTopWeight = b.top; node.strokeRightWeight = b.right; node.strokeBottomWeight = b.bottom; node.strokeLeftWeight = b.left;
  }
  if (v.icon) {
    const slotRe = new RegExp(v.icon.slot || '^ic_');
    const slot = node.findOne(n => n.type === 'INSTANCE' && slotRe.test(n.name));
    const main = slot ? await component(v.icon.key, v.icon.set) : null;
    if (slot && main) {
      const w0 = v.icon.w || slot.width, h0 = v.icon.h || slot.height;  // the screen's icon size, not the swapped component's own
      try {
        slot.swapComponent(main);
        for (const [k, val] of Object.entries(v.icon.props || {})) { const key = propKey(slot, k); if (key) { try { slot.setProperties({ [key]: val }); } catch (e) {} } }
        try { slot.resize(w0, h0); } catch (e) {}
      } catch (e) { warnings.push(name + ': icon swap ' + String(e).slice(0, 50)); }
    }
    else if (!slot) warnings.push(name + ': no icon slot');
    else warnings.push(name + ': icon did not import, kept the default');
  }
  if (v.tabs) {
    const all = node.findAll(n => n.type === 'INSTANCE' && /^tab\b/i.test(n.name));
    const tabs = all.filter(n => !all.some(m => m !== n && m.findOne(x => x === n)))
      .sort((a, b) => a.absoluteTransform[0][2] - b.absoluteTransform[0][2]);
    tabs.forEach((t, i) => {
      if (i < v.tabs.length) { const tx = t.findOne(n => n.type === 'TEXT'); if (tx) { try { tx.characters = v.tabs[i]; } catch (e) {} } }
      else t.visible = false;
    });
  }
}
const imports = new Map(); const created = []; const failed = [];
async function component(key, isSet) {
  if (!imports.has(key)) {
    try {
      const c = isSet ? await figma.importComponentSetByKeyAsync(key) : await figma.importComponentByKeyAsync(key);
      imports.set(key, isSet ? c.defaultVariant : c);
    } catch (e) { imports.set(key, null); }
  }
  return imports.get(key);
}
for (const [id, parentId, type, name0, x, y, w, h, p] of NODES) {
  let name = name0;
  const parent = byId.get(parentId) || root;
  let node;
  if (type === 'I') {
    const main = await component(p.key, p.set);
    if (main) {
      node = main.createInstance();
      if (p.v) await apply(node, p.v, name);
      try { node.resize(Math.max(1, w), Math.max(1, h)); } catch (e) {}
    } else {
      failed.push(name);
      node = figma.createFrame(); node.fills = []; node.resize(Math.max(1, w), Math.max(1, h)); name = 'IMPORT FAILED: ' + name;
    }
  } else if (type === 'T') {
    node = await makeText(p, w);
  } else {
    node = figma.createFrame(); node.resize(Math.max(1, w), Math.max(1, h)); node.clipsContent = false;
    node.fills = p.fill ? [paint(p.fill)] : [];
    if (p.stroke && p.sw) { node.strokes = [paint(p.stroke)]; node.strokeWeight = p.sw; node.strokeAlign = 'INSIDE'; }
    if (p.r) node.cornerRadius = p.r;
    if (p.text) { const dx = p.text.dx || 0; const t = await makeText(p.text, w - dx); t.name = 'text'; node.appendChild(t); t.x = dx; t.y = Math.max(0, (h - t.height) / 2); }
  }
  node.name = name + ' #' + id;
  parent.appendChild(node); node.x = x; node.y = y;
  byId.set(id, node); created.push(node.id);
}
if (LAST) for (const n of root.findAll(n => / #\d+$/.test(n.name))) n.name = n.name.replace(/ #\d+$/, '');
return { rootId: root.id, created: created.length, failedImports: [...new Set(failed)], warnings: [...new Set(warnings)].slice(0, 30), instances: root.findAllWithCriteria({ types: ['INSTANCE'] }).length };
