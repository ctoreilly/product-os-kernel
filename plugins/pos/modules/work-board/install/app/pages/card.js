// The card: one column for a project and,
// the same card for a process, a deliverable and a session outside a project. Its asks come
// first, newest first, each opening in place, with the asks later work settled struck through beneath them;
// then what it's for and where it stands, what's working now, its scheduled runs, its assets with the working
// files apart beneath them, what moved this week, its parts, and its sessions, with Act here on each one
// that holds an ask. The bar across the top with the back button is the shell's, the same on every detail page.
// Styles this page adds sit in the style block below; colours come only from index.html's :root tokens.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc, WEEK = 7 * 864e5;
var OPENS = {};
try { OPENS = JSON.parse(sessionStorage.getItem('wb.card.open') || '{}'); } catch (e) {}
var FOLDS = WB.load('wb.card.folds', {});
var HOLD = {}, DEFAULT_OPEN = {};
var HOME = { project: 'projects', operation: 'processes', deliverable: 'deliverables', session: 'outside' };
var KIND_NAME = { project: 'Project', operation: 'Process', deliverable: 'Deliverable', session: 'Session outside a project' };
var SHOW_ASSETS = 8, SHOW_MOVES = 6, SHOW_SETTLED = 3;

(function style() {
  var css = [
    '.cd-sec { padding: 20px 22px; gap: 12px; }',
    '.cd-sec.cd-rows { padding: 16px 10px 10px; gap: 2px; }',
    '.cd-rows > .cd-h { padding: 0 12px 6px; }',
    '.cd-rows > .cd-note { padding: 0 12px 4px; }',
    '.cd-h { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; }',
    '.cd-h .n { font-family: Inter, system-ui, sans-serif; font-size: 13px; font-weight: 500; color: var(--label); }',
    '.cd-note { margin: 0; font-size: 13.5px; line-height: 1.5; color: var(--label); }',
    '.cd-head { align-items: flex-end; }',
    '.cd-head { flex-wrap: nowrap; }',
    '.cd-head > div:first-child { gap: 10px; flex: 1 1 auto; }',
    '.cd-head > .btns { flex: 0 0 auto; }',
    '@media (max-width: 760px) { .cd-head { flex-wrap: wrap; } }',
    '.cd-name { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; }',
    '.cd-tag { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 999px; white-space: nowrap; }',
    '.cd-tag.wait { color: var(--on-pill); background: var(--wait-pill); }',
    '.cd-tag.work { color: var(--work-text); background: var(--work-tag); padding-left: 8px; }',
    '.cd-tag.stall { color: var(--on-pill); background: var(--fail); }',
    '.metabits a { font-weight: 600; text-decoration: none; }',
    '.nrow .rtitle.cd-wrap { white-space: normal; }',
    '.cd-settled { display: flex; flex-direction: column; gap: 6px; margin: 10px 12px 2px; }',
    '.cd-settled .fold-btn { padding-left: 4px; }',
    '.cd-work { display: grid; grid-template-columns: 16px minmax(0, 1fr) auto; gap: 4px 10px; align-items: center; }',
    '.cd-work + .cd-work { border-top: 1px solid var(--work-edge); padding-top: 12px; }',
    '.cd-work .t { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 14.5px; font-weight: 600; }',
    '.cd-work .d { grid-column: 2 / 4; font-size: 13.5px; line-height: 1.5; color: var(--text-2); }',
    '.cd-work .d b { color: var(--text); font-weight: 600; }',
    '.cd-sec .subrow { margin: 0 0 4px 26px; }',
    '.cd-runs { display: flex; flex-direction: column; }',
    '.cd-run { display: flex; flex-direction: column; gap: 4px; padding: 12px 0; border-top: 1px solid var(--rule); }',
    '.cd-run:first-child { border-top: 0; padding-top: 0; }',
    '.cd-run-t { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 2px 12px; }',
    '.cd-run-t b { font-size: 15px; font-weight: 600; }',
    '.cd-run-t span { font-size: 12.5px; color: var(--label); }',
    '.cd-run p { margin: 0; font-size: 14px; line-height: 1.5; color: var(--text-2); }',
    '.cd-run p.bad { color: var(--fail-text); }',
    '.cd-run p.gate { color: var(--wait-text); }',
    '.cd-asset { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; align-items: center; padding: 10px 0; border-top: 1px solid var(--rule); }',
    '.cd-asset-t { display: flex; flex-direction: column; gap: 2px; min-width: 0; }',
    '.cd-asset-t b { font-size: 14px; font-weight: 600; overflow-wrap: anywhere; }',
    '.cd-asset-t span { font-size: 12.5px; line-height: 1.45; color: var(--label); }',
    '.cd-files { border-top: 1px solid var(--rule); margin-top: 4px; padding-top: 6px; }',
    '.cd-files .fold-btn, .cd-more .fold-btn { padding-left: 0; }',
    '.cd-files .fold-body { padding-left: 0; }',
    '.cd-sess { display: grid; grid-template-columns: 16px minmax(0, 1fr) auto auto; gap: 2px 12px; align-items: center; padding: 9px 4px; border-top: 1px solid var(--rule); }',
    '.cd-sess-b { display: flex; flex-direction: column; gap: 2px; min-width: 0; }',
    '.cd-sess-t { display: flex; gap: 8px; align-items: center; min-width: 0; }',
    '.cd-sess-t .t { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 14px; font-weight: 600; }',
    '.cd-sess.quiet .cd-sess-t .t { font-weight: 500; color: var(--text-2); }',
    '.cd-sess-s { font-size: 12.5px; line-height: 1.45; color: var(--label); }',
    '.cd-parts { display: flex; flex-direction: column; gap: 2px; margin: 0 -12px; }',
    '@media (max-width: 560px) { .cd-sess { grid-template-columns: 16px minmax(0, 1fr) auto; } .cd-sess .btn { grid-column: 2 / 4; justify-self: start; } }'
  ].join('\n');
  var el = document.createElement('style');
  el.id = 'wb-card-style';
  el.textContent = css;
  document.head.appendChild(el);
})();

