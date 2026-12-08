// Anything scanned before v64 was read under a six-creative cap with no
// orchestra field. The photos were kept but nothing could re-read them, so the
// only way to pick up a better reading was to photograph the program again.
// These drive a re-read of stored pages and check what it keeps.
const vm = require('vm');
const fs = require('fs');
const src = fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html', 'utf8');

let bad = 0;
const ok = (c, m, x) => { console.log((c ? '  PASS  ' : '  FAIL  ') + m + (c ? '' : '  -> ' + JSON.stringify(x))); if (!c) bad++; };

const body = src.slice(src.indexOf('async function rescanDraft(){'));
const code = body.slice(0, body.indexOf('\n}\n') + 3);

function run(parsed, draft, pages) {
  const said = [];
  const ctx = {
    console, Error, String, Object, KINDS: ["Theatre", "Musical", "Opera", "Classical", "Jazz", "Cabaret", "Dance", "Other"],
    S: { draft: draft, busy: false, error: "" },
    render() {}, say: m => said.push(['say', m]), fail: m => said.push(['fail', m]),
    castToText: c => (c || []).map(x => x.actor + (x.role ? " as " + x.role : "")).join("\n"),
    readProgram: async imgs => { ctx.sentImages = imgs; if (parsed instanceof Error) throw parsed; return parsed; },
  };
  ctx.globalThis = ctx;
  return vm.runInNewContext(code + '\nrescanDraft()', ctx)
    .then(() => ({ draft: ctx.S.draft, said, sent: ctx.sentImages, err: ctx.S.error }));
}

const base = () => ({
  title: "Candide", kind: "Opera", director: "Francesca Zambello", company: "LA Opera",
  venue: "Dorothy Chandler Pavilion", city: "Los Angeles",
  dateInfo: { exact: "2026-12-02", monthYear: "", rangeStart: "", rangeEnd: "", printed: "DECEMBER 2026" },
  creativesText: "Composer: Leonard Bernstein\nBook: Hugh Wheeler",
  castText: "Scott Bakula as Voltaire", understudyText: "", orchestraText: "",
  notes: "Slip: Baroness played by Erin Alford.",
  impressions: "Wonderful singing. QED", rating: 4, attendedBy: ["eric", "janine"],
  pageViews: [{ full: "data:image/jpeg;base64,AAA", thumb: "t1" },
              { full: "data:image/jpeg;base64,BBB", thumb: "t2" }],
});

(async () => {
  // the whole point: a better reading of the SAME photos
  const richer = {
    title: "Candide", kind: "Opera", director: "Francesca Zambello", company: "LA Opera",
    venue: "Dorothy Chandler Pavilion", city: "Los Angeles",
    dateInfo: { exact: "2026-12-02", printed: "DECEMBER 2026" },
    creatives: [{ role: "Composer", name: "Leonard Bernstein" }, { role: "Book", name: "Hugh Wheeler" },
                { role: "Additional lyrics", name: "Stephen Sondheim" },
                { role: "Additional lyrics", name: "Dorothy Parker" }],
    cast: [{ actor: "Scott Bakula", role: "Voltaire" }, { actor: "Patti LuPone", role: "The Old Lady" }],
    understudies: [], orchestra: [{ actor: "Jane Doe", role: "Principal Oboe" }], notes: "",
  };
  let r = await run(richer, base());
  ok(r.sent.length === 2 && /base64/.test(r.sent[0]),
     'the stored photos are what gets sent, not nothing', r.sent && r.sent.length);
  ok(/Additional lyrics: Stephen Sondheim/.test(r.draft.creativesText),
     'the lyricists the old six-cap dropped now arrive', r.draft.creativesText);
  ok(/Jane Doe as Principal Oboe/.test(r.draft.orchestraText),
     'and the orchestra, which had nowhere to go before', r.draft.orchestraText);
  ok(/Patti LuPone/.test(r.draft.castText), 'the cast is refreshed', r.draft.castText);

  // what you wrote must survive
  ok(r.draft.rating === 4, 'your rating is kept', r.draft.rating);
  ok(r.draft.impressions === "Wonderful singing. QED", 'your comments are kept', r.draft.impressions);
  ok(JSON.stringify(r.draft.attendedBy) === '["eric","janine"]', 'who saw it is kept', r.draft.attendedBy);
  ok(/Slip: Baroness played by Erin Alford/.test(r.draft.notes), 'and your notes are kept', r.draft.notes);
  const gained = (r.said[0] || [])[1] || '';
  ok(/more /.test(gained) && /credits/.test(gained) && /orchestra/.test(gained),
     'and it says what it gained', gained);

  // a note from the reading joins yours rather than replacing them
  r = await run(Object.assign({}, richer, { notes: "Ticket: Wed 7:30pm, Orch H12" }), base());
  ok(/Erin Alford/.test(r.draft.notes) && /Orch H12/.test(r.draft.notes),
     'a new note is added to yours, not substituted for them', r.draft.notes);
  r = await run(Object.assign({}, richer, { notes: "Slip: Baroness played by Erin Alford." }), base());
  ok((r.draft.notes.match(/Erin Alford/g) || []).length === 1,
     'and a note you already have is not doubled', r.draft.notes);

  // a thin reading must not wipe a good record
  r = await run({ title: "", kind: "", director: "", company: "", venue: "", city: "",
                  dateInfo: {}, creatives: [], cast: [], understudies: [], orchestra: [], notes: "" }, base());
  ok(r.draft.title === "Candide", 'an empty reading does not erase the title', r.draft.title);
  ok(/Scott Bakula/.test(r.draft.castText), 'nor the cast you already had', r.draft.castText);
  ok(r.draft.dateInfo.exact === "2026-12-02", 'nor the date', r.draft.dateInfo);
  ok(/Nothing new/.test((r.said[0] || [])[1] || ''), 'and it admits it found nothing', r.said);

  // failures and empties
  r = await run(new Error("over the daily limit"), base());
  ok(/over the daily limit/.test(r.err), 'a failed reading reports why and changes nothing', r.err);
  ok(r.draft.title === "Candide", 'leaving the record as it was', r.draft.title);

  r = await run(richer, Object.assign(base(), { pageViews: [] }));
  ok((r.said[0] || [])[0] === 'fail', 'a show with no stored pages says so', r.said);

  ok(/data-act="rescan"/.test(src), 'the button exists');
  ok(/Your\s+rating, comments, notes and who-saw-it are kept/.test(src.replace(/\s+/g, ' ')),
     'and says what it keeps before you press it');
  ok(/Uses one of your scans for the day/.test(src), 'and that it costs a scan');

  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
})();
