#!/usr/bin/env python3
"""The sign-in screen is the front door, and it was a sentence and a button.

A tester clicks a link in an email, possibly days later, possibly forwarded
from somebody else, and lands here. One line of description and "Sign in with
Google" asks them to hand over an account before telling them what they are
joining, what will happen, or that there is a guide.

So it becomes a short invitation:

  - what the thing is, in the first two sentences
  - what the next minute looks like, as three steps, so signing in is not a
    leap into the unknown
  - the button, with the reassurance about Google sign-in directly under it,
    because that is the moment the hesitation happens
  - the three honest cautions in brief -- early build, Eric can see the
    entries, scanning is rationed -- and the guide, reachable before signing
    in rather than only after

Idempotent. Run against the multi-user build; the live build keeps its plain
sign-in, since only Eric and Janine ever see that one.
"""
import sys

OLD = """  if (S.phase === "signin") return GATEMARK + '<div class="gate" style="padding-top:18px">'
    + '<p class="muted">A permanent, searchable record of every performance you go to \\u2014 '
    + 'scanned from the program, searchable by actor, kept for good.</p>'
    + '<button class="btn" style="max-width:260px;margin:0 auto" data-act="signin">Sign in with Google</button>'
    + (S.error ? '<p class="small" style="color:var(--brass);margin-top:18px">'+esc(S.error)+'</p>' : '') + '</div>';"""

NEW = """  if (S.phase === "signin") return GATEMARK + '<div class="gate wide">'
    + '<p class="small"><b>You have been invited to try this.</b> It keeps a permanent, searchable '
    + 'record of every performance you go to. Photograph the program and it reads the title, the cast, '
    + 'the venue and the date, and files it \\u2014 and you can add your own notes about the evening. '
    + 'Years later you can look up an actor and find every production you have seen them in.</p>'

    + '<div class="card"><div class="eyebrow">The first minute</div>'
    + '<ol class="small" style="padding-left:20px;line-height:1.7;margin:12px 0 0">'
    + '<li>Sign in with Google, below.</li>'
    + '<li>Give your log a name. It is yours alone, and starts empty.</li>'
    + '<li>Photograph a program \\u2014 or type a show in by hand.</li>'
    + '</ol></div>'

    + '<button class="btn" style="margin-top:20px" data-act="signin">Sign in with Google</button>'
    + '<p class="tiny muted" style="text-align:center;margin:10px 0 0;max-width:none">'
    + 'Used only to know which log is yours. No password is shared with the app, '
    + 'and nothing is posted anywhere.</p>'

    + '<div class="card" style="margin-top:24px"><div class="eyebrow">Worth knowing first</div>'
    + '<ul class="small" style="padding-left:20px;line-height:1.6;margin:12px 0 0">'
    + '<li>It is an early test build, so keep a backup of anything you put real work into. '
    + 'There is a button for that inside.</li>'
    + '<li>Your entries live in Eric\\'s database, so they are visible to him.</li>'
    + '<li>Reading programs is shared between testers \\u2014 ten each a day. Typing shows '
    + 'in by hand is unlimited.</li>'
    + '</ul>'
    + '<p class="small" style="margin:14px 0 0"><a href="guide.html" style="color:var(--brass)">'
    + 'Read the short guide</a> \\u2014 what is worth trying, what is already known to be rough, '
    + 'and where to send a bug.</p></div>'

    + (S.error ? '<p class="small" style="color:var(--brass);margin-top:18px">'+esc(S.error)+'</p>' : '')
    + '</div>';"""

# the gate's paragraphs are centred and narrow, which is right for one line of
# text and wrong for a page of it
STYLE = """  .gate.wide{text-align:left;max-width:520px;margin:0 auto;padding:14px 0 40px}
  .gate.wide p{max-width:none;margin:0 0 16px}
  .gate.wide li{margin:0 0 7px}
  .gate.wide li:last-child{margin-bottom:0}
"""


def patch(path):
    s = open(path).read()
    if "You have been invited to try this" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    assert OLD in s, "signin branch"
    s = s.replace(OLD, NEW); n += 1

    anchor = "  .gate p{text-align:center;"
    if anchor not in s:
        anchor = "  .gate p{"
    assert anchor in s, "gate style"
    i = s.index(anchor)
    j = s.index("\n", i) + 1
    s = s[:j] + STYLE + s[j:]; n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