// ------------------------------------------------------------ what a card holds
function sessionsOf(u) { return (u.sessions || []).map(function (t) { return WB.M.sessions[t]; }).filter(Boolean); }
function thisWeek(s) { return s.state === 'working' || Date.now() - (s.lastTurn || 0) < WEEK; }
function latestAt(s) { return Math.max(s.state === 'working' ? (s.turnStart || 0) : 0, s.lastTurn || 0, s.created || 0); }
function newestFirst(a, b) { return (b.since || 0) - (a.since || 0); }
// The sessions that hold an ask that counts, so their rows carry Act here.
function actsIn(u) {
  var out = {};
  WB.waitsOf(u).forEach(function (w) { if (w.session) out[w.session] = true; });
  return out;
}
function quietAge(u) {
  var ts = u.lastTurn || u.age;
  if (!ts) return 'no session yet';
  return WB.days(ts) < 1 ? 'today' : WB.plural(WB.days(ts), 'day') + ' ago';
}
function sumHtml(w) {
  var s = WB.checksSummary(w.checks);
  return s ? '<span class="ln-sum' + (s.tone === 'fail' ? ' fail' : '') + '">' + esc(s.text) + '</span>' : '';
}
function subjectOf(w) {
  var s = w.session && WB.M.sessions[w.session];
  if (w.kind === 'stalled' && !WB.subject(w) && s) return (s.stalled || {}).reason || 'Stopped before its turn finished';
  return WB.subject(w);
}
function foldBtn(id, open, label, n, hot) {
  return '<button type="button" class="fold-btn" data-cfold="' + esc(id) + '" data-k="cf:' + esc(id) + '" aria-expanded="' + open + '">' +
    (open ? WB.SVG.chevOpen : WB.SVG.chevShut) + '<span>' + esc(label) + '</span><span class="fold-n' + (hot ? ' hot' : '') + '">' + n + '</span></button>';
}
function h2(text, n) { return '<div class="cd-h"><h2 class="h2">' + esc(text) + '</h2>' + (n ? '<span class="n">' + esc(n) + '</span>' : '') + '</div>'; }

