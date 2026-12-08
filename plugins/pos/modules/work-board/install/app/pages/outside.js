// Outside a project.
// Every session that isn't part of a project, process or deliverable, newest first, so none goes missing.
// Each row shows its asks, or its last report with whether the owner has opened it. Picking a row opens it in
// place: the offered answers show as text beside Open session, never answered here.
// Sessions that moved this week come first; the rest sit under Quiet for over a week. Each group is a tile
// tinted by the most urgent state in it. #/outside/<key> opens that session in place, which is where Find sends one.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc, WEEK = 7 * 864e5;
var CHIP = 'all', OPEN = '';
try { CHIP = sessionStorage.getItem('wb.outside.chip') || 'all'; OPEN = sessionStorage.getItem('wb.outside.open') || ''; } catch (e) {}
var HOLD = { week: {}, quiet: {} };
var SCROLL_TO = '';
var CHIPS = [['all', 'All'], ['waiting', 'Waiting on you'], ['working', 'Working'], ['unseen', 'Not seen']];
var CHIP_DOT = { waiting: 'var(--wait)', working: 'var(--work)', unseen: 'var(--text-2)' };

(function css() {
  if (document.getElementById('wb-css-outside')) return;
  var st = document.createElement('style');
  st.id = 'wb-css-outside';
  st.textContent = [
    '.ogroups { display: flex; flex-direction: column; gap: 14px; min-width: 0; }',
    '.ofoot { display: flex; flex-wrap: wrap; gap: 8px 18px; align-items: center; border-top: 1px solid var(--rule); padding-top: 12px; }'
  ].join('\n');
  document.head.appendChild(st);
})();

// ------------------------------------------------------------ one row per session outside a project
function gather() {
  var M = WB.M, U = M.units, now = Date.now(), rows = [];
  var keys = Object.keys(U).filter(function (k) { return U[k].kind === 'session'; });
  keys.forEach(function (k) {
    var u = U[k], waits = WB.waitsOf(u, { all: true }).filter(function (w) { return !WB.foldedPast(w); });
    (u.sessions || []).forEach(function (t, i) {
      var s = M.sessions[t];
      if (!s) return;
      var asks = waits.filter(function (w) { return w.session === t || (!w.session && i === 0); })
        .sort(function (a, b) { return (b.since || 0) - (a.since || 0); });
      var r = { key: 's:' + t, title: s.title, session: t, s: s, unitKey: k, asks: asks, carried: [] };
      if (s.state === 'working') r.working = true;
      else if (!asks.length) {
        if (s.seen === false && s.state === 'finished' && !s.movedPast) r.unseen = true;
        else r.done = true;
      }
      r.latest = Math.max(asks.length ? asks[0].since || 0 : 0, s.lastTurn || 0, r.working ? s.turnStart || 0 : 0);
      r.week = !!(r.working || asks.length || now - (s.lastTurn || 0) < WEEK);
      if (!r.week) r.quiet = true;
      rows.push(r);
    });
  });
  rows.sort(function (a, b) { return b.latest - a.latest; });
  return rows;
}
function passes(r) {
  if (CHIP === 'waiting') return r.asks.length > 0;
  if (CHIP === 'working') return !!r.working;
  if (CHIP === 'unseen') return notSeen(r);
  return true;
}
// Finished and not opened since, whether or not later work moved past it.
function notSeen(r) { return !!r.unseen || !!(r.s && r.s.seen === false && r.s.state === 'finished'); }
// The open row gets a line to the session's own card, where everything it made is listed. WB.rows ends an
// open row with the panel's closing tag and then the row's, so the line goes just inside the panel.
function rowHtml(r) {
  var html = WB.rows.html(r, { all: true, stale: true, flagHeld: true }, { open: OPEN, chip: 'all', attr: 'data-orow' });
  if (!html || OPEN !== r.key) return html;
  var END = '</div></div>';
  if (html.slice(-END.length) !== END) return html;
  var foot = '<div class="ofoot" data-k="ofoot"><a class="glink" href="' + WB.unitHref(r.unitKey) + '">' + esc(WB.CARD_WORD.session) + '<span class="sr"> for ' + esc(r.title) + '</span>' + WB.SVG.next + '</a>' +
    '<span class="small">Its card lists what it made.</span></div>';
  return html.slice(0, -END.length) + foot + END;
}
function groupHtml(id, name, rows) {
  var shown = rows.filter(passes);
  if (!shown.length) return '';
  var order = WB.holdOrder(HOLD[id], shown.map(function (r) { return r.key; }));
  var byKey = {};
  shown.forEach(function (r) { byKey[r.key] = r; });
  var nAsk = shown.reduce(function (n, r) { return n + r.asks.length; }, 0), nWork = shown.filter(function (r) { return r.working; }).length;
  var meta = [WB.plural(shown.length, 'session')];
  if (nAsk) meta.push(WB.plural(nAsk, 'ask'));
  if (nWork) meta.push(nWork + ' working');
  return '<section class="tile' + WB.tint(WB.rows.tintOf(shown)) + '" data-k="og:' + id + '" aria-label="' + esc(name) + '"><div class="ghead"><div class="gname">' +
    '<h2 class="bucket">' + esc(name) + '</h2><span class="gmeta' + (nAsk ? ' hot' : nWork ? ' work' : '') + '">' + esc(meta.join(', ')) + '</span></div></div>' +
    order.map(function (k) { return rowHtml(byKey[k]); }).join('') + '</section>';
}

