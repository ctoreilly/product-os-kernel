// Processes: a tracker. Each process is a tile tinted by
// its most urgent state, with its stages grouped into phase columns and each run a card in the column where it
// is, so two runs of one process sit side by side. A run stopped at a gate or with a failed stage comes first,
// then the rest, running first and then by next run. Done for now on a failed run's item moves the run to the
// foot of the page until it runs again. Picking a run opens its last run in place: the stages listed
// inside each phase, what failed and what that meant for the rest, what to do, when it runs next, and the runs
// where a stage failed, each of which can be shown stage by stage. #/processes/<run> opens that run.
// The phase lists come from the runs reader (sources/runs.py, `phases`); this file keeps its own styles,
// every colour a token from index.html's :root.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc;
var OPEN = sessionStorage.getItem('wb.processes.open') || '';
var PAST = {};          // run key -> the date of a past run shown in place of the last run
var SCROLL_TO = '';
var DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

// ------------------------------------------------------------ this page's own styles (tokens only)
(function css() {
  if (document.getElementById('wb-processes-css')) return;
  var s = document.createElement('style');
  s.id = 'wb-processes-css';
  s.textContent = [
    '.pr-groups { display: flex; flex-direction: column; gap: 22px; }',
    '.pr-group { display: flex; flex-direction: column; gap: 10px; }',
    '.pr-ghead { display: flex; flex-wrap: wrap; gap: 2px 10px; align-items: baseline; padding: 6px 4px 0; }',
    '.pr-ghead h2 { font-size: 16.5px; }',
    '.pr-ghead .gmeta { font-weight: 600; }',
    '.pr-tile { gap: 4px; }',
    '.pr-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 4px 14px; padding: 2px 12px 6px; }',
    '.pr-name { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; min-width: 0; }',
    '.pr-name h3 { font-size: 17px; }',
    '.pr-name h3 a { color: var(--text); text-decoration: none; }',
    '.pr-name h3 a:hover { text-decoration: underline; }',
    '.pr-sched { font-size: 12.5px; color: var(--label); }',
    '.pr-right { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 14px; }',
    '.pr-many { font-size: 12.5px; font-weight: 600; color: var(--text-2); }',
    '.pr-colwrap { padding: 4px 4px 6px; }',
    '.pr-cols { display: grid; gap: 8px; align-items: stretch; }',
    '@media (max-width: 860px) { .pr-cols { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; } }',
    '@media (max-width: 560px) { .pr-cols { grid-template-columns: minmax(0, 1fr) !important; } }',
    '.pr-col { display: flex; flex-direction: column; gap: 8px; min-width: 0; padding: 10px; border-radius: 12px; background: var(--col-bg); border: 1px solid var(--edge); }',
    '.pr-col.c-fail { background: var(--fail-block); border-color: var(--fail-edge); }',
    '.pr-chead { display: flex; flex-direction: column; gap: 1px; }',
    '.pr-cname { font-size: 12.5px; font-weight: 700; color: var(--text); }',
    '.pr-csub { font-size: 11.5px; color: var(--label); }',
    '.pr-none { font-size: 12px; color: var(--label); }',
    '.pr-gate { font-size: 11px; font-weight: 700; color: var(--label); border-top: 1px dashed var(--control-edge); padding-top: 6px; margin-top: auto; }',
    '.pr-gate.hot { color: var(--wait-text); }',
    '.pr-card { display: flex; flex-direction: column; gap: 4px; width: 100%; padding: 9px 10px; border-radius: 10px; background: var(--control); border: 1px solid var(--control-edge); color: var(--text); text-align: left; font: inherit; }',
    '.pr-card.t-wait { background: var(--wait-block); border-color: var(--wait-edge); }',
    '.pr-card.t-work { background: var(--work-block); border-color: var(--work-edge); }',
    '.pr-card.t-fail { background: var(--fail-block); border-color: var(--fail-edge); }',
    '.pr-card:hover { box-shadow: inset 0 0 0 1px var(--label); }',
    '.pr-card.open { box-shadow: inset 0 0 0 1px var(--text-2); }',
    '.pr-card-top { display: flex; gap: 6px; align-items: center; }',
    '.pr-card-top span:last-child { font-size: 13px; font-weight: 600; line-height: 1.3; }',
    '.pr-card-where { font-size: 12px; line-height: 1.4; color: var(--text-2); }',
    '.pr-stages { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 5px; }',
    '.pr-st { display: grid; grid-template-columns: 14px minmax(0, 1fr); gap: 6px; align-items: start; font-size: 12px; line-height: 1.4; color: var(--text-2); }',
    '.pr-st .ic { display: flex; padding-top: 1px; }',
    '.pr-st.failed { color: var(--fail-text); font-weight: 700; }',
    '.pr-st.running { color: var(--work-text); font-weight: 600; }',
    '.pr-st.gate { color: var(--wait-text); font-weight: 600; }',
    '.pr-st.waiting, .pr-st.skipped { color: var(--label); }',
    '.pr-st .note { display: block; font-size: 11.5px; font-weight: 400; color: var(--label); }',
    '.pr-st.joined { color: var(--label); font-style: italic; }',
    '.pr-open { margin: 4px 4px 8px; }',
    '.pr-lastline { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 13px; color: var(--label); }',
    '.pr-lastline b { color: var(--text-2); font-weight: 600; }',
    '.pr-inset { display: flex; flex-direction: column; gap: 6px; padding: 12px 14px; border-radius: 10px; background: var(--inset); border: 1px solid var(--edge); }',
    '.pr-inset p { margin: 0; font-size: 14px; line-height: 1.5; color: var(--text-2); }',
    '.pr-inset .ask-q { font-size: 16px; color: var(--text); }',
    '.pr-hist { display: flex; flex-direction: column; gap: 6px; }',
    '.pr-hrow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; align-items: center; padding: 10px 12px; border-radius: 10px; background: var(--control); }',
    '.pr-hrow.on { box-shadow: inset 0 0 0 1px var(--text-2); }',
    '.pr-hrow div { display: flex; flex-direction: column; gap: 3px; min-width: 0; font-size: 13.5px; line-height: 1.45; color: var(--text-2); }',
    '.pr-hrow b { color: var(--fail-text); font-weight: 700; }',
    '.pr-hrow .small b { color: var(--text-2); font-weight: 600; }',
    '.pr-pasthead { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 14px; padding: 10px 12px; border-radius: 10px; background: var(--control); font-size: 13.5px; color: var(--text-2); }',
    '.pr-pasthead b { color: var(--text); }'
  ].join('\n');
  document.head.appendChild(s);
})();