// ------------------------------------------------------------ the head: name, state, facts, the latest session
function headHtml(u, ss, waits) {
  var M = WB.M, week = ss.filter(thisWeek), acts = actsIn(u);
  var working = week.filter(function (s) { return s.state === 'working'; });
  var onSub = working.filter(function (s) { return WB.onWait(s); });
  var stalled = week.filter(function (s) { return s.state === 'stalled'; });
  var tags = [];
  if (waits.length) tags.push('<span class="cd-tag wait">' + waits.length + ' waiting on you</span>');
  if (working.length > onSub.length) tags.push('<span class="cd-tag work">' + WB.SVG.workingSm + 'Working now</span>');
  else if (onSub.length) tags.push('<span class="cd-tag work">' + WB.SVG.onSub + esc(WB.workLabel(onSub[0])) + '</span>');
  // A stall shows here only while it counts; one marked done for now stays on its session's row below.
  if (waits.some(function (w) { return w.kind === 'stalled'; })) tags.push('<span class="cd-tag stall">Stalled</span>');
  var facts = ['<span><b>Kind:</b> ' + esc(KIND_NAME[u.kind] || 'Work') + (u.personal ? ', personal, outside this system' : '') + '</span>'];
  if (u.stage) facts.push('<span><b>Stage:</b> ' + esc(u.stage) + '</span>');
  if (u.ops && u.ops.schedule) facts.push('<span><b>Schedule:</b> ' + esc(u.ops.schedule) + '</span>');
  var parent = u.parent && M.units[u.parent];
  if (parent) facts.push('<span><b>Part of:</b> <a href="' + WB.unitHref(parent.key) + '">' + esc(parent.name) + '</a></span>');
  facts.push('<span><b>Last moved:</b> ' + esc(u.lastTurn ? WB.rel(u.lastTurn) : quietAge(u)) + '</span>');
  if (u.kind !== 'session' && ss.length) {
    var nAct = week.filter(function (s) { return s.state !== 'working' && acts[s.token]; }).length;
    var nDone = week.length - working.length - stalled.length - week.filter(function (s) { return s.state !== 'working' && s.state !== 'stalled' && acts[s.token]; }).length;
    var parts = [];
    if (working.length) parts.push(working.length + ' working');
    if (nAct) parts.push(nAct + ' waiting on you');
    if (stalled.length) parts.push(stalled.length + ' stalled');
    if (nDone) parts.push(nDone + ' finished');
    facts.push('<span><b>Sessions:</b> ' + (week.length ? esc(week.length + ' this week: ' + parts.join(', ')) : 'none this week, ' + ss.length + ' before') + '</span>');
  }
  var newest = ss.slice().sort(function (a, b) { return latestAt(b) - latestAt(a); })[0];
  var btn = newest ? WB.openLink(newest.token, u.kind === 'session' ? 'Open session' : 'Open latest session') : '';
  return '<header class="head cd-head" data-k="head"><div><div class="cd-name"><h1>' + esc(u.name) + '</h1>' + tags.join('') + '</div>' +
    '<div class="metabits">' + facts.join('') + '</div></div>' + (btn ? '<div class="btns">' + btn + '</div>' : '') + '</header>';
}

