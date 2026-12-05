#!/usr/bin/env python3
"""Two different screens were both called "setup", and the wrong one won.

Eric signed into the beta with a fresh account and got the fifteen-minute
"connect this copy to a database" instructions -- the screen meant for someone
who has downloaded the file and has no Firebase project at all. His copy is
connected; that was never the right screen.

The cause is a name I reused. S.phase = "setup" already meant "this build has
no Firebase config"; when I added multi-user onboarding I used the same word
for "signed in, but no log yet". viewGate tests them in order, so the first
branch returned the Firebase instructions and the Welcome screen below it --
Start fresh, Join someone else's -- was unreachable code. Nobody could ever
have created a log, which is the entire point of the beta.

The new-user state becomes "newlog". The unconfigured state keeps "setup",
since that is what the downloadable copy still needs.

Idempotent. Run against the multi-user build.
"""
import sys


def patch(path):
    s = open(path).read()
    if '"newlog"' in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    # the welcome screen gets a name of its own
    old = '  if (S.phase === "setup") return viewSetup();'
    assert old in s, "gate branch"
    s = s.replace(old, '  if (S.phase === "newlog") return viewSetup();'); n += 1

    # signed in, no log yet
    old = '''      S.legacyCount = await countLegacy();
      S.phase = "setup"; return render();'''
    assert old in s, "first run"
    s = s.replace(old, '''      S.legacyCount = await countLegacy();
      S.phase = "newlog"; return render();'''); n += 1

    # and after leaving a shared log, which drops you back to the same place
    old = '      S.phase = "setup"; S.logId = null; S.log = null; S.members = []; S.entries = [];'
    assert old in s, "leave log"
    s = s.replace(old, '      S.phase = "newlog"; S.logId = null; S.log = null; S.members = []; S.entries = [];'); n += 1

    # nothing else may still be testing the old name for the welcome screen
    assert s.count('S.phase === "setup"') == 1, "an unconfigured-check went missing"
    assert s.count('S.phase = "newlog"') == 2, "a new-user site was missed"

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
