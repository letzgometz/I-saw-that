// 'I click the share button, it greys out and nothing happens.' Firestore's
// setDoc resolves only on BACKEND acknowledgement; an unreachable backend never
// settles the promise at all, so the button stayed disabled for ever with no
// error. These drive a write that never settles and assert the button comes
// back and says something useful.
const { chromium } = require('playwright');
const fs = require('fs');
const BUILD = process.env.BUILD || '/home/claude/i-saw-that/index.html';

let bad = 0;
const ok = (c, m, x) => { console.log((c ? '  PASS  ' : '  FAIL  ') + m + (c ? '' : '  -> ' + JSON.stringify(x))); if (!c) bad++; };

(async () => {
  const src = fs.readFileSync(BUILD, 'utf8');

  // --- the guard itself, statically ---
  ok(/function withTimeout\(/.test(src), 'a timeout helper exists');
  ok(/withTimeout\(makeInvite\(\)/.test(src), 'the invite write goes through it');
  ok(/if\(S\.busyNote\) return;\s*\n\s*S\.busyNote = "Making an invitation/.test(src),
     'and a second click while busy is ignored rather than stacking');
  ok(/showNotice\(\);/.test(src) && /function fail\(msg\)\{ S\.error = msg; render\(\); showNotice\(\); \}/.test(src),
     'fail() brings its notice into view');

  // --- behaviour: a promise that never settles must still release the button ---
  const b = await chromium.launch();
  const p = await b.newPage();
  p.on('pageerror', e => { console.log('      pageerror: ' + e.message); });

  const body = src.slice(src.indexOf('function withTimeout('));
  const helper = body.slice(0, body.indexOf('\n}\n') + 3);

  const r = await p.evaluate(({ helper }) => {
    eval(helper);
    const never = new Promise(() => {});           // exactly what a dead backend gives you
    const t0 = Date.now();
    return withTimeout(never, 300, 'The invitation')
      .then(() => ({ settled: 'resolved' }))
      .catch(e => ({ settled: 'rejected', ms: Date.now() - t0, msg: e.message }));
  }, { helper });

  ok(r.settled === 'rejected', 'a write that never settles is rejected, not left hanging', r);
  ok(r.ms < 2000, 'and it gives up promptly', r.ms);
  ok(/not confirmed within/.test(r.msg), 'the message says it was not confirmed', r.msg);
  ok(/other tab/.test(r.msg), 'and names the other-tab cause, which is the likely one here', r.msg);

  // a write that DOES come back must pass straight through, with no stray timer
  const good = await p.evaluate(({ helper }) => {
    eval(helper);
    return withTimeout(Promise.resolve('ABC123'), 5000, 'The invitation')
      .then(v => ({ ok: true, v })).catch(e => ({ ok: false, e: e.message }));
  }, { helper });
  ok(good.ok && good.v === 'ABC123', 'a write that succeeds is untouched', good);

  await b.close();
  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
})();
