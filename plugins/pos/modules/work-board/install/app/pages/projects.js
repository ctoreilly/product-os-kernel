// Projects: a card grid.
// Every project, the ones that moved this week first as cards two across, newest first, each with where it
// stands and its sessions this week; the card holding the open row spans both columns. Sessions that finished
// with nothing for the owner fold under each card. Quiet projects follow as small tiles three across, quiet longest
// last, with quiet parts nested under their parent. A session opens in place; a project's name opens its card.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc, WEEK = 7 * 864e5;
var CHIP = sessionStorage.getItem('wb.projects.chip') || 'all';
var OPEN = sessionStorage.getItem('wb.projects.open') || '';
var FOLDS = WB.load('wb.projects.folds', {});
var HOLD = { cards: {} };
var CHIPS = [['all', 'All'], ['waiting', 'Waiting on you'], ['working', 'Working'], ['quiet', 'Quiet']];
var CHIP_DOT = { waiting: 'var(--wait)', working: 'var(--work)', quiet: 'var(--quiet-mark)' };

// ------------------------------------------------------------ what one project holds this week
function rowsOf(u) {
  var M = WB.M, now = Date.now(), rows = {}, list = [];
  function sRow(s) {
    var k = 's:' + s.token;
    if (!rows[k]) { rows[k] = { key: k, title: s.title, session: s.token, s: s, asks: [], carried: [], latest: 0 }; list.push(rows[k]); }
    return rows[k];
  }
  var week = {};
  (u.sessions || []).forEach(function (t) {
    var s = M.sessions[t];
    if (s && (s.state === 'working' || now - (s.lastTurn || 0) < WEEK)) week[t] = s;
  });
  // Asks: the ones that count, as Needs you shows them, then reports not yet asked, and anything older still
  // open in a session that moved this week. A moved-past ask still open sits under the project's newest session.
  WB.waitsOf(u, { all: true }).forEach(function (w) {
    if (WB.foldedPast(w)) return;
    var s = w.session && M.sessions[w.session];
    if (w.stale && !(s && week[s.token])) return;
    if (!s) {
      var run = w.run && M.runByKey[w.run], k = 'r:' + (w.run || w.id);
      if (!rows[k]) { rows[k] = { key: k, title: run ? run.name : u.name, run: run, unitKey: w.unit, asks: [], carried: [], latest: 0 }; list.push(rows[k]); }
      rows[k].asks.push(w); rows[k].latest = Math.max(rows[k].latest, w.since || 0);
      return;
    }
    var ns = WB.counts(w) && w.movedPast && u.newest && M.sessions[u.newest];
    if (ns && ns.token !== w.session) {
      var nr = sRow(ns);
      nr.carried.push(w);
      nr.latest = Math.max(nr.latest, ns.lastHuman || 0, ns.lastTurn || 0, ns.created || 0);
      return;
    }
    var r = sRow(s);
    r.asks.push(w);
    r.latest = Math.max(r.latest, w.since || 0);
  });
  Object.keys(week).forEach(function (t) {
    var s = week[t], r = rows['s:' + t];
    if (s.state === 'working') { r = sRow(s); r.working = true; r.latest = Math.max(r.latest, s.turnStart || s.lastTurn || 0); return; }
    if (r) return;
    r = sRow(s);
    r.latest = s.lastTurn || 0;
    if (s.seen === false && !s.movedPast && s.state === 'finished') r.unseen = true;
    else r.done = true;
  });
  var newest = function (a, b) { return (b.since || 0) - (a.since || 0); };
  list.forEach(function (r) { r.asks.sort(newest); r.carried.sort(newest); });
  list.sort(function (a, b) { return b.latest - a.latest; });
  return { open: list.filter(function (r) { return !r.done; }), done: list.filter(function (r) { return r.done; }), week: Object.keys(week).length };
}
function counting(u) { return WB.waitsOf(u).length; }
function workingIn(u) { return (u.sessions || []).filter(function (t) { var s = WB.M.sessions[t]; return s && s.state === 'working'; }).length; }
function quietAge(u) {
  var ts = u.lastTurn || u.age;
  if (!ts) return 'no session yet';
  var d = WB.days(ts);
  return d < 1 ? 'today' : WB.plural(d, 'day');
}
function passes(u) {
  if (CHIP === 'all') return true;
  if (CHIP === 'waiting') return counting(u) > 0;
  if (CHIP === 'working') return workingIn(u) > 0;
  if (CHIP === 'quiet') return !u.active;
  return true;
}