// ------------------------------------------------------------ marks this page needs beyond WB.SVG
var GATE = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none"><rect x="1.5" y="1.5" width="11" height="11" rx="3" style="fill:var(--wait)"/><path d="M5 4.2v5.6M9 4.2v5.6" style="stroke:var(--on-pill)" stroke-width="1.6" stroke-linecap="round"/></svg>';
var CLOCK = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="5.4" style="stroke:var(--label)" stroke-width="1.5"/><path d="M7 4.3V7l1.9 1.3" style="stroke:var(--label)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var SKIP = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="4.5" style="stroke:var(--quiet-mark)" stroke-width="1.5" stroke-dasharray="2 2"/></svg>';

// ------------------------------------------------------------ words
function lc(t) { return t ? t.charAt(0).toLowerCase() + t.slice(1) : ''; }
function uc(t) { return t ? t.charAt(0).toUpperCase() + t.slice(1) : ''; }
function stop(t) { return String(t || '').replace(/([^.!?])$/, '$1.'); }
function short(label) { return String(label || '').split(':')[0]; }
function dayStart(d) { return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); }
function nextWhen(ts) {
  var d = new Date(ts), days = Math.round((dayStart(d) - dayStart(new Date())) / 864e5);
  if (days === 0) return 'next today ' + WB.hm(d);
  if (days === 1) return 'next tomorrow ' + WB.hm(d);
  if (days > 1 && days < 7) return 'next ' + DAYS[d.getDay()] + ' ' + WB.hm(d);
  return 'next ' + d.getDate() + ' ' + MONTHS[d.getMonth()];
}
function dateOf(h) { return new Date(h + 'T12:00:00').getTime(); }
function span(l) {
  if (!l || !l.started) return '';
  var a = new Date(l.started);
  // A start read from a date alone (the pipeline's gate) sits at midnight to the millisecond: show the day, not a made-up 00:00.
  if (!l.finished) return WB.day(l.started) + (a.getTime() === dayStart(a) ? '' : ', ' + WB.hm(a));
  var b = new Date(l.finished);
  return WB.day(l.started) + ', ' + WB.hm(a) + ' to ' + (dayStart(a) === dayStart(b) ? '' : WB.day(l.finished) + ' ') + WB.hm(b);
}

