#!/usr/bin/env python3
"""'Yours, mine and ours' as three categories that actually partition the log.

The seen-by row was 'Seen by anyone | Eric | Lois', and a person chip matched
any show they attended -- so a show they saw together appeared under Eric AND
under Lois, and there was no way to ask 'what did we see together'. The counts
overlapped and nothing answered 'ours'.

Now the three categories are mutually exclusive and add up to the whole log:

    Both    -- everyone in the log went
    Eric    -- Eric went and the other(s) did not
    Lois    -- Lois went and the other(s) did not

A show with no attendedBy predates the question, so it counts as Both. With
more than two people the first chip reads 'All of you' and each name still
means that person alone.

Tapping the chip that is already on clears it, and the count line offers
'clear' the way search does, so three chips need no fourth to get back to
everything.

Idempotent. Multi-user build only.
"""
import sys

HELPERS = """// Who went, as a partition rather than overlapping sets. 'Both' is everyone in
// the log; a name is that person and nobody else. An entry with no attendedBy
// predates the question, so it belongs to everyone -- it is 'both', and it
// must never vanish just because a filter is on.
function wentTogether(e, mem){
  if(!e.attendedBy || !e.attendedBy.length) return true;
  return mem.every(m => e.attendedBy.indexOf(m.uid) >= 0);
}
function wentAlone(e, uid, mem){
  if(!e.attendedBy || !e.attendedBy.length) return false;   // untagged is everyone's
  if(e.attendedBy.indexOf(uid) < 0) return false;
  return mem.every(m => m.uid === uid || e.attendedBy.indexOf(m.uid) < 0);
}
function matchesSeenBy(e, sel, mem){
  if(!sel) return true;
  if(sel === "both") return wentTogether(e, mem);
  return wentAlone(e, sel, mem);
}

"""

OLD_FILTER = """  if (S.seenBy) list = list.filter(e => !e.attendedBy || !e.attendedBy.length
    || e.attendedBy.indexOf(S.seenBy) >= 0);"""
NEW_FILTER = """  if (S.seenBy) list = list.filter(e => matchesSeenBy(e, S.seenBy, S.members || []));"""

OLD_CHIPS = """        + '<button class="seg'+(S.seenBy?"":" on")+'" data-act="seenby:all">Seen by anyone</button>'
        + (S.members||[]).map(function(m){ return '<button class="seg'+(S.seenBy===m.uid?" on":"")
            + '" data-act="seenby:'+m.uid+'">'+esc(m.name||m.email)+'</button>'; }).join("")
        + '</div>';"""
NEW_CHIPS = """        + (function(){
            var mem = S.members || [];
            var n = function(e, sel){ return S.entries.filter(function(x){
              return matchesSeenBy(x, sel, mem); }).length; };
            // tapping the chip that is already on clears it, so three chips
            // need no fourth to get back to the whole log
            var chip = function(sel, label){
              var on = S.seenBy === sel;
              return '<button class="seg' + (on ? " on" : "") + '" data-act="seenby:'
                + (on ? "all" : sel) + '">' + esc(label) + ' ' + n(null, sel) + '</button>';
            };
            return chip("both", mem.length > 2 ? "All of you" : "Both")
              + mem.map(function(m){
                  return chip(m.uid, (m.name || m.email || "").split(/[ @]/)[0]); }).join("");
          })()
        + '</div>';"""

OLD_COUNT = """      + (q || S.kindFilter!=="All" ? list.length + " of " + S.entries.length + " shows" : list.length + (list.length===1?" show":" shows"))
      + (q ? ' · <button class="tab" style="border:0;padding:0;font-size:11px" data-act="clearq">clear</button>' : '')"""
NEW_COUNT = """      + (q || S.kindFilter!=="All" || S.seenBy ? list.length + " of " + S.entries.length + " shows" : list.length + (list.length===1?" show":" shows"))
      + (q ? ' · <button class="tab" style="border:0;padding:0;font-size:11px" data-act="clearq">clear</button>' : '')
      + (S.seenBy ? ' · <button class="tab" style="border:0;padding:0;font-size:11px" data-act="seenby:all">show everyone’s</button>' : '')"""


def patch(path):
    s = open(path).read()
    if "function matchesSeenBy" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_FILTER, NEW_FILTER, "filter"),
                            (OLD_CHIPS, NEW_CHIPS, "chips"),
                            (OLD_COUNT, NEW_COUNT, "count line")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    anchor = "// the rows the current search and filters are showing, in the chosen order"
    assert anchor in s, f"{path}: visibleLog anchor not found"
    s = s.replace(anchor, HELPERS + anchor, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
