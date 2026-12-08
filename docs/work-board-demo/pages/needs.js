// Needs you: the main page. One column grouped by project. Each row is a
// session with each of its asks on a line under it; picking a row opens it under itself and closes the
// one open.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc, WEEK = 7 * 864e5;
var CHIP = sessionStorage.getItem('wb.needs.chip') || 'all';
var OPEN = sessionStorage.getItem('wb.needs.open') || '';
var FOLDS = WB.load('wb.needs.folds', {});
var HOLD = { groups: {}, rows: {} };   // order held still while the owner is using the page

var CHIP_DOT = { decide: 'var(--wait-text)', review: 'var(--review)', step: 'var(--step)', stalled: 'var(--fail)', stops: 'var(--wait-pill)', working: 'var(--work)' };
var CHIPS = [['all', 'All'], ['decide', 'Decide'], ['review', 'Review'], ['step', 'Your step'], ['stalled', 'Stalled'],
  ['stops', 'Stops work'], ['quick', 'Quick yes'], ['working', 'Working']];

function unitGroup(ukey) {
  var u = ukey && WB.M.units[ukey];
  return !u || u.kind === 'session' ? 'outside' : ukey;
}

// ------------------------------------------------------------ what the page holds
function gather() {
  var M = WB.M, now = Date.now(), groups = {}, folded = { unseen: [], held: [], stale: [], past: [] }, past = {};
  function pastOf(gk) { return (past[gk] = past[gk] || { asks: [], sessions: [] }); }
  function group(gk) {
    if (groups[gk]) return groups[gk];
    var u = M.units[gk];
    return (groups[gk] = gk === 'outside' ? { key: gk, name: 'Outside a project', bucket: true, rows: {} }
      : gk === 'teammates' ? { key: gk, name: 'Teammates’ pull requests', bucket: true, rows: {} }
      : { key: gk, name: u ? u.name : 'Unplaced', unit: u, rows: {} });
  }
  function row(g, rk, base) {
    if (!g.rows[rk]) { g.rows[rk] = base; base.key = rk; base.asks = []; base.carried = []; base.latest = 0; }
    return g.rows[rk];
  }
  function sessionRow(g, s) { return row(g, 's:' + s.token, { title: s.title, session: s.token, s: s }); }
  function askRow(g, w) {
    if (w.teammate) {
      var p = M.pullByKey[w.pull] || {};
      return row(g, 'p:' + (w.pull || w.id), { title: 'Pull request ' + (p.number || '') + ', a teammate’s', pull: p, w0: w });
    }
    if (!w.session || !M.sessions[w.session]) {
      var run = w.run && M.runByKey[w.run], u = M.units[w.unit];
      return row(g, 'r:' + (w.run || w.id), { title: run ? run.name : (u ? u.name : 'A scheduled run'), run: run, unitKey: w.unit });
    }
    return sessionRow(g, M.sessions[w.session]);
  }
  M.waits.forEach(function (w) {
    if (w.cleared) return;
    if (w.stale) { folded.stale.push(w); return; }
    var s = w.session && M.sessions[w.session], gk = w.teammate ? 'teammates' : unitGroup(w.unit || (s && s.unit));
    if (WB.foldedPast(w)) { pastOf(gk).asks.push(w); return; }
    if (w.held) { folded.held.push(w); return; }
    var g = group(gk), u = M.units[w.unit || (s && s.unit)];
    // Moved past but still open: carried under the project's newest session, where acting moves the project on.
    var ns = w.movedPast && u && u.newest && M.sessions[u.newest];
    if (ns && ns.token !== w.session) {
      var nr = sessionRow(g, ns);
      nr.carried.push(w);
      nr.latest = Math.max(nr.latest, ns.lastHuman || 0, ns.lastTurn || 0, ns.created || 0);
      return;
    }
    var r = askRow(g, w);
    r.asks.push(w);
    r.latest = Math.max(r.latest, w.since || 0);
  });
  Object.keys(M.sessions).forEach(function (t) {
    var s = M.sessions[t];
    if (s.state !== 'working') return;
    var r = sessionRow(group(unitGroup(s.unit)), s);
    r.working = true;
    r.latest = Math.max(r.latest, s.turnStart || s.lastTurn || 0);
  });
  // Finished and not seen: under its project when that project is listed, otherwise in the fold.
  Object.keys(M.sessions).forEach(function (t) {
    var s = M.sessions[t];
    if (s.state !== 'finished' || s.seen !== false || now - (s.lastTurn || 0) > WEEK) return;
    var gk = unitGroup(s.unit), ex = groups[gk] && groups[gk].rows['s:' + t];
    if (s.movedPast) { pastOf(gk).sessions.push(s); return; }
    if (ex) { if (!ex.asks.length && !ex.working) { ex.unseen = true; ex.latest = Math.max(ex.latest, s.lastTurn || 0); } }
    else if (groups[gk]) {
      var r = sessionRow(groups[gk], s);
      r.unseen = true; r.latest = Math.max(r.latest, s.lastTurn || 0);
    } else folded.unseen.push(s);
  });
  Object.keys(groups).forEach(function (gk) {
    var g = groups[gk], rows = Object.keys(g.rows).map(function (k) { return g.rows[k]; });
    var newest = function (a, b) { return (b.since || 0) - (a.since || 0); };
    rows.forEach(function (r) {
      r.asks.sort(newest); r.carried.sort(newest);
      r.stops = r.asks.concat(r.carried).some(function (w) { return w.stops; });
    });
    rows.sort(function (a, b) { return b.latest - a.latest; });
    g.list = rows;
    g.stops = rows.some(function (r) { return r.stops; });
    g.latest = rows.reduce(function (n, r) { return Math.max(n, r.latest); }, 0);
    g.nWait = rows.reduce(function (n, r) { return n + r.asks.length + r.carried.length; }, 0);
    g.past = past[gk] || null;
    g.nWork = rows.filter(function (r) { return r.working; }).length;
  });
  var order = Object.keys(groups).filter(function (k) { return k !== 'outside' && k !== 'teammates'; })
    .sort(function (a, b) { return groups[b].latest - groups[a].latest; });
  if (groups.outside) order.push('outside');
  if (groups.teammates) order.push('teammates');
  // A project with nothing open isn't listed; what later work moved past there folds at the foot of the page.
  Object.keys(past).forEach(function (gk) {
    if (groups[gk]) return;
    folded.past = folded.past.concat(past[gk].asks.map(function (w) { return { w: w, gk: gk }; }), past[gk].sessions.map(function (s) { return { s: s, gk: gk }; }));
  });
  return { groups: groups, order: order, folded: folded };
}

