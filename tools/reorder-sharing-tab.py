#!/usr/bin/env python3
"""Put sharing first on the sharing tab.

Splitting Stats in two was not enough on its own: the join box still sat
1,563px down, because the tab was assembled in the order the code happened to
be written -- backups, duplicates, tester notes, and only then the sharing
that gives the tab its name.

Reordered so the headline is at the top: who shares this log and the
invitation, joining another log, the logs you are in. Then the archive and the
housekeeping. Your account stays at the bottom, where a sign-out belongs.

Done by moving the assembled blocks rather than rewriting them, so the markup
is untouched and the diff is small.

Idempotent. Multi-user build only.
"""
import sys

ANCHOR = """  // everything above is what you have seen; everything below is what you
  // do with it. They are separate tabs now.
  if(!wantShare) return h;
  h = "";"""

REORDER = '''
// The sharing tab was assembled in the order the code was written: backups,
// duplicates, tester notes, then the sharing it is named after -- which left
// the join box 1,563px down. Put the headline at the top and keep the account
// at the foot, by moving the finished blocks rather than rewriting them.
function sharingFirst(h){
  const share = '<div class="hr"></div><div class="eyebrow">Who shares this log</div>';
  const acct  = '<div class="hr"></div><div class="eyebrow">Your account</div>';
  const i = h.indexOf(share), j = h.indexOf(acct);
  if(i < 0 || j <= i) return h;                 // shape changed: leave it alone
  return h.slice(i, j) + h.slice(0, i) + h.slice(j);
}

'''


def patch(path):
    s = open(path).read()
    if "function sharingFirst" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert ANCHOR in s, f"{path}: split anchor not found"

    # find the end of viewSeason and make its share branch return the reordered h
    start = s.index("function viewSeason(section){")
    end = s.index("\n}\n", start) + 3
    body = s[start:end]
    assert body.rstrip().endswith("return h;\n}"), "viewSeason does not end with return h"
    body = body[::-1].replace("return h;"[::-1], "return wantShare ? sharingFirst(h) : h;"[::-1], 1)[::-1]
    s = s[:start] + body + s[end:]; n += 1

    s = s.replace("function viewSeason(section){", REORDER + "function viewSeason(section){", 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
