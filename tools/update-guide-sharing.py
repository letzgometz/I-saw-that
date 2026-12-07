#!/usr/bin/env python3
"""Rewrite 'Sharing your log' in the tester guide.

The old section predates everything that now makes sharing work: joining from
inside a log you already have, bringing your own shows across, the tick-based
Who saw it, and the Both/each-person filter. It also described a screen that
no longer exists.

Written for John and Kathleen's case specifically: two people who have each
been logging on their own and want one shared archive that still tells apart
what they saw together from what they saw alone.
"""
import sys

OLD = """<h2>Sharing your log</h2>
<p>Under <b>Stats</b> you can create an invitation code and give it to a partner. They sign
in, open the line that says someone sent them an invitation code, and enter it. You'll then
both be writing to the same log, and each of you sees the other's entries within a second or
two. This is the part I'm least sure of, so it's the most useful thing to test.</p>"""

NEW = """<h2>Sharing a log between two people</h2>
<p>Two people, one archive. Every show records who actually went, so a shared log still
tells apart the nights you were both there from the nights only one of you was. This is the
newest part of the app and the part I most want tested.</p>

<h3>Before you start</h3>
<p>One of you creates the shared log and the other joins it. It doesn't matter which —
once you're both in, it belongs to the pair of you equally. If you've each been logging on
your own already, pick either; the other person's shows can be brought across afterwards
and nothing is lost.</p>
<p>Use an ordinary browser window for this, not a private or incognito one. Private windows
throw away everything when you close them, which can lose entries that haven't finished
saving.</p>

<h3>Setting it up</h3>
<ol class="steps">
  <li><b>One of you makes the invitation.</b> Say John. Open <b>Stats</b>, find
  <b>Who shares this log</b>, and tap <b>Invite someone to share this log</b>. A short code
  appears with a <b>Copy</b> button. Send it however you like — text, email, read it down
  the hall.</li>

  <li><b>The other one enters it.</b> Kathleen signs in at the same address on her own
  phone. If she has never made a log, the welcome screen asks her what she wants to do, and
  one of the choices is joining someone else's — the code goes there. If she already has a
  log of her own, she goes to <b>Stats</b>, finds <b>Join another log</b>, types the code
  into the box and taps <b>Join</b>.</li>

  <li><b>Check you both landed.</b> Under <b>Stats</b>, <b>Who shares this log</b> should
  now name both of you, and the small line at the top of every screen should say
  <b>shared</b>. Add a show on one phone and it should appear on the other within a second
  or two.</li>
</ol>
<p>A code works once and expires after thirty days. If it says the code has already been
used, just make a fresh one — there's no limit.</p>

<h3>Bringing your own shows into the shared log</h3>
<p>Joining a log shows you <i>that</i> log. It doesn't move your own shows into it, so if
Kathleen had a hundred entries of her own, they're still sitting in her own log and her
screen will look suddenly unfamiliar. Nothing has been lost.</p>
<p>Under <b>Stats</b> there's <b>Logs you are in</b>, listing every log you belong to. Next
to each one that isn't the one you're reading:</p>
<ul class="plain">
  <li><b>Open</b> — switch to that log. Your own shows are all still there.</li>
  <li><b>Bring its shows here</b> — copy them into the shared log, marked as seen by you.</li>
</ul>
<p>That second button is how two separate histories become one shared archive. It copies
rather than moves: the log you took them from is left exactly as it was, so if you don't
like the result you can open it again and everything is where you left it. Running it twice
won't duplicate anything — it skips whatever is already there.</p>
<p>One thing it deliberately leaves behind: photographs of programs. They're the bulk of
the storage and the test doesn't need them. The log they came from keeps its own.</p>

<h3>Recording who went</h3>
<p>When you file a show in a shared log, <b>Who saw it?</b> appears above the comments with
both your names, and <b>both start selected</b>. Tap a name to add or remove it; a tick
marks who's on. Both ticked means you went together. You can't turn off the last one — a
show nobody attended isn't a thing — so to record a night only Kathleen went to, turn
<i>John</i> off rather than trying to turn Kathleen on.</p>

<h3>Yours, mine and ours</h3>
<p>In <b>The log</b>, under the row of Theatre / Musical / Opera chips, there's a second row:</p>
<ul class="plain">
  <li><b>Both</b> — nights you were both there</li>
  <li><b>John</b> — nights he went and she didn't</li>
  <li><b>Kathleen</b> — nights she went and he didn't</li>
</ul>
<p>They don't overlap, so the three counts add up to everything in the log. Tap whichever
one is lit to go back to the whole thing. It stacks with the kind chips and with search, so
"Kathleen's operas" is two taps.</p>
<p>A show brought over from an older log that never recorded who went is filed under
whoever logged it, which is almost always the right answer.</p>"""


def patch(path):
    s = open(path).read()
    if "Sharing a log between two people" in s:
        print(f"  {path}: already applied")
        return False
    assert OLD in s, f"{path}: old sharing section not found"
    s = s.replace(OLD, NEW, 1)
    open(path, 'w').write(s)
    print(f"  {path}: sharing section rewritten")
    return True


for p in sys.argv[1:]:
    patch(p)