// ------------------------------------------------------------ waiting on you: each ask a row that opens in place
function askRow(w, openKey) {
  var M = WB.M, s = w.session && M.sessions[w.session], run = w.run && M.runByKey[w.run];
  var rk = 'a:' + w.id, open = openKey === rk, subj = subjectOf(w);
  var where = s ? s.title : run ? run.name : w.teammate ? 'A teammate’s pull request' : '';
  var extra = WB.marks(w) + sumHtml(w) + (w.held ? '<span class="ln-sum">Reported, not asked</span>' : '') +
    (w.stale ? '<span class="ln-sum warn">Waiting ' + WB.days(w.since) + ' days</span>' : '');
  var fg = WB.KIND_FG[w.kind] || WB.KIND_FG.decide;
  var icon = WB.SVG[w.kind] || WB.SVG.waiting;
  var r = { key: rk, title: subj, session: s ? w.session : null, s: s || null, asks: [w], carried: [], run: run || null };
  var rid = 'op-' + rk.replace(/[^a-zA-Z0-9]/g, '');
  return '<div class="nrw" data-k="cw:' + esc(w.id) + '">' +
    '<button type="button" class="nrow' + (open ? ' open' : '') + '" data-crow="' + esc(rk) + '" data-k="crow:' + esc(w.id) + '" data-a="1" aria-expanded="' + open + '"' + (open ? ' aria-controls="' + esc(rid) + '"' : '') + '>' +
    '<span class="ric">' + icon + '</span><span class="rtitle cd-wrap">' + esc(subj) + '</span><span class="rwhen">' + esc(WB.short(w.since)) + '</span><span></span>' +
    '<span class="rlines"><span class="ln" data-w="' + esc(w.id) + '"><span class="ln-lead" style="color:' + fg + '">' + esc(WB.KIND[w.kind] || 'Waiting') + '</span>' +
    (where ? '<span class="ln-text">' + esc(where) + '</span>' : '') + extra + '</span></span></button>' +
    (open ? WB.rows.openHtml(r) : '') + '</div>';
}
function settledLine(w) {
  var M = WB.M, s = w.session && M.sessions[w.session], run = w.run && M.runByKey[w.run], mp = w.movedPast || {};
  var by = mp.by && M.sessions[mp.by];
  var why = mp.settled && mp.settledBy ? 'Settled' + (mp.at ? ' ' + WB.short(mp.at) : '') + ': ' + mp.settledBy
    : 'Moved past' + (mp.at ? ' ' + WB.short(mp.at) : '') + ' by later work' + (by ? ' in ' + by.title : '') + '.';
  var asked = s ? 'Asked ' + WB.short(w.since) + ' in ' + s.title : run ? 'Raised by ' + run.name + ', ' + WB.short(w.since) : 'Asked ' + WB.short(w.since);
  return '<div class="struck" data-k="st:' + esc(w.id) + '"><s>' + esc(subjectOf(w)) + '</s><span>' + esc(why) + '</span><span class="small">' + esc(asked) + '</span></div>';
}
function asksHtml(u) {
  var all = WB.waitsOf(u, { all: true });
  var live = all.filter(function (w) { return !WB.foldedPast(w); });
  var counting = live.filter(WB.counts).sort(newestFirst);
  var held = live.filter(function (w) { return w.held && !w.stale; }).sort(newestFirst);
  var older = live.filter(function (w) { return w.stale; }).sort(newestFirst);
  var settled = all.filter(WB.foldedPast).sort(newestFirst);
  var list = counting.concat(held, older);
  DEFAULT_OPEN[u.key] = counting.length ? 'a:' + counting[0].id : '';
  var openKey = typeof OPENS[u.key] === 'string' ? OPENS[u.key] : DEFAULT_OPEN[u.key];
  var tint = counting.some(function (w) { return w.kind === 'stalled' || w.run; }) ? 'fail' : counting.length ? 'wait' : '';
  var sub = counting.length ? (counting.length > 1 ? counting.length + ', most recent first' : '') : '';
  var html = [h2('Waiting on you', sub)];
  if (!list.length) html.push('<p class="cd-note">Nothing waiting on you.</p>');
  html.push(list.map(function (w) { return askRow(w, openKey); }).join(''));
  if (settled.length) {
    var fid = 'set:' + u.key, fopen = !!FOLDS[fid];
    html.push('<div class="cd-settled" data-k="settled"><span class="lbl">No longer waiting: settled or moved past by later work</span>' +
      settled.slice(0, SHOW_SETTLED).map(settledLine).join('') +
      (settled.length > SHOW_SETTLED ? (fopen ? settled.slice(SHOW_SETTLED).map(settledLine).join('') : '') + foldBtn(fid, fopen, fopen ? 'Show fewer' : 'More no longer waiting', fopen ? '' : settled.length - SHOW_SETTLED) : '') + '</div>');
  }
  return '<section class="tile cd-sec cd-rows' + WB.tint(tint) + '" data-k="sec:asks" aria-label="Waiting on you">' + html.join('') + '</section>';
}

