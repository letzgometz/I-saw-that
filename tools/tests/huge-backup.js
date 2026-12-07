// A full backup of the archive is one JSON string -- Eric's is 311 MB. It used
// to be kept in S.backupText and rendered into a textarea on every render, via
// esc(), which allocates several more copies of it. One backup wedged the
// desktop tab for the rest of the session. These assert the string can never
// reach esc()/innerHTML above the paste limit, and is not held in memory either.
const fs = require('fs');
const builds = process.env.BUILD
  ? [process.env.BUILD]
  : ['/home/claude/i-saw-that/index.html'];

let bad = 0;
const ok = (c, m, x) => { console.log((c ? '  PASS  ' : '  FAIL  ') + m + (c ? '' : '  -> ' + JSON.stringify(x))); if (!c) bad++; };

for (const path of builds) {
  console.log('  ' + path);
  const s = fs.readFileSync(path, 'utf8');

  const lim = /const PASTE_LIMIT = (\d+) \* (\d+);/.exec(s);
  ok(!!lim, 'a paste limit is defined');
  if (lim) ok(+lim[1] * +lim[2] <= 4 * 1048576, 'and it is small enough to be safe', +lim[1] * +lim[2]);

  const guard = s.indexOf('S.backupText && S.backupText.length <= PASTE_LIMIT');
  ok(guard >= 0, 'the copy box is gated on the payload size');

  // every place the payload is escaped must sit after that guard
  const escs = [];
  for (let i = s.indexOf('esc(S.backupText)'); i >= 0; i = s.indexOf('esc(S.backupText)', i + 1)) escs.push(i);
  ok(escs.length > 0, 'the payload is escaped somewhere (the copy box exists at all)');
  ok(escs.every(i => i > guard), 'and every escape of it sits inside the guard', escs);

  // the close of the guarded block must come after the textarea
  const ta = s.indexOf('<textarea rows="6" readonly', guard);
  ok(ta > guard, 'the textarea itself is inside the guard too', ta);

  ok(/if\(S\.backupText\.length > PASTE_LIMIT\) S\.backupText = "";/.test(s),
     'a large payload is released once the file is downloaded, not held');

  // the old behaviour: a size check that only changed the wording
  ok(!/mb > 4 \? " Too large to copy as text\."/.test(s),
     'the old wording-only size check is gone');
}

console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
process.exit(bad ? 1 : 0);
