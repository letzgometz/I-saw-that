#!/usr/bin/env python3
"""The archive copy stopped at 57 of 618, and there was no way to resume it.

Two faults.

The copy wrote each show and all of its programme pages as one batch, and the
whole run was one try/catch. So a single show that a batch could not take --
most likely one carrying several large photographs, since a batch is capped at
10 MiB and the pages are base64 inside the documents -- threw, and the loop
stopped dead at that show. Everything after it was never attempted. Eric got
57 and an error he did not notice.

And there was no second chance. The Welcome screen with the copy button only
appears before you have a log, so once the partial copy left him inside one,
the remaining 561 shows were unreachable.

Now:

  - Each show is one write, and each page is its own write. A show too big to
    carry its pictures still arrives; one unwriteable page costs that page.
  - A show that fails is recorded and the run continues. The report says how
    many arrived, how many pages, and names what did not make it.
  - The run skips what is already there, so it can be run again and only
    fetches the gap. Stats offers that to the two people who have an original
    log to copy from.

Idempotent. Multi-user build only; the live build has nothing to migrate.
"""
import sys

OLD = '''async function migrateLegacy(){
  const snap = await getDocs(collection(db, "shows"));
  const docs = snap.docs;
  let moved = 0, pages = 0;
  for(let i = 0; i < docs.length; i++){
    if(i % 10 === 0){
      S.busyNote = "Copying your archive \\u2014 " + i + " of " + docs.length;
      render(); await new Promise(r => setTimeout(r, 0));
    }
    const d = docs[i];
    const b = writeBatch(db);
    b.set(showDoc(d.id), d.data());
    try {
      const ps = await getDocs(collection(db, "shows", d.id, "pages"));
      ps.forEach(pg => { b.set(pageDoc(d.id, pg.data().n || 0), pg.data()); pages++; });
    } catch {}
    await b.commit();
    moved++;
  }
  S.busyNote = "";
  return { moved, pages };
}'''

NEW = '''// Copying 618 shows must not be all-or-nothing. It used to write each show and
// every one of its pages as a single batch inside a single try/catch, so one
// show a batch could not carry -- a batch is capped at 10 MiB and the programme
// photographs live base64 inside the documents -- threw and stopped the run
// where it stood. Now each write stands alone, a failure is recorded rather
// than fatal, and anything already copied is skipped so this can be run again
// to fetch only the gap.
async function migrateLegacy(){
  let docs = [];
  try { docs = (await getDocs(collection(db, "shows"))).docs; }
  catch(err){ return { moved:0, pages:0, failed:[], total:0, unreadable:true }; }

  const have = new Set();
  try { (await getDocs(showsCol())).forEach(d => have.add(d.id)); } catch {}

  let moved = 0, pages = 0, skipped = 0;
  const failed = [];
  for(let i = 0; i < docs.length; i++){
    if(i % 5 === 0){
      S.busyNote = "Copying your archive \\u2014 " + (i + 1) + " of " + docs.length
        + (failed.length ? " (" + failed.length + " would not copy)" : "");
      render(); await new Promise(r => setTimeout(r, 0));
    }
    const d = docs[i], data = d.data() || {};
    if(have.has(d.id)){ skipped++; continue; }

    try { await setDoc(showDoc(d.id), data); moved++; }
    catch(err){ failed.push((data.title || d.id) + " \\u2014 " + (err.message || err.code)); continue; }

    // pages one at a time: a single picture that will not go cannot take the show with it
    try {
      const ps = await getDocs(collection(db, "shows", d.id, "pages"));
      for(const pg of ps.docs){
        try { await setDoc(pageDoc(d.id, pg.data().n || 0), pg.data()); pages++; } catch {}
      }
    } catch {}
  }
  S.busyNote = "";
  return { moved, pages, failed, skipped, total: docs.length };
}'''

OLD_CALL = '''      const r = await migrateLegacy();
      S.busyNote = ""; S.legacyCount = null;
      openLog(id);
      say("Copied " + r.moved + " shows and " + r.pages + " programme pages into your log");'''

