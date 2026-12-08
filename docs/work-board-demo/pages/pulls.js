// Pull requests.
// Every open pull request that waits on the owner, from GitHub: their own to merge, then reviews a teammate asked
// of them. Within each, any that stop work come first, then the longest open; a deadline doesn't move one up.
// A row says what it changes, the session and work that opened it, how long it's been open, its size and checks.
// Picking a row opens it in place; the pull request opens on GitHub, where the owner approves and merges, and its session
// is one click away. A teammate's pull request says a teammate's and never names them. A merge of their own is a
// Quick yes at up to 100 lines changed.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc, QUICK_LINES = 100;
var OPEN = '';
try { OPEN = sessionStorage.getItem('wb.pulls.open') || ''; } catch (e) {}
var HOLD = { mine: {}, review: {} };

(function css() {
  if (document.getElementById('wb-css-pulls')) return;
  var st = document.createElement('style');
  st.id = 'wb-css-pulls';
  st.textContent = [
    '.plgroups { display: flex; flex-direction: column; gap: 14px; min-width: 0; }',
    '.plrow { display: grid; grid-template-columns: 44px minmax(0, 1fr) auto; gap: 4px 10px; align-items: center; width: 100%; text-align: left; padding: 9px 12px 10px; border: 0; border-radius: 10px; background: transparent; color: var(--text); font: inherit; }',
    '.plrow:hover { background: var(--hover); }',
    '.plrow.open { background: var(--open-panel); box-shadow: inset 0 0 0 1px var(--text-2); }',
    '.plnum { font-family: \'Space Grotesk\', Inter, sans-serif; font-size: 15px; font-weight: 600; }',
    '.pllines { grid-column: 2 / 4; display: flex; flex-direction: column; gap: 4px; min-width: 0; }',
    '.plsize { display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: center; font-size: 12px; line-height: 1.45; color: var(--label); }',
    '.plck { display: inline-flex; align-items: center; gap: 5px; }',
    '.plck.fail { color: var(--fail-text); font-weight: 600; }',
    '.plopen { margin-left: 66px; }',
    '@media (max-width: 700px) { .plopen { margin-left: 0; } }',
    '.plkv { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 8px 16px; font-size: 14px; line-height: 1.45; border-top: 1px solid var(--rule); padding-top: 14px; }',
    '.plkv > span:nth-child(odd) { color: var(--label); }',
    '.plkv .plck { align-items: flex-start; gap: 8px; }',
    '@media (max-width: 560px) { .plkv { grid-template-columns: minmax(0, 1fr); } }'
  ].join('\n');
  document.head.appendChild(st);
})();