// ------------------------------------------------------------ one run: where it is and whether it needs the owner
function phasesOf(r) {
  var ph = (r.phases || []).filter(function (p) { return p && (p.stages || []).length; });
  if (ph.length) return ph;
  return [{ name: 'Stages', stages: ((r.last || {}).stages || []).map(function (s) { return s.id; }), starts: null, gate: null }];
}
function phaseOf(r, id) {
  var ph = phasesOf(r);
  for (var i = 0; i < ph.length; i++) if (ph[i].stages.indexOf(id) >= 0) return i;
  return ph.length - 1;
}
// Stage numbers show where the run numbers its own stages; elsewhere a position.
function numbered(stages) { return stages.length > 0 && stages.every(function (s) { return /^\d+[a-z]?$/.test(s.id); }); }
function ref(stages, s) {
  if (!s) return '';
  if (numbered(stages)) return 'Stage ' + s.id;
  return 'Step ' + (stages.indexOf(s) + 1) + ' of ' + stages.length;
}
// The item the model raised for this run's last run (model.py: run:<key>@<started>), if any.
function itemOf(r) {
  var M = WB.M, l = r.last || {}, started = l.started || (r.gate && r.gate.since) || 0;
  return M.waitById['run:' + r.key + '@' + started] || null;
}
function stateOf(r, past) {
  var l = past ? { started: dateOf(past.date), finished: null, outcome: past.outcome === 'ok' ? 'ok' : past.partial || past.outcome === 'partial' ? 'partial' : 'failed', stages: past.stages || [], failedStage: past.failedStage }
    : (r.last || null);
  var w = past ? null : itemOf(r);
  var st = { r: r, l: l, w: w, past: past || null, cleared: !!(w && w.cleared), stages: (l && l.stages) || [] };
  var o = l && l.outcome;
  if (!l) st.kind = 'none';
  else if (r.gate && o === 'waiting' && !past) st.kind = 'gate';
  else if (o === 'running') st.kind = r.stalled ? 'stalled' : 'running';
  else if (o === 'stopped') st.kind = 'stopped';
  else if (o === 'failed') st.kind = 'failed';
  else if (o === 'partial') st.kind = (l.failedStage || st.stages.some(function (s) { return s.outcome === 'failed'; })) ? 'failed' : 'partial';
  else if (o === 'waiting') st.kind = 'held';
  else if (o === 'skipped') st.kind = 'skipped';
  else st.kind = 'ok';
  st.problem = ['gate', 'stalled', 'stopped', 'failed'].indexOf(st.kind) >= 0;
  st.needs = st.problem && !st.cleared && !past;
  st.tone = st.needs ? (st.kind === 'gate' ? 'wait' : 'fail') : (st.kind === 'running' && !past ? 'work' : '');
  // Where the run sits: the stage that failed, else the gate, else the stage running, else the first still to
  // come; a finished run sits where its last stage ran.
  var s = st.stages, find = function (f) { for (var i = 0; i < s.length; i++) if (f(s[i])) return s[i]; return null; };
  var at = find(function (x) { return x.outcome === 'failed'; }) || find(function (x) { return x.atGate; }) ||
    find(function (x) { return x.outcome === 'running'; }) || find(function (x) { return x.outcome === 'waiting'; });
  if (!at && st.kind !== 'skipped') for (var i = s.length - 1; i >= 0; i--) if (s[i].outcome === 'ok') { at = s[i]; break; }
  st.at = at;
  st.phase = at ? phaseOf(r, at.id) : 0;
  return st;
}
function iconOf(st) {
  return { gate: GATE, failed: WB.SVG.failed, stopped: WB.SVG.failed, stalled: WB.SVG.stalled, running: WB.SVG.working,
    held: CLOCK, ok: WB.SVG.finished, partial: WB.SVG.finished, skipped: SKIP, none: CLOCK }[st.kind] || CLOCK;
}
function doneCount(st) { return st.stages.filter(function (s) { return s.outcome === 'ok'; }).length; }
function untilOf(st) {
  var w = st.stages.filter(function (s) { return s.outcome === 'waiting'; })[0], m = w && /until (.+?)\.?$/i.exec(w.note || '');
  return m ? ' until ' + m[1] : '';
}
// The card's one line: where the run is.
function whereWords(st) {
  var s = st.stages, n = s.length, at = st.at, r = ref(s, at);
  switch (st.kind) {
    case 'none': return 'No run read yet';
    case 'skipped': return 'Didn’t start';
    case 'gate': return r + ': ' + short(at.label) + ', waiting on you';
    case 'failed':
      var ran = s.filter(function (x) { return x.outcome === 'ok' || x.outcome === 'failed'; }).length;
      return ran === n ? 'All ' + n + ' ran; ' + lc(r) + ' failed' : r + ' failed; ' + (st.l.outcome === 'partial' ? 'the run carried on' : 'nothing after it ran');
    case 'stopped': return 'Stopped at ' + lc(r) + ': ' + short(at && at.label);
    case 'running': case 'stalled': return n === 1 ? (at ? at.label : 'Running') : (numbered(s) ? r + ' running: ' + at.label : r + ' running: ' + short(at.label));
    case 'held': return doneCount(st) + ' of ' + n + ' done; the rest waits' + untilOf(st);
    case 'partial': return 'Finished with work left';
    default: return n === 1 ? 'Finished' : 'All ' + n + ' finished';
  }
}
// The run's name on its card: the pipeline's feature, else the day it ran.
function cardName(st) {
  if (st.past) return WB.day(st.l.started) + ' run';
  if (st.r.runName) return st.r.runName;
  if (!st.l || !st.l.started) return 'Next run';
  return WB.day(st.l.started) + ' ' + (st.r.cardWord || 'run');
}

