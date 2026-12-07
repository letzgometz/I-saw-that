#!/usr/bin/env python3
"""Let people choose the name they appear under.

A member's name came from their Google account -- display name, or the bit of
the email before the @. That name is on every attendance tick, every seen-by
chip and every entry they file, and there was no way to change it. Two people
sharing a log see each other's Google names whether or not that is what either
of them wants to be called.

Now: under Who shares this log, your own row offers Rename. The name is
written to your own member document, which the rules already let you update,
so it needs no new permission. Everything that displays a name picks it up at
once, on both phones.

It is only ever your own name -- the rule is uid == me(), and the control is
only drawn on your own row.

Idempotent. Multi-user build only.
"""
import sys

OLD = """  mem.forEach(function(m){
    const isMe = m.uid === S.user.uid;
    h += '<div class="kv"><span>' + esc(m.name || m.email || "Someone")
      + (isMe ? ' <span class="muted">(you)</span>' : '') + '</span><i class="lead"></i>'
      + '<span>' + (isMe
          ? '<button class="btn sm ghost" data-act="leavelog">Leave</button>'
          : '<span class="muted tiny">' + esc(m.email || "") + '</span>')
      + '</span></div>';
  });"""

NEW = """  mem.forEach(function(m){
    const isMe = m.uid === S.user.uid;
    // Your name is on every tick, chip and entry you file. It should be the
    // one you want, not whatever Google happens to hold.
    if(isMe && S.nameDraft !== null){
      h += '<div class="row" style="margin:8px 0">'
        + '<input data-field="membername" maxlength="24" placeholder="What should you be called?" '
        + 'style="flex:1 1 auto;min-width:0" value="' + esc(S.nameDraft) + '">'
        + '<button class="btn" style="width:auto;flex:0 0 auto;margin:0;padding:13px 18px" '
        + 'data-act="savename"' + (S.busyNote ? ' disabled' : '') + '>Save</button>'
        + '<button class="btn ghost" style="width:auto;flex:0 0 auto;margin:0;padding:13px 14px" '
        + 'data-act="cancelname">Cancel</button></div>'
        + '<p class="tiny muted" style="margin:0 0 10px">This is how you appear to everyone '
        + 'in the log, including on shows you have already filed.</p>';
      return;
    }
    h += '<div class="kv"><span>' + esc(m.name || m.email || "Someone")
      + (isMe ? ' <span class="muted">(you)</span>' : '') + '</span><i class="lead"></i>'
      + '<span>' + (isMe
          ? '<button class="btn sm ghost" data-act="rename">Rename</button> '
            + '<button class="btn sm ghost" data-act="leavelog">Leave</button>'
          : '<span class="muted tiny">' + esc(m.email || "") + '</span>')
      + '</span></div>';
  });"""

OLD_ACT = """  if(act==="copyinvite"){ return copyText(S.inviteCode); }"""
NEW_ACT = """  if(act==="copyinvite"){ return copyText(S.inviteCode); }
  if(act==="rename"){
    const me = (S.members || []).filter(m => m.uid === S.user.uid)[0];
    S.nameDraft = (me && me.name) || firstName(S.user) || "";
    return render();
  }
  if(act==="cancelname"){ S.nameDraft = null; return render(); }
  if(act==="savename"){
    if(S.busyNote) return;
    const name = (S.nameDraft || "").trim();
    if(!name) return failAt("Type the name you want to appear under.", "membername");
    S.busyNote = "Saving your name\\u2026"; render();
    try {
      await withTimeout(setDoc(memberDoc(S.logId, S.user.uid), { name }, { merge:true }),
        15000, "Your name");
      S.nameDraft = null; S.busyNote = "";
      say("You now appear as " + name + ".");
    } catch(err){ S.busyNote = ""; fail(err.message || err.code); }
    return render();
  }"""

OLD_FIELD = """  if(f==="joincode"){ S.joinCode = val;"""
NEW_FIELD = """  if(f==="membername"){ S.nameDraft = val;
    if(S.fieldError && S.fieldError.field === "membername"){ S.fieldError = null; render(); }
    return; }
  if(f==="joincode"){ S.joinCode = val;"""


def patch(path):
    s = open(path).read()
    if 'data-act="rename"' in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD, NEW, "member rows"),
                            (OLD_ACT, NEW_ACT, "actions"),
                            (OLD_FIELD, NEW_FIELD, "field handler")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    assert "  dead: false, ask: null," in s
    s = s.replace("  dead: false, ask: null,", "  dead: false, ask: null, nameDraft: null,", 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
