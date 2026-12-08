// Find: results grouped by kind.
// Every project, process, deliverable and session whose name has the words typed, grouped by kind, newest first.
// It matches names only, never the words of an ask. Each result says where it lives and opens there:
// a project, or a session in one, on the project's card; a process on its card or on Processes; a deliverable
// open in place on Deliverables; a session outside a project open in place on Outside. Under the box, the count
// of published artifacts that reach no page (assetsUnplaced in the model).
(function () {
'use strict';
var WB = window.WB, esc = WB.esc, WEEK = 7 * 864e5;
var Q = '';
try { Q = sessionStorage.getItem('wb.find.q') || ''; } catch (e) {}

(function css() {
  if (document.getElementById('wb-css-find')) return;
  var st = document.createElement('style');
  st.id = 'wb-css-find';
  st.textContent = [
    '.fdgroups { display: flex; flex-direction: column; gap: 14px; min-width: 0; }',
    '.fdrow { display: grid; grid-template-columns: 16px minmax(0, 1fr) auto; gap: 2px 10px; align-items: center; min-height: 44px; padding: 7px 12px 8px; border-radius: 10px; color: var(--text); text-decoration: none; }',
    '.fdrow:hover { background: var(--hover); color: var(--text); }',
    '.fdname { display: flex; align-items: center; gap: 8px; min-width: 0; }',
    '.fdname > span:first-child { min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 14px; font-weight: 500; color: var(--text-2); }',
    '.fdhit { background: transparent; color: var(--text); font-weight: 700; text-decoration: underline; text-decoration-color: var(--cobalt); text-decoration-thickness: 2px; text-underline-offset: 3px; }',
    '.fdline { grid-column: 2 / 4; display: flex; flex-wrap: wrap; gap: 2px 10px; font-size: 12px; line-height: 1.45; }',
    '.fdline .st { font-weight: 600; }',
    '.fdline .wh { color: var(--label); }',
    '.fdnone { margin: 0; padding: 4px 12px 6px 38px; font-size: 13px; color: var(--label); }',
    '.mkns { flex: 0 0 auto; font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 999px; color: var(--link-hover); background: var(--here); white-space: nowrap; }',
    '.fdnote { margin: 0; font-size: 13.5px; line-height: 1.5; color: var(--text-2); }',
    '.fdnote b { color: var(--text); }',
    '.fdunplaced { padding: 10px 14px; border-radius: 10px; background: var(--inset); border: 1px solid var(--edge); }'
  ].join('\n');
  document.head.appendChild(st);
})();

// ------------------------------------------------------------ what each result is and where it opens
var STATE_FG = { wait: 'var(--wait-text)', work: 'var(--work-text)', fail: 'var(--fail-text)', unseen: 'var(--text-2)', seen: 'var(--label)', quiet: 'var(--label)' };
function ms(x) { x = +x || 0; while (x > 1e13) x /= 1000; return x; }
function unitTime(u) {
  var out = (u.outputs || []).reduce(function (m, o) { return Math.max(m, ms(o.at)); }, 0);
  return Math.max(ms(u.lastTurn), ms(u.age), out);
}
function quietFor(ts) { return ts ? (WB.days(ts) < 1 ? 'today' : WB.plural(WB.days(ts), 'day')) : 'no session yet'; }
function unitState(u) {
  var M = WB.M, n = WB.waitsOf(u).length, older = WB.waitsOf(u, { older: true }).length;
  var work = (u.sessions || []).filter(function (t) { var s = M.sessions[t]; return s && s.state === 'working'; }).length;
  var waitText = n === 1 ? 'Waiting on you' : n + ' waiting on you';
  if (work) return { text: (work === 1 ? 'Working now' : work + ' working now') + (n ? ', ' + n + ' waiting on you' : ''), tone: n ? 'wait' : 'work', icon: n ? WB.SVG.waiting : WB.SVG.working };
  if (n) return { text: waitText, tone: 'wait', icon: WB.SVG.waiting };
  if (older) return { text: WB.plural(older, 'ask') + ' waited over a week', tone: 'wait', icon: WB.SVG.waiting };
  var ts = unitTime(u);
  if (ts && Date.now() - ts < WEEK) return { text: 'Moved ' + WB.short(ts), tone: 'seen', icon: WB.SVG.finished };
  return { text: 'Quiet, ' + quietFor(ts), tone: 'quiet', icon: WB.SVG.quiet };
}
function runState(run) {
  var l = run.last || {};
  if (run.stalled) return { text: 'Stalled, running well past its usual length', tone: 'fail', icon: WB.SVG.stalled };
  if (run.gate || l.outcome === 'waiting') return { text: 'Waiting on you at a gate', tone: 'wait', icon: WB.SVG.waiting };
  if (l.outcome === 'failed') return { text: 'A stage failed', tone: 'fail', icon: WB.SVG.failed };
  if (l.outcome === 'partial') return { text: 'A stage failed, the run went on', tone: 'fail', icon: WB.SVG.failed };
  if (l.outcome === 'running') return { text: 'Running now', tone: 'work', icon: WB.SVG.working };
  return { text: l.finished || l.started ? 'Last ran ' + WB.short(l.finished || l.started) : 'Hasn’t run yet', tone: 'seen', icon: WB.SVG.finished };
}
function sessionState(s) {
  var M = WB.M, asks = (M.waits || []).filter(function (w) { return w.session === s.token && WB.counts(w); }).length;
  if (asks) return { text: asks === 1 ? 'Waiting on you' : asks + ' waiting on you', tone: 'wait', icon: WB.SVG.waiting };
  if (s.state === 'working') return { text: WB.workLabel(s), tone: 'work', icon: WB.workIcon(s) };
  if (s.state === 'stalled') return { text: 'Stalled', tone: 'fail', icon: WB.SVG.stalled };
  if (Date.now() - (s.lastTurn || 0) >= WEEK) return { text: 'Quiet, ' + quietFor(s.lastTurn), tone: 'quiet', icon: WB.SVG.quiet };
  if (s.seen === false) return { text: 'Finished, not seen', tone: 'unseen', icon: WB.SVG.finished, unseen: true };
  return { text: 'Finished, seen', tone: 'seen', icon: WB.SVG.finished };
}
var CARD_OF = { project: 'project card', operation: 'process card', deliverable: 'deliverable card' };
function gather(q) {
  var M = WB.M, U = M.units, hit = function (name) { return String(name || '').toLowerCase().indexOf(q) >= 0; };
  var groups = { project: [], process: [], deliverable: [], session: [] };
  Object.keys(U).forEach(function (k) {
    var u = U[k];
    if (u.kind === 'session' || !hit(u.name)) return;
    var st = unitState(u), r = { name: u.name, when: unitTime(u), st: st };
    if (u.kind === 'project') { r.href = WB.unitHref(k); r.where = 'Project' + (u.parent && U[u.parent] ? ', part of ' + U[u.parent].name : '') + '. Opens its card.'; groups.project.push(r); }
    else if (u.kind === 'operation') {
      var run = (M.runs || []).filter(function (x) { return x.unit === k; })[0];
      if (run) { r.st = runState(run); r.when = (run.last && (run.last.finished || run.last.started)) || r.when; }
      r.href = WB.unitHref(k); r.where = 'Process. Opens its card, with its runs.'; groups.process.push(r);
    } else if (u.kind === 'deliverable') { r.href = '#/deliverables/' + encodeURIComponent(k); r.where = 'Deliverable. Opens on Deliverables, open in place.'; groups.deliverable.push(r); }
  });
  // A run that belongs to a project rather than a process of its own is still a process: it opens on Processes.
  (M.runs || []).forEach(function (run) {
    var u = U[run.unit];
    if ((u && u.kind === 'operation') || !hit(run.name)) return;
    groups.process.push({ name: run.name, when: (run.last && (run.last.finished || run.last.started)) || 0, st: runState(run),
      href: '#/processes/' + encodeURIComponent(run.key), where: 'Process' + (u ? ' run for ' + u.name : '') + '. Opens on Processes.' });
  });
  Object.keys(M.sessions).forEach(function (t) {
    var s = M.sessions[t];
    if (!hit(s.title)) return;
    var u = U[s.unit], r = { name: s.title, when: s.state === 'working' ? (s.turnStart || s.lastTurn) : s.lastTurn, st: sessionState(s) };
    if (!u || u.kind === 'session') { r.href = '#/outside/' + encodeURIComponent(s.unit || t); r.where = 'Session outside a project. Opens on Outside, open in place.'; }
    else { r.href = WB.unitHref(u.key); r.where = 'Session in ' + u.name + '. Opens on its ' + (CARD_OF[u.kind] || 'card') + '.'; }
    groups.session.push(r);
  });
  Object.keys(groups).forEach(function (g) { groups[g].sort(function (a, b) { return (b.when || 0) - (a.when || 0); }); });
  return groups;
}
function nameHtml(name, q) {
  var i = name.toLowerCase().indexOf(q);
  if (i < 0) return esc(name);
  return esc(name.slice(0, i)) + '<mark class="fdhit">' + esc(name.slice(i, i + q.length)) + '</mark>' + esc(name.slice(i + q.length));
}
function rowHtml(r, q, i) {
  return '<a class="fdrow" href="' + esc(r.href) + '" data-k="fr:' + esc(r.href) + ':' + i + '" data-a="1"><span class="ric">' + r.st.icon + '</span>' +
    '<span class="fdname"><span>' + nameHtml(r.name, q) + '</span>' + (r.st.unseen ? '<span class="mkns">Not seen</span>' : '') + '</span>' +
    '<span class="rwhen">' + esc(WB.short(r.when)) + '</span><span></span>' +
    '<span class="fdline"><span class="st" style="color:' + STATE_FG[r.st.tone] + '">' + esc(r.st.text) + '</span><span class="wh">' + esc(r.where) + '</span></span></a>';
}

// ------------------------------------------------------------ the page
function unplacedHtml() {
  var n = WB.M.assetsUnplaced;
  if (typeof n !== 'number') return '';
  return '<p class="fdnote fdunplaced" data-k="unplaced">' + (n
    ? '<b>' + WB.plural(n, 'published artifact') + '</b> ' + (n === 1 ? 'reaches' : 'reach') + ' no page yet. The board found ' + (n === 1 ? 'it' : 'them') + ' in your artifact gallery, but nothing ties ' + (n === 1 ? 'it' : 'them') + ' to a project, process, deliverable or session, so Find can’t reach ' + (n === 1 ? 'it' : 'them') + ' by name either.'
    : 'Every published artifact the board found reaches a page.') + '</p>';
}
function render() {
  var M = WB.M, q = Q.trim().toLowerCase(), html = [];
  var nUnits = function (kind) { return Object.keys(M.units).filter(function (k) { return M.units[k].kind === kind; }).length; };
  var nProc = nUnits('operation') + (M.runs || []).filter(function (r) { var u = M.units[r.unit]; return !u || u.kind !== 'operation'; }).length;
  html.push('<header class="head" data-k="head"><div><h1>Find</h1><p>Find a project, process, deliverable or session by its name.</p></div></header>');
  html.push('<div class="search" data-k="search"><label class="sr" for="wb-find-q">Find a project, process, deliverable or session</label>' +
    '<input id="wb-find-q" type="search" autocomplete="off" spellcheck="false" placeholder="Find a project, process, deliverable or session" value="' + esc(Q) + '"></div>');
  if (!q) {
    html.push('<p class="fdnote" data-k="intro">Type part of a name. Find looks through the names of ' + WB.plural(nUnits('project'), 'project') + ', ' + WB.plural(nProc, 'process', 'processes') + ', ' +
      WB.plural(nUnits('deliverable'), 'deliverable') + ' and ' + WB.plural(Object.keys(M.sessions).length, 'session') + ', not the words of an ask.</p>');
    html.push(unplacedHtml());
    return html.join('');
  }
  var g = gather(q), total = g.project.length + g.process.length + g.deliverable.length + g.session.length;
  html.push('<p class="fdnote" data-k="intro">' + (total ? WB.plural(total, 'name') + (total === 1 ? ' matches' : ' match') + ', by kind, newest first. Each says where it lives; picking one goes there.'
    : 'No name has “' + esc(Q.trim()) + '”. Find matches names only, not the words of an ask.') + '</p>');
  html.push(unplacedHtml());
  if (!total) return html.join('');
  var KINDS = [['project', 'Projects', 'No project’s name has it.'], ['process', 'Processes', 'No process’s name has it.'],
    ['deliverable', 'Deliverables', 'No deliverable’s name has it.'], ['session', 'Sessions', 'No session’s name has it.']];
  html.push('<div class="fdgroups" data-k="groups">' + KINDS.map(function (k) {
    var list = g[k[0]];
    return '<section class="tile" data-k="fg:' + k[0] + '" aria-label="' + k[1] + '"><div class="ghead"><div class="gname"><h2 class="bucket">' + k[1] + '</h2><span class="gmeta">' + list.length + '</span></div></div>' +
      (list.length ? list.map(function (r, i) { return rowHtml(r, q, i); }).join('') : '<p class="fdnone">' + k[2] + '</p>') + '</section>';
  }).join('') + '</div>');
  return html.join('');
}

WB.page('find', {
  title: 'Find',
  enter: function () {
    setTimeout(function () { var el = document.getElementById('wb-find-q'); if (el && !Q) el.focus(); }, 30);
  },
  render: render
});
document.addEventListener('input', function (e) {
  if (!e.target || e.target.id !== 'wb-find-q') return;
  Q = e.target.value;
  try { sessionStorage.setItem('wb.find.q', Q); } catch (err) {}
  WB.render();
});
})();
