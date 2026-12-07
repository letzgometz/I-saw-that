// The copy stopped at 57 of 618 because every show and all its pages went in
// one batch inside one try/catch: the first show a batch would not take killed
// the run. These assert the new shape -- one bad show costs that show only, and
// a second run copies the gap rather than starting over.
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html','utf8');
// the copy routine, whatever it is called in this build
const start = [/async function copyEverything\(/, /async function migrateLegacy\(/]
  .map(re => src.search(re)).find(i => i >= 0);
const body = src.slice(start);
const code = body.slice(0, body.indexOf('\n}\n') + 3);

let bad = 0;
const ok = (c,m,x) => { console.log((c?'  PASS  ':'  FAIL  ')+m+(c?'':'  -> '+JSON.stringify(x))); if(!c) bad++; };

function run({ total, failOn = [], already = [], serverHas = null, withPages = false }){
  const legacy = Array.from({length: total}, (_, i) => ({
    id: 's' + i, data: () => ({ title: 'Show ' + i })
  }));
  const written = [], pagesWritten = [];
  const ctx = {
    S: { busyNote: "" }, render(){}, console, setTimeout, Set, Promise, Error, String,
    waitForPendingWrites: async () => {},
    // serverHas simulates an upload cut short: the local cache resolved every
    // write, but the backend only ever received some of them.
    getCountFromServer: async () => ({ data: () => ({
      count: serverHas === null ? already.length + written.length : serverHas }) }),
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
  ctx.WITHPAGES = withPages;
  ctx.globalThis = ctx;
  return vm.runInNewContext(code + '\ncopyEverything(WITHPAGES)', ctx)
    .then(r => ({ ...r, written, pagesWritten }));
}

(async () => {
  // the actual failure: a show mid-run that no batch will carry
  let r = await run({ total: 10, failOn: ['s4'], withPages: true });
  ok(r.moved === 9, 'one unwriteable show costs only that show', r.moved);
  ok(r.total === 10, 'the run still reports the true total', r.total);
  ok(r.failed.length === 1 && /Show 4/.test(r.failed[0]) && /too large/.test(r.failed[0]),
     'the failure is named, with the reason', r.failed);
  ok(r.written.includes('s9'), 'shows after the bad one are still copied', r.written);
  ok(r.pagesWritten.length === 9, 'pages follow the shows that made it', r.pagesWritten.length);

  // 296 MB of programme photographs must not ride along by default
  r = await run({ total: 10 });
  ok(r.moved === 10, 'the default copy still brings every show', r.moved);
  ok(r.pagesWritten.length === 0 && r.pages === 0,
     'but leaves the programme images behind unless asked', r.pagesWritten.length);
  r = await run({ total: 10, withPages: true });
  ok(r.pages === 10, 'and brings them when asked', r.pages);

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

  // the bug that actually cost 561 shows: every local write resolved, the
  // upload was still in flight, and closing the Incognito window binned it
  r = await run({ total: 618, serverHas: 57 });
  ok(r.moved === 618, 'all 618 local writes resolve, as they did for Eric', r.moved);
  ok(r.confirmed === 57, 'but the server-confirmed count is the truth', r.confirmed);
  ok(r.confirmed < r.moved, 'so the run can tell it was cut short', [r.confirmed, r.moved]);

  // and when the upload does finish, the two agree and nothing is cried wolf over
  r = await run({ total: 30 });
  ok(r.confirmed === r.moved && r.confirmed === 30, 'a finished upload confirms every show', [r.confirmed, r.moved]);

  // reportCopy must refuse to call a cut-short upload a success
  const fs2 = require('fs');
  const rep = src.slice(src.indexOf('function reportCopy('));
  const repCode = rep.slice(0, rep.indexOf('\n}\n') + 3);
  const said = [];
  const rctx = { S: {}, console,
    say: m => said.push(['say', m]), fail: m => said.push(['fail', m]) };
  rctx.globalThis = rctx;
  vm.runInNewContext(repCode + '\nthis.reportCopy = reportCopy;', rctx);

  said.length = 0;
  rctx.reportCopy({ moved: 618, pages: 1206, skipped: 0, failed: [], confirmed: 57, total: 618 });
  ok(said[0][0] === 'fail', 'a cut-short upload is reported as a failure, not a success', said[0]);
  ok(/57 of 618/.test(said[0][1]), 'and it says how many really made it', said[0][1]);
  ok(/run the copy again/.test(said[0][1]), 'and tells you what to do about it', said[0][1]);

  said.length = 0;
  rctx.reportCopy({ moved: 618, pages: 1206, skipped: 0, failed: [], confirmed: 618, total: 618 });
  ok(said[0][0] === 'say', 'a complete copy is still reported as a success', said[0]);

  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
})();
