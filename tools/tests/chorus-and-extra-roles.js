// The LA Opera Candide page carries three lists the app could not hold:
// ADDITIONAL ROLES (twelve singers with named parts), LA OPERA CHORUS
// (fourteen by voice part) and an orchestra of about 53 across sixteen
// sections -- more than the cap of 40 the field shipped with.
const vm = require('vm');
const fs = require('fs');
const src = fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html', 'utf8');

let bad = 0;
const ok = (c, m, x) => { console.log((c ? '  PASS  ' : '  FAIL  ') + m + (c ? '' : '  -> ' + JSON.stringify(x))); if (!c) bad++; };

// --- what the reader is told ---
ok(/cast: up to 60 performers/.test(src), 'the cast may run past the principals');
ok(/ADDITIONAL ROLES, OTHER ROLES, ALSO APPEARING/.test(src),
   'and the reader is told to take in the additional-roles lists, not just the first');
ok(/Erin Alford \/ NURSE, SHEEP/.test(src), 'with a worked example from the page itself');
ok(/orchestra: up to 80 entries/.test(src), 'the orchestra is wide enough for a full opera pit');
ok(/read every section, strings through percussion, not only the first column/.test(src),
   'and the reader is warned the list runs across columns');
ok(/music librarian or orchestra personnel manager/.test(src),
   'while non-playing staff are kept out of it');
ok(/chorus: up to 60 singers or dancers/.test(src), 'there is a chorus instruction');
ok(/anyone credited with a character goes in cast instead/.test(src),
   'and a clear line between chorus and cast');
ok(/"chorus":\[\{"actor":"","role":""\}\]/.test(src), 'the schema has somewhere to put it');

// --- the field, the save, the card ---
ok(/data-field="chorusText"/.test(src), 'there is a chorus field to type into');
ok(/chorus:textToCast\(d\.chorusText\|\|""\)/.test(src), 'and it is saved with the show');
ok(/chorusText: castToText\(base\.chorus\)/.test(src), 'and reloaded when you edit');
ok(/chorus:\(parsed\.chorus\|\|\[\]\)\.filter/.test(src), 'and filled by a scan');
ok(/\(e\.chorus\|\|\[\]\)\.map\(c => c\.actor/.test(src), 'and searchable');
ok(/<div class="eyebrow">Chorus and ensemble<\/div>/.test(src), 'and shown on the card');

// order on the card: cast, note, standbys, orchestra, chorus
const viewer = src.slice(src.indexOf("const house = [e.venue, e.city]"));
const body = viewer.slice(0, viewer.indexOf('return h;'));
const at = n => body.indexOf(n);
ok(at('<div class="eyebrow">Orchestra</div>') > at('Understudies and standbys'),
   'the orchestra follows the standbys');
ok(at('Chorus and ensemble') > at('<div class="eyebrow">Orchestra</div>'),
   'and the chorus follows the orchestra');

// --- a re-read picks it all up ---
const rbody = src.slice(src.indexOf('async function rescanDraft(){'));
const rcode = rbody.slice(0, rbody.indexOf('\n}\n') + 3);
const draft = {
  title: "Candide", kind: "Opera", castText: "Scott Bakula as Voltaire",
  creativesText: "", understudyText: "", orchestraText: "", chorusText: "",
  notes: "", impressions: "keep me", rating: 5, attendedBy: ["eric"],
  pageViews: [{ full: "data:image/jpeg;base64,AAA" }], dateInfo: {},
};
const parsed = {
  title: "Candide", kind: "Opera", dateInfo: {}, creatives: [], understudies: [],
  cast: [{ actor: "Scott Bakula", role: "Voltaire" },
         { actor: "Erin Alford", role: "Nurse, Sheep" },
         { actor: "Gibran Mahmud", role: "Grand Inquisitor, King of El Dorado" }],
  orchestra: [{ actor: "Alyssa Park", role: "First Violin, Concertmaster" },
              { actor: "Doug Tornquist", role: "Tuba, Principal" }],
  chorus: [{ actor: "Christina Borgioli", role: "Soprano" },
           { actor: "Steve Pence", role: "Bass" }],
  notes: "",
};
const ctx = {
  console, Error, String, Object,
  KINDS: ["Theatre", "Musical", "Opera", "Classical", "Jazz", "Cabaret", "Dance", "Other"],
  S: { draft, busy: false, error: "" }, render() {},
  say: m => (ctx.said = m), fail: m => (ctx.said = m),
  castToText: c => (c || []).map(x => x.actor + (x.role ? " as " + x.role : "")).join("\n"),
  readProgram: async () => parsed,
};
ctx.globalThis = ctx;

vm.runInNewContext(rcode + '\nrescanDraft()', ctx).then(() => {
  ok(/Erin Alford as Nurse, Sheep/.test(draft.castText),
     'a re-read brings the additional roles into the cast', draft.castText);
  ok(/Christina Borgioli as Soprano/.test(draft.chorusText),
     'and the chorus into its own field', draft.chorusText);
  ok(/Alyssa Park as First Violin, Concertmaster/.test(draft.orchestraText),
     'and the section and chair stay together', draft.orchestraText);
  ok(draft.rating === 5 && draft.impressions === "keep me",
     'while what you wrote is still kept', [draft.rating, draft.impressions]);
  ok(/chorus/.test(ctx.said || ''), 'and the chorus is named in what it gained', ctx.said);

  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
});
