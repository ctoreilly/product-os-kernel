// The work board demo's stand-in for the board's server, loaded before the board's own page files.
// It answers the page's requests from the model in demo-data.js, keeps Done for now and Undo in memory,
// runs the clock from the scenario's moment, shows a note in place of links that lead off the page,
// and opens the intro panel. Nothing here is used by the real board.
(function () {
'use strict';
var D = window.WB_DEMO;
var WEEK = 7 * 864e5;

// ------------------------------------------------------------ the clock
// It starts at the scenario's moment and runs forward from there. Local time reads as UTC, the zone the
// model was built in, so every visitor sees the same times whatever their own zone.
var RealDate = Date, T0 = RealDate.now();
function now() { return D.now + (RealDate.now() - T0); }
function DemoDate(a, b, c, d, e, f, g) {
  if (!(this instanceof DemoDate)) return new RealDate(now()).toUTCString();
  var n = arguments.length, x;
  if (n === 0) x = new RealDate(now());
  else if (n === 1) x = new RealDate(a instanceof RealDate ? a.getTime() : a);
  else x = new RealDate(RealDate.UTC(a, b, n > 2 ? c : 1, n > 3 ? d : 0, n > 4 ? e : 0, n > 5 ? f : 0, n > 6 ? g : 0));
  Object.setPrototypeOf(x, DemoDate.prototype);
  return x;
}
DemoDate.prototype = Object.create(RealDate.prototype);
DemoDate.prototype.constructor = DemoDate;
DemoDate.now = now;
DemoDate.UTC = RealDate.UTC;
DemoDate.parse = RealDate.parse;
['FullYear', 'Month', 'Date', 'Day', 'Hours', 'Minutes', 'Seconds', 'Milliseconds'].forEach(function (p) {
  var get = RealDate.prototype['getUTC' + p], set = RealDate.prototype['setUTC' + p];
  DemoDate.prototype['get' + p] = function () { return get.call(this); };
  if (set) DemoDate.prototype['set' + p] = function () { return set.apply(this, arguments); };
});
DemoDate.prototype.getTimezoneOffset = function () { return 0; };
DemoDate.prototype.toString = function () { return RealDate.prototype.toUTCString.call(this); };
['toLocaleString', 'toLocaleDateString', 'toLocaleTimeString'].forEach(function (p) {
  var real = RealDate.prototype[p];
  DemoDate.prototype[p] = function (locales, opts) {
    var o = {}, k;
    for (k in (opts || {})) o[k] = opts[k];
    if (!o.timeZone) o.timeZone = 'UTC';
    return real.call(this, locales, o);
  };
});
window.Date = DemoDate;

// ------------------------------------------------------------ the server's answers
// The same counts the board's test server makes (board_server.test_model), with each project's count
// and state redone so a project whose last item is set aside stops reading as waiting.
var BASE = JSON.stringify(D.model), VERSION = 1;
var CLEARED = { waits: {}, entries: {}, log: [] };
function foldedPast(w) {
  if (typeof w.folded === 'boolean') return w.folded;
  var mp = w.movedPast;
  return !!(mp && (mp.settled || w.held));
}
function counts(w) { return !!w && !w.cleared && !w.stale && !w.held && !foldedPast(w); }
function model() {
  var m = JSON.parse(BASE), t = now(), byId = {};
  (m.waits || []).forEach(function (w) {
    if (CLEARED.waits[w.id]) w.cleared = true;
    byId[w.id] = w;
  });
  var live = (m.waits || []).filter(counts), c = m.counts || (m.counts = {});
  c.waiting = live.length;
  ['decide', 'review', 'step', 'stalled'].forEach(function (k) {
    c[k] = live.filter(function (w) { return w.kind === k; }).length;
  });
  c.stops = live.filter(function (w) { return w.stops; }).length;
  c.quick = live.filter(function (w) { return w.quick; }).length;
  Object.keys(m.units || {}).forEach(function (k) {
    var u = m.units[k];
    if (CLEARED.entries[k] != null && CLEARED.entries[k] >= (u.mark || 0)) u.cleared = true;
    if (!u.waits) return;
    u.nWaiting = u.waits.filter(function (id) { return counts(byId[id]); }).length;
    if (u.state === 'waiting' && !u.nWaiting) u.state = t - (u.lastTurn || 0) < WEEK ? 'finished' : 'quiet';
  });
  m.clearedLog = CLEARED.log.slice(-20);
  m.asOf = t;
  if (m.board) m.board.readAt = t;
  m.version = VERSION;
  return m;
}
function reply(obj, status) {
  return Promise.resolve(new Response(JSON.stringify(obj), { status: status || 200, headers: { 'Content-Type': 'application/json' } }));
}
var realFetch = window.fetch ? window.fetch.bind(window) : null;
window.fetch = function (input, init) {
  var url = typeof input === 'string' ? input : (input && input.url) || '', path = url.split('?')[0].replace(/^.*?(api\/[a-z]+)$/, '$1');
  var method = ((init && init.method) || 'GET').toUpperCase(), body = {};
  if (path.indexOf('api/') !== 0) return realFetch ? realFetch(input, init) : Promise.reject(new Error('no fetch'));
  try { body = JSON.parse((init && init.body) || '{}'); } catch (e) {}
  if (method === 'GET' && path === 'api/model') return reply(model());
  if (method === 'GET' && path === 'api/version') { var t = now(); return reply({ version: VERSION, asOf: t, readAt: t, now: t, error: false, page: 1 }); }
  if (method === 'GET' && path === 'api/pages') return reply(D.pages);
  if (method === 'POST' && path === 'api/clear') {
    var id = String(body.id || '').slice(0, 200);
    if (body.type === 'wait' && id) CLEARED.waits[id] = now();
    else if (body.type === 'entry' && id) CLEARED.entries[id] = +body.mark || 0;
    else return reply({ error: 'type and id needed' }, 400);
    CLEARED.log.push({ type: body.type, id: id, at: now(), label: String(body.label || '').slice(0, 200) });
    VERSION++;
    return reply({ ok: true });
  }
  if (method === 'POST' && path === 'api/undo') {
    var last = CLEARED.log.pop();
    if (last) { delete (last.type === 'wait' ? CLEARED.waits : CLEARED.entries)[last.id]; VERSION++; }
    return reply({ ok: true });
  }
  return reply({ error: 'not found' }, 404);
};

// ------------------------------------------------------------ no notification offer
// The real board offers Mac notifications; the demo has nothing new to notify about.
try { delete window.Notification; } catch (e) {}
if ('Notification' in window) { try { localStorage.setItem('wb.notifyAsked', '1'); } catch (e) {} }

// ------------------------------------------------------------ links that lead off the page
function noteFor(href) {
  if (/^claude:/.test(href)) return 'On your own board, this opens the session in the Claude app, where you answer it. This session is made up, so there’s nothing to open.';
  if (/^https:\/\/claude\.ai\/code\/artifact\//.test(href)) return 'On your own board, this opens the page the session published. This page is made up, so there’s nothing to open.';
  if (/^https:\/\/github\.com\/[^\/]+\/[^\/]+\/pull\//.test(href)) return 'On your own board, this opens the pull request on GitHub. This one is made up, so there’s nothing to open.';
  return 'On your own board, this opens the link. Everything here is made up, so there’s nothing to open.';
}
var NOTE = null, NOTE_T = 0;
function showNote(text) {
  if (!NOTE) {
    NOTE = document.createElement('div');
    NOTE.className = 'demo-note';
    NOTE.setAttribute('role', 'status');
    document.body.appendChild(NOTE);
  }
  NOTE.innerHTML = '<div class="toast-in"><span></span><button type="button" class="btn sm plain" data-demo-note-close="1">Close</button></div>';
  NOTE.querySelector('span').textContent = text;
  clearTimeout(NOTE_T);
  NOTE_T = setTimeout(function () { NOTE.innerHTML = ''; }, 9000);
}
function offPage(e) {
  var a = e.target.closest && e.target.closest('a[href]');
  if (!a || a.hasAttribute('data-demo-out')) return;
  var href = a.getAttribute('href') || '';
  if (href.charAt(0) === '#') return;
  e.preventDefault();
  e.stopPropagation();
  if (e.type === 'click') showNote(noteFor(href));
}
document.addEventListener('click', offPage, true);
document.addEventListener('auxclick', offPage, true);
document.addEventListener('click', function (e) {
  if (e.target.closest && e.target.closest('[data-demo-note-close]')) { clearTimeout(NOTE_T); NOTE.innerHTML = ''; }
});

// ------------------------------------------------------------ the intro panel
var intro = document.getElementById('demo-intro');
function openIntro() {
  if (!intro) return;
  if (intro.showModal) { if (!intro.open) intro.showModal(); }
  else intro.setAttribute('open', '');
}
function closeIntro() {
  if (!intro) return;
  if (intro.close) intro.close(); else intro.removeAttribute('open');
}
document.addEventListener('click', function (e) {
  if (!e.target.closest) return;
  if (e.target.closest('[data-demo-close]')) { e.preventDefault(); closeIntro(); }
  else if (e.target.closest('[data-demo-about]')) { e.preventDefault(); openIntro(); }
  else if (intro && e.target === intro) closeIntro();   // a click on the backdrop
});
openIntro();
})();
