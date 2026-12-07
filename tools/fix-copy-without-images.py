#!/usr/bin/env python3
"""Keep the beta log to text and leave the programme images at home.

Eric's archive is 296 MB of base64 programme photographs across 437 of 618
shows. Copying it into a second log duplicates that, and Firestore's free tier
caps stored data at 1 GiB -- so the full copy would spend well over half the
quota on pictures nobody needs in order to test shared logging.

So the copy now leaves the images out by default: 618 shows, about 15 MB. The
pictures stay exactly where they are in the original log, which this never
writes to. Including them is still one button away for anyone who wants it.

And because 57 shows already arrived WITH their pages, there is a way to send
those back out again and get the space back.

Idempotent. Multi-user build only.
"""
import sys

# ---- the copy takes a choice, and defaults to leaving pictures behind ----
OLD = '''async function migrateLegacy(){
  holdTheWindow(true);
  try { return await copyEverything(); } finally { holdTheWindow(false); }
}

async function copyEverything(){'''
NEW = '''async function migrateLegacy(withPages){
  holdTheWindow(true);
  try { return await copyEverything(withPages); } finally { holdTheWindow(false); }
}

// withPages is off unless asked for. The programme photographs are ~296 MB of
// base64 across the archive; a second copy of them would eat most of the 1 GiB
// free tier to no purpose. The originals are never touched either way.
async function copyEverything(withPages){'''

OLD_PAGES = '''    // pages one at a time: a single picture that will not go cannot take the show with it
    try {
      const ps = await getDocs(collection(db, "shows", d.id, "pages"));
      for(const pg of ps.docs){
        try { await setDoc(pageDoc(d.id, pg.data().n || 0), pg.data()); pages++; } catch {}
      }
    } catch {}'''
NEW_PAGES = '''    // pages one at a time: a single picture that will not go cannot take the show with it
    if(withPages) try {
      const ps = await getDocs(collection(db, "shows", d.id, "pages"));
      for(const pg of ps.docs){
        try { await setDoc(pageDoc(d.id, pg.data().n || 0), pg.data()); pages++; } catch {}
      }
    } catch {}'''

# ---- send the pictures that already came over back out again ----
DROP = '''// 57 shows arrived with their programme pages before the copy began leaving
// them out. This gives that space back. It deletes pages in THIS log only --
// the original log is a different collection and is never touched.
async function dropPagesHere(){
  let gone = 0, kept = 0;
  const shows = (await getDocs(showsCol())).docs;
  for(let i = 0; i < shows.length; i++){
    if(i % 5 === 0){
      S.busyNote = "Clearing programme images \\u2014 " + (i + 1) + " of " + shows.length;
      render(); await new Promise(r => setTimeout(r, 0));
    }
    const d = shows[i];
    try {
      const ps = await getDocs(pagesCol(d.id));
      for(const pg of ps.docs){
        try { await deleteDoc(pg.ref); gone++; } catch { kept++; }
      }
      if(ps.docs.length) await setDoc(showDoc(d.id), { ...d.data(), pageCount: 0 });
    } catch { kept++; }
  }
  S.busyNote = "Finishing \\u2014 leave this open."; render();
  await new Promise(r => setTimeout(r, 0));
  try { await waitForPendingWrites(db); } catch {}
  S.busyNote = "";
  return { gone, kept };
}

'''

OLD_UI = '''      + '<button class="btn ghost" data-act="copyrest"' + (S.busyNote ? ' disabled' : '')
      + '>Copy anything still missing</button>';'''
NEW_UI = '''      + '<button class="btn ghost" data-act="copyrest"' + (S.busyNote ? ' disabled' : '')
      + '>Copy anything still missing</button>'
      + '<p class="small muted" style="margin:10px 0 0">Programme images are left behind: they '
      + 'are most of the size of the archive and nothing here needs them. The originals keep '
      + 'theirs.</p>'
      + '<details class="adv"><summary>More</summary>'
      + '<button class="btn ghost" data-act="copyrest:images"' + (S.busyNote ? ' disabled' : '')
      + '>Copy with programme images too</button>'
      + '<button class="btn ghost" style="margin-top:8px" data-act="droppages"'
      + (S.busyNote ? ' disabled' : '') + '>Remove programme images from this log</button>'
      + '<p class="small muted">Removing them frees the space again. It only touches this log.</p>'
      + '</details>';'''

OLD_ACT = '''  if(act==="copyrest"){
    if(S.busyNote) return;
    S.copyFailed = null;
    S.busyNote = "Looking at the original log\\u2026"; render();
    const r = await migrateLegacy();
    S.busyNote = "";
    reportCopy(r);
    return render();
  }'''
NEW_ACT = '''  if(act==="copyrest"){
    if(S.busyNote) return;
    S.copyFailed = null;
    S.busyNote = "Looking at the original log\\u2026"; render();
    const r = await migrateLegacy(arg === "images");
    S.busyNote = "";
    reportCopy(r);
    return render();
  }
  if(act==="droppages"){
    if(S.busyNote) return;
    if(!await ask("Remove the programme images from this log? The original log keeps its own.",
                  "Remove them")) return;
    S.copyFailed = null;
    S.busyNote = "Clearing programme images\\u2026"; render();
    try {
      const r = await dropPagesHere();
      say(r.gone
        ? "Removed " + r.gone + (r.gone === 1 ? " programme image" : " programme images")
          + " from this log." + (r.kept ? " " + r.kept + " would not go." : "")
        : "There were no programme images in this log.");
    } catch(err){ fail("Could not clear them: " + (err.message || err.code)); }
    S.busyNote = "";
    return render();
  }'''


def patch(path):
    s = open(path).read()
    if "dropPagesHere" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD, NEW, "copy signature"),
                            (OLD_PAGES, NEW_PAGES, "page loop"),
                            (OLD_UI, NEW_UI, "stats controls"),
                            (OLD_ACT, NEW_ACT, "actions")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    anchor = "// Closing the window mid-copy is what cost 561 shows. Ask first."
    assert anchor in s, f"{path}: guard anchor not found"
    s = s.replace(anchor, DROP + anchor, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
