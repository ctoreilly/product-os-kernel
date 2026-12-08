// Deliverables: a card grid.
// Every deliverable as a card, three across. One holding a question for the owner comes first, across the row, with
// its question open; then those changed in the last week, then the rest newest first, with those
// quiet for over six weeks folded at the foot. Picking a card opens it under itself, across the row.
// #/deliverables/<key> opens that deliverable in place, which is where Find sends one.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc, DAY = 864e5, WEEK = 7 * DAY, SIX_WEEKS = 42 * DAY;
var OPEN = null;          // null: the newest one with a question opens by itself; '': the owner closed it
try { OPEN = sessionStorage.getItem('wb.deliv.open'); } catch (e) {}
var FOLDS = WB.load('wb.deliv.folds', {});
var HOLD = { ask: {}, week: {}, older: {}, quiet: {} };
var SCROLL_TO = '';

(function css() {
  if (document.getElementById('wb-css-deliverables')) return;
  var st = document.createElement('style');
  st.id = 'wb-css-deliverables';
  st.textContent = [
    '.dlsec { display: flex; flex-direction: column; gap: 10px; }',
    '.dlgrid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: start; }',
    '@media (max-width: 960px) { .dlgrid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }',
    '@media (max-width: 600px) { .dlgrid { grid-template-columns: minmax(0, 1fr); } }',
    '.dlcell { display: flex; flex-direction: column; gap: 6px; min-width: 0; }',
    '.dlcell.wide { grid-column: 1 / -1; }',
    '.dlcard { display: flex; flex-direction: column; gap: 8px; width: 100%; min-height: 96px; padding: 14px 16px; border-radius: 14px; border: 1px solid var(--edge); background: var(--card); color: var(--text); text-align: left; font: inherit; }',
    '.dlcard:hover { background: var(--hover); }',
    '.dlcard.t-wait { background: var(--wait-block); border-color: var(--wait-edge); }',
    '.dlcard.t-work { background: var(--work-block); border-color: var(--work-edge); }',
    '.dlcard.t-fail { background: var(--fail-block); border-color: var(--fail-edge); }',
    '.dlcard.open { box-shadow: inset 0 0 0 1px var(--text-2); }',
    '.dltop { display: flex; justify-content: space-between; align-items: center; gap: 8px; }',
    '.dlname { font-size: 14.5px; font-weight: 600; line-height: 1.35; color: var(--text); }',
    '.dlcard.quiet .dlname { font-weight: 500; color: var(--text-2); }',
    '.dlask { display: flex; flex-wrap: wrap; gap: 2px 10px; align-items: center; font-size: 12.5px; line-height: 1.45; }',
    '.dlstate { margin-top: auto; font-size: 12px; color: var(--label); }',
    '.dlcell .nopen { margin: 0; }',
    '.dlcell.c-wait .nopen { border-color: var(--wait-edge); }',
    '.dlcell.c-work .nopen { border-color: var(--work-edge); }',
    '.dlcell.c-fail .nopen { border-color: var(--fail-edge); }',
    '.dlfold { grid-column: 1 / -1; padding: 4px; }',
    '.dlfold .dlgrid { padding: 6px 6px 6px; }',
    '.dlfoot { display: flex; flex-wrap: wrap; gap: 8px 18px; align-items: center; }'
  ].join('\n');
  document.head.appendChild(st);
})();

