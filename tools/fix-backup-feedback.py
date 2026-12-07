#!/usr/bin/env python3
"""The backup buttons looked dead. They were not; the receipt was off-screen.

Both buttons sit near the foot of a 2,700px Stats page. The confirmation went
into the page-top notice, which on a phone-height screen renders about 600px
ABOVE the top of the viewport. The file downloaded every time and the message
said so, somewhere nobody was looking. Eric pressed both and reported neither
worked.

Measured on a 412x860 viewport, before: notice at y=-605, button at y=+506.
After: notice at y=+526, button at y=+399 -- both in view.

The receipt now renders directly under the buttons that produced it, says what
is in the file and what it is called, and admits it when the browser refuses
the download instead of claiming success.

Idempotent. Applies to both builds.
"""
import sys

OLD_MSG = '''    S.error = "Backup ready \\u2014 " + mb.toFixed(1) + " MB. "
      + (ok ? "Check your downloads. " : "This browser would not download it. ")
      + (mb > 4 ? "Too large to copy as text, so use a computer if the file did not arrive."
                : "You can also copy it from the box below.");
    return render();'''

NEW_MSG = '''    // Answer where the question was asked. This used to go into the page-top
    // notice, ~600px above the button on a phone, so the button looked dead.
    S.backupNote = (ok ? "Saved \\u2014 " : "This browser would not download it \\u2014 ")
      + mb.toFixed(1) + " MB, " + S.entries.length
      + (S.entries.length === 1 ? " show" : " shows")
      + (arg === "full" ? ", programme pages included." : ", without programme pages.")
      + (ok ? " Look in your downloads for i-saw-that-"
              + new Date().toISOString().slice(0,10) + ".json." : "")
      + (mb > 4 ? " Too large to copy as text." : " You can also copy it from the box below.");
    S.backupOk = ok;
    return render();'''

BOX = '''  if(S.backupText) h += '<div style="margin:14px 0">'''

NOTE = '''  if(S.backupNote) h += '<p class="small" style="margin:0 0 4px;color:var(--brass)">'
    + (S.backupOk ? '\\u2713 ' : '') + esc(S.backupNote) + '</p>';
'''


def patch(path):
    s = open(path).read()
    if 'S.backupNote' in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert OLD_MSG in s, f"{path}: backup message not found"
    s = s.replace(OLD_MSG, NEW_MSG); n += 1
    assert BOX in s, f"{path}: backup box not found"
    s = s.replace(BOX, NOTE + BOX, 1); n += 1
    assert '  openId: null,' in s, f"{path}: state not found"
    s = s.replace('  openId: null,', '  backupNote: "", backupOk: false,\n  openId: null,', 1); n += 1
    old = 'if(act==="closebackup"){ S.backupText = "";'
    assert old in s, f"{path}: closebackup not found"
    s = s.replace(old, 'if(act==="closebackup"){ S.backupText = ""; S.backupNote = "";'); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
