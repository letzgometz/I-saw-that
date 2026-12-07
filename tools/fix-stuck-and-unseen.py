#!/usr/bin/env python3
"""Two faults behind 'the share button greys out and nothing happens'.

1. The write could never finish, and nothing said so.

   Firestore's setDoc resolves only once the BACKEND has acknowledged the
   write. If the backend cannot be reached the promise never settles at all --
   it does not reject -- so S.busyNote stays set and the button stays grey for
   ever, with no error, no timeout and no way back but a reload.

   A likely cause here: the live app and the beta are served from the same
   origin, so they share one IndexedDB and one Firestore persistence layer.
   persistentMultipleTabManager gives the network connection to a single
   primary tab; with both apps open they contend for it, and a secondary tab's
   writes can sit unacknowledged indefinitely.

   Every write a button waits on is now bounded. On timeout the button comes
   back and says what to try, naming the other-tab case.

2. Even when something IS said, you cannot see it.

   fail() renders the notice at the top of the page. The Stats tab is ~2,700px
   long and these buttons sit near its foot, so the message lands hundreds of
   pixels above the viewport. This is the third bug this session whose whole
   symptom was 'nothing happens' when in fact something was said off-screen.

   say() and fail() now bring the notice into view.

Idempotent. Applies to both builds.
"""
import sys

OLD_SAY = """function say(msg){ S.toast = msg; render();
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { S.toast = ""; render(); }, 4000); }
function fail(msg){ S.error = msg; render(); }"""

NEW_SAY = """// Both of these render at the top of the page. Several of the buttons that
// use them sit near the foot of a 2,700px tab, so the answer arrived hundreds
// of pixels above the viewport and the button looked dead. Bring it into view.
function showNotice(){
  requestAnimationFrame(() => {
    try {
      const n = document.querySelector(".notice, .toast");
      if(!n) return;
      const r = n.getBoundingClientRect();
      if(r.top < 0 || r.bottom > innerHeight) n.scrollIntoView({ block:"center", behavior:"smooth" });
    } catch {}
  });
}
function say(msg){ S.toast = msg; render(); showNotice();
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { S.toast = ""; render(); }, 4000); }
function fail(msg){ S.error = msg; render(); showNotice(); }

// Firestore resolves a write only once the BACKEND acknowledges it. An
// unreachable backend does not reject -- it never settles -- so a button that
// awaits one stays disabled for ever. Bound anything a button waits on.
function withTimeout(p, ms, what){
  let t;
  return Promise.race([
    Promise.resolve(p).finally(() => clearTimeout(t)),
    new Promise((_, rej) => { t = setTimeout(() => rej(new Error(
      what + " was not confirmed within " + Math.round(ms / 1000) + " seconds. "
      + "You may be offline, or another tab of this app may be holding the database "
      + "connection \\u2014 close the other tabs, reload, and try again.")), ms); }),
  ]);
}"""

OLD_INVITE = """  if(act==="makeinvite"){
    S.busyNote = "Making an invitation\\u2026"; render();
    try { S.inviteCode = await makeInvite(); S.busyNote = ""; render(); }
    catch(err){ S.busyNote = ""; fail("Could not create an invitation: " + (err.message || err.code)); }
    return;
  }"""

NEW_INVITE = """  if(act==="makeinvite"){
    if(S.busyNote) return;
    S.busyNote = "Making an invitation\\u2026"; render();
    try { S.inviteCode = await withTimeout(makeInvite(), 15000, "The invitation"); S.busyNote = ""; render(); }
    catch(err){ S.busyNote = ""; fail("Could not create an invitation: " + (err.message || err.code)); }
    return;
  }"""

OLD_LEAVE = """    try {
      await leaveLog();"""
NEW_LEAVE = """    try {
      await withTimeout(leaveLog(), 15000, "Leaving the log");"""


def patch(path):
    s = open(path).read()
    if "function withTimeout" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert OLD_SAY in s, f"{path}: say/fail not found"
    s = s.replace(OLD_SAY, NEW_SAY, 1); n += 1
    if OLD_INVITE in s:
        s = s.replace(OLD_INVITE, NEW_INVITE, 1); n += 1
    if OLD_LEAVE in s:
        s = s.replace(OLD_LEAVE, NEW_LEAVE, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
