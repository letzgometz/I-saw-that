#!/usr/bin/env python3
"""An untagged show belongs to whoever filed it, not to everybody.

The beta log read 'Both 57, Eric 0, Lois 0'. Those 57 came out of Eric's own
archive; Lois has never seen one of them. Treating a show with no attendedBy
as everyone's was convenient -- it kept the back catalogue from vanishing
behind a filter -- but it is wrong the moment a second person joins, and it
gets more wrong the more people are in the log.

The app already knows who filed each one. Every record carries addedBy, and in
the migrated archive all 618 carry addedBy = 'ericpeterbrown@gmail.com' --
note an EMAIL, not a uid, so the match has to allow both.

So attendance resolves in three steps:

  1. attendedBy, when the show records it;
  2. otherwise whoever filed it, if addedBy matches somebody in the log;
  3. otherwise everyone, which is the honest answer when nothing is known.

Eric's 57 land under Eric. Step 3 keeps the partition total, so the three
counts still add up and nothing disappears behind a filter.

Idempotent. Multi-user build only.
"""
import sys

OLD = """function wentTogether(e, mem){
  if(!e.attendedBy || !e.attendedBy.length) return true;
  return mem.every(m => e.attendedBy.indexOf(m.uid) >= 0);
}
function wentAlone(e, uid, mem){
  if(!e.attendedBy || !e.attendedBy.length) return false;   // untagged is everyone's
  if(e.attendedBy.indexOf(uid) < 0) return false;
  return mem.every(m => m.uid === uid || e.attendedBy.indexOf(m.uid) < 0);
}"""

NEW = """// Who went, resolved in three steps. A show that does not say is not
// everybody's by default -- it belongs to whoever filed it, which the record
// knows. The original archive stamped addedBy with an email address rather
// than a uid, so match either.
function whoWent(e, mem){
  if(e.attendedBy && e.attendedBy.length) return e.attendedBy;
  if(e.addedBy){
    const m = mem.filter(x => x.uid === e.addedBy || x.email === e.addedBy)[0];
    if(m) return [m.uid];
  }
  return null;            // nothing known: everyone's, so nothing is hidden
}
function wentTogether(e, mem){
  const who = whoWent(e, mem);
  if(!who) return true;
  return mem.every(m => who.indexOf(m.uid) >= 0);
}
function wentAlone(e, uid, mem){
  const who = whoWent(e, mem);
  if(!who) return false;                       // unknown belongs to everyone
  if(who.indexOf(uid) < 0) return false;
  return mem.every(m => m.uid === uid || who.indexOf(m.uid) < 0);
}"""


def patch(path):
    s = open(path).read()
    if "function whoWent" in s:
        print(f"  {path}: already applied")
        return False
    assert OLD in s, f"{path}: attendance helpers not found"
    s = s.replace(OLD, NEW, 1)
    open(path, 'w').write(s)
    print(f"  {path}: 1 edit applied")
    return True


for p in sys.argv[1:]:
    patch(p)
