#!/usr/bin/env python3
"""Let the person inviting say who they are inviting.

Renaming yourself fixes your own name, but only after you have arrived -- so
there is always a window where the other person shows up as whatever Google
calls them, and every tick and entry they file in that window carries it. The
inviter cannot help, because a member document may only be written by its own
owner.

Naming them on the invitation closes the window instead of patching it
afterwards. John types 'Kathleen' when he makes the code; the name rides on
the invitation; when she redeems it her member document is created with that
name already set. She never appears as anything else, on either phone.

No rules change and nothing to redeploy: the inviter writes the name onto an
invitation he is already allowed to create, and the invitee still writes her
own member document, which is the only one she is allowed to write. She can
still rename herself afterwards -- the invitation suggests a name, it does not
impose one.

Idempotent. Multi-user build only.
"""
import sys

OLD_UI = """  } else {
    h += '<button class="btn ghost" style="margin-top:10px" data-act="makeinvite"'
      + (S.busyNote ? ' disabled' : '') + '>Invite someone to share this log</button>';
  }"""

NEW_UI = """  } else if(S.inviting){
    // Ask who it is for, so they never appear under a Google handle at all.
    h += '<p class="small muted" style="margin:10px 0 6px">What should they be called in '
      + 'this log? This is the name on their entries and on the who-saw-it buttons. They '
      + 'can change it themselves later.</p>'
      + '<div class="row"><input data-field="inviteename" maxlength="24" placeholder="Their name" '
      + 'style="flex:1 1 auto;min-width:0" value="' + esc(S.inviteName || "") + '">'
      + '<button class="btn" style="width:auto;flex:0 0 auto;margin:0;padding:13px 18px" '
      + 'data-act="makeinvite"' + (S.busyNote ? ' disabled' : '') + '>Make a code</button>'
      + '<button class="btn ghost" style="width:auto;flex:0 0 auto;margin:0;padding:13px 14px" '
      + 'data-act="cancelinvite">Cancel</button></div>'
      + (S.fieldError && S.fieldError.field === "inviteename"
         ? '<p class="small" style="margin:6px 0 0;color:var(--brass)">' + esc(S.fieldError.msg) + '</p>' : '');
  } else {
    h += '<button class="btn ghost" style="margin-top:10px" data-act="startinvite"'
      + (S.busyNote ? ' disabled' : '') + '>Invite someone to share this log</button>';
  }"""

OLD_CODE = """      + '<p class="small" style="margin:0 0 8px">Give them this code. It works once, and expires in 30 days.</p>'"""
NEW_CODE = """      + '<p class="small" style="margin:0 0 8px">Give '
      + (S.inviteFor ? esc(S.inviteFor) : "them") + ' this code. It works once, and expires in 30 days.</p>'"""

OLD_MAKE = """async function makeInvite(){
  const code = makeCode();
  await setDoc(doc(db, "invites", code), {
    code, logId: S.logId, logName: (S.log && S.log.name) || "",
    createdBy: S.user.uid, createdAt: Date.now(),
    expiresAt: Date.now() + 1000*60*60*24*30, usedBy: null
  });
  return code;
}"""

NEW_MAKE = """async function makeInvite(forName){
  const code = makeCode();
  await setDoc(doc(db, "invites", code), {
    code, logId: S.logId, logName: (S.log && S.log.name) || "",
    // the name the inviter chose, carried to the member document on redemption
    // so nobody ever appears under a Google handle
    inviteeName: (forName || "").trim() || null,
    createdBy: S.user.uid, createdAt: Date.now(),
    expiresAt: Date.now() + 1000*60*60*24*30, usedBy: null
  });
  return code;
}"""

OLD_JOIN = """    await setDoc(memberDoc(inv.logId, S.user.uid), {
      uid: S.user.uid, name: firstName(S.user) || S.user.email,
      email: S.user.email, joinedAt: Date.now(), viaCode: code
    });"""
NEW_JOIN = """    await setDoc(memberDoc(inv.logId, S.user.uid), {
      // the name on the invitation wins: whoever sent it knows who you are
      // better than your Google account does. Rename changes it afterwards.
      uid: S.user.uid, name: inv.inviteeName || firstName(S.user) || S.user.email,
      email: S.user.email, joinedAt: Date.now(), viaCode: code
    });"""

OLD_ACT = """  if(act==="makeinvite"){
    if(S.busyNote) return;
    S.busyNote = "Making an invitation\\u2026"; render();
    try { S.inviteCode = await withTimeout(makeInvite(), 15000, "The invitation"); S.busyNote = ""; render(); }
    catch(err){ S.busyNote = ""; fail("Could not create an invitation: " + (err.message || err.code)); }
    return;
  }"""

NEW_ACT = """  if(act==="startinvite"){ S.inviting = true; S.inviteName = ""; return render(); }
  if(act==="cancelinvite"){ S.inviting = false; S.inviteName = ""; S.fieldError = null; return render(); }
  if(act==="makeinvite"){
    if(S.busyNote) return;
    const forName = (S.inviteName || "").trim();
    if(!forName) return failAt("Type the name they should appear under.", "inviteename");
    S.busyNote = "Making an invitation\\u2026"; render();
    try {
      S.inviteCode = await withTimeout(makeInvite(forName), 15000, "The invitation");
      S.inviteFor = forName; S.inviting = false; S.inviteName = ""; S.busyNote = ""; render();
    }
    catch(err){ S.busyNote = ""; fail("Could not create an invitation: " + (err.message || err.code)); }
    return;
  }"""

OLD_FIELD = """  if(f==="membername"){ S.nameDraft = val;"""
NEW_FIELD = """  if(f==="inviteename"){ S.inviteName = val;
    if(S.fieldError && S.fieldError.field === "inviteename"){ S.fieldError = null; render(); }
    return; }
  if(f==="membername"){ S.nameDraft = val;"""


def patch(path):
    s = open(path).read()
    if "inviteeName" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_UI, NEW_UI, "invite ui"),
                            (OLD_CODE, NEW_CODE, "code card"),
                            (OLD_MAKE, NEW_MAKE, "makeInvite"),
                            (OLD_JOIN, NEW_JOIN, "joinByCode"),
                            (OLD_ACT, NEW_ACT, "actions"),
                            (OLD_FIELD, NEW_FIELD, "field handler")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    assert "  dead: false, ask: null," in s
    s = s.replace("  dead: false, ask: null,",
                  '  dead: false, ask: null, inviting: false, inviteName: "", inviteFor: "",', 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