// ------------------------------------------------------------ the page
function render() {
  var rows = gather();
  var week = rows.filter(function (r) { return r.week; }), quiet = rows.filter(function (r) { return !r.week; });
  var nAsks = rows.reduce(function (n, r) { return n + r.asks.length; }, 0), withAsks = rows.filter(function (r) { return r.asks.length; }).length;
  var unseen = rows.filter(notSeen).length;
  var kc = { all: rows.length, waiting: withAsks, working: rows.filter(function (r) { return r.working; }).length, unseen: rows.filter(notSeen).length };
  var html = [];
  html.push('<header class="head" data-k="head"><div><h1>Outside a project</h1><p>The ' + WB.plural(rows.length, 'session') + ' that aren’t part of any project, process or deliverable, newest first, so none goes missing. ' +
    'Each row shows its ask or its last report. Pick one and it opens under its row.</p></div>' +
    '<div class="hstats"><span><b class="' + (nAsks ? 'n-wait' : 'n-text') + '">' + nAsks + '</b> ' + (nAsks === 1 ? 'ask' : 'asks') + ' in ' + WB.plural(withAsks, 'session') + '</span>' +
    '<span><b class="n-text">' + unseen + '</b> not seen</span><span>Read at ' + esc(WB.hm(new Date(WB.readAt()))) + '</span></div></header>');
  html.push('<div class="chips" role="group" aria-label="Show sessions by what they hold" data-k="chips">' + CHIPS.map(function (ch) {
    return '<button type="button" class="chip" data-ochip="' + ch[0] + '" data-k="chip:' + ch[0] + '" aria-pressed="' + (CHIP === ch[0]) + '">' +
      (CHIP_DOT[ch[0]] ? '<span class="dot" aria-hidden="true" style="background:' + CHIP_DOT[ch[0]] + '"></span>' : '') + ch[1] + ' <span>' + kc[ch[0]] + '</span></button>';
  }).join('') + '</div>');
  var body = [groupHtml('week', 'This week, newest first', week), groupHtml('quiet', 'Quiet for over a week', quiet)].filter(Boolean);
  if (!body.length) html.push('<p class="empty" data-k="empty">' + (rows.length ? 'No session outside a project matches this filter right now.' : 'No session sits outside a project, process or deliverable.') + '</p>');
  else html.push('<div class="ogroups" data-k="groups">' + body.join('') + '</div>');
  return html.join('');
}

WB.page('outside', {
  title: 'Outside',
  enter: function (arg) {
    Object.keys(HOLD).forEach(function (k) { HOLD[k].reset = true; });
    if (!arg || !WB.M) return;
    var u = WB.M.units[arg], t = u && u.kind === 'session' ? (u.sessions || [])[0] : (WB.M.sessions[arg] ? arg : '');
    if (!t) return;
    OPEN = 's:' + t; SCROLL_TO = OPEN; CHIP = 'all';
    try { sessionStorage.setItem('wb.outside.open', OPEN); sessionStorage.setItem('wb.outside.chip', CHIP); } catch (e) {}
    setTimeout(function () {
      var k = SCROLL_TO; SCROLL_TO = '';
      var el = document.querySelector('[data-k="rw:' + k.replace(/["\\]/g, '\\$&') + '"]');
      if (el) { el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -16); }
    }, 30);
  },
  render: render
});
WB.on('data-orow', function (el) {
  var k = el.getAttribute('data-orow');
  OPEN = OPEN === k ? '' : k;
  try { sessionStorage.setItem('wb.outside.open', OPEN); } catch (e) {}
  WB.render();
  var b = document.querySelector('[data-orow="' + k.replace(/["\\]/g, '\\$&') + '"]');
  if (b) b.focus({ preventScroll: true });
});
WB.on('data-ochip', function (el) {
  CHIP = el.getAttribute('data-ochip');
  try { sessionStorage.setItem('wb.outside.chip', CHIP); } catch (e) {}
  Object.keys(HOLD).forEach(function (k) { HOLD[k].reset = true; });
  WB.render();
});
})();
