// The work board's shell: the rail, routing, reading the model, patching the page
// in place, the count outside the page, notifications, and Done for now with Undo. Pages register
// themselves from their own files in pages/, which the server lists at /api/pages.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc;
var VERSION = -1, REACH_FAIL = 0, PAGE_V = 0, PAGE_STALE = false;
var LAST_ROUTE = null, LAST_MAIN = '', NEW_WAITS = {}, PREV_COUNTED = null, TOAST = null, TOAST_T = 0;
var NOTIFY = WB.load('wb.notify', 0) === 1, NOTIFY_ASKED = WB.load('wb.notifyAsked', 0) === 1;
var SCROLLS = {};
try { SCROLLS = JSON.parse(sessionStorage.getItem('wb.scrolls') || '{}'); } catch (e) {}
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';

// ------------------------------------------------------------ routes
// #/needs (the main page), #/projects, #/processes, #/deliverables, #/outside, #/pulls, #/find, #/key, #/card/<key>.
// Old links land where their content went: Active work and Right now on Needs you, a work page on its card.
function routeOf(h) {
  h = h || '';
  if (h === '' || h === '#' || h === '#/' || h === '#/now' || h === '#/sample') return { name: 'needs', arg: '', hash: '#/needs' };
  if (h.indexOf('#/u/') === 0) return { name: 'card', arg: decodeURIComponent(h.slice(4)), hash: '#/card/' + h.slice(4) };
  var m = /^#\/([a-z]+)(?:\/(.*))?$/.exec(h);
  if (!m || !WB.pages[m[1]]) return { name: 'needs', arg: '', hash: '#/needs' };
  return { name: m[1], arg: m[2] ? decodeURIComponent(m[2]) : '', hash: h };
}
function route() { return routeOf(location.hash); }
WB.route = route;
WB.routeOf = routeOf;

// ------------------------------------------------------------ detail pages and the back bar
// A detail page is the card, or any page registered with detail: true. Each gets the same bar across the top:
// a back button that names the page it was opened from and returns there at the same scroll position, and the
// page's own name. Opened from a link with no page before it, the button goes to the rail page it lives under.
// A page sets home(arg), the rail page it lives under, and barName(arg), its name; the card has defaults here.
// Where it was opened from is kept in its history entry, so a reload, Back and Forward all keep it.
(function style() {
  var el = document.createElement('style');
  el.id = 'wb-bar-style';
  el.textContent = [
    '.wb-bar { position: sticky; top: 0; z-index: 12; display: flex; align-items: center; gap: 12px; min-height: 52px; padding: 4px 20px; background: var(--panel); border-bottom: 1px solid var(--edge); }',
    '.wb-back { display: inline-flex; align-items: center; gap: 10px; flex: 0 1 auto; max-width: 60%; min-height: 44px; padding: 0 16px 0 12px; border-radius: 999px; background: var(--control); color: var(--text); text-decoration: none; font-size: 14px; font-weight: 600; }',
    '.wb-back svg { flex: 0 0 auto; }',
    '.wb-back span { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }',
    '.wb-back:hover { color: var(--text); box-shadow: inset 0 0 0 1px var(--control-edge); }',
    '.wb-bar-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13px; color: var(--label); }',
    '.mainwrap:has(.wb-bar) .newnote { top: 62px; }',
    '@media (max-width: 700px) { .wb-bar { padding: 4px 12px; } }'
  ].join('\n');
  document.head.appendChild(el);
})();
var ARROW_LEFT = '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 8H3.5M7.5 3.5L3 8l4.5 4.5"/></svg>';
function isDetail(r) { var p = WB.pages[r.name]; return r.name === 'card' || !!(p && p.detail); }
function homeOf(r) { var p = WB.pages[r.name]; return p && p.home ? p.home(r.arg) : (r.name === 'card' ? cardRail(r.arg) : 'needs'); }
function nameOf(r) {
  var p = WB.pages[r.name];
  if (!p) return null;
  if (!isDetail(r)) return p.title || null;
  if (p.barName) return p.barName(r.arg);
  var u = r.name === 'card' && WB.M && WB.M.units[r.arg];
  return u ? u.name : null;
}
function hasFrom() { var st = history.state; return !!(st && typeof st === 'object' && Object.prototype.hasOwnProperty.call(st, 'wbFrom')); }
// On first entering a detail page's history entry, note the page before it; an entry that already has one keeps it.
function noteFrom(r, prev) {
  if (!isDetail(r) || hasFrom()) return;
  history.replaceState({ wbFrom: prev && prev !== r.hash ? prev : null }, '', r.hash);
}
function backOf(r) {
  var from = hasFrom() ? history.state.wbFrom : null;
  var name = from ? nameOf(routeOf(from)) : null;
  if (from && name) return { hash: from, name: name, pop: true };
  var home = homeOf(r);
  return { hash: '#/' + home, name: (WB.pages[home] && WB.pages[home].title) || 'Needs you', pop: false };
}
function barHtml(r) {
  var b = backOf(r), own = nameOf(r) || 'Not on the board any more';
  return '<div class="wb-bar" data-k="bar"><a class="wb-back" href="' + esc(b.hash) + '" data-back="' + esc(b.hash) + '"' + (b.pop ? ' data-back-pop="1"' : '') +
    ' data-k="back" aria-label="Back to ' + esc(b.name) + '">' + ARROW_LEFT + '<span>' + esc(b.name) + '</span></a><span class="wb-bar-name">' + esc(own) + '</span></div>';
}