// ------------------------------------------------------------ what one deliverable holds
// The model writes some file times in micro- or nanoseconds, so a time past the year 2286 is scaled back to ms.
function ms(x) { x = +x || 0; while (x > 1e13) x /= 1000; return x; }
// Its last change: its newest session turn, its newest output, or its own files' time, whichever is latest.
function changed(u) {
  var out = (u.outputs || []).reduce(function (m, o) { return Math.max(m, ms(o.at)); }, 0);
  return Math.max(ms(u.lastTurn), ms(u.age), out);
}
function asksOf(u) {
  return WB.waitsOf(u, { all: true }).filter(function (w) { return !WB.foldedPast(w); })
    .sort(function (a, b) { return (b.since || 0) - (a.since || 0); });
}
function sessionsOf(u) { return (u.sessions || []).map(function (t) { return WB.M.sessions[t]; }).filter(Boolean); }
function newestSession(u) { var M = WB.M; return (u.newest && M.sessions[u.newest]) || sessionsOf(u)[0] || null; }
function working(u) { return sessionsOf(u).filter(function (s) { return s.state === 'working'; })[0] || null; }
function info(u) {
  var asks = asksOf(u), ch = changed(u), w = working(u), s = newestSession(u);
  var state = asks.some(function (x) { return x.kind === 'stalled'; }) ? 'fail' : asks.length ? 'wait' : w ? 'work' : '';
  var lbl;
  if (asks.length) lbl = null;
  else if (w) lbl = [WB.workLabel(w), 'var(--work-text)', WB.workIcon(w)];
  else if (!s) lbl = ['Quiet, no session on this Mac worked on it', 'var(--label)', WB.SVG.quiet];
  else if (s.state === 'stalled') lbl = ['Stalled', 'var(--fail-text)', WB.SVG.stalled];
  else if (s.seen === false && s.state === 'finished' && !s.movedPast) lbl = ['Finished, not seen', 'var(--text-2)', WB.SVG.finished];
  else if (Date.now() - ch < WEEK) lbl = ['Finished and seen', 'var(--label)', WB.SVG.finished];
  else lbl = ['Quiet', 'var(--label)', WB.SVG.quiet];
  return { u: u, key: u.key, asks: asks, ch: ch, state: state, lbl: lbl, s: s, working: w };
}
function whenOf(ts) {
  if (!ts) return '';
  return WB.days(ts) < 1 ? WB.hm(new Date(ts)) : WB.age(ts);
}

