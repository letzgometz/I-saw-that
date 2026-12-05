#!/usr/bin/env python3
"""Build beta/index.html from the multi-user branch.

I had been assembling this by hand on every push -- inject the banner, suffix
the build number -- which is exactly the sort of thing that drifts. One script
now, run from main:

    git show multi-user:index.html > /tmp/mu.html
    python3 tools/make-beta.py /tmp/mu.html beta/index.html

The band says only "TEST VERSION". It used to add "your live log is untouched
at /I-saw-that/", which was a note to me: a tester has no live log and no idea
what that address is.
"""
import re
import sys

BANNER = (
    """  let head = '<div class="marquee"><span>I Saw That</span></div>'
    + '<div style="background:var(--brass);color:var(--house);text-align:center;"""
    """padding:5px 10px;margin:0 -20px 10px;font-size:12px;letter-spacing:.14em;"""
    """text-transform:uppercase">Test version</div>'
    + '<div class="colophon">'"""
)

ANCHOR = """  let head = '<div class="marquee"><span>I Saw That</span></div>'
    + '<div class="colophon">'"""


def build(src, out):
    s = open(src).read()
    assert ANCHOR in s, "the head block has moved; update tools/make-beta.py"
    s = s.replace(ANCHOR, BANNER, 1)

    m = re.search(r'const BUILD = "(v\d+)";', s)
    assert m, "no build number"
    s = s.replace(m.group(0), 'const BUILD = "%s-test";' % m.group(1), 1)

    open(out, "w").write(s)
    print(f"  {out}: built from {src}, {m.group(1)}-test")


build(sys.argv[1], sys.argv[2])