// ------------------------------------------------------------ a run's row (picking it opens the run in place)
function statusLine(st) {
  var L = WB.rows.line, r = st.r, l = st.l, at = st.at, s = st.stages;
  switch (st.kind) {
    case 'gate':
      return L('Waiting at gate ' + r.gate.number + ' for you', 'var(--wait-text)', 'At its ' + lc(r.gate.name) + ' for ' + WB.plural(WB.days(r.gate.since), 'day') + '.');
    case 'failed':
      var nf = s.filter(function (x) { return x.outcome === 'failed'; }).length;
      var first = at && /^([^;.]+)/.exec(at.note || '');
      return L(WB.plural(nf, 'stage') + ' failed, ' + (l.outcome === 'partial' ? 'run went on' : 'run stopped'), 'var(--fail-text)',
        WB.day(l.started) + '. ' + ref(s, at) + ', ' + lc(at ? at.label : '') + (first ? ': ' + stop(lc(first[1])) : '.'));
    case 'stopped': return L('Stopped before it finished', 'var(--fail-text)', WB.day(l.started) + '. ' + stop(whereWords(st)));
    case 'stalled': return L('Stalled', 'var(--fail-text)', 'Running for ' + WB.dur(Date.now() - l.started) + ', more than twice its usual length. ' + stop(whereWords(st)));
    case 'running': return L('Running now', 'var(--work-text)', stop(whereWords(st)) + ' For ' + WB.dur(Date.now() - l.started) + '.');
    case 'held': return L('In progress', 'var(--work-text)', WB.day(l.started) + '. ' + stop(whereWords(st)));
    case 'skipped': return L('Didn’t start', 'var(--label)', WB.day(l.started) + '. ' + (l.meant || ''));
    case 'partial': return L('Finished with work left', 'var(--label)', span(l) + '. ' + (l.meant || ''));
    case 'none': return L('No run yet', 'var(--label)', r.schedule || '');
    default: return L('Last run finished', 'var(--label)', span(l) + (s.length > 1 ? ', all ' + s.length + ' stages.' : '.'));
  }
}
function whenOf(st) {
  var r = st.r;
  if (st.kind === 'gate') return 'since ' + WB.short(r.gate.since);
  if (st.kind === 'running' || st.kind === 'stalled') return 'since ' + WB.hm(new Date(st.l.started));
  if (r.next) return nextWhen(r.next);
  return st.l ? WB.short(st.l.finished || st.l.started) : '';
}
function rowHtml(st) {
  var r = st.r, open = OPEN === r.key, lines = [statusLine(st)];
  if (st.w && !st.cleared) lines.push(WB.rows.askLine(st.w, { stale: true }));
  if (st.cleared) lines.push(WB.rows.line('Done for now', 'var(--label)', 'Moved to the foot of this page until it runs again.'));
  var state = st.needs ? (st.kind === 'gate' ? 'waiting on you at a gate' : 'a stage failed') : st.kind === 'running' ? 'running now' : 'nothing for you';
  return '<div class="nrw" data-k="prw:' + esc(r.key) + '"><button type="button" class="nrow' + (open ? ' open' : '') + (st.needs || st.kind === 'running' ? '' : ' quiet') +
    '" data-prun="' + esc(r.key) + '" data-k="prow:' + esc(r.key) + '" data-a="1" aria-expanded="' + open + '"' + (open ? ' aria-controls="pro-' + esc(r.key.replace(/[^a-zA-Z0-9]/g, '')) + '"' : '') + '>' +
    '<span class="ric">' + iconOf(st) + '</span><span class="rtitle">' + esc(r.name) + '<span class="sr">, ' + state + '</span></span>' +
    '<span class="rwhen">' + esc(whenOf(st)) + '</span><span></span><span class="rlines">' + lines.join('') + '</span></button></div>';
}

