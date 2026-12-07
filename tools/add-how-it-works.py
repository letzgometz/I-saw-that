#!/usr/bin/env python3
"""Put plain directions at the top of the app, not only in the guide.

A new tester landed on an empty log with a link to a guide. Most people will
not read a guide before trying a thing; they want to know what the three tabs
are for and how to get one show in. That belongs on the first screen.

So the banner becomes a short how-it-works card: what each section is for, the
one sentence that gets a show in, and -- in a shared log -- the two sentences
about who saw it. It folds away and stays away, and can be brought back from
Stats, because directions you cannot find again are worse than none.

Written for someone who has not used it before and has not read anything.

Idempotent. Multi-user build only.
"""
import sys

OLD = """  if (!lsGet("cc:guideread")) h += '<div class="guidecard">'
    + '<div><b>New here?</b> <a href="guide.html">Read the short guide</a> \\u2014 what to try, '
    + 'what is already known to be rough, and where to send a bug.</div>'
    + '<button class="btn sm ghost" data-act="guideread">Hide</button></div>';"""

NEW = """  if (!lsGet("cc:guideread")) h += howItWorks();"""

CARD = '''// What someone needs in the first thirty seconds, before they have read
// anything. Short enough to actually be read, and it goes away for good once
// they tap Hide -- Stats brings it back.
function howItWorks(){
  const shared = (S.members || []).length > 1;
  return '<div class="guidecard" style="display:block">'
    + '<div class="row" style="align-items:flex-start">'
      + '<b style="font-size:16px">How this works</b>'
      + '<button class="btn sm ghost" style="flex:0 0 auto" data-act="guideread">Hide</button>'
    + '</div>'
    + '<p class="small" style="margin:8px 0 0">Three sections across the top:</p>'
    + '<ul class="small" style="margin:6px 0 0;padding-left:18px">'
      + '<li><b>The log</b> \\u2014 everything you have recorded. Search it from the box here.</li>'
      + '<li><b>Add a show</b> \\u2014 put one in, by photograph or by hand.</li>'
      + '<li><b>Stats</b> \\u2014 what you have seen, backups, and sharing.</li>'
    + '</ul>'
    + '<p class="small" style="margin:10px 0 0"><b>To add a show:</b> tap '
      + '<b>Add a show</b>, then photograph the cover and cast pages of the programme. '
      + 'It reads the title, date, venue and cast, and you can fix anything it got wrong '
      + 'before filing. No programme? Type the title and file it \\u2014 everything else '
      + 'can wait.</p>'
    + (shared
       ? '<p class="small" style="margin:10px 0 0"><b>You are sharing this log.</b> Each show '
         + 'records who went: under <b>Who saw it?</b> both names start ticked, and you tap a '
         + 'name to take it off. In the log, the <b>Both</b> row filters by who was there.</p>'
       : '<p class="small" style="margin:10px 0 0"><b>Sharing:</b> under <b>Stats</b> you can '
         + 'invite someone, or enter a code you have been sent. You then both write to the '
         + 'same log and each show records which of you went.</p>')
    + '<p class="small muted" style="margin:10px 0 0">'
      + '<a href="guide.html">The longer guide</a> has the rest \\u2014 what to try, what is '
      + 'known to be rough, and where to send a bug.</p>'
    + '</div>';
}

'''

# bring it back from Stats, since directions you cannot find again are no use
OLD_STATS = """  h += '<div class="hr"></div><div class="eyebrow">Your account</div>'"""
NEW_STATS = """  // Directions you cannot find again are worse than none.
  if(lsGet("cc:guideread")){
    h += '<div class="hr"></div>'
      + '<button class="btn ghost" data-act="showhow">Show the directions again</button>';
  }

  h += '<div class="hr"></div><div class="eyebrow">Your account</div>'"""

OLD_ACT = """  if(act==="guideread"){ lsSet("cc:guideread", "1"); return render(); }"""
NEW_ACT = """  if(act==="guideread"){ lsSet("cc:guideread", "1"); return render(); }
  if(act==="showhow"){
    try { localStorage.removeItem("cc:guideread"); } catch {}
    S.tab = "log"; S.openId = null;
    say("The directions are back at the top of the log.");
    return render();
  }"""


def patch(path):
    s = open(path).read()
    if "function howItWorks" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert OLD in s, f"{path}: banner not found"
    s = s.replace(OLD, NEW, 1); n += 1
    anchor = "function viewLog(){"
    assert anchor in s, f"{path}: viewLog not found"
    s = s.replace(anchor, CARD + anchor, 1); n += 1
    if OLD_STATS in s:
        s = s.replace(OLD_STATS, NEW_STATS, 1); n += 1
    assert OLD_ACT in s, f"{path}: guideread action not found"
    s = s.replace(OLD_ACT, NEW_ACT, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
