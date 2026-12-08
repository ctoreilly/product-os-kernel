// The work board's shared helpers Every page file uses these through WB.
// A page that needs a new helper keeps it in its own file.
(function () {
'use strict';
var WB = window.WB = window.WB || {};
WB.M = null;              // the model, as /api/model serves it, plus waitById and runByKey
WB.pages = {};            // name -> { title, render(arg), enter(arg), interim }
WB.handlers = [];         // [attr, fn] pairs for clicks the shell doesn't handle itself
WB.lastInput = 0;         // when the owner last clicked, typed or scrolled: a list holds still for a minute after
WB.HOLD_MS = 60000;

WB.page = function (name, def) {
  var cur = WB.pages[name];
  if (cur && !cur.interim && def.interim) return;   // a real page always wins over its interim stand-in
  WB.pages[name] = def;
};
WB.on = function (attr, fn) { WB.handlers.push([attr, fn]); };
WB.store = function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} };
WB.load = function (k, dflt) { try { var v = localStorage.getItem(k); return v == null ? dflt : JSON.parse(v); } catch (e) { return dflt; } };

// ------------------------------------------------------------ text and time
var esc = WB.esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); };
var DAYS = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'], MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
var hm = WB.hm = function (d) { return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2); };
function sameDay(a, b) { return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate(); }
WB.clock = function (ts) {
  if (!ts) return '';
  var d = new Date(ts), n = new Date(), y = new Date(n.getTime() - 864e5);
  if (sameDay(d, n)) return hm(d);
  if (sameDay(d, y)) return 'yesterday, ' + hm(d);
  if (n - d < 6 * 864e5) return DAYS[d.getDay()] + ' ' + hm(d);
  return d.getDate() + ' ' + MONTHS[d.getMonth()];
};
// The design's short form: 18:52 today, Fri 15:12 this week, 23 Nov before that.
WB.short = function (ts) {
  if (!ts) return '';
  var d = new Date(ts), n = new Date();
  if (sameDay(d, n)) return hm(d);
  if (n - d < 6 * 864e5) return DAYS[d.getDay()] + ' ' + hm(d);
  return d.getDate() + ' ' + MONTHS[d.getMonth()];
};
WB.rel = function (ts) {
  if (!ts) return '';
  var m = Math.floor((Date.now() - ts) / 60000);
  if (m < 1) return 'just now';
  if (m < 60) return m + ' min ago';
  if (m < 60 * 6) return Math.floor(m / 60) + ' h ' + (m % 60 ? (m % 60) + ' min ' : '') + 'ago';
  return WB.clock(ts);
};
WB.dur = function (ms) {
  var m = Math.max(0, Math.floor(ms / 60000));
  if (m < 1) return 'under a minute';
  if (m < 60) return m + ' min';
  return Math.floor(m / 60) + ' h' + (m % 60 ? ' ' + (m % 60) + ' min' : '');
};
WB.age = function (ts) {
  if (!ts) return '';
  var d = Math.floor((Date.now() - ts) / 864e5);
  if (d < 1) return 'today';
  if (d < 7) return DAYS[new Date(ts).getDay()];
  if (d < 60) return d + ' days';
  return Math.round(d / 30) + ' months';
};
WB.days = function (ts) { return Math.max(0, Math.floor((Date.now() - ts) / 864e5)); };
WB.longDate = function (ts, withTime) {
  var d = new Date(ts), full = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'], months = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  return full[d.getDay()] + ' ' + d.getDate() + ' ' + months[d.getMonth()] + (withTime ? ', ' + hm(d) : '');
};
WB.plural = function (n, one, many) { return n + ' ' + (n === 1 ? one : (many || one + 's')); };
WB.firstSentence = function (t) { var m = /^(.+?[.!?])(\s|$)/.exec(String(t || '')); return m ? m[1] : String(t || ''); };

