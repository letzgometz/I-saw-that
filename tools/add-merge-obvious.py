#!/usr/bin/env python3
"""Offering a merge is not the same as making one.

Eric asked twice for the logs to be combined, and both times I improved the
*detection* and left him a list to click through. For the clearest case there
is nothing to decide: the titles are identical, the dates agree, and one of
the two records is an empty calendar stub while the other has the cast and
the programme pages. That is a scan filling in a stub. Nothing is weighed up,
nothing is lost, and there is no reason to ask about each one.

So: one button that merges all of those at once.

It stays narrow on purpose. It will not touch two stubs with no cast between
them -- those are the weekly Misfit Cabaret and National Theatre nights, which
are different performances that happen to share a title. It will not touch two
records that both have content, because then there is a real choice about what
survives. And it will not touch anything the date rule puts outside one run.
Everything it declines stays in the list below it, to be decided by hand.

Idempotent. Run against either build.
"""
import re, sys

HELPER = '''// The one case with nothing to decide: identical titles, dates that agree, and
// one side is an empty calendar stub while the other carries the programme. Two
// stubs are left alone -- those are the weekly cabaret and broadcast nights,
// different performances under one title -- and so are two filled-in records,
// where there is a real choice about which survives.
function obviousFill(p){
  const a = p.keep, b = p.drop;
  if(normTitle(a.title) !== normTitle(b.title)) return false;
  if(!datesCompatible(a.dateSeen, b.dateSeen)) return false;
  const va = normVenue(a.venue), vb = normVenue(b.venue);
  if(va && vb && va !== vb && !va.includes(vb) && !vb.includes(va)) return false;
  const body = x => (x.cast||[]).length + (x.understudies||[]).length
                  + (x.creatives||[]).length + (x.pageCount||0) + (x.impressions||"").trim().length;
  return body(a) > 0 && body(b) === 0;
}

'''


def patch(path):
    s = open(path).read()
    if "function obviousFill" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    anchor = "function findDuplicatePairs(loose){"
    assert anchor in s, "anchor"
    s = s.replace(anchor, HELPER + anchor); n += 1

    # the button, above the list it would empty
    old = """    dups.slice(0,25).forEach(function(pr){"""
    assert old in s, "list"
    s = s.replace(old, """    const obvious = dups.filter(obviousFill);
    if(obvious.length){
      h += '<div style="border:1px solid var(--brassDim);padding:12px;margin-bottom:12px">'
        + '<div class="small">' + obvious.length + ' of these need no thought: same title, dates that agree, '
        + 'and one side is an empty calendar entry while the other has the cast and the programme.</div>'
        + '<button class="btn" style="margin:10px 0 0" data-act="dupmergeobvious">Merge those '
        + obvious.length + '</button></div>';
    }
    dups.slice(0,25).forEach(function(pr){"""); n += 1

    # merging them in one go, skipping any pair whose records a previous merge consumed
    old = """  if(act==="dupkeep"){"""
    assert old in s, "action"
    s = s.replace(old, """  if(act==="dupmergeobvious"){
    if(S.busyNote) return;
    const todo = (findDuplicatePairs(true) || [])
      .filter(p => !(S.dupDismissed||{})[p.keep.id + "|" + p.drop.id])
      .filter(p => p.strong && obviousFill(p));
    let done = 0, gone = {};
    for(const p of todo){
      if(gone[p.keep.id] || gone[p.drop.id]) continue;   // an earlier merge already took one
      S.busyNote = "Combining \\u2014 " + (done + 1) + " of " + todo.length; render();
      try { await mergePair(p.keep.id, p.drop.id); } catch(err){
        S.busyNote = ""; return fail("Stopped after " + done + ": " + (err.message || err.code)); }
      gone[p.drop.id] = true; done++;
    }
    S.busyNote = "";
    say("Combined " + done + (done === 1 ? " pair." : " pairs."));
    return;
  }
""" + old); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