// ------------------------------------------------------------ the phase columns, each run a card in its column
// prev: the stage listed just above it; a note the stage above already gave isn't repeated.
function stageLine(s, all, prev) {
  var cls = s.atGate ? 'gate' : s.outcome === 'unknown' ? 'skipped' : s.outcome, ic = { ok: WB.SVG.finished, failed: WB.SVG.failed, running: WB.SVG.workingSm, skipped: SKIP }[s.outcome] || (s.atGate ? GATE : WB.SVG.quiet);
  var num = numbered(all) ? s.id : String(all.indexOf(s) + 1);
  var repeat = prev && prev.outcome === s.outcome && prev.note === s.note;
  var note = s.note && !repeat && !(s.outcome === 'waiting' && s.note === 'Not started.') ? '<span class="note">' + esc(s.note) + '</span>' : '';
  return '<li class="pr-st ' + esc(cls) + '"><span class="ic">' + ic + '</span><span>' + esc(num + ' ' + s.label) + note + '</span></li>';
}
function cardHtml(st, procKey) {
  var cls = st.cleared ? '' : WB.tint(st.tone), open = OPEN === st.r.key && !st.past;
  var label = esc(cardName(st)) + ', ' + esc(whereWords(st));
  return '<button type="button" class="pr-card' + cls + (open ? ' open' : '') + '" data-k="pcard:' + esc(st.r.key) + (st.past ? ':past' : '') + '"' +
    (st.past ? ' data-ppast-back="' + esc(st.r.key) + '"' : ' data-prun="' + esc(st.r.key) + '"') + ' aria-label="' + label + '">' +
    '<span class="pr-card-top">' + iconOf(st) + '<span>' + esc(cardName(st)) + '</span></span><span class="pr-card-where">' + esc(whereWords(st)) + '</span></button>';
}
// sts: the runs to draw as cards; lineFor: the run whose stages are listed in each column, or null.
function columns(procKey, phases, sts, lineFor) {
  var cols = phases.map(function (p, i) {
    var here = sts.filter(function (st) { return st.phase === i; });
    var fail = here.some(function (st) { return st.problem && st.kind !== 'gate' && (st.needs || st.past); });
    var gateHot = p.gate && here.some(function (st) { return st.kind === 'gate' && st.needs; });
    var n = p.stages.length, sub = WB.plural(n, 'stage') + (p.starts ? ', starts ' + p.starts : '');
    var lines = '';
    if (lineFor) {
      var all = lineFor.stages, mine = all.filter(function (s) { return phaseOf(lineFor.r, s.id) === i; });
      var missing = p.stages.filter(function (id) { return !all.some(function (s) { return s.id === id; }); }).length;
      lines = '<ul class="pr-stages" aria-label="' + esc(p.name) + ', stage by stage">' + mine.map(function (s, k) { return stageLine(s, all, mine[k - 1]); }).join('') +
        (missing && all.length ? '<li class="pr-st joined"><span class="ic"></span><span>' + (missing === 1 ? '1 stage joined the run after this one' : missing + ' stages joined the run after this one') + '</span></li>' : '') + '</ul>';
    }
    var cards = here.map(function (st) { return cardHtml(st, procKey); }).join('');
    return '<div class="pr-col' + (fail ? ' c-fail' : '') + '" data-k="pcol:' + esc(procKey) + ':' + i + '"><div class="pr-chead"><span class="pr-cname">' + esc(p.name) + '</span><span class="pr-csub">' + esc(sub) + '</span></div>' +
      lines + cards + (cards || lines ? '' : '<span class="pr-none">No run here</span>') +
      (p.gate ? '<span class="pr-gate' + (gateHot ? ' hot' : '') + '">' + esc(p.gate) + '</span>' : '') + '</div>';
  });
  return '<div class="pr-cols" style="grid-template-columns:repeat(' + phases.length + ',minmax(0,1fr))" data-k="pcols:' + esc(procKey) + '">' + cols.join('') + '</div>';
}