// ------------------------------------------------------------ what it's for and where it stands
function aboutHtml(u, ss) {
  var f = [];
  if (u.purpose) f.push('<div class="field"><span class="lbl">' + (u.kind === 'deliverable' ? 'What it is' : 'What it’s for') + '</span><p class="for">' + esc(u.purpose) + '</p></div>');
  f.push('<div class="field"><span class="lbl">Where it stands</span><p>' + esc(u.stands || (ss.length ? 'No session has reported on this yet.' : 'No session in the Claude app has worked on this yet.')) + '</p></div>');
  if (u.kind === 'deliverable') f.push('<div class="field"><span class="lbl">Not done yet</span>' + ((u.notDone || []).length ?
    '<ul class="plain">' + u.notDone.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '<p class="for">Its sessions didn’t report anything left undone.</p>') + '</div>');
  return '<section class="tile cd-sec" data-k="sec:about" aria-label="About this ' + esc(WB.UNIT_WORD[u.kind] || 'work') + '">' + f.join('') + '</section>';
}

// ------------------------------------------------------------ working now, with each running subagent under its session
function workingHtml(u, ss) {
  var working = ss.filter(function (s) { return s.state === 'working'; }).sort(function (a, b) { return latestAt(b) - latestAt(a); });
  if (!working.length) return '';
  var rows = working.map(function (s) {
    var subs = s.subagents || [], wt = WB.rows.workText(s), lead;
    var jobs = s.jobs || [];
    if (s.onSubagent) {
      lead = 'Waiting on ' + (subs.length > 1 ? subs.length + ' subagents it started' : 'its subagent') + ', running for ' + WB.dur(Date.now() - WB.waitStart(s)) + '.';
    } else if (s.onJob) {
      lead = 'Waiting on ' + (jobs.length > 1 ? jobs.length + ' background jobs it started' : 'a background job it started') + ', running for ' + WB.dur(Date.now() - WB.waitStart(s)) + '.';
    } else lead = 'Working for ' + WB.dur(Date.now() - (s.turnStart || s.lastTurn)) + '.';
    var subRows = WB.runningRows(s, s.token);
    return '<div class="cd-work" data-k="wk:' + esc(s.token) + '" data-a="1"><span class="ric">' + WB.workIcon(s) + '</span>' +
      '<span class="t">' + esc(s.title) + '</span>' + WB.openLink(s.token, 'Open session', 'sm plain') +
      '<span class="d"><b>' + esc(lead) + '</b>' + (wt && !WB.rows.same(wt, lead) ? ' ' + esc(wt) : '') + '</span></div>' + subRows;
  }).join('');
  return '<section class="tile cd-sec t-work" data-k="sec:work" aria-label="Working now">' + h2('Working now', working.length > 1 ? String(working.length) : '') + rows + '</section>';
}

// ------------------------------------------------------------ its scheduled or gated runs, in brief; Processes holds every stage
function runsHtml(u) {
  var M = WB.M, runs = (M.runs || []).filter(function (r) { return r.unit === u.key; });
  if (!runs.length) return '';
  var tint = '';
  var rows = runs.map(function (run) {
    var L = run.last || {}, out = L.outcome, cls = '', words;
    var counted = (M.waits || []).some(function (w) { return w.run === run.key && WB.counts(w); });
    var failed = (L.failedStages && L.failedStages.length ? L.failedStages : (L.failedStage ? [L.failedStage] : [])).map(function (x) { return x.label; });
    if (run.gate) { words = run.gate.words; cls = 'gate'; if (counted && tint !== 'fail') tint = 'wait'; }
    else if (out === 'partial' || out === 'failed') {
      words = (failed.length ? failed.join(', ') + (failed.length > 1 ? ' failed.' : ' failed.') : 'A stage failed.') + (L.meant ? ' ' + L.meant : '');
      cls = 'bad'; if (counted) tint = 'fail';
    } else if (out === 'running') { words = 'Running now' + (L.started ? ', since ' + WB.hm(new Date(L.started)) : '') + '.'; if (!tint) tint = 'work'; }
    else if (out === 'ok') words = 'Every stage ran.';
    else words = L.started ? 'Outcome not read.' : 'It hasn’t run yet.';
    if (run.stalled) { words = 'Running well past its usual length. ' + words; cls = 'bad'; tint = 'fail'; }
    var next = run.nextWords || (run.next ? WB.longDate(run.next, true) : '');
    // A start read from a date alone (the pipeline's run) sits at midnight to the millisecond: show the day, not a made-up 00:00.
    var s0 = L.started ? new Date(L.started) : null;
    var dayOnly = !!s0 && s0.getTime() === new Date(s0.getFullYear(), s0.getMonth(), s0.getDate()).getTime();
    return '<div class="cd-run" data-k="run:' + esc(run.key) + '" data-a="1"><div class="cd-run-t"><b>' + esc(run.name) + '</b><span>' + esc(next ? 'Next run ' + next : (run.schedule || '')) + '</span></div>' +
      (L.started ? '<p class="small">Last run ' + esc(WB.longDate(L.started, !dayOnly)) + '</p>' : '') +
      '<p' + (cls ? ' class="' + cls + '"' : '') + '>' + esc(words) + '</p></div>';
  }).join('');
  return '<section class="tile cd-sec' + WB.tint(tint) + '" data-k="sec:runs" aria-label="Runs">' + h2(runs.length > 1 ? 'Runs' : 'Its run') +
    '<div class="cd-runs">' + rows + '</div><a class="glink" href="#/processes" data-k="runs-link">Every stage on Processes' + WB.SVG.next + '</a></section>';
}