// ------------------------------------------------------------ the rail: navigation only, two counts
// The rail: each icon in a grey circle; the page you're on keeps a dark circle, one grey step
// lighter, with a white icon and a thin white ring (index.html, .ri.here).
var RAIL = [
  ['find', 'Find', 'Find a project, process, deliverable or session'],
  ['needs', 'Needs you'], ['projects', 'Projects'], ['processes', 'Processes'], ['deliverables', 'Deliver\u00adables'],
  ['outside', 'Outside'], ['pulls', 'Pull requests']
];
function railItem(id, label, aria, here, badge, badgeCls) {
  return '<a class="ri' + (here ? ' here' : '') + '" data-k="ri:' + id + '" href="#/' + id + '"' + (here ? ' aria-current="page"' : '') + ' aria-label="' + esc(aria) + '">' +
    '<span class="ri-ic">' + WB.SVG[id] + (badge ? '<span class="ri-badge ' + badgeCls + '" aria-hidden="true">' + badge + '</span>' : '') + '</span>' +
    '<span class="ri-l">' + label + '</span></a>';
}
function renderRail(r) {
  var M = WB.M, c = M.counts, pulls = c.pulls || 0, at = isDetail(r) ? homeOf(r) : r.name;
  var sb = M.sidebar || {}, n = function (k) { return (sb[k] || []).filter(function (key) { return M.units[key] && !M.units[key].parent; }).length; };
  var out = ['<span class="ri-logo" data-k="logo" title="Work board">' + WB.SVG.logo + '</span>'];
  RAIL.forEach(function (it) {
    var id = it[0], aria = it[2] || it[1].replace('\u00ad', '');
    if (id === 'needs') aria = 'Needs you, ' + c.waiting + ' waiting, ' + (c.working || 0) + ' working';
    if (id === 'projects') aria = 'Projects, ' + n('projects');
    if (id === 'processes') aria = 'Processes, ' + n('operations');
    if (id === 'deliverables') aria = 'Deliverables, ' + (sb.deliverables || []).length;
    if (id === 'outside') aria = 'Sessions outside a project, ' + (sb.loose || []).length;
    if (id === 'pulls') aria = 'Pull requests, ' + pulls + ' open';
    out.push(railItem(id, it[1], aria, at === id, id === 'needs' ? (c.waiting || '') : (id === 'pulls' ? (pulls || '') : ''), id === 'needs' ? 'wait' : 'grey'));
    if (id === 'find') out.push('<span class="ri-rule" data-k="rule" aria-hidden="true"></span>');
  });
  out.push('<span class="ri-gap" data-k="gap"></span>');
  out.push(railItem('key', 'Key', 'What the marks mean', at === 'key'));
  WB.morph(document.getElementById('rail'), out.join(''));
}
// A card sits under the rail page its kind lives on (the default when the card page doesn't set home).
function cardRail(key) {
  var u = WB.M && WB.M.units[key];
  return !u ? 'needs' : ({ project: 'projects', operation: 'processes', deliverable: 'deliverables', session: 'outside' })[u.kind] || 'projects';
}