// ------------------------------------------------------------ the open run
function headOf(st) {
  var at = st.at, s = st.stages, r = st.r, l = st.l;
  switch (st.kind) {
    case 'gate': return stop(r.gate.words);
    case 'failed': return ref(s, at) + ', ' + lc(at.label) + ', failed' + (st.past ? ' on ' + WB.longDate(l.started) : '') + '.';
    case 'stopped': return 'Stopped at ' + lc(ref(s, at)) + ', ' + lc(at ? at.label : '') + '.';
    case 'stalled': return 'Running for ' + WB.dur(Date.now() - l.started) + ', more than twice its usual length.';
    case 'running': return stop(whereWords(st));
    case 'held': return stop(whereWords(st));
    case 'skipped': return 'The ' + WB.longDate(l.started) + ' run didn’t start.';
    case 'none': return 'The board hasn’t read a run of this yet.';
    case 'partial': return 'Finished with work left.';
    default: return s.length > 1 ? 'All ' + s.length + ' stages finished.' : 'Finished.';
  }
}
function detailOf(st) {
  var at = st.at, l = st.l, out = [];
  if (st.kind === 'failed' || st.kind === 'stopped') {
    // The stage's own note says what failed and what that meant for the rest; the run's summary only fills in without one.
    var meant = at && at.note ? at.note : (st.past ? st.past.note : l.meant);
    if (meant) out.push(meant);
  } else if (st.kind === 'ok' && l.started) out.push('From ' + span(l).replace(/^[^,]+, /, '') + ' on ' + WB.longDate(l.started) + '.');
  else if (st.kind === 'partial' || st.kind === 'skipped') { if (l.meant) out.push(l.meant); }
  return out.map(stop).join(' ');
}
function stepBox(st) {
  var r = st.r, l = st.l || {};
  if (st.past) return st.past.step ? '<div class="pr-inset" data-k="pstep"><span class="lbl">The step it asked of you then</span><p>' + esc(st.past.step) + '</p></div>' : '';
  if (st.w && st.cleared) return '<div class="pr-inset" data-k="pstep"><span class="lbl">Done for now</span><p>' + esc(stop(WB.subject(st.w))) + '</p>' +
    '<p class="small">You marked this done for now, so the run sits at the foot of this page. It moves back up when it runs again and the new run needs you.</p></div>';
  if (st.w) {
    var stale = st.w.stale ? '<span class="ln-sum warn">Waiting ' + WB.days(st.w.since) + ' days</span>' : '';
    return '<div class="pr-inset" data-k="pstep"><span class="lbl" style="color:' + WB.KIND_FG.step + '">Your step</span><p class="ask-q">' + esc(WB.subject(st.w)) + '</p>' + stale +
      '<div class="btns">' + WB.doneBtn(st.w) + '</div></div>';
  }
  if (st.needs && l.step) return '<div class="pr-inset" data-k="pstep"><span class="lbl" style="color:' + WB.KIND_FG.step + '">Your step</span><p class="ask-q">' + esc(l.step) + '</p></div>';
  var why = l.step || (st.kind === 'running' ? 'The run is going; the board shows each stage as it finishes.' : st.kind === 'held' ? 'The rest of the run starts on its own.' :
    st.kind === 'none' ? 'Nothing has run yet.' : 'The last run needs nothing from you.');
  return '<div class="pr-inset" data-k="pstep"><span class="lbl">Nothing waits on you</span><p>' + esc(stop(why)) + '</p></div>';
}
function failedRuns(r) { return (r.history || []).filter(function (h) { return h.outcome !== 'ok'; }); }
function histHtml(r) {
  var hs = failedRuns(r);
  if (!hs.length) return '<span>None in the runs the board can read</span>';
  return '<div class="pr-hist">' + hs.map(function (h) {
    var on = PAST[r.key] === h.date, f = h.failedStage, title;
    if (f && (h.stages || []).length) {
      var s = (h.stages || []).filter(function (x) { return x.id === f.id; })[0];
      title = (s ? ref(h.stages, s) + ', ' + lc(f.label) : f.label) + ', failed';
    } else title = h.title;
    var btn = (h.stages || []).length ? '<button type="button" class="btn sm plain" data-ppast="' + esc(r.key) + '" data-date="' + esc(h.date) + '" aria-pressed="' + on + '">' + (on ? 'Showing its stages' : 'Show its stages') + '</button>' : '';
    return '<div class="pr-hrow' + (on ? ' on' : '') + '" data-k="ph:' + esc(r.key) + ':' + esc(h.date) + '"><div><span><b>' + esc(WB.day(dateOf(h.date))) + ':</b> ' + esc(title) + '</span>' +
      (h.note ? '<span class="small">' + esc(h.note) + '</span>' : '') + (h.step ? '<span class="small"><b>Your step then:</b> ' + esc(h.step) + '</span>' : '') + '</div>' + btn + '</div>';
  }).join('') + '</div>';
}
function openHtml(proc, sts, st) {
  var r = st.r, M = WB.M, pastH = PAST[r.key] && failedRuns(r).filter(function (h) { return h.date === PAST[r.key]; })[0];
  var shown = pastH ? stateOf(r, pastH) : st;
  var parts = [];
  var lastLbl = st.kind === 'running' || st.kind === 'stalled' || st.kind === 'gate' || st.kind === 'held' ? 'This run' : 'Last run';
  parts.push('<div class="pr-lastline" data-k="pll"><span><b>' + lastLbl + '</b> ' + esc(st.l ? span(st.l) : 'none yet') + '</span><span>' + esc(stop(r.schedule || '')) + '</span></div>');
  if (pastH) parts.push('<div class="pr-pasthead" data-k="pph"><span>Showing the run of <b>' + esc(WB.longDate(dateOf(pastH.date))) + '</b>, from its incident note.</span>' +
    '<button type="button" class="btn sm plain" data-ppast-back="' + esc(r.key) + '">Back to the last run</button></div>');
  parts.push(columns(proc.key, proc.phases, pastH ? [shown] : sts, shown.l ? shown : null));
  parts.push('<p class="ask-q" data-k="phd">' + esc(headOf(shown)) + '</p>');
  var det = detailOf(shown);
  if (det) parts.push('<p class="detail" data-k="pdt">' + esc(det) + '</p>');
  parts.push(stepBox(shown));
  var next = r.nextWords || (r.next ? WB.longDate(r.next, true) : (r.schedule && /hand/i.test(r.schedule) ? 'Started by hand, so no next run is set' : 'None set'));
  var btns = [];
  if (r.unit && r.unit !== r.processUnit && M.units[r.unit]) btns.push('<a class="btn sm plain" href="' + WB.unitHref(r.unit) + '">Open this run’s card</a>');
  parts.push('<div class="kv" data-k="pkv"><span>Next run</span><span>' + esc(next) + '</span><span>Earlier runs where a stage failed</span>' + histHtml(r) + '</div>');
  if (btns.length) parts.push('<div class="btns" data-k="pbt">' + btns.join('') + '</div>');
  var tint = shown.cleared ? '' : (shown.tone || (shown.past ? 'fail' : ''));
  return '<div class="nopen pr-open' + (tint ? ' t-' + tint : '') + '" role="region" id="pro-' + esc(r.key.replace(/[^a-zA-Z0-9]/g, '')) + '" aria-label="' + esc(r.name) + ', the open run" data-k="pop:' + esc(r.key) + '">' + parts.join('') + '</div>';
}