// ------------------------------------------------------------ a card for a project that moved this week
function partsHtml(u, kids) {
  var quiet = kids.filter(function (k) { return !k.active; });
  if (!quiet.length) return '';
  return '<div class="parts" data-k="parts:' + esc(u.key) + '"><span class="lbl" style="padding:2px 12px 2px">Parts, quiet for more than a week</span>' + quiet.map(function (k) {
    return '<a class="part" href="' + WB.unitHref(k.key) + '" data-k="part:' + esc(k.key) + '"><span class="ric">' + WB.SVG.quiet + '</span><span class="nm">' + esc(k.name) + '</span><span class="rwhen">' + esc(quietAge(k)) + '</span></a>';
  }).join('') + '</div>';
}
function cardHtml(u, kids) {
  var M = WB.M, d = rowsOf(u), ctx = { open: OPEN, chip: 'all', attr: 'data-prow' };
  var rows = d.open.map(function (r) { return WB.rows.html(r, { all: true, stale: true, flagHeld: true }, ctx); }).filter(Boolean);
  var holdsOpen = d.open.concat(d.done).some(function (r) { return r.key === OPEN; });
  var tint = WB.rows.tintOf(d.open);
  var nWait = counting(u), nWork = workingIn(u), stops = WB.waitsOf(u).some(function (w) { return w.stops; });
  var meta = [];
  if (nWait) meta.push(nWait + ' waiting');
  if (nWork) meta.push(nWork + ' working');
  if (stops) meta.push('stops work');
  var parent = u.parent && M.units[u.parent];
  var metaHtml = (meta.length ? '<b class="' + (nWait ? 'hot' : 'work') + '">' + esc(meta.join(', ')) + '</b>' : '<b>Nothing open</b>') +
    '<span>' + WB.plural(d.week, 'session') + ' this week</span>' + (parent ? '<span>Part of ' + esc(parent.name) + '</span>' : '');
  var fid = 'pjf:' + u.key, fopen = !!FOLDS[fid];
  var fold = d.done.length ? '<div class="gpast" data-k="pf:' + esc(u.key) + '"><button type="button" class="fold-btn" data-pfold="' + esc(fid) + '" data-k="fold:' + esc(fid) + '" aria-expanded="' + fopen + '">' +
    (fopen ? WB.SVG.chevOpen : WB.SVG.chevShut) + '<span>Finished this week, nothing for you</span><span class="fold-n">' + d.done.length + '</span></button>' +
    (fopen ? '<div class="fold-body" data-k="fb:' + esc(fid) + '">' + d.done.map(function (r) { return WB.rows.html(r, { all: true }, ctx); }).join('') + '</div>' : '') + '</div>' : '';
  return '<section class="tile pcard' + WB.tint(tint) + (holdsOpen ? ' wide' : '') + '" data-k="pc:' + esc(u.key) + '" aria-label="' + esc(u.name) + '">' +
    '<div class="ptop"><div class="ptitle"><h2><a href="' + WB.unitHref(u.key) + '">' + esc(u.name) + '</a></h2><span class="rwhen">' + esc(WB.short(u.lastTurn)) + '</span></div>' +
    '<div class="pmeta">' + metaHtml + '</div>' + (u.stands ? '<p class="pstands">' + esc(u.stands) + '</p>' : '') +
    '<div class="pbits"><span>Last moved ' + esc(WB.rel(u.lastTurn)) + '</span><a class="glink" href="' + WB.unitHref(u.key) + '">Project card<span class="sr"> for ' + esc(u.name) + '</span>' + WB.SVG.next + '</a></div></div>' +
    rows.join('') + (rows.length ? '' : '<p class="small" style="padding:4px 12px">Nothing waiting, working or unseen.</p>') + fold + partsHtml(u, kids) + '</section>';
}

// ------------------------------------------------------------ a small tile for a quiet project
function quietTile(u, note) {
  var older = WB.waitsOf(u, { older: true }).length;
  var sub = note || (older ? WB.plural(older, 'ask') + ' waited over a week' : '');
  return '<a class="qtile" href="' + WB.unitHref(u.key) + '" data-k="q:' + esc(u.key) + '" data-a="1"><span class="qtop"><span class="qname">' + WB.SVG.quiet + '<span>' + esc(u.name) + '</span></span>' +
    '<span class="age">' + esc(quietAge(u)) + '</span></span>' + (sub ? '<span class="note">' + esc(sub) + '</span>' : '') + '</a>';
}