// ------------------------------------------------------------ one pull request
function waitOf(p) {
  var ws = (WB.M.waits || []).filter(function (w) { return w.pull === p.key; });
  return ws.filter(function (w) { return !w.cleared; })[0] || ws[0] || null;
}
function lines(p) { return (p.additions || 0) + (p.deletions || 0); }
function quick(p, w) { return !!(w && w.quick) || (p.mine && lines(p) <= QUICK_LINES); }
function sizeText(p, long) {
  var bits = [];
  if (p.files) bits.push(WB.plural(p.files, 'file'));
  if (lines(p) === 2 && p.additions === 1 && p.deletions === 1) bits.push('1 line changed');
  else bits.push((p.additions || 0) + (long ? ' lines added' : ' added') + (long ? ' and ' : ', ') + (p.deletions || 0) + ' removed');
  return bits.join(', ');
}
function checks(p) {
  var c = p.checks || {}, f = c.failed || [];
  if (c.state === 'fail') return { icon: WB.SVG.failed, text: f.length ? 'Failed: ' + f.join(', ') : 'A check failed', fail: true };
  if (c.state === 'pending') return { icon: WB.SVG.workingSm, text: 'Checks still running' };
  if (c.state === 'pass') return { icon: WB.SVG.finished, text: c.total ? (c.total === 1 ? 'Its check passed' : 'All ' + c.total + ' checks pass') : 'Checks pass' };
  return { icon: WB.SVG.quiet, text: 'No checks ran' };
}
function openedBy(p) {
  var M = WB.M, s = p.session && M.sessions[p.session], u = p.unit && M.units[p.unit];
  if (!p.mine) return 'A teammate’s pull request, asking your review.' + (s ? ' ' + s.title + ' on this Mac knows about it.' : ' No session opened it or knows about it.') + ' Open ' + WB.plural(WB.days(p.opened), 'day') + '.';
  if (!s) return 'Opened from your account. No session on this Mac knows about it.';
  return 'Opened by ' + s.title + (u && u.kind !== 'session' ? ', in ' + u.name : ', outside a project') + '.' + (s.state === 'stalled' ? ' That session stopped before its turn finished.' : '');
}
function rowHtml(p) {
  var w = waitOf(p), open = OPEN === p.key, ck = checks(p), q = quick(p, w), stops = !!(w && w.stops);
  var fg = p.mine ? 'var(--step)' : 'var(--review)', lead = p.mine ? 'Your step' : 'Review';
  var state = p.mine ? 'yours to merge' : 'review requested from you';
  return '<div class="nrw" data-k="pr:' + esc(p.key) + '"' + (w ? ' data-w="' + esc(w.id) + '"' : '') + '>' +
    '<button type="button" class="plrow' + (open ? ' open' : '') + '" data-plrow="' + esc(p.key) + '" data-k="plb:' + esc(p.key) + '" data-a="1" aria-expanded="' + open + '">' +
    '<span class="plnum" style="color:' + fg + '"><span class="sr">Pull request </span>' + esc(String(p.number)) + '</span>' +
    '<span class="rtitle">' + esc(p.title) + '<span class="sr">, ' + state + '</span></span><span class="rwhen">' + esc(WB.short(p.opened)) + '</span><span></span>' +
    '<span class="pllines"><span class="ln"><span class="ln-lead" style="color:' + fg + '">' + lead + '</span><span class="ln-text">' + esc(openedBy(p)) + '</span>' +
    (stops ? '<span class="mk stops">Stops work</span>' : '') + (w && w.cleared ? '<span class="ln-sum">Done for now</span>' : '') + '</span>' +
    '<span class="plsize"><span>' + esc(sizeText(p)) + '</span><span class="plck' + (ck.fail ? ' fail' : '') + '">' + ck.icon + esc(ck.text) + '</span>' +
    (q ? '<span class="mk quick">Quick yes</span>' : '') + (p.repo && repoCount() > 1 ? '<span>' + esc(repoName(p)) + '</span>' : '') + '</span></span></button>' +
    (open ? openHtml(p, w) : '') + '</div>';
}
function openHtml(p, w) {
  var M = WB.M, s = p.session && M.sessions[p.session], u = p.unit && M.units[p.unit], ck = checks(p), q = quick(p, w);
  var asked = p.mine
    ? 'Your step. Opened ' + esc(WB.short(p.opened)) + (s ? ' by <b>' + esc(s.title) + '</b>' : '') +
      (u && u.kind !== 'session' ? ', in <a href="' + WB.unitHref(u.key) + '">' + esc(u.name) + '</a>' : s ? ', outside a project' : '') + '.'
    : 'Review. Opened ' + esc(WB.short(p.opened)) + ' by a teammate. No session on this Mac asked this one.';
  var subj = w ? WB.subject(w) : (p.mine ? 'Merge pull request ' + p.number + ': ' + p.title : 'Review pull request ' + p.number + ': ' + p.title);
  var same = WB.rows.same, body = '';
  if (w && w.body && !same(w.body, subj)) body = '<div class="wbody">' + WB.bodyHtml(w.body) + '</div>';
  else if (w && w.recap && !same(w.recap, subj)) body = '<p class="detail">' + esc(w.recap) + '</p>';
  var size = sizeText(p, true) + (p.mine ? (q ? ', so a quick yes.' : ', so not a quick yes.') : '.');
  var kv = '<div class="plkv"><span>Size</span><span>' + esc(size) + '</span>' +
    '<span>Checks</span><span class="plck' + (ck.fail ? ' fail' : '') + '">' + ck.icon + '<span>' + esc(ck.text) + '.</span></span>' +
    '<span>Open for</span><span>' + esc(WB.plural(WB.days(p.opened), 'day')) + (WB.days(p.opened) < 1 ? ', since ' + esc(WB.hm(new Date(p.opened))) : '') + '</span>' +
    (p.repo ? '<span>Repository</span><span>' + esc(repoName(p)) + '</span>' : '') + '</div>';
  var btns = ['<a class="btn primary" href="' + esc(p.link) + '" target="_blank" rel="noopener">Open the pull request</a>'];
  if (s) btns.push(WB.openLink(p.session, 'Open session', 'plain'));
  if (w && !w.cleared) btns.push(WB.doneBtn(w));
  return '<div class="nopen plopen" role="region" aria-label="Pull request ' + esc(String(p.number)) + '" data-k="plop:' + esc(p.key) + '">' +
    '<div class="ask-block"><span class="asked">' + asked + '</span><p class="ask-q">' + esc(subj) + (w ? WB.marks(w) : '') + '</p>' + body + kv +
    (w ? WB.checksBox(w.checks) : '') + '<div class="btns">' + btns.join('') + '</div></div></div>';
}
var REPOS = 0;
function repoCount() { return REPOS; }
// The repository as words, not its GitHub slug: release_notes reads as release notes.
function repoName(p) { return String(p.repo || '').replace(/[_-]+/g, ' ').trim(); }

