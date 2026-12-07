// The copy stopped at 57 of 618 because every show and all its pages went in
// one batch inside one try/catch: the first show a batch would not take killed
// the run. These assert the new shape -- one bad show costs that show only, and
// a second run copies the gap rather than starting over.
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html','utf8');
const body = src.slice(src.indexOf('async function migrateLegacy(){'));
const code = body.slice(0, body.indexOf('\n}\n') + 3);

let bad = 0;
const ok = (c,m,x) => { console.log((c?'  PASS  ':'  FAIL  ')+m+(c?'':'  -> '+JSON.stringify(x))); if(!c) bad++; };

function run({ total, failOn = [], already = [] }){
  const legacy = Array.from({length: total}, (_, i) => ({
    id: 's' + i, data: () => ({ title: 'Show ' + i })
  }));
  const written = [], pagesWritten = [];
  const ctx = {
    S: { busyNote: "" }, render(){}, console, setTimeout, Set, Promise, Error, String,
    db: {}, collection: (...a) => ({ path: a.slice(1).join('/') }),
    showsCol: () => ({ dest: true }),
    showDoc: id => ({ dest: true, id }),
    pageDoc: (id, n) => ({ dest: true, id, n }),
    getDocs: async c => {
      if(c.dest) return { forEach: f => already.map(id => ({ id })).forEach(f) };
      if(c.path === 'shows') return { docs: legacy };
      return { docs: [{ data: () => ({ n: 0, full: 'x' }) }] };   // one page each
    },
    // v47 wrote each show plus all its pages as one batch
    writeBatch: () => { const q=[]; return {
      set(ref,v){ q.push([ref,v]); },
      commit: async () => { for(const [ref] of q){
        if(ref.n !== undefined){ pagesWritten.push(ref.id); continue; }
        if(failOn.includes(ref.id)) throw new Error('document too large');
        written.push(ref.id); } },
    }; },
    setDoc: async (ref, v) => {
      if(ref.n !== undefined){ pagesWritten.push(ref.id); return; }
      if(failOn.includes(ref.id)) throw new Error('document too large');
      written.push(ref.id);
    },
  };
  ctx.globalThis = ctx;
  return vm.runInNewContext(code + '\nmigrateLegacy()', ctx)
    .then(r => ({ ...r, written, pagesWritten }));
}

(async () => {
  // the actual failure: a show mid-run that no batch will carry
  let r = await run({ total: 10, failOn: ['s4'] });
  ok(r.moved === 9, 'one unwriteable show costs only that show', r.moved);
  ok(r.total === 10, 'the run still reports the true total', r.total);
  ok(r.failed.length === 1 && /Show 4/.test(r.failed[0]) && /too large/.test(r.failed[0]),
     'the failure is named, with the reason', r.failed);
  ok(r.written.includes('s9'), 'shows after the bad one are still copied', r.written);
  ok(r.pagesWritten.length === 9, 'pages follow the shows that made it', r.pagesWritten.length);

  // several bad ones, scattered
  r = await run({ total: 20, failOn: ['s0','s7','s19'] });
  ok(r.moved === 17 && r.failed.length === 3, 'a bad first and last show are survivable', [r.moved, r.failed.length]);

  // the second run: Eric has 57, wants the other 561
  r = await run({ total: 100, already: Array.from({length: 57}, (_, i) => 's' + i) });
  ok(r.moved === 43, 'a repeat run copies only what is missing', r.moved);
  ok(r.skipped === 57, 'and says how many were already there', r.skipped);
  ok(!r.written.includes('s0') && r.written.includes('s57'), 'it does not rewrite what it already has', r.written.slice(0,3));

  // nothing to do
  r = await run({ total: 5, already: ['s0','s1','s2','s3','s4'] });
  ok(r.moved === 0 && r.skipped === 5 && !r.failed.length, 'a finished copy is a no-op', r);

  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
})();
