#!/usr/bin/env python3
"""A programme printed in May for a ticket in June is one show.

Eric's Rhinoceros duplicate was not really a failure of the duplicate finder;
it was a failure to prevent. The scan-time matcher -- the one that offers to
fold a new scan into an entry already in the log -- only reached 21 days. A
masthead reading "May 2019" pads to the 15th, the calendar said 11 June, and
27 days was out of range, so the scan filed a second Rhinoceros instead of
offering the merge.

21 days was also the wrong *shape* of rule. How far apart two dates can sit
and still be one production depends on how precisely they were recorded:

  one is a year only  -> anything in that year (a 2019 masthead against a
                         December ticket is 172 days apart and still one show)
  one is a month only -> a couple of months either side
  both are exact      -> within a run

So that becomes one function, used by the scan-time matcher and the duplicate
finder alike, instead of three different numbers in two places. The title test
is lifted out alongside it so both agree on what counts as the same title.

Idempotent. Run against either build.
"""
import re, sys

HELPERS = '''/* ============ is this the same show? ============ */
// Beyond one night a shared word or two is not enough: "Salonen Mahler" and
// "Salonen Firebird" are different concerts, and three different silent films
// all end their titles "San Francisco Silent Film Festival". Containment has to
// earn it too -- a one-word title swallowed by a longer one is usually something
// else (Manon inside Manon Lescaut, Bernstein inside "Gershwin and Bernstein",
// an entry titled just "Theatre" inside every National Theatre night).
function titleSame(x, y){
  const a = normTitle(x), b = normTitle(y);
  if(!a || !b) return false;
  if(a === b) return true;
  const s = a.length <= b.length ? a : b, l = a.length <= b.length ? b : a;
  const words = s.split(" ").filter(w => w.length > 2).length;
  return l.includes(s) && (words >= 2 || s.length >= 10);
}

// How far apart two dates may sit and still be one production. A programme
// often prints the month it went to press, or nothing but the year, while the
// ticket was for a night weeks later -- so the tolerance follows the precision
// of whichever date is vaguer, rather than being one flat number.
function datesCompatible(a, b){
  if(!a || !b) return true;                                   // nothing to contradict
  if(a.length === 4 || b.length === 4) return a.slice(0,4) === b.slice(0,4);
  if(a.length === 7 || b.length === 7) return daysApart(a, b) <= 60;  // ~2 months either side
  return daysApart(a, b) <= 120;                              // both exact: within a run
}

'''

OLD_PAIRS = '''      // On one night, a shared first word or most of the words is evidence enough.
      // Across months it is not: "Salonen Mahler" and "Salonen Firebird" are
      // different concerts, and three different silent films all end their titles
      // "San Francisco Silent Film Festival". So past a week the titles themselves
      // have to match, or one has to contain the other.
      // Containment has to earn it too. A one-word title swallowed by a longer one
      // is usually a different show: Manon inside Manon Lescaut, Bernstein inside
      // "Gershwin and Bernstein", and an entry titled just "Theatre" inside every
      // National Theatre night. So the shorter title needs two real words, or
      // enough length to be distinctive on its own.
      const ta = normTitle(a.title), tb = normTitle(b.title);
      const shortT = ta.length <= tb.length ? ta : tb, longT = ta.length <= tb.length ? tb : ta;
      const shortWords = shortT.split(" ").filter(w => w.length > 2).length;
      const titleSame = !!ta && !!tb && (ta === tb
        || (longT.includes(shortT) && (shortWords >= 2 || shortT.length >= 10)));

      let why = null, strong = true, rank = 9;
      if((alike || sameStart) && gap <= 7){ why = "same show, dates within a week"; rank = 0; }
      // a calendar stub may carry only a month, or no date at all
      else if(titleSame && coarse && gap <= RUN){ why = "same title, one date is approximate"; rank = 1; }
      // two precise dates inside one run: a stub and the programme that fills it
      else if(titleSame && gap <= RUN){
        why = "same title, " + Math.round(gap) + " days apart"; rank = 2; }
      // same title, far apart. Still worth showing \u2014 but say plainly what it
      // probably is, because merging these would delete a night he actually sat through.
      else if(titleSame){'''

NEW_PAIRS = '''      const same = titleSame(a.title, b.title);

      let why = null, strong = true, rank = 9;
      if((alike || sameStart) && gap <= 7){ why = "same show, dates within a week"; rank = 0; }
      // the programme month against the ticket night, or a stub carrying only a year
      else if(same && coarse && datesCompatible(a.dateSeen, b.dateSeen)){
        why = "same title, one date is approximate"; rank = 1; }
      // two exact dates inside one run: a stub and the programme that fills it
      else if(same && datesCompatible(a.dateSeen, b.dateSeen)){
        why = "same title, " + Math.round(gap) + " days apart"; rank = 2; }
      // same title, far apart. Still worth showing \u2014 but say plainly what it
      // probably is, because merging these would delete a night he actually sat through.
      else if(same){'''


def patch(path):
    s = open(path).read()
    if "function datesCompatible" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    # the shared helpers go in front of the first thing that uses them
    anchor = "function findExisting(draft){"
    assert anchor in s, "anchor"
    s = s.replace(anchor, HELPERS + anchor); n += 1

    assert OLD_PAIRS in s, "pairs"
    s = s.replace(OLD_PAIRS, NEW_PAIRS); n += 1

    # RUN is no longer referenced
    s = s.replace('''      // A run is a couple of months at the outside; past that, two entries under
      // one title are far more likely two productions than one record twice.
      const RUN = 120;
''', ''); n += 1

    # and the prevention: the scan-time matcher gets the same tolerance
    old = '''    if(alike && gap <= 21) cands.push({ e, gap, by: "title" });'''
    assert old in s, "findExisting"
    s = s.replace(old, '''    // 21 days used to be the whole rule, which filed a second Rhinoceros when the
    // programme said May and the ticket said June. Same tolerance as the duplicate
    // finder now, so a scan offers the merge instead of quietly making a twin.
    if(alike && gap <= 7) cands.push({ e, gap, by: "title" });
    else if(titleSame(e.title, draft.title) && datesCompatible(e.dateSeen, draft.dateSeen))
      cands.push({ e, gap, by: "title" });'''); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