// ------------------------------------------------------------ a card, and the panel it opens
function askLine(w) {
  var lead = 'Waiting on you' + (w.stale ? ', ' + WB.days(w.since) + ' days' : '');
  if (w.kind === 'stalled') lead = 'Stalled';
  return '<span class="dlask" data-w="' + esc(w.id) + '"><span class="ln-lead" style="color:' + (w.kind === 'stalled' ? 'var(--fail-text)' : 'var(--wait-text)') + '">' + esc(lead) + '</span>' +
    '<span class="ln-text">' + esc(WB.subject(w)) + '</span>' + WB.marks(w) + '</span>';
}
function cardHtml(d, open) {
  var u = d.u, icon = d.asks.length ? (d.state === 'fail' ? WB.SVG.stalled : WB.SVG.waiting) : d.lbl[2];
  var words = d.asks.length ? 'waiting on you' : d.lbl[0].charAt(0).toLowerCase() + d.lbl[0].slice(1);
  var parent = u.parent && WB.M.units[u.parent];
  var quiet = !d.asks.length && !d.working;
  return '<button type="button" class="dlcard' + WB.tint(d.state) + (open ? ' open' : '') + (quiet ? ' quiet' : '') + '" data-dlcard="' + esc(u.key) + '" data-k="dc:' + esc(u.key) + '" data-a="1" aria-expanded="' + open + '">' +
    '<span class="dltop"><span class="ric">' + icon + '</span><span class="rwhen">' + esc(whenOf(d.asks.length ? d.asks[0].since : d.ch)) + '</span></span>' +
    '<span class="dlname">' + esc(u.name) + '<span class="sr">, ' + esc(words) + '</span></span>' +
    d.asks.map(askLine).join('') +
    (d.lbl ? '<span class="dlstate" style="color:' + d.lbl[1] + '">' + esc(d.lbl[0]) + (parent ? '. Part of ' + esc(parent.name) : '') + '</span>' : '') + '</button>';
}
function askBlock(w) {
  var M = WB.M, s = w.session && M.sessions[w.session], subj = WB.subject(w);
  var same = WB.rows.same;
  var body = w.body && !same(w.body, subj) ? '<div class="wbody">' + WB.bodyHtml(w.body) + '</div>'
    : (w.recap && !same(w.recap, subj) ? '<p class="detail">' + esc(w.recap) + '</p>' : '');
  var asked = (w.kind === 'stalled' ? 'Stopped ' : w.asked === false ? 'Reported ' : 'Asked ') + esc(WB.short(w.since)) +
    (s ? ' in <b>' + esc(s.title) + '</b>' : '') + '. ' + (w.stale ? 'Waiting on you ' + WB.days(w.since) + ' days.' : 'Waiting on you since ' + esc(WB.rel(w.since)) + '.');
  if (w.stale) body += '<p class="detail">It has waited over a week, so Needs you holds it apart, with the older questions. It may be settled already; mark it done for now if so.</p>';
  if (w.held) body += '<p class="detail">The session reported this without asking, so it joins the count on ' + esc(WB.longDate((w.since || 0) + WEEK)) + '.</p>';
  var btns = [];
  if (s) btns.push(WB.openLink(w.session));
  if (w.output && w.output.url) btns.push(WB.outLink(w.output, s ? 'out' : 'primary'));
  btns.push(WB.doneBtn(w));
  return '<div class="ask-block" data-k="ab:' + esc(w.id) + '"><span class="asked">' + asked + '</span>' +
    '<p class="ask-q">' + esc(subj) + WB.marks(w) + '</p>' + body + WB.offered(w) + WB.checksBox(w.checks) +
    '<div class="btns">' + btns.join('') + '</div></div>';
}
function aboutBlock(d) {
  var u = d.u, s = d.s, w = d.working;
  var asked = 'Changed ' + esc(WB.short(d.ch)) + (s ? ', last worked on in <b>' + esc(s.title) + '</b>.' : '. No session on this Mac worked on it.');
  if (w) asked = WB.workLabel(w) + ', for ' + esc(WB.dur(Date.now() - (WB.onWait(w) ? WB.waitStart(w) : (w.turnStart || w.lastTurn)))) + ', in <b>' + esc(w.title) + '</b>.';
  var text = u.stands || u.purpose || '';
  var btns = [];
  if (w) btns.push(WB.openLink(w.token, 'Open session', 'plain'));
  else if (s) btns.push(WB.openLink(s.token, 'Open latest session', 'plain'));
  return '<div class="ask-block" data-k="ab:about"><span class="asked">' + asked + '</span>' +
    (text ? '<p class="detail">' + esc(text) + '</p>' : '') + (btns.length ? '<div class="btns">' + btns.join('') + '</div>' : '') + '</div>';
}
function notDone(d) {
  var nd = d.u.notDone || [];
  var lines = nd.length ? nd.map(function (x) { return '<span class="ck">' + esc(x) + '</span>'; })
    : ['<span class="ck">' + (sessionsOf(d.u).length ? 'Its sessions say nothing is left.' : 'No session on this Mac worked on it, so nothing says what’s left.') + '</span>'];
  return '<div class="checks" data-k="nd"><span class="lbl">Not done yet</span>' + lines.join('') + '</div>';
}
function panelHtml(d) {
  var u = d.u, parts = d.asks.map(askBlock);
  if (!d.asks.length) parts.push(aboutBlock(d));
  var page = (u.outputs || []).filter(function (o) { return o.url && o.type === 'page'; })[0];
  var foot = '<div class="dlfoot" data-k="foot">' + (page ? WB.outLink({ url: page.url, label: 'Open ' + page.label }, 'sm plain') : '') +
    '<a class="glink" href="' + WB.unitHref(u.key) + '">' + esc(WB.CARD_WORD.deliverable) + '<span class="sr"> for ' + esc(u.name) + '</span>' + WB.SVG.next + '</a>' +
    '<span class="small">' + ((u.outputs || []).length ? WB.plural((u.nOutputs || u.outputs.length), 'output') + ' and its sessions are on its card.' : 'Its sessions are on its card.') + '</span></div>';
  return '<div class="nopen" role="region" id="dl-op" aria-label="' + esc(u.name) + '" data-k="dlop:' + esc(u.key) + '">' + parts.join('<hr>') + notDone(d) + foot + '</div>';
}
function cellHtml(d, wideAlways) {
  var open = OPEN === d.key, wide = open || wideAlways;
  return '<div class="dlcell' + (wide ? ' wide' : '') + (d.state ? ' c-' + d.state : '') + '" data-k="dw:' + esc(d.key) + '">' + cardHtml(d, open) + (open ? panelHtml(d) : '') + '</div>';
}

