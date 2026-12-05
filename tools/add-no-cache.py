#!/usr/bin/env python3
"""Stop the browser serving yesterday's app.

Three times today Eric has been looking at a build older than the one I had
just pushed, and each time we spent a round trip working out whether the bug
was real or the file was stale. GitHub Pages sends an ETag but no
no-cache directive, so Safari in particular will happily reuse the HTML it
already has without asking whether it changed.

These ask the browser to revalidate before using its copy. It still gets a
304 and the cached bytes when nothing has changed, so this costs one
conditional request on open, not a re-download.

It is not a complete cure -- a page already added to the home screen can hold
a copy past this -- but it removes the common case, and the build number is
now on every screen for the rest.

Idempotent. Run against any build.
"""
import sys

ANCHOR = '<meta charset="utf-8">'

ADD = '''<meta charset="utf-8">
<!-- Check with the server before reusing a stored copy. Pushing a fix and having
     the browser quietly serve the old file wastes more time than the request. -->
<meta http-equiv="Cache-Control" content="no-cache, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">'''


def patch(path):
    s = open(path).read()
    if 'http-equiv="Cache-Control"' in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    assert ANCHOR in s, "charset meta"
    s = s.replace(ANCHOR, ADD, 1)
    open(path, 'w').write(s)
    print(f"  {path}: cache headers added")
    return True


for p in sys.argv[1:]:
    patch(p)