// ------------------------------------------------------------ banners the shell puts on every page
// The time the board last read the app, and whether the page should say it's behind.
WB.readAt = function () { var M = WB.M; return (M.board && M.board.readAt) || M.asOf; };
WB.late = function () { return !WB.M ? '' : [Date.now() - WB.M.asOf > 90000, Date.now() - WB.readAt() > 60000].join(); };
// A first word with a capital inside it, such as GitHub or PDF, keeps its capitals.
function lower1(t) { return t && !/^.\S*[A-Z]/.test(t) ? t.charAt(0).toLowerCase() + t.slice(1) : t; }
function banners() {
  var M = WB.M, out = [];
  if (REACH_FAIL > 2) out.push('<div class="banner" data-k="b:reach" role="status">The board can’t reach its reader on this Mac, so this view stopped at ' + esc(WB.clock(M.asOf)) + '. Ask Claude to run work-board-diagnose.</div>');
  else if (Date.now() - M.asOf > 90000) out.push('<div class="banner" data-k="b:late" role="status">The board last read the Claude app at ' + esc(WB.clock(M.asOf)) + ', more than a minute ago.</div>');
  var rd = (M.board && M.board.readers) || {};
  if (rd.github && !rd.github.ok) out.push('<div class="banner" data-k="b:gh" role="status">' + (rd.github.at
    ? 'The pull request list is out of date: GitHub last answered at ' + esc(WB.clock(rd.github.at)) + (rd.github.error ? '. ' + esc(rd.github.error) : '') + '.'
    : 'Pull requests aren’t showing: ' + esc(lower1(rd.github.error || 'GitHub hasn’t answered since the board started')) + '.') + '</div>');
  // what's off on this Mac, and why: no claude command for rewrites, or no config.json
  if (rd.rewrite && !rd.rewrite.ok) out.push('<div class="banner" data-k="b:rewrite" role="status">Rewrites are off: ' + esc(rd.rewrite.error || '') + '. Ask Claude to run work-board-diagnose.</div>');
  if (rd.config && !rd.config.ok) out.push('<div class="banner" data-k="b:config" role="status">' + esc(rd.config.error || '') + '</div>');
  if (rd.runs && !rd.runs.ok) out.push('<div class="banner" data-k="b:runs" role="status">The scheduled runs couldn’t be read' + (rd.runs.at ? ' since ' + esc(WB.clock(rd.runs.at)) : '') + ', so a failed run may not show here yet.</div>');
  if (!NOTIFY_ASKED && !NOTIFY && 'Notification' in window && Notification.permission !== 'denied')
    out.push('<div class="banner plain" data-k="b:notify"><span>Get a Mac notification when something new needs you? Clicking one opens its session.</span>' +
      '<span class="btns"><button type="button" class="btn sm primary" data-notify-offer="yes">Turn on</button><button type="button" class="btn sm plain" data-notify-offer="no">Not now</button></span></div>');
  return out.join('');
}

