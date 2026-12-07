#!/usr/bin/env python3
"""57 of 618 arrived and nothing reported an error, because nothing failed.

The build runs Firestore with persistentLocalCache. Under that cache a write
resolves as soon as it is in the LOCAL store -- the server has not seen it yet.
So the copy loop raced through all 618 shows, every await resolved, and the run
reported success while the upload was still in progress in the background. Eric
was in an Incognito window; closing it discarded the cache, and with it every
write that had not yet reached the server. 57 had. 561 were thrown away.

Nothing in the diagnosis was about size: show #58 in id order is "Concert at
the Brests", which has no programme pages at all, no page document comes within
half of Firestore's 1 MiB cap, and no show's batch approached 10 MiB.

So the copy now:

  - awaits waitForPendingWrites(db) before claiming anything, which resolves
    only once the backend has acknowledged every pending write, and says that
    this upload is the slow part rather than looking stalled;
  - counts what is actually on the SERVER with getCountFromServer and reports
    that number, not the number of local writes it issued;
  - holds the window during the upload, so closing the tab asks first.

Idempotent. Multi-user build only; the live build has nothing to migrate.
"""
import sys

OLD_IMPORT = """  query, where, limit, arrayUnion, arrayRemove }"""
NEW_IMPORT = """  query, where, limit, arrayUnion, arrayRemove, waitForPendingWrites, getCountFromServer }"""

OLD_TAIL = """  S.busyNote = "";
  return { moved, pages, failed, skipped, total: docs.length };
}"""

NEW_TAIL = """  // Every await above resolved against the local cache, which is NOT the
  // server. This is where the upload actually happens, and on a large archive
  // it is by far the slow part -- so say so rather than looking stalled.
  S.busyNote = "Uploading to the server \\u2014 the slow part. Leave this open.";
  render(); await new Promise(r => setTimeout(r, 0));
  let confirmed = null;
  try {
    await waitForPendingWrites(db);
    confirmed = (await getCountFromServer(showsCol())).data().count;
  } catch(err){ failed.push("Upload did not finish \\u2014 " + (err.message || err.code)); }

  S.busyNote = "";
  return { moved, pages, failed, skipped, confirmed, total: docs.length };
}"""

OLD_GUARD = """async function migrateLegacy(){"""
NEW_GUARD = """// Closing the window mid-copy is what cost 561 shows. Ask first.
let holdWindow = null;
function holdTheWindow(on){
  if(on && !holdWindow){
    holdWindow = e => { e.preventDefault(); e.returnValue = ""; return ""; };
    addEventListener("beforeunload", holdWindow);
  } else if(!on && holdWindow){
    removeEventListener("beforeunload", holdWindow); holdWindow = null;
  }
}

async function migrateLegacy(){
  holdTheWindow(true);
  try { return await copyEverything(); } finally { holdTheWindow(false); }
}

async function copyEverything(){"""

# report the server-confirmed number, not the number of writes issued
OLD_REPORT = """  const bits = [];
  if(r.moved) bits.push(r.moved + (r.moved === 1 ? " show" : " shows"));"""
NEW_REPORT = """  const bits = [];
  // r.moved counts writes issued; r.confirmed counts what the server actually
  // holds. They differ when an upload was cut short, which is the bug that
  // lost 561 shows, so the confirmed number is the one worth saying.
  if(r.confirmed != null && r.moved && r.confirmed < r.moved){
    S.copyFailed = (r.failed || []).concat(
      "Only " + r.confirmed + " of " + r.moved + " reached the server. Run this again.");
    return fail("The upload was cut short \\u2014 " + r.confirmed + " of " + r.moved
      + " shows are on the server. Nothing was lost from the original; run the copy again "
      + "and it will pick up where it stopped.");
  }
  if(r.moved) bits.push(r.moved + (r.moved === 1 ? " show" : " shows"));"""


def patch(path):
    s = open(path).read()
    if "waitForPendingWrites" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_IMPORT, NEW_IMPORT, "import"),
                            (OLD_TAIL, NEW_TAIL, "tail"),
                            (OLD_GUARD, NEW_GUARD, "guard"),
                            (OLD_REPORT, NEW_REPORT, "report")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
