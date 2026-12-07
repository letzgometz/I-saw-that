#!/usr/bin/env python3
"""The code box was squashed to a sliver by the Join button beside it.

.btn carries width:100%. Inside a flex .row that makes the button claim
essentially the whole line, and the input next to it -- flex:1, no intrinsic
width -- collapsed to about 25px. There was nowhere visible to type, so the
Join button looked broken again. It was a layout fault, not a logic one.

The button is sized to its text and the input takes the rest, with min-width:0
so a long placeholder cannot push it back out.

Idempotent. Multi-user build only.
"""
import sys

OLD = """    + '<div class="row"><input data-field="joincode" placeholder="Invitation code" '
    + 'autocapitalize="characters" autocorrect="off" spellcheck="false" style="flex:1" value="'
    + esc(S.joinCode || "") + '">'
    + '<button class="btn" data-act="joinhere"' + (S.busyNote ? ' disabled' : '') + '>Join</button></div>'"""

NEW = """    // .btn is width:100%, which in a flex row squashes the input beside it to a
    // sliver. Size the button to its text and let the box have the rest.
    + '<div class="row"><input data-field="joincode" placeholder="Invitation code" '
    + 'autocapitalize="characters" autocorrect="off" spellcheck="false" '
    + 'style="flex:1 1 auto;min-width:0" value="'
    + esc(S.joinCode || "") + '">'
    + '<button class="btn" style="width:auto;flex:0 0 auto;margin:0;padding:13px 22px" '
    + 'data-act="joinhere"' + (S.busyNote ? ' disabled' : '') + '>Join</button></div>'"""


def patch(path):
    s = open(path).read()
    if "flex:0 0 auto;margin:0;padding:13px 22px" in s:
        print(f"  {path}: already applied")
        return False
    assert OLD in s, f"{path}: join row not found"
    s = s.replace(OLD, NEW, 1)
    open(path, 'w').write(s)
    print(f"  {path}: 1 edit applied")
    return True


for p in sys.argv[1:]:
    patch(p)
