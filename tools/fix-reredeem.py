#!/usr/bin/env python3
"""'Missing or insufficient permissions' on a code that was already yours.

Lois redeemed Eric's invitation this morning, switched back to her own log,
and tried the same code again. joinByCode allows that -- it only refuses a
code claimed by SOMEBODY ELSE:

    if(inv.usedBy && inv.usedBy !== S.user.uid) throw ...

but it then unconditionally wrote the claim, and the rule for that write is

    allow update: if ... resource.data.usedBy == null ...

so re-claiming a code you already hold is denied. The client said yes and the
rules said no.

The claim write is only there to give the membership rule something to verify,
and that rule asks for invite(code).usedBy == me() -- which is already true for
a code you claimed before. So when the code is already yours, skip the claim
and go straight to the membership. No rules change, nothing to redeploy.

Also: the raw Firestore string is no use to anyone. Each step now says what it
was doing when it failed.

Idempotent. Multi-user build only.
"""
import sys

OLD = """  if(inv.usedBy && inv.usedBy !== S.user.uid) throw new Error("That invitation has already been used.");
  if(inv.expiresAt && inv.expiresAt < Date.now()) throw new Error("That invitation has expired.");
  // claim it first, so the membership rule has something to verify against
  await setDoc(doc(db, "invites", code), { usedBy: S.user.uid, usedAt: Date.now() }, { merge:true });
  await setDoc(memberDoc(inv.logId, S.user.uid), {
    uid: S.user.uid, name: firstName(S.user) || S.user.email,
    email: S.user.email, joinedAt: Date.now(), viaCode: code
  });"""

NEW = """  if(inv.usedBy && inv.usedBy !== S.user.uid) throw new Error("That invitation has already been used.");
  if(inv.expiresAt && inv.expiresAt < Date.now()) throw new Error("That invitation has expired.");

  // Claim it, so the membership rule has something to verify against -- but
  // ONLY if it is not already claimed by us. The rule for this write demands
  // usedBy == null, so re-claiming a code we already hold is denied, and
  // coming back to a log you left used to fail here with a bare 'Missing or
  // insufficient permissions'. A code already ours needs no second claim:
  // the membership rule asks for invite(code).usedBy == me(), already true.
  if(inv.usedBy !== S.user.uid){
    try {
      await setDoc(doc(db, "invites", code), { usedBy: S.user.uid, usedAt: Date.now() }, { merge:true });
    } catch(err){
      throw new Error(err.code === "permission-denied"
        ? "That invitation could not be claimed \\u2014 it may have just been used by someone else. Ask for a fresh code."
        : "Could not claim that invitation: " + (err.message || err.code));
    }
  }

  try {
    await setDoc(memberDoc(inv.logId, S.user.uid), {
      uid: S.user.uid, name: firstName(S.user) || S.user.email,
      email: S.user.email, joinedAt: Date.now(), viaCode: code
    });
  } catch(err){
    throw new Error(err.code === "permission-denied"
      ? "That code did not let you into the log. It may have expired, or been made for a different log."
      : "Could not join that log: " + (err.message || err.code));
  }"""


def patch(path):
    s = open(path).read()
    if 'if(inv.usedBy !== S.user.uid){' in s:
        print(f"  {path}: already applied")
        return False
    assert OLD in s, f"{path}: joinByCode body not found"
    s = s.replace(OLD, NEW, 1)
    open(path, 'w').write(s)
    print(f"  {path}: 1 edit applied")
    return True


for p in sys.argv[1:]:
    patch(p)