// ------------------------------------------------------------ assets, with the working files apart beneath them
var KIND_OF_OUTPUT = { page: 'Page', pr: 'Pull request' };
function fromOutput(o) {
  return { label: o.label, kind: o.kind || KIND_OF_OUTPUT[o.type] || 'Document', at: o.at, url: o.url, session: o.session, sessionTitle: o.sessionTitle, state: o.state, archived: o.archived };
}
function openWord(kind) {
  if (kind === 'Pull request') return 'Open on GitHub';
  return 'Open ' + ({ Page: 'page', Design: 'design', Deck: 'deck', Document: 'document', Spreadsheet: 'spreadsheet' }[kind] || 'it');
}
function assetRow(a, pre) {
  var M = WB.M, meta = [a.kind || 'Document'];
  if (a.state) meta.push(a.state);
  if (a.at) meta.push('changed ' + WB.clock(a.at));
  if (a.earlier) meta.push(WB.plural(a.earlier, 'earlier version'));
  if (a.sessionTitle) meta.push('from ' + a.sessionTitle);
  var btn;
  if (a.url) btn = '<a class="btn sm plain" href="' + esc(a.url) + '" target="_blank" rel="noopener">' + esc(openWord(a.kind)) + '<span class="sr">: ' + esc(a.label) + '</span></a>';
  else if (a.session && M.sessions[a.session] && M.sessions[a.session].link) btn = WB.openLink(a.session, 'Open its session', 'sm plain');
  else btn = '<span class="small">' + (a.archived ? 'Its session is archived' : 'Its session isn’t on this Mac') + '</span>';
  return '<div class="cd-asset" data-k="' + esc(pre + ':' + (a.url || a.label + '@' + a.at)) + '"><div class="cd-asset-t"><b>' + esc(a.label) + '</b><span>' + esc(meta.join(' · ')) + '</span></div>' + btn + '</div>';
}
function assetsHtml(u) {
  var assets = u.assets || (u.outputs || []).map(fromOutput), files = u.workingFiles || [];
  var html = [h2('Assets', assets.length ? String(assets.length) : '')];
  if (!assets.length) html.push('<p class="cd-note">' + (u.kind === 'session' ? 'Nothing yet. Pages this session publishes, pull requests it opens and documents it writes for others show here.'
    : 'Nothing yet. Pages its sessions publish, pull requests they open and documents they write for others show here.') + '</p>');
  else {
    html.push('<p class="cd-note">Latest first. A page or pull request opens in the browser. A document opens the session that made it, where you read it.</p>');
    var aid = 'as:' + u.key, aopen = !!FOLDS[aid];
    html.push('<div>' + assets.slice(0, SHOW_ASSETS).map(function (a) { return assetRow(a, 'a'); }).join('') +
      (assets.length > SHOW_ASSETS ? (aopen ? assets.slice(SHOW_ASSETS).map(function (a) { return assetRow(a, 'a'); }).join('') : '') +
        '<div class="cd-more">' + foldBtn(aid, aopen, aopen ? 'Show fewer assets' : 'More assets', aopen ? '' : assets.length - SHOW_ASSETS) + '</div>' : '') + '</div>');
  }
  if (files.length) {
    var fid = 'wf:' + u.key, fopen = !!FOLDS[fid];
    html.push('<div class="cd-files" data-k="files">' + foldBtn(fid, fopen, 'Working files: briefs, check results and earlier versions', files.length) +
      (fopen ? '<div class="fold-body" data-k="files-body">' + files.map(function (a) { return assetRow(a, 'w'); }).join('') + '</div>' : '') + '</div>');
  }
  return '<section class="tile cd-sec" data-k="sec:assets" aria-label="Assets">' + html.join('') + '</section>';
}

