#!/usr/bin/env python3
"""programme -> program, in the user's spelling.

Playbills are programs here, not programmes. Whole-word only, so a word like
programmer is untouched, and case is preserved for the one capitalised use.

Idempotent. Applies to both builds and to the guide.
"""
import re
import sys

PAIRS = [(r'\bProgrammes\b', 'Programs'),
         (r'\bProgramme\b', 'Program'),
         (r'\bprogrammes\b', 'programs'),
         (r'\bprogramme\b', 'program')]


def patch(path):
    s = open(path).read()
    before = len(re.findall(r'\bprogrammes?\b', s, re.I))
    if not before:
        print(f"  {path}: already American")
        return False
    for pat, rep in PAIRS:
        s = re.sub(pat, rep, s)
    left = re.findall(r'\bprogrammes?\b', s, re.I)
    assert not left, f"{path}: {len(left)} left"
    open(path, 'w').write(s)
    print(f"  {path}: {before} changed")
    return True


for p in sys.argv[1:]:
    patch(p)