// ------------------------------------------------------------ the page
function render() {
  var M = WB.M, U = M.units, now = Date.now();
  var all = Object.keys(U).filter(function (k) { return U[k].kind === 'deliverable'; }).map(function (k) { return info(U[k]); });
  var byKey = {};
  all.forEach(function (d) { byKey[d.key] = d; });
  var withAsk = all.filter(function (d) { return d.asks.length; }).sort(function (a, b) { return (b.asks[0].since || 0) - (a.asks[0].since || 0); });
  var rest = all.filter(function (d) { return !d.asks.length; }).sort(function (a, b) { return b.ch - a.ch; });
  var week = rest.filter(function (d) { return d.working || now - d.ch < WEEK; });
  var older = rest.filter(function (d) { return !d.working && now - d.ch >= WEEK && now - d.ch < SIX_WEEKS; });
  var quiet = rest.filter(function (d) { return !d.working && now - d.ch >= SIX_WEEKS; });
  if (OPEN === null) OPEN = withAsk.length ? withAsk[0].key : '';
  if (SCROLL_TO && quiet.some(function (d) { return d.key === SCROLL_TO; })) FOLDS.quiet = true;
  function cells(list, store, wideAlways) {
    return WB.holdOrder(store, list.map(function (d) { return d.key; })).map(function (k) { return cellHtml(byKey[k], wideAlways); });
  }
  var html = [];
  var lead = withAsk.length === 1 ? 'The one with a question for you comes first, with the question open. '
    : withAsk.length > 1 ? 'The ' + withAsk.length + ' with a question for you come first, the newest open. ' : '';
  html.push('<header class="head" data-k="head"><div><h1>Deliverables</h1><p>All ' + all.length + ' finished pieces of work. ' + lead +
    'The rest follow newest first, and those quiet for over six weeks fold at the foot. Pick one and it opens under it.</p></div>' +
    '<div class="hstats"><span><b class="n-wait">' + withAsk.length + '</b> waiting on you</span><span><b class="n-text">' + week.length + '</b> changed this week</span>' +
    '<span>Read at ' + esc(WB.hm(new Date(WB.readAt()))) + '</span></div></header>');
  function section(id, title, meta, body) {
    return '<section class="dlsec" data-k="sec:' + id + '" aria-label="' + esc(title) + '"><div class="qhead"><h2>' + esc(title) + '</h2><span class="gmeta' + (id === 'ask' ? ' hot' : '') + '">' + esc(meta) + '</span></div>' +
      '<div class="dlgrid">' + body + '</div></section>';
  }
  if (withAsk.length) html.push(section('ask', 'Waiting on you', String(withAsk.length), cells(withAsk, HOLD.ask, true).join('')));
  if (week.length) html.push(section('week', 'Changed in the last week', week.length + ', newest first', cells(week, HOLD.week).join('')));
  if (older.length || quiet.length) {
    var fopen = !!FOLDS.quiet;
    var fold = quiet.length ? '<div class="tile dlfold" data-k="dlfold"><button type="button" class="fold-btn" data-dlfold="quiet" data-k="fold:quiet" aria-expanded="' + fopen + '">' +
      (fopen ? WB.SVG.chevOpen : WB.SVG.chevShut) + '<span>Quiet for over six weeks</span><span class="fold-n">' + quiet.length + '</span></button>' +
      (fopen ? '<div class="dlgrid" data-k="fold-grid">' + cells(quiet, HOLD.quiet).join('') + '</div>' : '') + '</div>' : '';
    html.push(section('older', 'Older, newest first', String(older.length + quiet.length), cells(older, HOLD.older).join('') + fold));
  }
  if (!all.length) html.push('<p class="empty" data-k="empty">No deliverable on the board yet.</p>');
  html.push('<p class="lastline" data-k="last">Every output a deliverable’s sessions made is on its card. A published page opens in the browser; a document opens the session that wrote it.</p>');
  return html.join('');
}

function scrollToOpen() {
  if (!SCROLL_TO) return;
  var k = SCROLL_TO;
  SCROLL_TO = '';
  setTimeout(function () {
    var el = document.querySelector('[data-k="dw:' + k.replace(/["\\]/g, '\\$&') + '"]');
    if (el) { el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -16); }
  }, 30);
}
WB.page('deliverables', {
  title: 'Deliverables',
  wide: true,
  enter: function (arg) {
    Object.keys(HOLD).forEach(function (k) { HOLD[k].reset = true; });
    if (arg && WB.M && WB.M.units[arg] && WB.M.units[arg].kind === 'deliverable') {
      OPEN = arg; SCROLL_TO = arg;
      try { sessionStorage.setItem('wb.deliv.open', OPEN); } catch (e) {}
      scrollToOpen();
    }
  },
  render: render
});
WB.on('data-dlcard', function (el) {
  var k = el.getAttribute('data-dlcard');
  OPEN = OPEN === k ? '' : k;
  try { sessionStorage.setItem('wb.deliv.open', OPEN); } catch (e) {}
  WB.render();
  var b = document.querySelector('[data-dlcard="' + k.replace(/["\\]/g, '\\$&') + '"]');
  if (b) b.focus({ preventScroll: true });
});
WB.on('data-dlfold', function (el) {
  var id = el.getAttribute('data-dlfold');
  FOLDS[id] = !FOLDS[id];
  WB.store('wb.deliv.folds', JSON.stringify(FOLDS));
  WB.render();
});
})();
