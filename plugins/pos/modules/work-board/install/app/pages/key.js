// Key: every mark and colour on the board with what it means,
// each drawn here with the same helper and token the pages use, so the key can't drift from the board.
(function () {
'use strict';
var WB = window.WB, esc = WB.esc;

(function css() {
  if (document.getElementById('wb-css-key')) return;
  var st = document.createElement('style');
  st.id = 'wb-css-key';
  st.textContent = [
    '.kygrid { display: flex; flex-direction: column; gap: 14px; }',
    '.kysec { padding: 16px 18px 14px; gap: 10px; }',
    '.kysec h2 { font-size: 16.5px; color: var(--text-2); }',
    '.kyrow { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 12px; align-items: center; font-size: 14px; line-height: 1.45; color: var(--text-2); }',
    '.kyrow b { color: var(--text); font-weight: 600; }',
    '.kyrow > span:first-child { display: flex; align-items: center; gap: 8px; min-width: 0; }',
    '@media (max-width: 560px) { .kyrow { grid-template-columns: minmax(0, 1fr); gap: 4px; } }',
    '.kysw { display: inline-block; width: 64px; height: 26px; border-radius: 8px; border: 1px solid var(--edge); background: var(--card); }',
    '.kysw.t-wait { background: var(--wait-block); border-color: var(--wait-edge); }',
    '.kysw.t-work { background: var(--work-block); border-color: var(--work-edge); }',
    '.kysw.t-fail { background: var(--fail-block); border-color: var(--fail-edge); }',
    '.kyrail { position: relative; display: inline-flex; align-items: center; justify-content: center; width: 34px; height: 34px; border-radius: 999px; background: var(--rail-chip); color: var(--rail-icon); }',
    '.kyrail.here { background: var(--rail-chip-here); color: var(--rail-icon-here); box-shadow: 0 0 0 1.5px var(--rail-ring); }',
    '.kyrail .ri-badge { top: -6px; right: -10px; }',
    '.kyns { font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 999px; color: var(--link-hover); background: var(--here); white-space: nowrap; }'
  ].join('\n');
  document.head.appendChild(st);
})();

function row(sample, label, text) {
  return '<div class="kyrow"><span>' + sample + '</span><span><b>' + esc(label) + '.</b> ' + esc(text) + '</span></div>';
}
function lead(label, fg) { return '<span class="ln-lead" style="color:' + fg + '">' + esc(label) + '</span>'; }
function section(id, title, rows) {
  return '<section class="tile kysec" data-k="ky:' + id + '" aria-label="' + esc(title) + '"><h2>' + esc(title) + '</h2>' + rows.join('') + '</section>';
}

function render() {
  var S = WB.SVG, FG = WB.KIND_FG;
  var html = ['<header class="head" data-k="head"><div><h1>Key</h1><p>What each mark and colour on the board means. Colour follows state on every page: orange is only ever something for you, teal is work running, red is something that stopped.</p></div></header>'];
  html.push('<div class="kygrid" data-k="grid">');
  html.push(section('states', 'A row’s mark', [
    row(S.waiting, 'Orange dot', 'a session or run waiting on you.'),
    row(S.working, 'Teal spinner', 'a session working now. It never adds to what waits on you.'),
    row(S.onSub, 'Teal ring with pause bars', 'a session waiting on something it started: a subagent, or a background job such as a command it left running or a run it detached. Each runs nested under it with its name and how long it has run. It counts among working.'),
    row(S.finished, 'Grey tick', 'finished. The line under it says whether you have opened it since.'),
    row(S.stalled, 'Red pause', 'stalled: a turn cut short, stopped or crashed, or silent half an hour with nothing running under it. It counts as your turn.'),
    row(S.failed, 'Red cross', 'a run stage that failed, or a pull request check that failed.'),
    row(S.quiet, 'Grey ring', 'quiet: nothing has moved for more than a week.')
  ]));
  html.push(section('tiles', 'Tiles and cards', [
    row('<span class="kysw t-wait"></span>', 'Orange', 'something in it waits on you.'),
    row('<span class="kysw t-work"></span>', 'Teal', 'work is running in it and nothing waits on you.'),
    row('<span class="kysw t-fail"></span>', 'Red', 'a session in it stalled or a run in it failed.'),
    row('<span class="kysw"></span>', 'Grey', 'nothing open: finished, seen or quiet.')
  ]));
  html.push(section('kinds', 'What an ask needs from you', [
    row(lead('Decide', FG.decide), 'Decide', 'a question with answers to pick from. The answers the session offered show as text; you answer in the session.'),
    row(lead('Review', FG.review), 'Review', 'something to read or check before you answer, including a teammate’s pull request asking your review.'),
    row(lead('Your step', FG.step), 'Your step', 'something only you can do outside Claude, such as signing in again or merging a pull request.'),
    row(lead('Stalled', FG.stalled), 'Stalled', 'a session that stopped before its turn finished.')
  ]));
  html.push(section('marks', 'Marks on an ask', [
    row('<span class="mk stops">Stops work</span>', 'Stops work', 'its session can’t go on until you answer.'),
    row('<span class="mk quick">Quick yes</span>', 'Quick yes', 'routine upkeep you can clear in seconds: a commit, push or rebase, or a merge of up to 100 lines changed.'),
    row('<span class="ln-sum fail">1 failed</span>', 'Checked before asking', 'what the session checked before it asked: failures first in red, then what it didn’t check, then what passed. Not checked means its report doesn’t say.'),
    row('<span class="ln-sum warn">Waiting 12 days</span>', 'Waited over a week', 'no session has moved on it for more than a week. Needs you holds these apart, since some are settled already.'),
    row('<span class="ln-sum">Reported, not asked</span>', 'Reported, not asked', 'a session said something waits on you without asking. It joins the count after its first week.'),
    row(lead('Still open from Tue', 'var(--label)'), 'Still open from', 'an older ask later work in the same project didn’t answer, carried under the newest session there.'),
    row('<s style="color:var(--label)">Earlier ask</s>', 'Struck through', 'an earlier ask in the same piece of work, settled by later work and counted once.'),
    row(lead('Finished, not seen', FG.unseen), 'Finished, not seen', 'it finished and you haven’t opened it since. Finished alone means you have.'),
    row('<span class="kyns">Not seen</span>', 'Not seen', 'the same, on Find.')
  ]));
  html.push(section('rail', 'The rail', [
    row('<span class="kyrail">' + S.needs + '<span class="ri-badge wait" aria-hidden="true">5</span></span>', 'Orange count', 'on Needs you, how many things wait on you. It is the same number as the tab title and Needs you’s header.'),
    row('<span class="kyrail">' + S.pulls + '<span class="ri-badge grey" aria-hidden="true">2</span></span>', 'Grey count', 'on Pull requests, how many open pull requests wait on you.'),
    row('<span class="kyrail here">' + S.key + '</span>', 'Dark circle with a white ring', 'the page you are on.')
  ]));
  html.push('</div>');
  return html.join('');
}

WB.page('key', { title: 'Key', render: render });
})();
