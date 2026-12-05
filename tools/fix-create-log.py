#!/usr/bin/env python3
"""Founding a log was impossible, and said nothing when it failed.

Two faults, both mine.

1. createLog wrote the log, the membership and the user pointer in one
   writeBatch. The membership rule proves you may add yourself by reading the
   log and checking you created it:

       get(/databases/$(database)/documents/logs/$(logId)).data.createdBy == me()

   Security rules evaluate get() against the database as it stood BEFORE the
   request, and every write in a batch is judged against that same prior state.
   So the log being created in the very same batch is not visible, the lookup
   finds nothing, and the membership write is denied -- taking the whole batch
   with it. Founding a log could never have worked.

   The fix is ordering, not a weaker rule: write the log, wait for it, then
   write the membership, which can now see it. The rule still proves what it
   proved before -- only the creator may enrol themselves as founder. joinByCode
   already did it in this order, and I failed to carry that over.

2. The Welcome screen never rendered S.error, so the denial was invisible and
   the button looked dead. Any failure there is now shown.

Idempotent. Run against the multi-user build.
"""
import sys

OLD = '''async function createLog(name){
  const id = newLogId();
  const b = writeBatch(db);
  b.set(doc(db, "logs", id), {
    id, name: name || ((firstName(S.user) || "My") + "'s log"),
    createdBy: S.user.uid, createdAt: Date.now()
  });
  b.set(memberDoc(id, S.user.uid), {
    uid: S.user.uid, name: firstName(S.user) || S.user.email,
    email: S.user.email, joinedAt: Date.now(), founder: true
  });
  b.set(userDoc(S.user.uid), { uid:S.user.uid, email:S.user.email, logId:id, updatedAt:Date.now() });
  await b.commit();
  return id;
}'''

NEW = '''async function createLog(name){
  const id = newLogId();
  // These cannot go in one batch. The rule that lets you enrol yourself as
  // founder proves it by reading the log and checking you created it, and
  // security rules evaluate get() against the database as it stood before the
  // request -- so a log created in the same batch is invisible to it and the
  // membership is denied. Write the log first, wait, then the rest.
  await setDoc(doc(db, "logs", id), {
    id, name: name || ((firstName(S.user) || "My") + "'s log"),
    createdBy: S.user.uid, createdAt: Date.now()
  });
  await setDoc(memberDoc(id, S.user.uid), {
    uid: S.user.uid, name: firstName(S.user) || S.user.email,
    email: S.user.email, joinedAt: Date.now(), founder: true
  });
  await setDoc(userDoc(S.user.uid), { uid:S.user.uid, email:S.user.email, logId:id, updatedAt:Date.now() });
  return id;
}'''

ERR_OLD = '''  h += '<button class="btn ghost" style="margin-top:16px" data-act="signout">Sign out</button></div>';
  return h;
}'''

ERR_NEW = '''  // Anything that goes wrong here used to happen in silence, which made the
  // button look dead. Say it, on the screen the person is actually looking at.
  if (S.error) h += '<div class="notice" style="margin-top:16px"><div class="row">'
    + '<span>' + esc(S.error) + '</span>'
    + '<button class="btn sm ghost" data-act="clearerr">Dismiss</button></div></div>';

  h += '<button class="btn ghost" style="margin-top:16px" data-act="signout">Sign out</button></div>';
  return h;
}'''


def patch(path):
    s = open(path).read()
    if "cannot go in one batch" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    assert OLD in s, "createLog"
    s = s.replace(OLD, NEW); n += 1

    assert ERR_OLD in s, "viewSetup tail"
    s = s.replace(ERR_OLD, ERR_NEW); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
