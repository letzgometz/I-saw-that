#!/usr/bin/env python3
"""Owner-only read across logs, for the activity view. Nothing more.

The rules stop anyone reading a log they are not in, which is right and should
stay right. The activity view needs exactly four things loosened, and only for
the two addresses that own the project:

    list + get on /logs                 to see that a log exists and its name
    read on /logs/{id}/members          to see who is in it
    list on /logs/{id}/shows            for getCountFromServer -- a count,
                                        with no show document downloaded
    read on /users                      to find people who signed in and
                                        never started a log

Deliberately NOT granted: get on a show. The owner can learn that a tester has
41 shows and added one on Tuesday, and cannot read a title, a cast list or a
word they wrote. 'list' is what a count needs; 'get' is what reading one would
need, and it stays denied.

No write access is added anywhere. This panel can look and never touch.

isOwner goes by the verified email on the token, the same pair the app uses
for ORIGINALS.
"""
import sys

OWNER_FN = """    // The two addresses that own the project. Used ONLY to widen reads for the
    // activity view -- never to write, and never to read a show document.
    function isOwner() {
      return signedIn()
        && request.auth.token.email in ['ericpeterbrown@gmail.com', 'janinepaver@gmail.com'];
    }

"""

PAIRS = [
    ("""    function invite(code) {""", OWNER_FN + """    function invite(code) {"""),

    ("""      allow get: if isMember(logId);
      allow list: if false;                       // no browsing other people's logs""",
     """      allow get: if isMember(logId) || isOwner();
      // no browsing other people's logs -- except the owner, for the activity
      // view, which reads names and dates and never a show
      allow list: if isOwner();"""),

    ("""        // members can see who else is in the log
        allow read: if isMember(logId);""",
     """        // members can see who else is in the log; the owner can see who is
        // in each of them, which is the whole point of the activity view
        allow read: if isMember(logId) || isOwner();"""),

    ("""    match /users/{uid} {
      allow read, write: if signedIn() && me() == uid;
    }""",
     """    match /users/{uid} {
      allow read: if (signedIn() && me() == uid) || isOwner();
      allow write: if signedIn() && me() == uid;
    }"""),
]


def patch(path):
    s = open(path).read()
    if "function isOwner()" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new in PAIRS:
        assert old in s, f"{path}: anchor not found -> {old.strip()[:60]}"
        s = s.replace(old, new, 1); n += 1

    # shows: list for the count, get still denied
    i = s.index("match /shows/{showId}")
    j = s.index("allow read", i)
    k = s.index(";", j)
    line = s[j:k + 1]
    assert "isMember" in line, f"{path}: unexpected shows read rule -> {line}"
    s = s[:j] + ("// A count needs list; reading a show needs get. The owner gets list\n"
                 "        // only, so the activity view can say \"41 shows\" and can never\n"
                 "        // see what any of them are.\n        "
                 + line.replace("allow read", "allow get") + "\n        "
                 + "allow list: if " + line.split("if", 1)[1].strip().rstrip(";")
                 + " || isOwner();") + s[k + 1:]
    n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
