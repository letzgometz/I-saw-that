// Removing the programme images frees the space the partial copy spent. It
// deletes page documents in THIS log only; the original log is a different
// collection and must never be touched.
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html', 'utf8');
const body = src.slice(src.indexOf('async function dropPagesHere(){'));
const code = body.slice(0, body.indexOf('\n}\n') + 3);

let bad = 0;
const ok = (c, m, x) => { console.log((c ? '  PASS  ' : '  FAIL  ') + m + (c ? '' : '  -> ' + JSON.stringify(x))); if (!c) bad++; };

function run({ shows, refuse = [] }) {
  const deleted = [], touchedLegacy = [], shownWritten = [];
  const store = {};
  for (const [id, n] of Object.entries(shows)) {
    store[id] = Array.from({ length: n }, (_, i) => ({
      ref: { id, n: i, log: true }, data: () => ({ n: i }),
    }));
  }
  const ctx = {
    S: { busyNote: '' }, render() {}, console, setTimeout, Promise, Error, Object,
    db: {},
    // the legacy collection: if anything reaches for it, that is the bug
    collection: (...a) => { touchedLegacy.push(a.slice(1).join('/')); return { legacy: true }; },
    showsCol: () => ({ dest: 'shows' }),
    showDoc: id => ({ dest: 'show', id }),
    pagesCol: id => ({ dest: 'pages', id }),
    waitForPendingWrites: async () => {},
    getDocs: async c => {
      if (c.dest === 'shows') return { docs: Object.keys(shows).map(id => ({ id, data: () => ({ title: id, pageCount: shows[id] }) })) };
      if (c.dest === 'pages') return { docs: store[c.id] || [] };
      throw new Error('reached for the original log');
    },
    deleteDoc: async ref => {
      if (refuse.includes(ref.id)) throw new Error('nope');
      deleted.push(ref.id + '#' + ref.n);
    },
    setDoc: async (ref, v) => { shownWritten.push([ref.id, v.pageCount]); },
  };
  ctx.globalThis = ctx;
  return vm.runInNewContext(code + '\ndropPagesHere()', ctx)
    .then(r => ({ ...r, deleted, touchedLegacy, shownWritten }));
}

(async () => {
  // Eric's case: 57 shows came over with their pages
  let r = await run({ shows: { a: 3, b: 0, c: 2, d: 4 } });
  ok(r.gone === 9, 'every page in this log is removed', r.gone);
  ok(r.kept === 0, 'and none are reported stuck', r.kept);
  ok(r.touchedLegacy.length === 0, 'the ORIGINAL log is never read or written', r.touchedLegacy);

  const counts = Object.fromEntries(r.shownWritten);
  ok(counts.a === 0 && counts.c === 0 && counts.d === 0,
     'pageCount is reset so the app does not advertise images it no longer has', counts);
  ok(!('b' in counts), 'a show that had no pages is not rewritten for nothing', Object.keys(counts));

  // a page that refuses to go is counted, not fatal
  r = await run({ shows: { a: 2, b: 2 }, refuse: ['b'] });
  ok(r.gone === 2 && r.kept === 2, 'a refused delete is counted and the rest still go', [r.gone, r.kept]);

  // nothing to do
  r = await run({ shows: { a: 0, b: 0 } });
  ok(r.gone === 0 && r.kept === 0, 'a log with no images is a no-op', r);
  ok(r.shownWritten.length === 0, 'and nothing is rewritten', r.shownWritten);

  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
})();
