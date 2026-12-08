#!/usr/bin/env python3
"""Android had no way to take a photo.

One hidden input did both jobs:

    <input type="file" accept="image/*" multiple>

On iOS that opens an action sheet offering Photo Library, Take Photo, Choose
Files -- so taking a photo works, and the whole flow was built and tested on
iOS. On Android 13+ Chrome routes the same input to the system photo picker,
which shows Photos and Collections and NO camera. There was no way to
photograph a program on an Android phone at all. Eric's screenshot is the
picker, with not a camera button in sight.

Two jobs, two controls. A second input carries capture="environment", which
opens the camera directly on both platforms, and the buttons say which is
which. The camera input is deliberately not multiple: capture takes one shot,
and you tap again for the next page, which is how photographing a cover then
a cast page then a ticket actually goes.

The pair only appears on a touch device. On a laptop capture is ignored and
would just open a second file dialog, so there a single Choose button stands.

Idempotent. Applies to both builds.
"""
import sys

OLD_INPUT = """<input type="file" id="pageInput" accept="image/*" multiple class="hidden">"""
NEW_INPUT = """<input type="file" id="pageInput" accept="image/*" multiple class="hidden">
<!-- capture="environment" opens the camera itself. Without it, Android Chrome
     hands accept="image/*" to the system photo picker, which has no camera. -->
<input type="file" id="cameraInput" accept="image/*" capture="environment" class="hidden">"""

HELPER = '''// iOS offers "Take Photo" inside its own file sheet; Android Chrome does not,
// it opens the photo picker and that is all you get. So the camera needs a
// control of its own. On a laptop capture is ignored, so only offer it where
// there is plausibly a camera to open.
const ON_PHONE = (() => { try { return matchMedia("(pointer: coarse)").matches; } catch { return false; } })();

// The two ways to add a page, as one block of buttons.
function addPageButtons(target, hasSome){
  const busy = S.adding || S.busy;
  const dis = busy ? " disabled" : "";
  const shoot = target === "draft" ? "shoottodraft" : "shootpages";
  const pick  = target === "draft" ? "addtodraft"   : "addpages";
  if(S.adding) return '<button class="btn outline" disabled>Adding pages\\u2026</button>';
  if(!ON_PHONE)
    return '<button class="btn ' + (hasSome ? "ghost" : "outline") + '" data-act="' + pick + '"' + dis + '>'
      + (hasSome ? "Add more pages" : "Choose photos of the program") + '</button>';
  return '<button class="btn ' + (hasSome ? "ghost" : "outline") + '" data-act="' + shoot + '"' + dis + '>'
      + (hasSome ? "Take another photo" : "Take a photo of the program") + '</button>'
    + '<button class="btn ghost" data-act="' + pick + '"' + dis + '>'
      + (hasSome ? "Choose more from your photos" : "Choose from your photos") + '</button>';
}

'''

OLD_TRAY = """  h += '<button class="btn '+(S.pending.length?"ghost":"outline")+'" data-act="addpages"'+(S.adding||S.busy?" disabled":"")+'>'
    + (S.adding ? "Adding pages…" : (S.pending.length ? "Add more pages" : "Add photos of the program")) + '</button>';"""
NEW_TRAY = """  h += addPageButtons("tray", S.pending.length > 0);"""

OLD_DRAFT = """  h += '<button class="btn ghost" style="margin-bottom:14px" data-act="addtodraft"'+(S.adding?" disabled":"")+'>'
    + (S.adding ? "Adding pages…" : ((d.pageViews||[]).length ? "Add more program pages" : "Add program pages")) + '</button>';"""
NEW_DRAFT = """  h += '<div style="margin-bottom:14px">' + addPageButtons("draft", (d.pageViews||[]).length > 0) + '</div>';"""

OLD_ACTS = """  if(act==="addpages"){ S.pageTarget = "tray"; document.getElementById("pageInput").click(); return; }
  if(act==="addtodraft"){ S.pageTarget = "draft"; document.getElementById("pageInput").click(); return; }"""
NEW_ACTS = """  if(act==="addpages"){ S.pageTarget = "tray"; document.getElementById("pageInput").click(); return; }
  if(act==="addtodraft"){ S.pageTarget = "draft"; document.getElementById("pageInput").click(); return; }
  if(act==="shootpages"){ S.pageTarget = "tray"; document.getElementById("cameraInput").click(); return; }
  if(act==="shoottodraft"){ S.pageTarget = "draft"; document.getElementById("cameraInput").click(); return; }"""

OLD_LISTEN = """document.getElementById("pageInput").addEventListener("change", async ev => {"""
NEW_LISTEN = """// both inputs do the same thing with what comes back
["pageInput", "cameraInput"].forEach(id =>
document.getElementById(id).addEventListener("change", async ev => {"""


def patch(path):
    s = open(path).read()
    if "cameraInput" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_INPUT, NEW_INPUT, "input"),
                            (OLD_TRAY, NEW_TRAY, "tray buttons"),
                            (OLD_ACTS, NEW_ACTS, "actions"),
                            (OLD_LISTEN, NEW_LISTEN, "listener")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    if OLD_DRAFT in s:
        s = s.replace(OLD_DRAFT, NEW_DRAFT, 1); n += 1

    # close the forEach the listener now sits inside
    i = s.index(NEW_LISTEN)
    j = s.index("\n});", i)
    s = s[:j] + "\n}));" + s[j + 4:]; n += 1

    anchor = "function viewAdd(){"
    assert anchor in s, f"{path}: viewAdd not found"
    s = s.replace(anchor, HELPER + anchor, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
