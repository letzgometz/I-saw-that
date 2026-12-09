// A view of how much the testers are using it. The point of the design is what
// it does NOT do: counts come from getCountFromServer, so no show document is
// ever downloaded, and the rules give the owner list on shows but never get.
const vm = require('vm');
const fs = require('fs');
const BUILD = process.env.BUILD || '/home/claude/i-saw-that/index.html';
const RULES = process.env.RULES || '/home/claude/i-saw-that/firestore.rules';
const src = fs.readFileSync(BUILD, 'utf8');

let bad = 0;
const ok = (c, m, x) => { console.log((c ? '  PASS  ' : '  FAIL  ') + m + (c ? '' : '  -> ' + JSON.stringify(x))); if (!c) bad++; };

const body = src.slice(src.indexOf('async function loadActivity(){'));
const code = body.slice(0, body.indexOf('\n}\n') + 3);

function run(store, opts = {}) {
  const fetched = [];
  const ctx = {
    console, Error, String, Object, Set, Date, Math, Promise,
    S: { activity: null }, render() {},
    db: {}, fmtDate: d => d,
    collection: (...a) => ({ path: a.slice(1).join('/') }),
    getDocs: async c => {
      fetched.push(c.path);
      if (opts.denyAt && c.path.startsWith(opts.denyAt)) { const e = new Error('nope'); e.code = 'permission-denied'; throw e; }
      const rows = store[c.path] || [];
      return { docs: rows.map(r => ({ id: r.id, data: () => r })) };
    },
    getCountFromServer: async c => {
      fetched.push('COUNT ' + c.path);
      return { data: () => ({ count: (store[c.path] || []).length }) };
    },
  };
  ctx.globalThis = ctx;
  return vm.runInNewContext(code + '\nloadActivity()', ctx).then(() => ({ a: ctx.S.activity, fetched }));
}

const store = {
  'logs': [{ id: 'A', name: "John and Kathleen", createdAt: Date.now() - 6 * 864e5, lastShowAt: Date.now() - 864e5 },
           { id: 'B', name: "Ruth's shows", createdAt: Date.now() - 3 * 864e5, lastShowAt: 0 },
           { id: 'C', name: "Quiet log", createdAt: Date.now() - 20 * 864e5, lastShowAt: Date.now() - 10 * 864e5 }],
  'logs/A/members': [{ uid: 'john', name: 'John' }, { uid: 'kath', name: 'Kathleen' }],
  'logs/B/members': [{ uid: 'ruth', name: 'Ruth' }],
  'logs/C/members': [{ uid: 'sam', name: 'Sam' }],
  'logs/A/shows': Array.from({ length: 41 }, (_, i) => ({ id: 's' + i, title: 'SECRET ' + i })),
  'logs/B/shows': [],
  'logs/C/shows': Array.from({ length: 3 }, (_, i) => ({ id: 'c' + i, title: 'SECRET c' + i })),
  'users': [{ uid: 'john', email: 'john@x.com' }, { uid: 'kath', email: 'kath@x.com' },
            { uid: 'ruth', email: 'ruth@x.com' }, { uid: 'sam', email: 'sam@x.com' },
            { uid: 'bounced', email: 'curious@x.com', updatedAt: Date.now() - 2 * 864e5 }],
};

(async () => {
  const { a, fetched } = await run(store);

  ok(a.logs.length === 3, 'every log is listed', a.logs.length);
  ok(a.logs[0].name === "John and Kathleen", 'and the most recently active comes first',
     a.logs.map(l => l.name));
  ok(a.logs.find(l => l.id === 'A').shows === 41, 'with a real show count', a.logs[0].shows);
  ok(a.logs.find(l => l.id === 'B').shows === 0, 'including an empty one', a.logs[1]);
  ok(a.logs.find(l => l.id === 'A').people.length === 2, 'and who is in it', a.logs[0].people);

  // the whole point of the design
  ok(fetched.some(f => f === 'COUNT logs/A/shows'), 'counts come from a count, not a read', fetched);
  ok(!fetched.includes('logs/A/shows'), 'no show collection is ever downloaded', fetched);
  const blob = JSON.stringify(a);
  ok(!/SECRET/.test(blob), 'so not one show title reaches the screen',
     (blob.match(/SECRET[^"]*/) || [])[0]);

  // the most useful signal: signed in, never started anything
  ok(a.strays.length === 1 && a.strays[0].email === 'curious@x.com',
     'someone who signed in and never started a log is surfaced', a.strays);
  ok(!a.strays.some(s => ['john', 'kath', 'ruth', 'sam'].includes(s.uid)),
     'and people who are in a log are not', a.strays);

  // a log whose members cannot be read must not sink the whole view
  const partial = await run(store, { denyAt: 'logs/A/members' });
  ok(partial.a.logs.length === 3, 'one unreadable members list does not lose the other logs',
     partial.a.logs.length);

  // rules not published yet is the likeliest failure, and must say so
  const denied = await run(store, { denyAt: 'logs' });
  ok(/rules have not been published/.test(denied.a.error),
     'an unpublished ruleset is named as the cause', denied.a.error);

  // ---- the rules themselves ----
  const rules = fs.readFileSync(RULES, 'utf8');
  const shows = rules.slice(rules.indexOf('match /shows/{showId}'));
  const showsBlock = shows.slice(0, shows.indexOf('match /pages'));
  ok(/allow list: if isMember\(logId\) \|\| isOwner\(\);/.test(showsBlock),
     'the owner may list shows, which is what a count needs', showsBlock.trim().split('\n').pop());
  ok(!/allow (get|read)[^;]*isOwner/.test(showsBlock),
     'but may never get or read one', showsBlock);
  ok(!/isOwner/.test(showsBlock.replace(/allow list[^;]*;/, '')),
     'and has no other grant inside the shows block');
  ok(!/allow (write|create|update|delete)[^;]*isOwner/.test(rules),
     'the owner is given no write access anywhere in the rules');
  ok(/request\.auth\.token\.email in \[/.test(rules), 'the owner is identified by verified email');

  ok(/data-act="activity"/.test(src), 'there is a button for it');
  ok(/Show titles and comments are never fetched/.test(src),
     'and the panel says plainly what it does not fetch');

  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
})();
