#!/usr/bin/env python3
"""Read the photos you already took, again.

The pages are kept with the show, but nothing could re-read them: readProgram
only ever saw S.pending -- pages added in this sitting. To pick up any
improvement to the reading you had to photograph the program a second time.

That matters right now. Anything scanned before v64 was read under a
six-creative cap and with no orchestra field at all, so Candide lost five
lyricists and every musicians page ever photographed went unread. The images
are all still there.

So the edit form gets "Read these pages again". It sends the stored pages back
to be read and replaces what the program tells us -- title, kind, venue,
company, director, dates, creatives, cast, standbys, orchestra -- while
keeping what YOU wrote: your rating, your comments, who went, and your notes.
A note the reading finds that is not already there is added to yours rather
than replacing them.

The archived image is slightly smaller than the one originally sent (1100px
at .62 against 1400 at .75, because the archive has to fit Firestore's 1 MB
document limit), so a re-read is a little lower resolution than the first. In
practice it still reads a cast list; where it does not, the pages are still
there and nothing is lost.

It costs one scan against the daily limit, and says so.

Idempotent. Applies to both builds.
"""
import sys

RESCAN = '''// Re-read the pages already stored with a show. readProgram only ever saw
// pages added in this sitting, so there was no way to benefit from a better
// prompt without photographing the program again.
async function rescanDraft(){
  const d = S.draft;
  const pages = (d && d.pageViews || []).map(p => p.full).filter(Boolean);
  if(!pages.length) return fail("There are no stored pages to read.");

  S.busy = true; S.error = ""; render();
  try {
    const parsed = await readProgram(pages);
    const di = parsed.dateInfo || {};
    const info = { exact:di.exact||"", monthYear:di.monthYear||"", rangeStart:di.rangeStart||"",
                   rangeEnd:di.rangeEnd||"", printed:di.printed||"" };

    // What the program says is replaced. What you wrote is kept.
    d.title = parsed.title || d.title;
    d.kind = KINDS.includes(parsed.kind) ? parsed.kind : d.kind;
    d.director = parsed.director || d.director;
    d.company = parsed.company || d.company;
    d.venue = parsed.venue || d.venue;
    d.city = parsed.city || d.city;
    if(info.exact || info.monthYear || info.printed) d.dateInfo = info;
    const was = {
      creatives: d.creativesText, cast: d.castText,
      understudies: d.understudyText, orchestra: d.orchestraText,
    };
    if((parsed.creatives||[]).length) d.creativesText = (parsed.creatives||[]).map(c => (c.role ? c.role + ": " : "") + c.name).join("\\n");
    if((parsed.cast||[]).length) d.castText = castToText(parsed.cast);
    if((parsed.understudies||[]).length) d.understudyText = castToText(parsed.understudies);
    if((parsed.orchestra||[]).length) d.orchestraText = castToText(parsed.orchestra);

    // a note from the reading joins yours rather than replacing it
    const note = (parsed.notes||"").trim();
    if(note && !(d.notes||"").includes(note)) d.notes = d.notes ? d.notes + " " + note : note;

    const grew = [];
    const count = t => (t||"").split("\\n").filter(l => l.trim()).length;
    if(count(d.creativesText) > count(was.creatives)) grew.push("credits");
    if(count(d.castText) > count(was.cast)) grew.push("cast");
    if(count(d.understudyText) > count(was.understudies)) grew.push("standbys");
    if(count(d.orchestraText) > count(was.orchestra)) grew.push("orchestra");
    say(grew.length
      ? "Read again \\u2014 more " + grew.join(", ") + " than before. Check it, then save."
      : "Read again. Nothing new came out of it; check it, then save.");
  } catch(err){ S.error = err.message || "Something went wrong reading those pages."; }
  S.busy = false; render();
}

'''

OLD_BTN = """  h += '<div style="margin-bottom:14px">' + addPageButtons("draft", (d.pageViews||[]).length > 0) + '</div>';"""
NEW_BTN = """  h += '<div style="margin-bottom:14px">' + addPageButtons("draft", (d.pageViews||[]).length > 0)
    + ((d.pageViews||[]).length
       ? '<button class="btn ghost" data-act="rescan"' + (S.busy || S.adding ? ' disabled' : '') + '>'
         + (S.busy ? '<span class="spin">\\u25e0</span> Reading the pages again\\u2026'
                   : 'Read these pages again')
         + '</button>'
         + '<p class="tiny muted" style="margin:6px 0 0">Re-reads the photos already here and '
         + 'replaces what the program says \\u2014 title, cast, credits, orchestra, dates. Your '
         + 'rating, comments, notes and who-saw-it are kept. Uses one of your scans for the day.</p>'
       : '')
    + '</div>';"""

OLD_ACT = """  if(act==="scan") return scanPending();"""
NEW_ACT = """  if(act==="scan") return scanPending();
  if(act==="rescan"){
    if(S.busy || S.adding) return;
    if(!await askYesNo("Read these pages again?",
         "What the program says \\u2014 title, cast, credits, orchestra, dates \\u2014 is replaced "
         + "by whatever the reading finds. Your rating, comments, notes and who-saw-it are kept. "
         + "Nothing is saved until you press save.", "Read them again")) return;
    return rescanDraft();
  }"""


def patch(path):
    s = open(path).read()
    if "function rescanDraft" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert OLD_BTN in s, f"{path}: draft page buttons not found"
    s = s.replace(OLD_BTN, NEW_BTN, 1); n += 1
    assert OLD_ACT in s, f"{path}: scan action not found"
    s = s.replace(OLD_ACT, NEW_ACT, 1); n += 1
    anchor = "async function scanPending(){"
    assert anchor in s, f"{path}: scanPending not found"
    s = s.replace(anchor, RESCAN + anchor, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