// ------------------------------------------------------------ the page
function render() {
  var M = WB.M, P = M.pulls || { items: [] };
  var items = (P.items || []).filter(function (p) { return !p.draft && (p.mine || p.reviewRequested); });
  var drafts = (P.items || []).filter(function (p) { return p.draft && p.mine; }).length;
  var seen = {};
  items.forEach(function (p) { seen[p.repoFull || p.repo] = 1; });
  REPOS = Object.keys(seen).length;
  // Stops work first, then the longest open.
  var order = function (a, b) {
    var sa = !!(waitOf(a) || {}).stops, sb = !!(waitOf(b) || {}).stops;
    return (sa === sb ? 0 : sa ? -1 : 1) || ((a.opened || 0) - (b.opened || 0));
  };
  var mine = items.filter(function (p) { return p.mine; }).sort(order), review = items.filter(function (p) { return !p.mine; }).sort(order);
  var byKey = {};
  items.forEach(function (p) { byKey[p.key] = p; });
  var at = P.at ? WB.hm(new Date(P.at)) : '';
  var html = [];
  html.push('<header class="head" data-k="head"><div><h1>Pull requests</h1><p>' +
    (items.length ? 'The ' + items.length + ' open on repositories your sessions work in, in the order they need you: any that stop work first, then the longest open. ' : 'Every open pull request that waits on you: yours to merge, then reviews a teammate asked of you. ') +
    'Merging happens on GitHub. Pick one and it opens under its row.</p></div>' +
    '<div class="hstats"><span><b style="color:var(--step)">' + mine.length + '</b> to merge</span><span><b style="color:var(--review)">' + review.length + '</b> to review</span>' +
    (P.at ? '<span>GitHub read at ' + esc(WB.short(P.at)) + '</span>' : '') + '</div></header>');
  if (!P.at && !items.length) {
    html.push('<p class="empty" data-k="empty">GitHub hasn’t answered since the board started, so the board can’t say which pull requests are open.</p>');
    return html.join('');
  }
  function group(id, name, list) {
    if (!list.length) return '';
    var rows = WB.holdOrder(HOLD[id], list.map(function (p) { return p.key; })).map(function (k) { return rowHtml(byKey[k]); });
    var live = list.some(function (p) { var w = waitOf(p); return w && WB.counts(w); });
    return '<section class="tile' + (live ? ' t-wait' : '') + '" data-k="pg:' + id + '" aria-label="' + esc(name) + '"><div class="ghead"><div class="gname"><h2 class="bucket">' + esc(name) + '</h2>' +
      '<span class="gmeta">' + esc(list.length + (list.length > 1 ? ', longest open first' : '')) + '</span></div></div>' + rows.join('') + '</section>';
  }
  var body = [group('mine', 'Yours to merge', mine), group('review', 'Review requested from you', review)].filter(Boolean);
  if (body.length) html.push('<div class="plgroups" data-k="groups">' + body.join('') + '</div>');
  else html.push('<p class="empty" data-k="empty">None open. GitHub checked at ' + esc(at) + ': nothing of yours waits to merge and no teammate has asked for your review.</p>');
  html.push('<p class="lastline" data-k="last">A pull request leaves this page when it merges or closes.' +
    (drafts ? ' ' + WB.plural(drafts, 'draft') + ' of yours ' + (drafts === 1 ? 'isn’t' : 'aren’t') + ' listed until marked ready.' : '') + '</p>');
  return html.join('');
}

WB.page('pulls', {
  title: 'Pull requests',
  enter: function () { Object.keys(HOLD).forEach(function (k) { HOLD[k].reset = true; }); },
  render: render
});
WB.on('data-plrow', function (el) {
  var k = el.getAttribute('data-plrow');
  OPEN = OPEN === k ? '' : k;
  try { sessionStorage.setItem('wb.pulls.open', OPEN); } catch (e) {}
  WB.render();
  var b = document.querySelector('[data-plrow="' + k.replace(/["\\]/g, '\\$&') + '"]');
  if (b) b.focus({ preventScroll: true });
});
})();