// ------------------------------------------------------------ what moved this week
function movesHtml(u) {
  var mv = u.moves || [];
  if (!mv.length) return '';
  var mid = 'mv:' + u.key, open = !!FOLDS[mid];
  var row = function (m, i) {
    return '<div class="move" data-k="mv:' + m.at + ':' + i + '" data-a="1"><span class="w">' + esc(WB.short(m.at)) + '</span><div class="b">' +
      (m.tag === 'Decided' ? '<span class="tag decided">Decided</span>' : '') + '<span>' + esc(m.text) + '</span>' + (m.session ? '<span class="small">In session ' + esc(m.session) + '</span>' : '') + '</div></div>';
  };
  return '<section class="tile cd-sec" data-k="sec:moves" aria-label="What moved this week">' + h2('What moved this week') +
    '<p class="cd-note">' + (u.kind === 'session' ? 'Its latest report.' : 'Each session’s latest report, most recent first.') + '</p><div>' + mv.slice(0, SHOW_MOVES).map(row).join('') +
    (mv.length > SHOW_MOVES ? (open ? mv.slice(SHOW_MOVES).map(function (m, i) { return row(m, i + SHOW_MOVES); }).join('') : '') +
      '<div class="cd-more">' + foldBtn(mid, open, open ? 'Show fewer' : 'More this week', open ? '' : mv.length - SHOW_MOVES) + '</div>' : '') + '</div></section>';
}

// ------------------------------------------------------------ its parts, each opening its own card
function partsHtml(u) {
  var M = WB.M, kids = Object.keys(M.units).map(function (k) { return M.units[k]; }).filter(function (k) { return k.parent === u.key; })
    .sort(function (a, b) { return (b.lastTurn || b.age || 0) - (a.lastTurn || a.age || 0); });
  if (!kids.length) return '';
  return '<section class="tile cd-sec" data-k="sec:parts" aria-label="Parts">' + h2('Parts', String(kids.length)) + '<div class="cd-parts">' + kids.map(function (k) {
    var n = WB.waitsOf(k).length, icon = n ? WB.SVG.waiting : k.state === 'working' ? WB.SVG.working : k.active ? WB.SVG.finished : WB.SVG.quiet;
    return '<a class="part" href="' + WB.unitHref(k.key) + '" data-k="pt:' + esc(k.key) + '"><span class="ric">' + icon + '</span><span class="nm">' + esc(k.name) +
      (n ? ', ' + n + ' waiting' : '') + '</span><span class="rwhen">' + esc(k.lastTurn ? WB.short(k.lastTurn) : quietAge(k)) + '</span></a>';
  }).join('') + '</div></section>';
}

