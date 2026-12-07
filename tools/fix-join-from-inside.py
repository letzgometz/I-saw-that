#!/usr/bin/env python3
"""Someone who already has a log had nowhere to type an invitation code.

Eric's mother signed into the beta, got a log of her own, and then he sent her
a code. The only place to enter one is the Welcome screen, which you never see
again once you have a log. Her own shows were on screen and the invitation was
unusable.

Joining is not destructive -- joinByCode only repoints users/{uid}.logId and
leaves the old membership in place -- so the fix can be reversible:

  - Stats takes an invitation code from anyone, log or no log.
  - Every log you belong to is recorded on your own user document, so the
    ones you are already in can be listed and switched between. Her shows are
    two taps away rather than stranded.
  - The list only appears once there is more than one, so a tester with a
    single log sees nothing new.

Nothing is deleted and no show moves. Leaving a log is still a separate,
deliberate act.

Idempotent. Multi-user build only.
"""
import sys

# ---- remember every log you are in, so none of them is a dead end ----
OLD_JOIN = """  await setDoc(userDoc(S.user.uid), { uid:S.user.uid, email:S.user.email, logId:inv.logId, updatedAt:Date.now() }, { merge:true });
  return inv.logId;"""
NEW_JOIN = """  // Record it alongside any log you are already in. The old membership is
  // untouched by joining, so without this list those logs become unreachable.
  await setDoc(userDoc(S.user.uid), { uid:S.user.uid, email:S.user.email, logId:inv.logId,
    logs: arrayUnion(inv.logId), updatedAt:Date.now() }, { merge:true });
  return inv.logId;"""

OLD_CREATE = """  await setDoc(userDoc(S.user.uid), { uid:S.user.uid, email:S.user.email, logId:id, updatedAt:Date.now() });"""
NEW_CREATE = """  await setDoc(userDoc(S.user.uid), { uid:S.user.uid, email:S.user.email, logId:id, logs: arrayUnion(id), updatedAt:Date.now() });"""

SWITCH = """// The logs you belong to, so none of them is a dead end. A log you are a
// member of is readable by the rules, so this needs no extra permission.
async function loadMyLogs(){
  let ids = [];
  try {
    const u = await getDoc(userDoc(S.user.uid));
    ids = (u.exists() && u.data().logs) || [];
  } catch {}
  if(S.logId && ids.indexOf(S.logId) < 0) ids = ids.concat([S.logId]);
  const out = [];
  for(const id of ids){
    if(!id) continue;
    try {
      const d = await getDoc(doc(db, "logs", id));
      if(d.exists()) out.push({ id, name: d.data().name || "a log" });
    } catch {}      // no longer a member: quietly drop it
  }
  S.myLogs = out;
}

async function switchLog(id){
  await setDoc(userDoc(S.user.uid), { logId:id, logs: arrayUnion(id), updatedAt:Date.now() }, { merge:true });
  openLog(id);
}

"""

# ---- backfill the list for anyone already in a log before this shipped ----
OLD_OPEN = """function openLog(logId){
  S.logId = logId;
  S.phase = "loading"; render();"""
NEW_OPEN = """function openLog(logId){
  S.logId = logId;
  S.phase = "loading"; render();
  // anyone who had a log before this shipped is not in the list yet
  setDoc(userDoc(S.user.uid), { logs: arrayUnion(logId) }, { merge:true }).catch(() => {});
  loadMyLogs().then(() => { if(S.tab === "season") render(); }).catch(() => {});"""

# ---- the UI ----
OLD_UI = """  // Only the two people with an original log see this; for everybody else there
  // is nothing on the other side of it."""
NEW_UI = """  // An invitation is useless if there is nowhere to type it. The Welcome screen
  // is the only other place, and you never see it again once you have a log.
  h += '<div class="hr"></div><div class="eyebrow">Join another log</div>'
    + '<p class="small muted" style="margin-top:0">Someone sends you a code; this takes you '
    + 'there. Nothing of yours is deleted \\u2014 whatever log you are in now stays exactly as '
    + 'it is, and you can come back to it below.</p>'
    + '<div class="row"><input data-field="joincode" placeholder="Invitation code" '
    + 'autocapitalize="characters" autocorrect="off" spellcheck="false" style="flex:1" value="'
    + esc(S.joinCode || "") + '">'
    + '<button class="btn" data-act="joinhere"' + (S.busyNote ? ' disabled' : '') + '>Join</button></div>';

  if((S.myLogs || []).length > 1){
    h += '<p class="small muted" style="margin:14px 0 6px">Logs you are in:</p>';
    S.myLogs.forEach(function(l){
      h += '<div class="row" style="border-bottom:1px dotted var(--line);padding:6px 0">'
        + '<span>' + esc(l.name) + (l.id === S.logId ? ' <span class="tiny muted">(open now)</span>' : '') + '</span>'
        + (l.id === S.logId ? ''
           : '<button class="btn sm ghost" data-act="switchlog:' + esc(l.id) + '"'
             + (S.busyNote ? ' disabled' : '') + '>Open</button>')
        + '</div>';
    });
  }

  // Only the two people with an original log see this; for everybody else there
  // is nothing on the other side of it."""

OLD_ACT = """  if(act==="copyinvite"){ return copyText(S.inviteCode); }"""
NEW_ACT = """  if(act==="copyinvite"){ return copyText(S.inviteCode); }
  if(act==="joinhere"){
    if(S.busyNote) return;
    if(!(S.joinCode || "").trim()) return fail("Type the invitation code first.");
    S.busyNote = "Looking up that code\\u2026"; render();
    try {
      const id = await withTimeout(joinByCode(S.joinCode), 15000, "The invitation");
      S.joinCode = ""; S.busyNote = "";
      await loadMyLogs();
      openLog(id);
      say("You are in. Your previous log is still listed under Stats.");
    } catch(err){ S.busyNote = ""; fail(err.message || err.code); }
    return render();
  }
  if(act==="switchlog"){
    if(S.busyNote) return;
    S.busyNote = "Opening\\u2026"; render();
    try { await withTimeout(switchLog(arg), 15000, "Opening that log"); S.busyNote = ""; }
    catch(err){ S.busyNote = ""; fail(err.message || err.code); }
    return render();
  }"""


def patch(path):
    s = open(path).read()
    if "function loadMyLogs" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_JOIN, NEW_JOIN, "joinByCode"),
                            (OLD_CREATE, NEW_CREATE, "createLog"),
                            (OLD_OPEN, NEW_OPEN, "openLog"),
                            (OLD_UI, NEW_UI, "stats ui"),
                            (OLD_ACT, NEW_ACT, "actions")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    anchor = "async function joinByCode(code){"
    assert anchor in s
    s = s.replace(anchor, SWITCH + anchor, 1); n += 1
    assert "  logId: null, log: null, members: []" in s
    s = s.replace("  logId: null, log: null, members: []",
                  "  logId: null, log: null, members: [], myLogs: []", 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
