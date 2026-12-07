#!/usr/bin/env python3
"""The guide had no cache headers, so testers kept reading an old copy.

index.html has carried no-cache metas since v38, after cached builds bit us
three times. guide.html never got them, so a browser that had the guide once
would go on showing that version -- Eric read a three-section list twice while
the four-section one sat on the server.

Adds the same metas, and a dated stamp at the foot so anyone can tell at a
glance which copy they are looking at. A guide whose version you cannot see is
a guide you cannot trust.
"""
import re
import subprocess
import sys

METAS = """<meta http-equiv="Cache-Control" content="no-cache, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">
"""


def patch(path):
    s = open(path).read()
    changed = 0
    if "no-cache" not in s:
        anchor = '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        assert anchor in s, f"{path}: viewport meta not found"
        s = s.replace(anchor, anchor + METAS, 1)
        changed += 1

    # a dated stamp, refreshed on every build of the guide
    day = subprocess.run(["date", "-u", "+%-d %B %Y"], capture_output=True, text=True).stdout.strip()
    stamp = '<p class="tiny muted" id="guidestamp">Guide last updated %s.</p>' % day
    if 'id="guidestamp"' in s:
        s = re.sub(r'<p class="tiny muted" id="guidestamp">[^<]*</p>', stamp, s)
        changed += 1
    else:
        close = "</body>"
        assert close in s, f"{path}: no body close"
        s = s.replace(close, stamp + "\n" + close, 1)
        changed += 1

    open(path, 'w').write(s)
    print(f"  {path}: {changed} edits, stamped {day}")
    return True


for p in sys.argv[1:]:
    patch(p)
