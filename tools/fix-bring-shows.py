#!/usr/bin/env python3
"""Joining a log showed you THEIR shows and left yours behind.

Lois had a log with two shows of her own. She redeemed Eric's invitation, and
the screen filled with his 57. Nothing was transferred and nothing was lost --
her log is intact and still listed -- but 'yours, mine and ours' does not work
if joining means abandoning your own history in a log you have to switch away
to see.

The missing step is bringing your shows WITH you. This copies the shows from
another log you belong to into the one you are in, tagged as attended by you,
so they land as 'mine' inside 'ours' and the seen-by filter tells them apart
immediately.

  - The source log is never changed. Copy, not move; run it, dislike it, go
    back -- your originals are where they were.
  - Shows already here are skipped, so it can be run twice without doubling.
  - Programme images stay behind, as everywhere else in the beta.
  - A show that already records who attended keeps that; only untagged ones
    are claimed for you.

Idempotent. Multi-user build only.
"""
import sys

BRING = '''// Bring your own history into a shared log. The source log is read, never
// written -- if this turns out to be the wrong idea, the originals are
// untouched and you can switch back to them.
async function bringShowsFrom(srcId){
  let src = [];
  try { src = (await getDocs(collection(db, "logs", srcId, "shows"))).docs; }
  catch(err){ return { moved:0, skipped:0, failed:["Could not read that log \\u2014 " + (err.message || err.code)], total:0 }; }

  const have = new Set();
  try { (await getDocs(showsCol())).forEach(d => have.add(d.id)); } catch {}

  let moved = 0, skipped = 0;
  const failed = [];
  for(let i = 0; i < src.length; i++){
    if(i % 5 === 0){
      S.busyNote = "Bringing your shows across \\u2014 " + (i + 1) + " of " + src.length;
      render(); await new Promise(r => setTimeout(r, 0));
    }
    const d = src[i], data = d.data() || {};
    if(have.has(d.id)){ skipped++; continue; }
    try {
      // claim it for whoever is doing this, unless it already says who went
      const who = (data.attendedBy && data.attendedBy.length) ? data.attendedBy : [S.user.uid];
      await setDoc(showDoc(d.id), Object.assign({}, data, { attendedBy: who, pageCount: 0 }));
      moved++;
    } catch(err){ failed.push((data.title || d.id) + " \\u2014 " + (err.message || err.code)); }
  }

  S.busyNote = "Finishing \\u2014 leave this open."; render();
  await new Promise(r => setTimeout(r, 0));
  try { await waitForPendingWrites(db); } catch(err){ failed.push("Upload did not finish \\u2014 " + (err.message || err.code)); }
  S.busyNote = "";
  return { moved, skipped, failed, total: src.length };
}

'''

OLD_UI = """        + (l.id === S.logId ? ''
           : '<button class="btn sm ghost" data-act="switchlog:' + esc(l.id) + '"'
             + (S.busyNote ? ' disabled' : '') + '>Open</button>')
        + '</div>';"""

NEW_UI = """        + (l.id === S.logId ? ''
           : '<span><button class="btn sm ghost" data-act="bringshows:' + esc(l.id) + '"'
             + (S.busyNote ? ' disabled' : '') + '>Bring its shows here</button> '
             + '<button class="btn sm ghost" data-act="switchlog:' + esc(l.id) + '"'
             + (S.busyNote ? ' disabled' : '') + '>Open</button></span>')
        + '</div>';"""

OLD_NOTE = """    h += '<p class="small muted" style="margin:14px 0 6px">Logs you are in:</p>';"""
NEW_NOTE = """    h += '<p class="small muted" style="margin:14px 0 6px">Logs you are in. '
      + '<b>Open</b> switches to one. <b>Bring its shows here</b> copies them into the log you '
      + 'are in now, marked as seen by you \\u2014 that is how two separate histories become one '
      + 'shared log with a seen-by filter. The other log is never changed.</p>';"""

OLD_ACT = """  if(act==="switchlog"){"""
NEW_ACT = """  if(act==="bringshows"){
    if(S.busyNote) return;
    const from = (S.myLogs || []).find(l => l.id === arg);
    const into = (S.log && S.log.name) || "this log";
    if(!await ask("Copy the shows from \\u201c" + ((from && from.name) || "that log")
        + "\\u201d into \\u201c" + into + "\\u201d? They will be marked as seen by you. "
        + "Nothing is removed from the other log.", "Bring them across")) return;
    S.copyFailed = null;
    S.busyNote = "Reading that log\\u2026"; render();
    try {
      const r = await bringShowsFrom(arg);
      const bits = [];
      if(r.moved) bits.push(r.moved + (r.moved === 1 ? " show" : " shows"));
      if(r.skipped) bits.push(r.skipped + " already here");
      if((r.failed || []).length){
        S.copyFailed = r.failed;
        fail("Brought " + (bits.join(", ") || "nothing") + ". "
          + r.failed.length + " would not copy \\u2014 listed below. The other log is untouched.");
      } else {
        say(bits.length ? "Brought " + bits.join(", ") + "." : "Nothing left to bring across.");
      }
    } catch(err){ fail("Could not bring them across: " + (err.message || err.code)); }
    S.busyNote = "";
    return render();
  }
  if(act==="switchlog"){"""


def patch(path):
    s = open(path).read()
    if "bringShowsFrom" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_UI, NEW_UI, "logs list"),
                            (OLD_NOTE, NEW_NOTE, "logs note"),
                            (OLD_ACT, NEW_ACT, "action")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    anchor = "async function switchLog(id){"
    assert anchor in s, f"{path}: switchLog not found"
    s = s.replace(anchor, BRING + anchor, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