// ------------------------------------------------------------ processes: runs grouped by the process they belong to
function processes() {
  var M = WB.M, U = M.units, byKey = {}, list = [];
  (M.runs || []).forEach(function (r) {
    var k = r.process || r.key;
    if (!byKey[k]) {
      byKey[k] = { key: k, name: r.processName || r.name, unit: r.processUnit && U[r.processUnit] ? r.processUnit : (U[r.unit] ? r.unit : null), runs: [], phases: phasesOf(r), schedule: r.schedule };
      list.push(byKey[k]);
    }
    byKey[k].runs.push(r);
  });
  // A process the board holds with no run it reads still gets a tile, so every process is here.
  var covered = {};
  // A run's own card (the pipeline's run card) covers the process it sits under.
  list.forEach(function (p) {
    if (p.unit) covered[p.unit] = 1;
    p.runs.forEach(function (r) { if (r.unit) { covered[r.unit] = 1; if (U[r.unit] && U[r.unit].parent) covered[U[r.unit].parent] = 1; } });
  });
  (M.sidebar.operations || []).forEach(function (k) {
    var u = U[k];
    if (!u || covered[k] || (u.parent && covered[u.parent])) return;
    list.push({ key: 'u:' + k, name: u.name, unit: k, runs: [], phases: [], schedule: (u.ops && u.ops.schedule) || '', bare: u });
  });
  list.forEach(function (p) {
    p.sts = p.runs.map(function (r) { return stateOf(r); });
    var rank = function (st) { return st.needs ? 0 : st.kind === 'running' || st.kind === 'stalled' ? 1 : 2; };
    p.sts.sort(function (a, b) { return rank(a) - rank(b) || ((b.l && b.l.started) || 0) - ((a.l && a.l.started) || 0); });
    p.needs = p.sts.filter(function (st) { return st.needs; });
    p.running = p.sts.some(function (st) { return st.kind === 'running'; });
    p.cleared = !p.needs.length && p.sts.some(function (st) { return st.cleared && st.problem; }) && p.sts.every(function (st) { return (st.cleared && st.problem) || ['ok', 'none', 'skipped'].indexOf(st.kind) >= 0; });
    p.group = p.needs.length ? 0 : p.cleared ? 2 : 1;
    p.tint = p.needs.some(function (st) { return st.tone === 'fail'; }) ? 'fail' : p.needs.length ? 'wait' : p.running ? 'work' : '';
    p.since = Math.max.apply(null, [0].concat(p.needs.map(function (st) { return (st.w && st.w.since) || (st.r.gate && st.r.gate.since) || (st.l && (st.l.finished || st.l.started)) || 0; })));
    p.next = Math.min.apply(null, [Infinity].concat(p.runs.map(function (r) { return r.next || Infinity; })));
    p.lastRun = Math.max.apply(null, [0].concat(p.sts.map(function (st) { return (st.l && st.l.started) || 0; })));
  });
  return list;
}
function tileHtml(p) {
  var M = WB.M, u = p.unit && M.units[p.unit], n = p.phases.reduce(function (a, ph) { return a + ph.stages.length; }, 0);
  var open = p.sts.filter(function (st) { return st.r.key === OPEN; })[0];
  var head = '<div class="pr-head" data-k="phead:' + esc(p.key) + '"><div class="pr-name"><h3>' + (u ? '<a href="' + WB.unitHref(p.unit) + '">' + esc(p.name) + '</a>' : esc(p.name)) + '</h3>' +
    '<span class="pr-sched">' + esc(stop(p.schedule || '') + (n ? ' ' + WB.plural(n, 'stage') + '.' : '')) + '</span></div><div class="pr-right">' +
    (p.runs.length > 1 ? '<span class="pr-many">' + p.runs.length + ' runs at once</span>' : '') +
    (u ? '<a class="glink" href="' + WB.unitHref(p.unit) + '">' + esc(WB.CARD_WORD[u.kind] || 'Card') + '<span class="sr"> for ' + esc(u.name) + '</span>' + WB.SVG.next + '</a>' : '') + '</div></div>';
  var body = p.sts.map(rowHtml).join('');
  if (p.bare) body += '<p class="small" style="padding:4px 12px 8px">' + esc(p.bare.stands ? stop(p.bare.stands) + ' ' : '') + 'No run of this process is scheduled or recorded on this Mac, so no stages show.</p>';
  else if (open) body += openHtml(p, p.sts, open);
  else body += '<div class="pr-colwrap" data-k="pcw:' + esc(p.key) + '">' + columns(p.key, p.phases, p.sts, null) + '</div>';
  return '<section class="tile pr-tile' + WB.tint(p.tint) + '" data-k="pt:' + esc(p.key) + '" aria-label="' + esc(p.name) + '">' + head + body + '</section>';
}