// ------------------------------------------------------------ rows: drawn by WB.rows in shared.js, which Projects uses too
function rowHtml(r, opts) { return WB.rows.html(r, opts, { open: OPEN, chip: CHIP }); }

// ------------------------------------------------------------ groups, folds and the page
function groupHtml(g) {
  var rows = WB.holdOrder(HOLD.rows[g.key] = HOLD.rows[g.key] || {}, g.list.map(function (r) { return r.key; }))
    .map(function (k) { return g.rows[k]; }).map(function (r) { return rowHtml(r); }).filter(Boolean);
  if (!rows.length) return '';
  var meta = [], tint = WB.rows.tintOf(g.list);
  if (g.nWait) meta.push(g.nWait + ' waiting');
  if (g.nWork) meta.push(g.nWork + ' working');
  if (g.stops) meta.push('stops work');
  if (g.key === 'outside') meta.push(WB.plural(g.list.length, 'session'));
  var card = g.unit ? '<a class="glink" href="' + WB.unitHref(g.key) + '">' + esc(WB.CARD_WORD[g.unit.kind] || 'Card') + '<span class="sr"> for ' + esc(g.name) + '</span>' + WB.SVG.next + '</a>' : '';
  return '<section class="tile ngroup' + WB.tint(tint) + '" data-k="g:' + esc(g.key) + '" aria-label="' + esc(g.name) + '"><div class="ghead"><div class="gname">' +
    (g.unit ? '<h2><a href="' + WB.unitHref(g.key) + '">' + esc(g.name) + '</a></h2>' : '<h2 class="bucket">' + esc(g.name) + '</h2>') +
    '<span class="gmeta' + (g.nWait ? ' hot' : g.nWork ? ' work' : '') + '">' + esc(meta.join(', ')) + '</span></div>' + card + '</div>' + rows.join('') + groupPast(g) + '</section>';
}
function groupPast(g) {
  var p = g.past;
  if (!p || CHIP !== 'all' || !(p.asks.length + p.sessions.length)) return '';
  var id = 'mp:' + g.key, items = p.asks.map(function (w) { return { w: w }; }).concat(p.sessions.map(function (s) { return { s: s }; }));
  return '<div class="gpast" data-k="gp:' + esc(g.key) + '">' + foldBtn(id, 'Moved past by later work', pastLabel(p.asks.length, p.sessions.length)) + foldRows(id, pastHtml(items)) + '</div>';
}
function pastHtml(items) {
  // What later work moved past: each settled ask with what settled it, then each finished session the owner didn't open.
  var M = WB.M;
  var asks = items.filter(function (x) { return x.w; }).sort(function (a, b) { return (b.w.since || 0) - (a.w.since || 0); });
  var sess = items.filter(function (x) { return x.s; }).sort(function (a, b) { return (b.s.lastTurn || 0) - (a.s.lastTurn || 0); });
  var where = function (x) { var u = x.gk && x.where && M.units[x.gk]; return u ? ' · in ' + esc(u.name) : ''; };
  return asks.map(function (x) {
    var w = x.w, s = w.session && M.sessions[w.session], by = w.movedPast && w.movedPast.settledBy;
    return '<div class="past" data-k="pa:' + esc(w.id) + '"><span class="past-q">' + esc(WB.subject(w)) + '</span><span class="small">' +
      (by ? 'Settled: ' + esc(by) : 'Settled by later work') + ' · asked ' + esc(WB.short(w.since)) + (s ? ' in ' + esc(s.title) : '') + where(x) + '</span></div>';
  }).concat(sess.map(function (x) {
    return '<div class="past" data-k="ps:' + esc(x.s.token) + '"><span class="past-q">' + esc(x.s.title) + '</span><span class="small">Finished ' + esc(WB.short(x.s.lastTurn)) + ', not opened' + where(x) + '</span></div>';
  }));
}
function pastLabel(nAsks, nSess) {
  var bits = [];
  if (nAsks) bits.push(WB.plural(nAsks, 'ask'));
  if (nSess) bits.push(WB.plural(nSess, 'session') + ' you didn’t open');
  return bits.join(', ');
}
function foldRows(id, rows) {
  if (!FOLDS[id]) return '';
  return '<div class="fold-body" data-k="fb:' + id + '">' + (rows.join('') || '<p class="small" style="padding:4px 12px">None.</p>') + '</div>';
}
function foldBtn(id, label, count, hot) {
  var open = !!FOLDS[id];
  return '<button type="button" class="fold-btn" data-nfold="' + id + '" data-k="fold:' + id + '" aria-expanded="' + open + '">' + (open ? WB.SVG.chevOpen : WB.SVG.chevShut) +
    '<span>' + esc(label) + '</span><span class="fold-n' + (hot ? ' hot' : '') + '">' + esc(count) + '</span></button>';
}
function waitRowsFor(list, opts) {
  // Folded asks, one row per session (or run, or pull request), newest first.
  var M = WB.M, rows = {}, order = [];
  list.forEach(function (w) {
    var s = w.session && M.sessions[w.session];
    var k = s ? 's:' + s.token : (w.teammate ? 'p:' + (w.pull || w.id) : 'r:' + (w.run || w.id));
    if (!rows[k]) {
      rows[k] = { key: 'f' + opts.id + ':' + k, asks: [], latest: 0, s: s || null, session: s ? s.token : null,
        title: s ? s.title : (w.teammate ? 'A teammate’s pull request' : ((M.runByKey[w.run] || {}).name || (M.units[w.unit] || {}).name || 'A scheduled run')),
        unitKey: s ? null : w.unit, run: M.runByKey[w.run], pull: M.pullByKey[w.pull] };
      order.push(k);
    }
    rows[k].asks.push(w); rows[k].latest = Math.max(rows[k].latest, w.since || 0);
  });
  return order.map(function (k) { return rows[k]; }).sort(function (a, b) { return b.latest - a.latest; }).map(function (r) {
    var u = r.s ? M.units[r.s.unit] : null;
    return rowHtml(r, { all: true, stale: opts.stale, where: u && u.kind !== 'session' ? u.name : 'no project' });
  });
}
function render() {
  var M = WB.M, c = M.counts, d = gather();
  var order = WB.holdOrder(HOLD.groups, d.order);
  var listed = 0;
  order.forEach(function (k) { listed += d.groups[k].nWait; });
  WB.debug = { listed: listed, expected: c.waiting };
  var readAt = WB.readAt(), late = Date.now() - readAt > 60000;
  var html = [];
  html.push('<header class="head" data-k="head"><div><h1>Needs you</h1><p>Everything waiting on you, what’s working now, and what finished that you haven’t opened, grouped by project. Pick a session and it opens where it sits.</p></div>' +
    '<div class="hstats"><span><b class="n-wait">' + c.waiting + '</b> waiting on you</span><span class="hs-work">' + WB.SVG.workingSm + '<b class="n-work">' + (c.working || 0) + '</b> working</span>' +
    '<span class="' + (late ? 'late' : '') + '">' + (late ? 'Not read since ' : 'Read at ') + esc(WB.hm(new Date(readAt))) + '</span></div></header>');
  var kc = { all: c.waiting, working: c.working || 0 };
  M.waits.forEach(function (w) {
    if (!WB.counts(w)) return;
    kc[w.kind] = (kc[w.kind] || 0) + 1;
    if (w.stops) kc.stops = (kc.stops || 0) + 1;
    if (w.quick) kc.quick = (kc.quick || 0) + 1;
  });
  html.push('<div class="chips" role="group" aria-label="Show sessions by kind of ask or mark" data-k="chips">' + CHIPS.map(function (ch) {
    return '<button type="button" class="chip" data-chip="' + ch[0] + '" data-k="chip:' + ch[0] + '" aria-pressed="' + (CHIP === ch[0]) + '">' + (CHIP_DOT[ch[0]] ? '<span class="dot" aria-hidden="true" style="background:' + CHIP_DOT[ch[0]] + '"></span>' : '') + ch[1] + ' <span>' + (kc[ch[0]] || 0) + '</span></button>';
  }).join('') + '</div>');
  var body = order.map(function (k) { return groupHtml(d.groups[k]); }).filter(Boolean);
  if (!body.length) html.push('<p class="empty" data-k="empty">' + (CHIP === 'all' ? 'Nothing needs you right now.' : 'Nothing under ' + esc((CHIPS.filter(function (x) { return x[0] === CHIP; })[0] || [0, ''])[1]) + ' right now.') + '</p>');
  html.push('<div class="groups" data-k="groups">' + body.join('') + '</div>');
  // Folds at the foot, then what isn't listed.
  var un = d.folded.unseen.sort(function (a, b) { return b.lastTurn - a.lastTurn; });
  var unseenRows = un.map(function (s) { var u = M.units[s.unit]; return rowHtml({ key: 'fu:s:' + s.token, title: s.title, s: s, session: s.token, asks: [], unseen: true }, { all: true, where: u && u.kind !== 'session' ? u.name : 'no project' }); });
  var shownUnseen = 0;
  order.forEach(function (k) { d.groups[k].list.forEach(function (r) { if (r.unseen) shownUnseen++; }); });
  html.push('<div class="tile folds" data-k="folds">' +
    foldBtn('unseen', 'Finished, not seen', shownUnseen ? un.length + ' more' : String(un.length)) + foldRows('unseen', unseenRows) +
    foldBtn('held', 'Reported, not asked', String(d.folded.held.length), d.folded.held.length > 0) + foldRows('held', waitRowsFor(d.folded.held, { id: 'h' })) +
    foldBtn('stale', 'Waited over a week', String(d.folded.stale.length), d.folded.stale.length > 0) + foldRows('stale', waitRowsFor(d.folded.stale, { id: 's', stale: true })) +
    (d.folded.past.length ? foldBtn('past', 'Moved past by later work, in projects with nothing open', pastLabel(d.folded.past.filter(function (x) { return x.w; }).length, d.folded.past.filter(function (x) { return x.s; }).length)) +
      foldRows('past', pastHtml(d.folded.past.map(function (x) { x.where = true; return x; }))) : ''));
  var listedUnits = {};
  order.forEach(function (k) { listedUnits[k] = 1; });
  var listedSessions = {};
  if (d.groups.outside) d.groups.outside.list.forEach(function (r) { if (r.s) listedSessions[r.s.unit] = 1; });
  var quietProjects = (M.sidebar.projects || []).filter(function (k) { return !listedUnits[k] && !M.units[k].parent; }).length;
  var otherSessions = (M.sidebar.loose || []).filter(function (k) { return !listedSessions[k]; }).length;
  html.push('<p class="lastline">' + WB.plural(quietProjects, 'other project') + ' and ' + WB.plural(otherSessions, 'session') + ' outside a project have nothing for you, so they aren’t listed. Projects and Outside, in the rail, list them all.</p></div>');
  return html.join('');
}

WB.page('needs', {
  title: 'Needs you',
  enter: function () { HOLD.groups.reset = true; Object.keys(HOLD.rows).forEach(function (k) { HOLD.rows[k].reset = true; }); },
  render: render
});
WB.on('data-row', function (el) {
  var k = el.getAttribute('data-row');
  OPEN = OPEN === k ? '' : k;
  try { sessionStorage.setItem('wb.needs.open', OPEN); } catch (e) {}
  WB.render();
  var b = document.querySelector('[data-row="' + k.replace(/["\\]/g, '\\$&') + '"]');
  if (b) b.focus({ preventScroll: true });
});
WB.on('data-chip', function (el) {
  CHIP = el.getAttribute('data-chip');
  try { sessionStorage.setItem('wb.needs.chip', CHIP); } catch (e) {}
  HOLD.groups.reset = true;
  WB.render();
});
WB.on('data-nfold', function (el) {
  var id = el.getAttribute('data-nfold');
  FOLDS[id] = !FOLDS[id];
  WB.store('wb.needs.folds', JSON.stringify(FOLDS));
  WB.render();
});
})();