NEW_CALL = '''      const r = await migrateLegacy();
      S.busyNote = ""; S.legacyCount = null;
      openLog(id);
      reportCopy(r);'''

REPORT = '''// Say plainly what arrived and what did not. A copy that quietly brings 57 of
// 618 and calls it done is worse than one that admits the gap.
function reportCopy(r){
  if(r.unreadable) return fail("Could not read the original log from here.");
  const bits = [];
  if(r.moved) bits.push(r.moved + (r.moved === 1 ? " show" : " shows"));
  if(r.pages) bits.push(r.pages + (r.pages === 1 ? " programme page" : " programme pages"));
  if(r.skipped) bits.push(r.skipped + " already here");
  if((r.failed || []).length){
    S.copyFailed = r.failed;
    return fail("Copied " + (bits.join(", ") || "nothing") + ". "
      + r.failed.length + (r.failed.length === 1 ? " show" : " shows")
      + " would not copy \\u2014 they are listed under Stats, and the originals are untouched.");
  }
  say(bits.length ? "Copied " + bits.join(", ") + "." : "Nothing left to copy.");
}

'''


def patch(path):
    s = open(path).read()
    if "function reportCopy" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    assert OLD in s, "migrateLegacy"
    s = s.replace(OLD, NEW); n += 1

    assert OLD_CALL in s, "caller"
    s = s.replace(OLD_CALL, NEW_CALL); n += 1

    anchor = "async function migrateLegacy(){"
    s = s.replace("// Copying 618 shows must not be all-or-nothing.",
                  REPORT + "// Copying 618 shows must not be all-or-nothing.", 1); n += 1

    # ---- a way to run it again, for the two people who have an original ----
    old = """  h += '<div class="hr"></div><div class="eyebrow">Your account</div>'"""
    assert old in s, "stats anchor"
    s = s.replace(old, """  // Only the two people with an original log see this; for everybody else there
  // is nothing on the other side of it.
  if(ORIGINALS.indexOf((S.user && S.user.email) || "") >= 0){
    h += '<div class="hr"></div><div class="eyebrow">Your original log</div>'
      + '<p class="small muted" style="margin-top:0">Copies across anything the original log has '
      + 'that this one does not. Safe to run as often as you like \\u2014 it skips what is already '
      + 'here and never changes the original.</p>'
      + '<button class="btn ghost" data-act="copyrest"' + (S.busyNote ? ' disabled' : '')
      + '>Copy anything still missing</button>';
    if((S.copyFailed || []).length){
      h += '<p class="small" style="margin-top:12px;color:var(--brass)">These would not copy:</p>'
        + '<ul class="small muted" style="padding-left:18px;margin:6px 0 0">'
        + S.copyFailed.slice(0,12).map(function(t){ return '<li>' + esc(t) + '</li>'; }).join('')
        + ((S.copyFailed||[]).length > 12 ? '<li>and ' + (S.copyFailed.length - 12) + ' more</li>' : '')
        + '</ul>';
    }
  }

""" + old); n += 1

    old = '  if(act==="clearerr"){ S.error = ""; return render(); }'
    assert old in s, "act anchor"
    s = s.replace(old, old + """
  if(act==="copyrest"){
    if(S.busyNote) return;
    S.copyFailed = null;
    S.busyNote = "Looking at the original log\\u2026"; render();
    const r = await migrateLegacy();
    S.busyNote = "";
    reportCopy(r);
    return render();
  }"""); n += 1

    old = "  dead: false, ask: null,"
    assert old in s, "state"
    s = s.replace(old, '  dead: false, ask: null, copyFailed: null,\n'
                       '  // the two addresses with an original log behind them\n'
                       '  ' + '').replace("  dead: false, ask: null, copyFailed: null,\n  \n",
                                          "  dead: false, ask: null, copyFailed: null,\n"); n += 1

    anchor = "const S = {"
    assert anchor in s, "S"
    s = s.replace(anchor, 'const ORIGINALS = ["ericpeterbrown@gmail.com", "janinepaver@gmail.com"];\n\n' + anchor, 1); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