// ------------------------------------------------------------ its sessions: this week's, then the ones before
function sessRow(s, acts) {
  var act = !!acts[s.token], label, col, icon, quiet = false;
  if (s.state === 'working') { label = WB.workLabel(s); col = 'var(--work-text)'; icon = WB.workIcon(s); }
  else if (s.state === 'stalled') { label = 'Stalled: ' + ((s.stalled || {}).reason || 'stopped before its turn finished'); col = 'var(--fail-text)'; icon = WB.SVG.stalled; }
  else if (act) { label = 'Waiting on you'; col = 'var(--wait-text)'; icon = WB.SVG.waiting; }
  else if (s.state === 'quiet') { label = 'Quiet'; col = 'var(--label)'; icon = WB.SVG.quiet; quiet = true; }
  else if (s.seen === false) { label = 'Finished, not seen'; col = 'var(--text-2)'; icon = WB.SVG.finished; quiet = true; }
  else { label = 'Finished, seen'; col = 'var(--label)'; icon = WB.SVG.finished; quiet = true; }
  var when = s.state === 'working' ? 'since ' + WB.hm(new Date(s.turnStart || s.lastTurn)) : WB.short(s.lastTurn || s.created);
  return '<div class="cd-sess' + (quiet ? ' quiet' : '') + '" data-k="ss:' + esc(s.token) + '" data-a="1"><span class="ric">' + icon + '</span><span class="cd-sess-b">' +
    '<span class="cd-sess-t"><span class="t">' + esc(s.title) + '</span>' + (act ? '<span class="act">Act here</span>' : '') + '</span>' +
    '<span class="cd-sess-s"><span style="color:' + col + '">' + esc(label) + '</span>' + (s.parentTitle ? ' · started from ' + esc(s.parentTitle) : '') + '</span></span>' +
    '<span class="rwhen">' + esc(when) + '</span>' + WB.openLink(s.token, 'Open session', act ? 'sm primary' : 'sm plain') + '</div>';
}
function sessionsHtml(u, ss) {
  var acts = actsIn(u), week = ss.filter(thisWeek), before = ss.filter(function (s) { return !thisWeek(s); });
  var byLatest = function (a, b) { return latestAt(b) - latestAt(a); };
  week.sort(byLatest); before.sort(byLatest);
  var hold = HOLD[u.key] || (HOLD[u.key] = {});
  var order = WB.holdOrder(hold, week.map(function (s) { return s.token; }));
  var html = [h2('Sessions', u.kind === 'session' ? '' : (week.length ? week.length + ' this week' : 'none this week'))];
  if (!ss.length) html.push('<p class="cd-note">No session in the Claude app has worked on this yet. When one does, it shows here.</p>');
  else if (u.kind !== 'session') html.push('<p class="cd-note">Most recent first. Act here marks each session that holds one of your asks.</p>');
  html.push('<div>' + order.map(function (t) { return sessRow(WB.M.sessions[t], acts); }).join(''));
  if (before.length) {
    var fid = 'bf:' + u.key, open = !!FOLDS[fid];
    html.push('<div class="cd-more">' + foldBtn(fid, open, 'Before this week', before.length) + '</div>' + (open ? before.map(function (s) { return sessRow(s, acts); }).join('') : ''));
  }
  html.push('</div>');
  return '<section class="tile cd-sec" data-k="sec:sessions" aria-label="Sessions">' + html.join('') + '</section>';
}

// ------------------------------------------------------------ the page
function render(key) {
  var M = WB.M, u = M.units[key];
  if (!u) return '<p class="empty" data-k="gone">That item isn’t on the board any more. It may have been archived.</p>';
  var ss = sessionsOf(u), waits = WB.waitsOf(u);
  return [headHtml(u, ss, waits), asksHtml(u), aboutHtml(u, ss), workingHtml(u, ss), runsHtml(u), assetsHtml(u), movesHtml(u), partsHtml(u), sessionsHtml(u, ss)].join('');
}

WB.page('card', {
  title: 'Card',
  detail: true,
  // The rail page a card lives under, which the rail marks and the back button falls back to.
  home: function (key) { var u = WB.M && WB.M.units[key]; return u ? (HOME[u.kind] || 'projects') : 'needs'; },
  barName: function (key) { var u = WB.M && WB.M.units[key]; return u ? u.name : null; },
  enter: function (key) { if (HOLD[key]) HOLD[key].reset = true; },
  render: render
});
WB.on('data-crow', function (el) {
  var k = el.getAttribute('data-crow'), key = WB.route().arg;
  var cur = typeof OPENS[key] === 'string' ? OPENS[key] : DEFAULT_OPEN[key];
  OPENS[key] = cur === k ? '' : k;
  try { sessionStorage.setItem('wb.card.open', JSON.stringify(OPENS)); } catch (e) {}
  WB.render();
  var b = document.querySelector('[data-crow="' + k.replace(/["\\]/g, '\\$&') + '"]');
  if (b) b.focus({ preventScroll: true });
});
WB.on('data-cfold', function (el) {
  var id = el.getAttribute('data-cfold');
  FOLDS[id] = !FOLDS[id];
  WB.store('wb.card.folds', JSON.stringify(FOLDS));
  WB.render();
});
})();
