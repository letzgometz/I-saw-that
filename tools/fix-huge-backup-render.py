#!/usr/bin/env python3
"""A full backup wedged the desktop tab for the rest of the session.

buildBackup returns the whole archive as one JSON string. Eric's is 311 MB.
That string was kept in S.backupText and rendered into a textarea on EVERY
render: esc() runs several regex passes over it, each allocating a fresh
~311 MB copy, and the result is handed to innerHTML. One backup and the tab
crawls until it is reloaded. His phone was fine because he never ran the
backup there.

The existing size check only chose different WORDING ("Too large to copy as
text") -- it never stopped the textarea from rendering.

Now: the copy box is for backups small enough to paste. Past the limit the
string is released as soon as the file is downloaded, so nothing holds it and
nothing renders it. The download itself is unaffected; that is the part that
matters, and it already worked.

Idempotent. Applies to both builds.
"""
import sys

LIMIT = "const PASTE_LIMIT = 2 * 1048576;  // past this, the copy box is a liability, not a feature\n"

OLD_BOX = """  if(S.backupText) h += '<div style="margin:14px 0"><div class="row" style="margin-bottom:8px"><span class="tiny muted">'+(S.backupText.length/1024).toFixed(0)+' KB of text</span><span>'
    + '<button class="btn sm" data-act="copy">Copy all</button> <button class="btn sm ghost" data-act="closebackup">Close</button></span></div>'
    + '<textarea rows="6" readonly onfocus="this.select()">'+esc(S.backupText)+'</textarea></div>';"""

NEW_BOX = """  // Only ever render a backup small enough to paste. A 311 MB string run
  // through esc() and innerHTML on every render wedges the tab outright.
  if(S.backupText && S.backupText.length <= PASTE_LIMIT){
    h += '<div style="margin:14px 0"><div class="row" style="margin-bottom:8px"><span class="tiny muted">'+(S.backupText.length/1024).toFixed(0)+' KB of text</span><span>'
      + '<button class="btn sm" data-act="copy">Copy all</button> <button class="btn sm ghost" data-act="closebackup">Close</button></span></div>'
      + '<textarea rows="6" readonly onfocus="this.select()">'+esc(S.backupText)+'</textarea></div>';
  }"""

OLD_SET = """    try { S.backupText = await buildBackup(arg==="full"); }"""
NEW_SET = """    try { S.backupText = await buildBackup(arg==="full"); }"""

OLD_TAIL = """      + (mb > 4 ? " Too large to copy as text." : " You can also copy it from the box below.");
    S.backupOk = ok;
    return render();"""

NEW_TAIL = """      + (S.backupText.length > PASTE_LIMIT
          ? " Too large to show as text here \\u2014 the file is the backup."
          : " You can also copy it from the box below.");
    S.backupOk = ok;
    // Release it. Holding a few hundred MB of string for a box we will not
    // draw costs the rest of the session.
    if(S.backupText.length > PASTE_LIMIT) S.backupText = "";
    return render();"""


def patch(path):
    s = open(path).read()
    if "PASTE_LIMIT" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert OLD_BOX in s, f"{path}: backup box not found"
    s = s.replace(OLD_BOX, NEW_BOX, 1); n += 1
    assert OLD_TAIL in s, f"{path}: receipt tail not found"
    s = s.replace(OLD_TAIL, NEW_TAIL, 1); n += 1
    anchor = "async function buildBackup("
    assert anchor in s, f"{path}: buildBackup not found"
    s = s.replace(anchor, LIMIT + anchor, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