// ------------------------------------------------------------ render
function pickAnchor() {
  if (window.scrollY < 40) return null;
  var els = document.querySelectorAll('#main [data-a]');
  for (var i = 0; i < els.length; i++) {
    var r = els[i].getBoundingClientRect();
    if (r.height && r.top >= 0 && r.top < window.innerHeight) return { k: els[i].getAttribute('data-k'), top: r.top };
  }
  return null;
}
function keepAnchor(a) {
  if (!a) return;
  var el = document.querySelector('#main [data-k="' + a.k.replace(/["\\]/g, '\\$&') + '"]');
  if (!el) return;
  var d = el.getBoundingClientRect().top - a.top;
  if (Math.abs(d) >= 1) window.scrollBy(0, d);
}
function waitIdsOnPage() {
  var ids = {};
  document.querySelectorAll('#main [data-w]').forEach(function (el) { ids[el.getAttribute('data-w')] = 1; });
  return ids;
}
function renderNewNote() {
  var n = Object.keys(NEW_WAITS).length;
  WB.morph(document.getElementById('newnote'), n ? '<button type="button" data-k="nn" data-newnote="1">↑ ' + WB.plural(n, 'new item', 'new items') + ' waiting above · Show</button>' : '');
}
function renderToast() {
  var el = document.getElementById('toast');
  if (TOAST && Date.now() - TOAST_T > 15000) TOAST = null;
  WB.morph(el, TOAST ? '<div class="toast-in" data-k="t"><span>“' + esc(TOAST) + '” is done for now. It comes back when its work moves again.</span>' +
    ((WB.M.clearedLog || []).length ? '<button type="button" class="btn sm plain" data-undo="1">Undo</button>' : '') + '</div>' : '');
}
function render() {
  if (!WB.M) return;
  var r = route(), page = WB.pages[r.name];
  if (location.hash !== r.hash) history.replaceState(hasFrom() ? history.state : null, '', r.hash);
  var main = document.getElementById('main'), entering = r.hash !== LAST_ROUTE;
  if (entering) noteFrom(r, LAST_ROUTE);
  if (entering && page.enter) page.enter(r.arg);
  var html = (isDetail(r) ? barHtml(r) : '') + '<div class="wrap' + (page.wide ? ' wide' : '') + '" data-k="wrap">' + banners() + page.render(r.arg) + '</div>';
  if (entering) {
    main.innerHTML = html;
    LAST_ROUTE = r.hash; NEW_WAITS = {};
  } else if (html !== LAST_MAIN) {
    // Same page, new data: patch in place and hold the reading position.
    var anchor = pickAnchor(), before = waitIdsOnPage();
    WB.morph(main, html);
    keepAnchor(anchor);
    if (window.scrollY >= 40) {
      Object.keys(waitIdsOnPage()).forEach(function (id) {
        if (before[id]) return;
        var el = document.querySelector('#main [data-w="' + id.replace(/["\\]/g, '\\$&') + '"]');
        if (el && el.getBoundingClientRect().bottom < 8) NEW_WAITS[id] = 1;
      });
    }
    var now = waitIdsOnPage();
    Object.keys(NEW_WAITS).forEach(function (id) { if (!now[id]) delete NEW_WAITS[id]; });
  }
  LAST_MAIN = html;
  renderRail(r);
  renderNewNote();
  renderToast();
  badge(page, r);
}
WB.render = render;

// ------------------------------------------------------------ the count outside the page
var lastBadge = null;
function badge(page, r) {
  var n = WB.M.counts.waiting, name = r && isDetail(r) ? nameOf(r) || page.title : page && page.title;
  document.title = (n ? n + ' waiting · ' : '') + (name ? name + ' · ' : '') + 'Work board';
  if (navigator.setAppBadge) { try { n ? navigator.setAppBadge(n) : navigator.clearAppBadge(); } catch (e) {} }
  if (n === lastBadge) return;
  lastBadge = n;
  var cv = document.createElement('canvas'); cv.width = cv.height = 64;
  var x = cv.getContext('2d');
  x.fillStyle = WB.token('cobalt'); roundRect(x, 2, 2, 60, 60, 16); x.fill();
  x.strokeStyle = WB.token('text'); x.lineWidth = 5; x.lineCap = 'round';
  [[18, 22, 46], [18, 33, 46], [18, 44, 34]].forEach(function (l) { x.beginPath(); x.moveTo(l[0], l[1]); x.lineTo(l[2], l[1]); x.stroke(); });
  if (n) {
    x.fillStyle = WB.token('wait-pill'); x.beginPath(); x.arc(44, 44, 20, 0, 7); x.fill();
    x.fillStyle = WB.token('on-pill'); x.font = 'bold 26px Inter, system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillText(n > 99 ? '99' : String(n), 44, 45);
  }
  document.getElementById('favicon').href = cv.toDataURL('image/png');
}
function roundRect(x, a, b, w, h, r) { x.beginPath(); x.moveTo(a + r, b); x.arcTo(a + w, b, a + w, b + h, r); x.arcTo(a + w, b + h, a, b + h, r); x.arcTo(a, b + h, a, b, r); x.arcTo(a, b, a + w, b, r); x.closePath(); }

// ------------------------------------------------------------ notifications: only when something new joins the count
function notifyNew() {
  var M = WB.M, cur = {};
  M.waits.forEach(function (w) { if (WB.counts(w)) cur[w.id] = w; });
  if (PREV_COUNTED && NOTIFY && 'Notification' in window && Notification.permission === 'granted') {
    Object.keys(cur).forEach(function (id) {
      if (PREV_COUNTED[id]) return;
      var w = cur[id], s = w.session ? M.sessions[w.session] : null, u = w.unit ? M.units[w.unit] : null;
      var title = w.teammate ? 'A teammate’s pull request' : (u && u.kind !== 'session' ? u.name : (s ? s.title : 'Work board'));
      var n = new Notification(title, { body: (WB.KIND[w.kind] || 'Waiting') + ': ' + WB.subject(w), tag: id });
      var go = s && s.link ? s.link : (w.output && w.output.url) || null;
      n.onclick = function () { n.close(); if (go) window.location.href = go; else window.focus(); };
    });
  }
  PREV_COUNTED = cur;
}

// ------------------------------------------------------------ reading the model
function load() {
  return fetch('api/model', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (m) {
    m.waitById = {};
    (m.waits || []).forEach(function (w) { m.waitById[w.id] = w; });
    m.runByKey = {};
    (m.runs || []).forEach(function (x) { m.runByKey[x.key] = x; });
    m.pullByKey = {};
    ((m.pulls && m.pulls.items) || []).forEach(function (p) { m.pullByKey[p.key] = p; });
    WB.M = m; VERSION = m.version; REACH_FAIL = 0;
    notifyNew();
    render();
  });
}
function poll() {
  fetch('api/version', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (v) {
    REACH_FAIL = 0;
    if (v.page) { if (!PAGE_V) PAGE_V = v.page; else if (v.page !== PAGE_V) PAGE_STALE = true; }
    if (PAGE_STALE && document.hidden) { location.reload(); return; }
    if (v.version !== VERSION) return load();
    if (WB.M && v.asOf) {
      var was = WB.late();
      WB.M.asOf = v.asOf;
      if (WB.M.board) WB.M.board.readAt = v.readAt || v.asOf;
      if (WB.late() !== was) render();   // a read-time warning comes and goes without waiting for the 30-second redraw
    }
  }).catch(function () { REACH_FAIL++; if (WB.M) render(); }).then(function () { setTimeout(poll, 1500); });
}
function post(path, body) {
  return fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) }).then(load);
}
WB.post = post;

// ------------------------------------------------------------ events
['pointerdown', 'keydown', 'wheel', 'touchstart'].forEach(function (ev) {
  document.addEventListener(ev, function () { WB.lastInput = Date.now(); }, { passive: true, capture: true });
});
document.addEventListener('click', function (e) {
  var b = e.target.closest('[data-notify-offer],[data-clear-wait],[data-undo],[data-newnote]');
  if (b) {
    if (b.hasAttribute('data-notify-offer')) {
      NOTIFY_ASKED = true; WB.store('wb.notifyAsked', '1');
      if (b.getAttribute('data-notify-offer') === 'yes') Notification.requestPermission().then(function (p) { NOTIFY = p === 'granted'; WB.store('wb.notify', NOTIFY ? '1' : '0'); render(); });
      else render();
      return;
    }
    if (b.hasAttribute('data-clear-wait')) { TOAST = b.getAttribute('data-label'); TOAST_T = Date.now(); post('api/clear', { type: 'wait', id: b.getAttribute('data-clear-wait'), label: TOAST }); return; }
    if (b.hasAttribute('data-undo')) { TOAST = null; post('api/undo'); return; }
    if (b.hasAttribute('data-newnote')) { NEW_WAITS = {}; renderNewNote(); window.scrollTo({ top: 0, behavior: 'smooth' }); return; }
  }
  for (var i = 0; i < WB.handlers.length; i++) {
    var h = WB.handlers[i], el = e.target.closest('[' + h[0] + ']');
    if (el) { h[1](el, e); return; }
  }
});
// The back button: when the page before this entry is the one it names, go back through history, so the
// browser's own Back and Forward stay in step; otherwise the link opens the rail page the detail page lives under.
WB.on('data-back', function (el, e) {
  if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button) return;
  if (el.hasAttribute('data-back-pop') && hasFrom() && history.state.wbFrom === el.getAttribute('data-back')) { e.preventDefault(); history.back(); }
});
// A page's reading position: how far down it was, and the row at the top of the window, so going back lands
// on the same row even if something above it changed in the meantime.
function saveScroll(h) {
  SCROLLS[h] = { y: window.scrollY, a: pickAnchor() };
  try { sessionStorage.setItem('wb.scrolls', JSON.stringify(SCROLLS)); } catch (e) {}
}
function restoreScroll(h) {
  var s = SCROLLS[h];
  if (typeof s === 'number') s = { y: s };
  window.scrollTo(0, (s && s.y) || 0);
  if (s && s.a) keepAnchor(s.a);
}
window.addEventListener('hashchange', function () {
  var prev = LAST_ROUTE, returning = hasFrom();   // a detail page's entry seen before: Back or Forward to it
  if (prev) saveScroll(prev);
  if (PAGE_STALE) {
    var rn = route();
    noteFrom(rn, prev);
    if (isDetail(rn) && !returning) { delete SCROLLS[rn.hash]; try { sessionStorage.setItem('wb.scrolls', JSON.stringify(SCROLLS)); } catch (e) {} }
    location.reload();
    return;
  }
  TOAST = null;
  render();
  var r = route();
  if (isDetail(r) && !returning) window.scrollTo(0, 0);
  else restoreScroll(r.hash);
});
window.addEventListener('scroll', function () { if (window.scrollY < 40 && Object.keys(NEW_WAITS).length) { NEW_WAITS = {}; renderNewNote(); } }, { passive: true });
setInterval(function () { if (WB.M) render(); }, 30000);

// ------------------------------------------------------------ start: load every page file, then the model
function start() {
  load().then(function () { var r = route(); if (SCROLLS[r.hash]) restoreScroll(r.hash); })
    .catch(function () { document.getElementById('main').innerHTML = '<div class="wrap"><p class="banner">The board’s reader isn’t running on this Mac. Ask Claude to run work-board-diagnose.</p></div>'; })
    .then(poll);
}
fetch('api/pages', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (files) {
  var i = 0;
  (function next() {
    if (i >= files.length) return start();
    var s = document.createElement('script');
    s.src = 'pages/' + files[i++];
    s.onload = next;
    s.onerror = function () { console.error('page file failed to load: ' + s.src); next(); };
    document.body.appendChild(s);
  })();
}).catch(start);
})();
