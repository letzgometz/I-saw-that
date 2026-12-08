// From the Candide entry: the slip note opened the card, above the rating and
// long before the cast it explains; the orchestra had nowhere to go; and six
// creatives could not hold a title page that credits five additional
// lyricists. These check the rendered card and the scan prompt together.
const { chromium } = require('playwright');
const fs = require('fs');
const BUILD = process.env.BUILD || '/home/claude/i-saw-that/index.html';

let bad = 0;
const ok = (c, m, x) => { console.log((c ? '  PASS  ' : '  FAIL  ') + m + (c ? '' : '  -> ' + JSON.stringify(x))); if (!c) bad++; };

(async () => {
  const src = fs.readFileSync(BUILD, 'utf8');

  // --- what the scan is told to look for ---
  ok(/creatives: up to 20 others/.test(src), 'the scan may return more than six creatives');
  ok(/additional lyrics by/i.test(src), 'and is told to catch additional-lyrics credits');
  ok(/give each person their OWN entry with the same role/.test(src),
     'and to split a shared credit into one entry per person');
  ok(/orchestra: up to \d+ entries/.test(src), 'and to read the orchestra list');
  ok(/Do not put a conductor there, nor non-playing staff/.test(src),
     'without dragging the conductor into it');
  ok(/"orchestra":\[\{"actor":"","role":""\}\]/.test(src), 'the schema has somewhere to put it');

  // --- the rendered card ---
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 430, height: 1200 } });
  const stub = `<!DOCTYPE html><meta charset="utf-8"><body><div id="app"></div><script>
${src.slice(src.indexOf('function groupCast('), src.indexOf('function groupCast(') + 900).split('\n}')[0]}\n}
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
<\/script></body>`;
  await p.setContent(stub);

  // pull the renderer's ordering straight out of the build
  const viewer = src.slice(src.indexOf("const house = [e.venue, e.city]"));
  const body = viewer.slice(0, viewer.indexOf('return h;'));
  const pos = (needle) => body.indexOf(needle);

  const iNotes = pos('e.notes');
  const iRating = pos('ratingDots(e.rating)');
  const iCast = pos('<div class="eyebrow">Cast</div>');
  const iUnder = pos('Understudies and standbys');
  const iOrch = pos('<div class="eyebrow">Orchestra</div>');

  ok(iNotes > iCast, 'the note now comes AFTER the cast it is about', { iNotes, iCast });
  ok(iNotes > iRating, 'and after the rating, instead of opening the card', { iNotes, iRating });
  ok(iUnder > iNotes, 'with the standby list following the note', { iUnder, iNotes });
  ok(iOrch > iUnder, 'and the orchestra after that', { iOrch, iUnder });

  // --- the field, the save, and the button ---
  ok(/data-field="orchestraText"/.test(src), 'there is an orchestra field to type into');
  ok(/orchestra:textToCast\(d\.orchestraText\|\|""\)/.test(src), 'and it is saved with the show');
  ok(/orchestraText: castToText\(base\.orchestra\)/.test(src), 'and reloaded when you edit');
  ok(/orchestra:\(parsed\.orchestra\|\|\[\]\)\.filter/.test(src), 'and filled by a scan');
  ok(/\(e\.orchestra\|\|\[\]\)\.map\(c => c\.actor/.test(src), 'and searchable like the cast');
  ok(/data-act="save">Save \/ file this show<\/button>/.test(src), 'the button says Save / file this show');
  ok(!/>File this show</.test(src), 'and the old wording is gone');

  await b.close();
  console.log(bad ? `\n${bad} FAILURES` : '\nall clear');
  process.exit(bad ? 1 : 0);
})();