// ------------------------------------------------------------ the page
function render() {
  var M = WB.M, U = M.units, keys = (M.sidebar.projects || []).filter(function (k) { return U[k]; });
  var all = keys.map(function (k) { return U[k]; });
  var kidsOf = function (u) { return all.filter(function (c) { return c.parent === u.key; }); };
  var tops = all.filter(function (u) { return !u.parent || !U[u.parent]; });
  var moved = all.filter(function (u) { return u.active; });
  var quiet = all.filter(function (u) { return !u.active; });
  var html = [];
  html.push('<header class="head" data-k="head"><div><h1>Projects</h1><p>All ' + all.length + ' projects. The ' + moved.length + ' that moved this week come first, newest first, each with where it stands and the sessions that worked on it this week. Pick a session and it opens under its row. A project’s name opens its card.</p></div>' +
    '<div class="hstats"><span><b class="n-text">' + moved.length + '</b> moved this week</span><span><b>' + quiet.length + '</b> quiet</span><span>Read at ' + esc(WB.hm(new Date(WB.readAt()))) + '</span></div></header>');
  var kc = { all: all.length, waiting: all.filter(function (u) { return counting(u) > 0; }).length, working: all.filter(function (u) { return workingIn(u) > 0; }).length, quiet: quiet.length };
  html.push('<div class="chips" role="group" aria-label="Show projects by what they hold" data-k="chips">' + CHIPS.map(function (ch) {
    return '<button type="button" class="chip" data-pchip="' + ch[0] + '" data-k="chip:' + ch[0] + '" aria-pressed="' + (CHIP === ch[0]) + '">' +
      (CHIP_DOT[ch[0]] ? '<span class="dot" aria-hidden="true" style="background:' + CHIP_DOT[ch[0]] + '"></span>' : '') + ch[1] + ' <span>' + kc[ch[0]] + '</span></button>';
  }).join('') + '</div>');
  // Cards: every project that moved this week (an active part gets its own card), newest first.
  var cards = moved.filter(passes).sort(function (a, b) { return (b.lastTurn || 0) - (a.lastTurn || 0); });
  var order = WB.holdOrder(HOLD.cards, cards.map(function (u) { return u.key; }));
  if (cards.length) html.push('<div class="pgrid" data-k="grid">' + order.map(function (k) { return cardHtml(U[k], kidsOf(U[k])); }).join('') + '</div>');
  // Quiet tiles: top-level quiet projects, each followed by its quiet parts; a quiet part of a project that
  // moved sits in that project's card instead, unless the Quiet filter hides the card.
  var qtiles = [];
  var byAge = function (a, b) { return (b.lastTurn || b.age || 0) - (a.lastTurn || a.age || 0); };
  tops.filter(function (u) { return !u.active; }).sort(byAge).forEach(function (u) {
    var kids = kidsOf(u).filter(function (k) { return !k.active; }).sort(byAge);
    if (passes(u)) qtiles.push(quietTile(u));
    kids.forEach(function (k) { if (passes(k)) qtiles.push(quietTile(k, 'Part of ' + u.name)); });
  });
  var inCards = 0;
  tops.filter(function (u) { return u.active; }).forEach(function (u) {
    kidsOf(u).filter(function (k) { return !k.active; }).sort(byAge).forEach(function (k) {
      if (CHIP === 'quiet') qtiles.push(quietTile(k, 'Part of ' + u.name + ', which moved this week'));
      else if (passes(u)) inCards++;
    });
  });
  if (qtiles.length) html.push('<section class="qsec" data-k="quiet" aria-label="Quiet for more than a week"><div class="qhead"><h2>Quiet for more than a week</h2><span class="gmeta">' +
    qtiles.length + ', quiet longest last' + (inCards ? '. ' + WB.plural(inCards, 'more quiet part') + ' sit' + (inCards === 1 ? 's' : '') + ' in ' + (inCards === 1 ? 'its' : 'their') + ' project’s card above' : '') + '</span></div><div class="qgrid">' + qtiles.join('') + '</div></section>');
  if (!cards.length && !qtiles.length) html.push('<p class="empty" data-k="empty">' + (tops.length ? 'No project matches this filter right now.' : 'No projects yet. Each folder in Projects/ shows here, with the sessions working on it.') + '</p>');
  html.push('<p class="lastline" data-k="last">Sessions from before this week are on each project’s card.</p>');
  return html.join('');
}

WB.page('projects', {
  title: 'Projects',
  wide: true,
  enter: function () { HOLD.cards.reset = true; },
  render: render
});
WB.on('data-prow', function (el) {
  var k = el.getAttribute('data-prow');
  OPEN = OPEN === k ? '' : k;
  try { sessionStorage.setItem('wb.projects.open', OPEN); } catch (e) {}
  WB.render();
  var b = document.querySelector('[data-prow="' + k.replace(/["\\]/g, '\\$&') + '"]');
  if (b) b.focus({ preventScroll: true });
});
WB.on('data-pchip', function (el) {
  CHIP = el.getAttribute('data-pchip');
  try { sessionStorage.setItem('wb.projects.chip', CHIP); } catch (e) {}
  HOLD.cards.reset = true;
  WB.render();
});
WB.on('data-pfold', function (el) {
  var id = el.getAttribute('data-pfold');
  FOLDS[id] = !FOLDS[id];
  WB.store('wb.projects.folds', JSON.stringify(FOLDS));
  WB.render();
});
})();