// A rewritten body: paragraphs and "- " bullets, the closing question in bold.
WB.bodyHtml = function (t) {
  var blocks = String(t || '').split(/\n\s*\n/);
  return blocks.map(function (blk, bi) {
    var out = [], para = [], list = [];
    function flushP() {
      if (!para.length) return;
      var txt = para.join(' '), m = bi === blocks.length - 1 ? /^(.*[.!:])\s+([^.!?]+\?)$/.exec(txt) : null;
      if (m) out.push('<p>' + esc(m[1]) + '</p><p class="ask">' + esc(m[2]) + '</p>');
      else out.push('<p' + (bi === blocks.length - 1 && /\?$/.test(txt) ? ' class="ask"' : '') + '>' + esc(txt) + '</p>');
      para = [];
    }
    function flushL() { if (list.length) { out.push('<ul>' + list.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'); list = []; } }
    blk.split('\n').forEach(function (ln) {
      var m = /^\s*-\s+(.*)$/.exec(ln);
      if (m) { flushP(); list.push(m[1]); } else if (ln.trim()) { flushL(); para.push(ln.trim()); }
    });
    flushP(); flushL();
    return out.join('');
  }).join('');
};

// ------------------------------------------------------------ marks
// Every colour is a token in index.html's :root; marks name the token, never a colour.
WB.KIND = { decide: 'Decide', review: 'Review', step: 'Your step', stalled: 'Stalled' };
WB.KIND_FG = { decide: 'var(--wait-text)', review: 'var(--review)', step: 'var(--step)', stalled: 'var(--fail-text)', working: 'var(--work-text)', unseen: 'var(--text-2)' };
var SPIN = '<g class="wb-spin"><path d="M2.45 4.38A5.25 5.25 0 0 1 7 1.75" style="stroke:var(--work)" stroke-opacity="0.5" stroke-width="2"/><path d="M7 1.75A5.25 5.25 0 0 1 12.25 7" style="stroke:var(--work)" stroke-width="2" stroke-linecap="round"/></g>';
function railIcon(d) { return '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + d + '</svg>'; }
function spinner(size) { return '<svg aria-hidden="true" width="' + size + '" height="' + size + '" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="5.25" style="stroke:var(--work-track)" stroke-width="2"/>' + SPIN + '</svg>'; }
WB.SVG = {
  logo: '<svg aria-hidden="true" width="28" height="28" viewBox="0 0 26 26" fill="none"><rect x="1" y="1" width="24" height="24" rx="7" style="fill:var(--cobalt)"/><path d="M8 9h10M8 13h10M8 17h6" style="stroke:var(--text)" stroke-width="1.8" stroke-linecap="round"/><circle cx="19" cy="17" r="2.2" style="fill:var(--wait)"/></svg>',
  waiting: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14"><circle cx="7" cy="7" r="5" style="fill:var(--wait)"/></svg>',
  working: spinner(14),
  workingSm: spinner(13),
  // waiting on its subagent: the session's own thread is paused while its subagent, nested under it, spins
  onSub: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="5.25" style="stroke:var(--work)" stroke-width="1.8"/><path d="M5.6 4.9v4.2M8.4 4.9v4.2" style="stroke:var(--work)" stroke-width="1.6" stroke-linecap="round"/></svg>',
  finished: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2.5 7.5l3 3 6-6.5" style="stroke:var(--label)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  stalled: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14"><circle cx="7" cy="7" r="6" style="fill:var(--fail)"/><rect x="4.6" y="4.2" width="1.6" height="5.6" rx="0.5" style="fill:var(--on-pill)"/><rect x="7.8" y="4.2" width="1.6" height="5.6" rx="0.5" style="fill:var(--on-pill)"/></svg>',
  quiet: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="4.5" style="stroke:var(--quiet-mark)" stroke-width="1.5"/></svg>',
  failed: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14"><circle cx="7" cy="7" r="6" style="fill:var(--fail)"/><path d="M4.8 4.8l4.4 4.4M9.2 4.8l-4.4 4.4" style="stroke:var(--on-pill)" stroke-width="1.6" stroke-linecap="round"/></svg>',
  decide: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" style="stroke:var(--wait-text)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h6l4-6h8"/><path d="M9 12l4 6h8"/></svg>',
  review: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" style="stroke:var(--review-icon)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-6.5 10-6.5S22 12 22 12s-3.5 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  step: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" style="stroke:var(--step-icon)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg>',
  chevShut: '<svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" style="stroke:var(--label)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 2.5L8 6l-3.5 3.5"/></svg>',
  chevOpen: '<svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" style="stroke:var(--label)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 4.5L6 8l3.5-3.5"/></svg>',
  next: '<svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 2.5L8 6l-3.5 3.5"/></svg>',
  find: railIcon('<circle cx="10.5" cy="10.5" r="6.5"/><path d="M20 20l-4.8-4.8"/>'),
  needs: railIcon('<path d="M3 13l2.5-7.5h13L21 13v5.5a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/><path d="M3 13h5l1.5 2.5h5L16 13h5"/>'),
  projects: railIcon('<path d="M3.5 7A1.5 1.5 0 0 1 5 5.5h4l2 2.5h8a1.5 1.5 0 0 1 1.5 1.5V18a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 18z"/>'),
  processes: railIcon('<path d="M20 11a8 8 0 0 0-14.5-4.5L4 8"/><path d="M4 4v4h4"/><path d="M4 13a8 8 0 0 0 14.5 4.5L20 16"/><path d="M20 20v-4h-4"/>'),
  deliverables: railIcon('<path d="M14 3.5H7A1.5 1.5 0 0 0 5.5 5v14A1.5 1.5 0 0 0 7 20.5h10a1.5 1.5 0 0 0 1.5-1.5V8z"/><path d="M14 3.5V8h4.5M9 12.5h6M9 16h4"/>'),
  outside: railIcon('<path d="M4 6.5A1.5 1.5 0 0 1 5.5 5h13A1.5 1.5 0 0 1 20 6.5v9a1.5 1.5 0 0 1-1.5 1.5H9l-5 3.5z"/>'),
  pulls: railIcon('<circle cx="6.5" cy="6" r="2.5"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="18" r="2.5"/><path d="M6.5 8.5v7"/><path d="M17.5 15.5V10a3 3 0 0 0-3-3H11"/><path d="M13.5 4.5L11 7l2.5 2.5"/>'),
  key: railIcon('<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.5a2.5 2.5 0 0 1 4.8.9c0 1.6-2.4 2.1-2.4 3.6"/><path d="M12 17h.01"/>')
};

// A working session waiting on something it started: its subagent, or a background job a live process
// confirms, such as a command it left running or a run it detached. Either counts among working.
WB.onWait = function (s) { return !!(s && (s.onSubagent || s.onJob)); };
WB.workLabel = function (s) {
  if (s && s.onSubagent) return 'Waiting on its subagent';
  if (s && s.onJob) return (s.jobs || []).length > 1 ? 'Waiting on ' + s.jobs.length + ' background jobs' : 'Waiting on a background job';
  return 'Working now';
};
WB.workIcon = function (s) { return WB.onWait(s) ? WB.SVG.onSub : WB.SVG.working; };
// Each subagent, then each background job, still running under a working session, nested under its row.
WB.runningRows = function (s, key) {
  var esc = WB.esc, now = Date.now();
  function row(k, task, what, at) {
    return '<div class="subrow" data-k="' + esc(k) + '"><span class="elbow" aria-hidden="true"></span><span class="ric">' + WB.SVG.workingSm + '</span>' +
      '<span class="sub-task">' + esc(task) + '</span><span class="sub-ran">' + what + ', ' + esc(WB.dur(now - (at || now))) + '</span></div>';
  }
  return ((s && s.subagents) || []).map(function (a, i) { return row('sa:' + key + ':' + i, a.task || 'A subagent', 'Subagent', a.startedAt); }).join('') +
    ((s && s.jobs) || []).map(function (j, i) { return row('jb:' + key + ':' + i, j.task || 'A background job', j.detached ? 'Detached job' : 'Background job', j.startedAt); }).join('');
};
// When the oldest thing a waiting session waits on started, for "running for".
WB.waitStart = function (s) {
  var xs = (s.onSubagent ? s.subagents : s.jobs) || [];
  return xs.reduce(function (m, a) { return Math.min(m, a.startedAt || m); }, Date.now());
};
// The tile class for the most urgent state a tile holds: red for a stall or failure,
// orange for something waiting on the owner, teal for work running, the neutral grey otherwise.
WB.tint = function (state) { return state === 'fail' ? ' t-fail' : state === 'wait' ? ' t-wait' : state === 'work' ? ' t-work' : ''; };
// A token's value, for the few places that draw outside CSS (the tab icon's canvas).
WB.token = function (name) { try { return getComputedStyle(document.documentElement).getPropertyValue('--' + name).trim(); } catch (e) { return ''; } };

// ------------------------------------------------------------ the model
// An ask that counts: on Needs you, in the rail badge, the header and the tab title (counts.waiting).
// Moved past and settled by later work in the same project: folded at the foot of its project, not counted.
WB.foldedPast = function (w) { return !!w && (typeof w.folded === 'boolean' ? w.folded : !!(w.movedPast && (w.movedPast.settled || w.held))); };
WB.counts = function (w) { return !!w && !w.cleared && !w.stale && !w.held && !WB.foldedPast(w); };
WB.day = function (ts) { return new Date(ts).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' }).replace(',', ''); };
WB.waitsOf = function (u, opts) {
  opts = opts || {};
  return (u.waits || []).map(function (id) { return WB.M.waitById[id]; }).filter(function (w) {
    if (!w || w.cleared) return false;
    if (opts.older) return w.stale;
    if (opts.held) return w.held && !w.stale;
    if (opts.all) return true;
    return !w.stale && !w.held && !WB.foldedPast(w);
  });
};
WB.subject = function (w) { return (w.rewritten && (w.subject || w.decision)) || w.decision || w.q || ''; };
WB.unitHref = function (key) { return '#/card/' + encodeURIComponent(key); };
WB.UNIT_WORD = { project: 'project', operation: 'process', deliverable: 'deliverable', session: 'session' };
WB.CARD_WORD = { project: 'Project card', operation: 'Process card', deliverable: 'Deliverable card', session: 'Session card' };

// What the session checked before asking: "1 failed", "All 2 passed", "1 not checked", "Not checked".
WB.checksSummary = function (c) {
  if (!c) return null;
  var f = (c.failed || []).length, u = (c.unchecked || []).length, p = (c.passed || []).length;
  if (f) return { text: f + ' failed', tone: 'fail' };
  if (u) return { text: u + ' not checked', tone: 'plain' };
  if (p) return { text: p === 1 ? 'Check passed' : 'All ' + p + ' passed', tone: 'plain' };
  return { text: 'Not checked', tone: 'plain' };
};
WB.checksBox = function (c) {
  if (!c) return '';
  var f = c.failed || [], u = c.unchecked || [], p = c.passed || [], parts = [];
  if (f.length) parts.push(f.length + ' failed');
  if (u.length) parts.push(u.length + ' not checked');
  if (p.length) parts.push(p.length + ' passed');
  var head = parts.length ? 'Checked before asking: ' + parts.join(', ') : 'Checked before asking: not checked';
  var lines = f.map(function (x) { return '<span class="ck fail"><b>Failed:</b> ' + esc(x) + '</span>'; })
    .concat(u.map(function (x) { return '<span class="ck"><b>Not checked:</b> ' + esc(x) + '</span>'; }))
    .concat(p.map(function (x) { return '<span class="ck pass">' + esc(x) + '</span>'; }));
  if (!lines.length) lines.push('<span class="ck">The session’s report doesn’t say what it checked.</span>');
  return '<div class="checks"><span class="lbl">' + esc(head) + '</span>' + lines.join('') + '</div>';
};
WB.marks = function (w) {
  return (w.stops ? '<span class="mk stops">Stops work</span>' : '') + (w.quick ? '<span class="mk quick">Quick yes</span>' : '');
};

// ------------------------------------------------------------ buttons
// Open session is a plain link carrying the session's claude:// address, so it can be checked without clicking.
WB.openLink = function (token, label, cls) {
  var s = WB.M.sessions[token];
  if (!s || !s.link) return '';
  return '<a class="btn ' + (cls || 'primary') + '" href="' + esc(s.link) + '" data-session="' + esc(token) + '" aria-label="' + esc((label || 'Open session') + ': ' + s.title) + '">' + esc(label || 'Open session') + '</a>';
};
WB.outLink = function (o, cls) {
  if (!o || !o.url) return '';
  return '<a class="btn ' + (cls || 'out') + '" href="' + esc(o.url) + '" target="_blank" rel="noopener">' + esc(o.label || 'Open it') + '</a>';
};
WB.doneBtn = function (w) {
  return '<button type="button" class="btn" data-clear-wait="' + esc(w.id) + '" data-label="' + esc(WB.subject(w)) + '">Done for now</button>';
};
WB.offered = function (w) {
  var c = w.rewritten ? (w.choices || []) : (w.options || []);
  if (!c.length) return '';
  return '<p class="offered"><span>The session offered:</span> ' + c.map(esc).join(', ') + '. <span>You answer in the session.</span></p>';
};

// ------------------------------------------------------------ session rows, shared by Needs you and Projects
// A row is a session (or a run, or a teammate's pull request) with each of its asks on a line under it.
// Picking a row opens it in place under itself. ctx: { open: the open row's key, chip: the line filter }.
WB.rows = (function () {
  var WEEK = 7 * 864e5;
  function passes(w, chip) { return !chip || chip === 'all' || chip === w.kind || (chip === 'stops' && w.stops) || (chip === 'quick' && w.quick); }
  function line(lead, fg, text, extra, wid) {
    return '<span class="ln"' + (wid ? ' data-w="' + esc(wid) + '"' : '') + '><span class="ln-lead" style="color:' + fg + '">' + esc(lead) + '</span>' +
      '<span class="ln-text">' + esc(text) + '</span>' + (extra || '') + '</span>';
  }
  function sumHtml(w) {
    var sum = WB.checksSummary(w.checks);
    return sum ? '<span class="ln-sum' + (sum.tone === 'fail' ? ' fail' : '') + '">' + esc(sum.text) + '</span>' : '';
  }
  function askLine(w, opts) {
    var lead = WB.KIND[w.kind] || 'Waiting';
    var extra = WB.marks(w) + sumHtml(w);
    if (opts && opts.stale && w.stale) extra += '<span class="ln-sum warn">Waiting ' + WB.days(w.since) + ' days</span>';
    if (opts && opts.flagHeld && w.held) extra += '<span class="ln-sum">Reported, not asked</span>';
    var text = w.kind === 'stalled' && !WB.subject(w) && w.session ? ((WB.M.sessions[w.session].stalled || {}).reason || 'Stopped before its turn finished') : WB.subject(w);
    return line(lead, WB.KIND_FG[w.kind] || WB.KIND_FG.decide, text, extra, w.id);
  }
  function carriedLine(w) {
    return '<span class="ln carried" data-w="' + esc(w.id) + '"><span class="ln-lead" style="color:var(--label)">Still open from ' + esc(WB.day(w.since)) + '</span>' +
      '<span class="ln-lead" style="color:' + (WB.KIND_FG[w.kind] || WB.KIND_FG.decide) + '">' + esc(WB.KIND[w.kind] || 'Waiting') + '</span><span class="ln-text">' + esc(WB.subject(w)) + '</span>' + WB.marks(w) + sumHtml(w) + '</span>';
  }
  function workText(s) {
    if (s.plan) return 'Step ' + s.plan.n + ' of ' + s.plan.of + ': ' + s.plan.step;
    if (s.onSubagent) return s.note && !/^Running in the background/.test(s.note) ? s.note : '';
    if (s.onJob) return '';   // the job is listed under the row, with how long it has run
    return s.note || 'Working for ' + WB.dur(Date.now() - (s.turnStart || s.lastTurn));
  }
  function reportOf(s) { return s.report || WB.firstSentence(s.recap) || 'Finished its turn.'; }
  function subs(s) { return (s && s.subagents) || []; }
  function lines(r, opts, ctx) {
    var chip = ctx.chip || 'all', out = [];
    r.asks.forEach(function (w) { if (opts.all || passes(w, chip)) out.push(askLine(w, opts)); });
    if (r.working && (opts.all || chip === 'all' || chip === 'working'))
      out.push(line(WB.workLabel(r.s), WB.KIND_FG.working, workText(r.s)));
    if (r.unseen && (opts.all || chip === 'all')) out.push(line('Finished, not seen', WB.KIND_FG.unseen, reportOf(r.s)));
    if (r.done && (opts.all || chip === 'all')) out.push(line('Finished', 'var(--label)', reportOf(r.s), r.s.seen === false ? '<span class="ln-sum">Not opened</span>' : ''));
    var carried = (r.carried || []).filter(function (w) { return opts.all || passes(w, chip); }).map(carriedLine);
    if (carried.length && !out.length) out.push(line('Latest here', 'var(--label)', reportOf(r.s)));   // the newest session, carrying older asks
    return out.concat(carried);
  }
  function icon(r) {
    if (r.asks.some(function (w) { return w.kind === 'stalled'; })) return WB.SVG.stalled;
    if (r.asks.length || (r.carried || []).length) return WB.SVG.waiting;
    if (r.working) return WB.workIcon(r.s);
    if (r.quiet) return WB.SVG.quiet;
    return WB.SVG.finished;
  }
  function when(r) {
    if (r.asks.length) return WB.short(r.asks[0].since);
    if ((r.carried || []).length && !r.working) return WB.short(Math.max(r.s.lastHuman || 0, r.s.lastTurn || 0));
    if (r.working) return 'since ' + WB.hm(new Date(r.s.turnStart || r.s.lastTurn));
    return WB.short(r.s.lastTurn);
  }
  // Each subagent and background job still running under a working session, nested under its row with how long it has run.
  function subRows(r) {
    if (!r.working || !r.s) return '';
    return WB.runningRows(r.s, r.key);
  }
  function html(r, opts, ctx) {
    opts = opts || {}; ctx = ctx || {};
    var ls = lines(r, opts, ctx);
    if (!ls.length) return '';
    var waits = r.asks.length + (r.carried || []).length;
    var open = ctx.open === r.key, quiet = !waits && !r.working;
    var state = waits ? 'waiting on you' : r.working ? WB.workLabel(r.s).toLowerCase() : r.unseen ? 'finished, not seen' : 'finished';
    var where = opts.where ? '<span class="ln"><span class="ln-text" style="color:var(--label)">In ' + esc(opts.where) + '</span></span>' : '';
    return '<div class="nrw" data-k="rw:' + esc(r.key) + '">' +
      '<button type="button" class="nrow' + (open ? ' open' : '') + (quiet ? ' quiet' : '') + '" ' + (ctx.attr || 'data-row') + '="' + esc(r.key) + '" data-k="row:' + esc(r.key) + '" data-a="1" aria-expanded="' + open + '"' + (open ? ' aria-controls="op-' + esc(r.key.replace(/[^a-zA-Z0-9]/g, '')) + '"' : '') + '>' +
      '<span class="ric">' + icon(r) + '</span><span class="rtitle">' + esc(r.title) + '<span class="sr">, ' + state + '</span></span>' +
      '<span class="rwhen">' + esc(when(r)) + '</span><span></span><span class="rlines">' + ls.join('') + where + '</span></button>' +
      subRows(r) + (open ? openHtml(r) : '') + '</div>';
  }

  // ---------------------------------------------------------- the open row
  function askedLine(w) {
    if (w.teammate) return 'Opened ' + WB.short(w.since) + ' by a teammate. No session on this Mac asked this one.';
    if (!w.session) return 'Raised by the run ' + WB.short(w.since) + ', not by a session';
    // The row already names the session; say where only when another session asked it.
    return (w.kind === 'stalled' ? 'Stopped ' : w.asked === false ? 'Reported ' : 'Asked ') + WB.short(w.since) + (w.askedIn ? ' in <b>' + esc(w.askedIn) + '</b>' : '');
  }
  // Two texts that say the same thing, so the page prints it once.
  function same(a, b) { var n = function (t) { return String(t || '').toLowerCase().replace(/[\s.!?…]+$/, '').replace(/\s+/g, ' ').trim(); }; return !!a && n(a) === n(b); }
  function earlierHtml(w) {
    var e = w.earlier || [], stop = w.kind === 'stalled';
    if (!e.length) return '';
    var verb = stop ? 'Stopped ' : 'Asked ';
    var at = function (x) { return x.since ? '<span class="small">' + verb + esc(WB.short(x.since)) + '</span>' : ''; };
    if (e.every(function (x) { return same(x.q, w.q); }))   // the same ask or stop again and again: name each place once, not the words
      return '<div class="earlier"><span class="lbl">' + (stop ? 'Stopped the same way ' : 'Asked the same ') + WB.plural(e.length, 'more time') + ', counted once at the newest</span>' +
        e.map(function (x, i) { var by = String(x.by || '').replace(/;\s*counted once.*$/i, '').replace(/^(stopped|asked) too, in /i, 'In '); return '<div class="struck" data-k="ea:' + i + '">' + (by ? '<span>' + esc(by) + '</span>' : '') + at(x) + '</div>'; }).join('') + '</div>';
    return '<div class="earlier"><span class="lbl">One piece of work, counted once: ' + WB.plural(e.length, stop ? 'earlier stop' : 'earlier ask') + (stop ? '' : ' settled') + '</span>' +
      e.map(function (x, i) { return '<div class="struck" data-k="ea:' + i + '"><s>' + esc(x.q) + '</s>' + (x.by ? '<span>' + esc(x.by) + '</span>' : '') + at(x) + '</div>'; }).join('') + '</div>';
  }
  function askBlock(w, r, carried) {
    var M = WB.M, s = w.session && M.sessions[w.session];
    var subj = WB.subject(w);
    var body = w.body && !same(w.body, subj) ? '<div class="wbody">' + WB.bodyHtml(w.body) + '</div>'
      : (w.recap && !same(w.recap, subj) ? '<p class="detail">' + esc(w.recap) + '</p>' : '');
    if (w.kind === 'stalled' && s && s.stalled && s.stalled.reason && !w.body) body = same(s.stalled.reason, subj) ? '' : '<p class="detail">' + esc(s.stalled.reason.replace(/([^.!?])$/, '$1.')) + '</p>';
    if (w.stale) body += '<p class="detail">No session has moved on this for more than a week. It may be settled already; mark it done for now if so.</p>';
    if (w.held) body += '<p class="detail">The session reported that this waits on you without asking, so it stays here for its first week and joins the count on ' + esc(WB.longDate((w.since || 0) + WEEK)) + '.</p>';
    var btns = [];
    if (s && carried) btns.push(WB.openLink(w.session, 'Open where it was asked', 'plain'));
    else if (s) btns.push(WB.openLink(w.session));
    if (w.output && w.output.url) btns.push(WB.outLink(w.output, s ? 'out' : 'primary'));
    if (!s && r.unitKey) btns.push('<a class="btn plain" href="' + WB.unitHref(r.unitKey) + '">Open the run</a>');
    btns.push(WB.doneBtn(w));
    var asked = carried ? 'Still open from ' + esc(WB.day(w.since)) + '. Asked in <b>' + esc(s ? s.title : (w.askedIn || 'an earlier session')) + '</b>, and no later report answers it.' : askedLine(w);
    return '<div class="ask-block' + (carried ? ' carried' : '') + '" data-k="ab:' + esc(w.id) + '"><span class="asked">' + asked + '</span>' +
      '<p class="ask-q">' + esc(WB.subject(w)) + WB.marks(w) + '</p>' + body + WB.offered(w) + WB.checksBox(w.checks) + earlierHtml(w) +
      '<div class="btns">' + btns.join('') + '</div></div>';
  }
  function standsOf(r) {
    var M = WB.M;
    if (r.s) return reportOf(r.s) !== 'Finished its turn.' ? reportOf(r.s) : ((M.units[r.s.unit] || {}).stands || '');
    if (r.run && r.run.last) return r.run.last.step ? r.run.last.step.replace(/([^.!?])$/, '$1.') : '';
    if (r.unitKey && M.units[r.unitKey]) return M.units[r.unitKey].stands || '';
    if (r.pull && r.pull.number) return 'Open ' + WB.dur(Date.now() - (r.pull.opened || Date.now())) + ', ' + (r.pull.additions || 0) + ' lines added and ' + (r.pull.deletions || 0) + ' removed' + (r.pull.checks && r.pull.checks.state === 'fail' ? ', with a failing check: ' + (r.pull.checks.failed || []).join(', ') : '') + '.';
    return '';
  }
  function openHtml(r) {
    var parts = r.asks.map(function (w) { return askBlock(w, r); });
    if (r.working) {
      var n = subs(r.s).length, nj = (r.s.jobs || []).length, first = WB.waitStart(r.s);
      var head = r.s.onSubagent ? 'Waiting on ' + (n === 1 ? 'its subagent' : n + ' subagents it started') + ', running for ' + esc(WB.dur(Date.now() - first))
        : r.s.onJob ? 'Waiting on ' + (nj === 1 ? 'a background job it started' : nj + ' background jobs it started') + ', running for ' + esc(WB.dur(Date.now() - first))
        : 'Working now, for ' + esc(WB.dur(Date.now() - (r.s.turnStart || r.s.lastTurn)));
      var wt = workText(r.s);
      parts.push('<div class="ask-block" data-k="wk"><span class="asked">' + head + '</span>' + (wt ? '<p class="detail">' + esc(wt) + '</p>' : '') +
        (r.asks.length ? '' : '<div class="btns">' + WB.openLink(r.session, 'Open session', 'plain') + '</div>') + '</div>');
    }
    if (r.unseen) parts.push('<div class="ask-block" data-k="us"><span class="asked">Finished ' + esc(WB.short(r.s.lastTurn)) + ', and you haven’t opened it since</span>' +
      '<div class="btns">' + WB.openLink(r.session) + '</div></div>');
    if (r.done) parts.push('<div class="ask-block" data-k="dn"><span class="asked">Finished ' + esc(WB.short(r.s.lastTurn)) + (r.s.seen === false ? ', and you haven’t opened it since; later work in this project moved past it' : '') + '</span>' +
      '<div class="btns">' + WB.openLink(r.session, 'Open session', 'plain') + '</div></div>');
    var carried = r.carried || [];
    if (carried.length && !parts.length) parts.push('<div class="ask-block" data-k="nw"><span class="asked">The latest session in this project, where its work goes on</span>' +
      '<div class="btns">' + WB.openLink(r.session) + '</div></div>');
    parts = parts.concat(carried.map(function (w) { return askBlock(w, r, true); }));
    var st = standsOf(r);
    if (r.asks.concat(carried).some(function (w) { return same(st, WB.subject(w)) || same(st, w.q); })) st = '';   // already said above
    return '<div class="nopen" role="region" id="op-' + esc(r.key.replace(/[^a-zA-Z0-9]/g, '')) + '" aria-label="' + esc(r.title) + '" data-k="op:' + esc(r.key) + '">' + parts.join('<hr>') +
      (st ? '<div class="stands"><span class="lbl">Where the work stands</span><p>' + esc(st) + '</p></div>' : '') + '</div>';
  }
  // The most urgent state among rows, for a tile's tint.
  function tintOf(rows) {
    var any = function (f) { return rows.some(f); };
    if (any(function (r) { return r.asks.concat(r.carried || []).some(function (w) { return w.kind === 'stalled' || (w.run && WB.counts(w)); }); })) return 'fail';
    if (any(function (r) { return r.asks.concat(r.carried || []).some(function (w) { return WB.counts(w); }); })) return 'wait';
    if (any(function (r) { return r.working; })) return 'work';
    return '';
  }
  return { passes: passes, line: line, askLine: askLine, html: html, openHtml: openHtml, reportOf: reportOf, workText: workText, tintOf: tintOf, same: same };
})();

// ------------------------------------------------------------ update in place
// Patch the live page to match new markup, keeping every node that is still there,
// so focus, selection and the reading position survive an update.
function keyOf(n) { return n.nodeType === 1 ? n.getAttribute('data-k') : null; }
function syncAttrs(a, b) {
  for (var i = a.attributes.length - 1; i >= 0; i--) { var nm = a.attributes[i].name; if (!b.hasAttribute(nm)) a.removeAttribute(nm); }
  for (var j = 0; j < b.attributes.length; j++) { var at = b.attributes[j]; if (a.getAttribute(at.name) !== at.value) a.setAttribute(at.name, at.value); }
}
function patch(a, b) {
  if (a.nodeType !== 1) { if (a.nodeValue !== b.nodeValue) a.nodeValue = b.nodeValue; return; }
  syncAttrs(a, b);
  if (a.tagName === 'INPUT') { if (document.activeElement !== a && a.value !== (b.getAttribute('value') || '')) a.value = b.getAttribute('value') || ''; return; }
  patchKids(a, b);
}
function patchKids(from, to) {
  var keyed = {}, kids = from.childNodes;
  for (var i = 0; i < kids.length; i++) { var k = keyOf(kids[i]); if (k) keyed[k] = kids[i]; }
  var cur = from.firstChild, incoming = Array.prototype.slice.call(to.childNodes);
  incoming.forEach(function (nn) {
    var k = keyOf(nn), match = null;
    if (k) { if (keyed[k] && keyed[k].nodeName === nn.nodeName) { match = keyed[k]; delete keyed[k]; } }
    else if (cur && !keyOf(cur) && cur.nodeType === nn.nodeType && cur.nodeName === nn.nodeName) match = cur;
    if (match) {
      if (match === cur) cur = cur.nextSibling; else from.insertBefore(match, cur);
      patch(match, nn);
    } else from.insertBefore(nn, cur);
  });
  while (cur) { var nx = cur.nextSibling; from.removeChild(cur); cur = nx; }
}
WB.morph = function (el, html) {
  var tmp = document.createElement(el.tagName);
  tmp.innerHTML = html;
  patchKids(el, tmp);
};

// Hold an order still while the owner is using the page: keys keep their last order for a minute after their
// last click, key or scroll; a new key goes in at its fresh place. Idle a minute, and the fresh order wins.
WB.holdOrder = function (store, fresh) {
  var now = Date.now(), held = store.keys;
  if (!held || now - WB.lastInput > WB.HOLD_MS || store.reset) { store.keys = fresh.slice(); store.reset = false; return fresh; }
  var have = {}, out = [];
  fresh.forEach(function (k) { have[k] = 1; });
  held.forEach(function (k) { if (have[k]) out.push(k); });
  var inOut = {};
  out.forEach(function (k) { inOut[k] = 1; });
  fresh.forEach(function (k, i) {
    if (inOut[k]) return;
    var j = out.length;
    for (var n = i + 1; n < fresh.length; n++) { var at = out.indexOf(fresh[n]); if (at >= 0) { j = at; break; } }
    out.splice(j, 0, k); inOut[k] = 1;
  });
  store.keys = out;
  return out;
};
})();