// ------------------------------------------------------------ the page
function render() {
  var M = WB.M, list = processes(), runs = M.runs || [];
  var all = [].concat.apply([], list.map(function (p) { return p.sts; }));
  var gates = all.filter(function (st) { return st.needs && st.kind === 'gate'; }).length;
  var failed = all.filter(function (st) { return st.needs && st.kind !== 'gate'; }).length;
  var running = all.filter(function (st) { return st.kind === 'running'; }).length;
  var aside = all.filter(function (st) { return st.cleared && st.problem; }).length;
  var rd = (M.board && M.board.readers && M.board.readers.runs) || {};
  var stats = [];
  if (gates) stats.push('<span><b class="n-wait">' + gates + '</b> at a gate</span>');
  if (failed) stats.push('<span><b style="color:var(--fail-text)">' + failed + '</b> ' + (failed === 1 ? 'run' : 'runs') + ' with a failed stage</span>');
  if (running) stats.push('<span class="hs-work">' + WB.SVG.workingSm + '<b class="n-work">' + running + '</b> running</span>');
  if (aside) stats.push('<span><b class="n-text">' + aside + '</b> done for now</span>');
  stats.push('<span>Read at ' + esc(WB.hm(new Date(rd.at || WB.readAt()))) + '</span>');
  var html = ['<header class="head" data-k="head"><div><h1>Processes</h1><p>All ' + WB.plural(list.length, 'process', 'processes') + ' on this Mac and their ' + WB.plural(runs.length, 'run') +
    ', each run a card in the phase where it is. A run stopped at a gate or with a failed stage comes first, then the rest, running first and then by next run. Pick a run and it opens under its row, stage by stage.</p></div>' +
    '<div class="hstats">' + stats.join('') + '</div></header>'];
  if (!list.length) return html.join('') + '<p class="empty" data-k="empty">The board hasn’t read any process yet.</p>';
  var groups = [[], [], []];
  list.forEach(function (p) { groups[p.group].push(p); });
  groups[0].sort(function (a, b) { return b.since - a.since; });
  groups[1].sort(function (a, b) { return (b.running - a.running) || (a.next - b.next) || (b.lastRun - a.lastRun); });
  groups[2].sort(function (a, b) { return b.lastRun - a.lastRun; });
  var names = ['Stopped at a gate or a stage failed', groups[1].some(function (p) { return p.running; }) ? 'Running, then by next run' : 'By next run', 'Done for now, until each runs again'];
  html.push('<div class="pr-groups" data-k="groups">');
  groups.forEach(function (g, i) {
    if (!g.length) return;
    var nRuns = g.reduce(function (a, p) { return a + p.runs.length; }, 0);
    html.push('<section class="pr-group" data-k="pg:' + i + '" aria-label="' + esc(names[i]) + '"><div class="pr-ghead"><h2>' + esc(names[i]) + '</h2><span class="gmeta">' +
      WB.plural(g.length, 'process', 'processes') + (nRuns !== g.length ? ', ' + WB.plural(nRuns, 'run') : '') + '</span></div>' + g.map(tileHtml).join('') + '</section>');
  });
  html.push('</div>');
  return html.join('');
}

WB.page('processes', {
  title: 'Processes',
  wide: true,
  enter: function (arg) { if (arg) { OPEN = arg; SCROLL_TO = arg; try { sessionStorage.setItem('wb.processes.open', OPEN); } catch (e) {} } },
  render: function (arg) {
    var html = render();
    if (SCROLL_TO) {
      var k = SCROLL_TO; SCROLL_TO = '';
      setTimeout(function () { var el = document.querySelector('[data-k="prw:' + k.replace(/["\\]/g, '\\$&') + '"]'); if (el) el.scrollIntoView({ block: 'start' }); }, 0);
    }
    return html;
  }
});
function refocus(sel) { var b = document.querySelector(sel); if (b) b.focus({ preventScroll: true }); }
WB.on('data-prun', function (el) {
  var k = el.getAttribute('data-prun');
  OPEN = OPEN === k ? '' : k;
  try { sessionStorage.setItem('wb.processes.open', OPEN); } catch (e) {}
  WB.render();
  refocus('[data-k="prow:' + k.replace(/["\\]/g, '\\$&') + '"]');
});
WB.on('data-ppast', function (el) {
  var k = el.getAttribute('data-ppast'), d = el.getAttribute('data-date');
  PAST[k] = PAST[k] === d ? '' : d;
  WB.render();
  refocus(PAST[k] ? '[data-k="pph"] button' : '[data-k="prow:' + k.replace(/["\\]/g, '\\$&') + '"]');
});
WB.on('data-ppast-back', function (el) {
  var k = el.getAttribute('data-ppast-back');
  PAST[k] = '';
  WB.render();
  refocus('[data-k="prow:' + k.replace(/["\\]/g, '\\$&') + '"]');
});
})();
