#!/usr/bin/env python3
"""A view of how much the testers are actually using it.

Nothing could answer this from inside the app, by design: the rules stop
anyone reading across logs, so even the person who built it could only find
out by going through the Firebase console.

This adds a panel, visible only to the two addresses that own the project,
showing for every log its name, who is in it, how many shows it holds and
when something was last added -- plus anyone who signed in and never started
a log at all, which is the most useful signal there is about where people
give up.

What it deliberately does NOT do is show what anyone logged. Show counts come
from getCountFromServer, which returns a number without downloading a single
show, so no title, cast or comment of a tester's ever reaches this screen.
That keeps the dashboard to the question actually being asked -- is this being
used -- and leaves their archives their own.

Recency needs one small thing maintained: saving a show now touches
lastShowAt on the log document. One extra field write per save, which is what
buys "last added 3 days ago" without reading anyone's shows.

The rules change is the narrowest that works: owner-only read on logs, their
members and the users collection, and list on shows for the count. No write
access anywhere, so this can look and never touch.

Idempotent. Multi-user build only.
"""
import sys

LOADER = '''// How much the testers are actually using it. Counts and dates only -- show
// contents are never fetched, so nobody's archive is on this screen.
async function loadActivity(){
  S.activity = { loading:true, logs:[], strays:[], error:"" };
  render();
  try {
    const out = [];
    const logs = await getDocs(collection(db, "logs"));
    for(const L of logs.docs){
      const d = L.data() || {};
      let people = [];
      try {
        people = (await getDocs(collection(db, "logs", L.id, "members"))).docs
          .map(m => m.data() || {});
      } catch {}
      let shows = null;
      // a count, not the shows themselves: nothing of theirs is downloaded
      try { shows = (await getCountFromServer(collection(db, "logs", L.id, "shows"))).data().count; }
      catch {}
      out.push({ id:L.id, name:d.name || "(unnamed)", createdAt:d.createdAt || 0,
                 lastShowAt:d.lastShowAt || 0, shows, people });
    }
    out.sort((a,b) => (b.lastShowAt || b.createdAt) - (a.lastShowAt || a.createdAt));

    // people who signed in and never started or joined anything
    const inLog = new Set();
    out.forEach(l => l.people.forEach(p => inLog.add(p.uid)));
    let strays = [];
    try {
      strays = (await getDocs(collection(db, "users"))).docs
        .map(u => u.data() || {}).filter(u => u.uid && !inLog.has(u.uid));
    } catch {}

    S.activity = { loading:false, logs:out, strays, error:"" };
  } catch(err){
    S.activity = { loading:false, logs:[], strays:[],
      error: err.code === "permission-denied"
        ? "The rules have not been published yet \\u2014 publish firestore.rules in the Firebase console."
        : (err.message || err.code) };
  }
  render();
}

function ago(ms){
  if(!ms) return "\\u2014";
  const d = Math.floor((Date.now() - ms) / 86400000);
  if(d <= 0) return "today";
  if(d === 1) return "yesterday";
  if(d < 30) return d + " days ago";
  return fmtDate(new Date(ms).toISOString().slice(0,10));
}

'''

UI = '''  // Only the two addresses that own the project. Counts and dates, never content.
  if(ORIGINALS.indexOf((S.user && S.user.email) || "") >= 0){
    h += '<div class="hr"></div><div class="eyebrow">Who is using this</div>';
    const A = S.activity;
    if(!A) h += '<p class="small muted" style="margin-top:0">Every log, how much is in it, and '
      + 'when anything was last added. Show titles and comments are never fetched \\u2014 only counts.</p>'
      + '<button class="btn ghost" data-act="activity">Have a look</button>';
    else if(A.loading) h += '<p class="small muted"><span class="spin">\\u25e0</span> Counting\\u2026</p>';
    else if(A.error) h += '<p class="small" style="color:var(--brass)">' + esc(A.error) + '</p>'
      + '<button class="btn ghost" data-act="activity">Try again</button>';
    else {
      const live = A.logs.filter(l => (l.shows || 0) > 0).length;
      h += '<p class="small muted" style="margin-top:0">' + A.logs.length
        + (A.logs.length === 1 ? " log" : " logs") + ", " + live + " with anything in "
        + (live === 1 ? "it" : "them")
        + (A.strays.length ? ", and " + A.strays.length + " signed in without starting one" : "")
        + '.</p>';
      A.logs.forEach(function(l){
        const who = l.people.map(p => esc(p.name || p.email || "someone")).join(", ") || "nobody";
        h += '<div style="border-bottom:1px dotted var(--line);padding:8px 0">'
          + '<div class="row"><b>' + esc(l.name) + '</b>'
          + '<span class="small muted">' + (l.shows == null ? "?" : l.shows)
          + (l.shows === 1 ? " show" : " shows") + '</span></div>'
          + '<div class="tiny muted">' + who
          + ' \\u00b7 last added ' + ago(l.lastShowAt)
          + ' \\u00b7 started ' + ago(l.createdAt) + '</div></div>';
      });
      if(A.strays.length){
        h += '<p class="small muted" style="margin:14px 0 4px">Signed in, never started a log:</p>';
        A.strays.forEach(function(u){
          h += '<div class="tiny muted" style="padding:2px 0">' + esc(u.email || u.uid)
            + ' \\u00b7 ' + ago(u.updatedAt) + '</div>';
        });
      }
      h += '<button class="btn ghost" style="margin-top:12px" data-act="activity">Refresh</button>';
    }
  }

'''

OLD_ANCHOR = """  h += '<div class="hr"></div><div class="eyebrow">Your account</div>'"""

OLD_ACT = """  if(act==="copyinvite"){ return copyText(S.inviteCode); }"""
NEW_ACT = """  if(act==="copyinvite"){ return copyText(S.inviteCode); }
  if(act==="activity") return loadActivity();"""

# recency, without reading anyone's shows
OLD_SAVE = """  writeShow(rec, pages)
    .then(() => unsentClear())"""
NEW_SAVE = """  // one field on the log, so the activity view can say when something was last
  // added without reading a single show. Best effort: never block a save.
  setDoc(doc(db, "logs", S.logId), { lastShowAt: Date.now() }, { merge:true }).catch(() => {});
  writeShow(rec, pages)
    .then(() => unsentClear())"""


def patch(path):
    s = open(path).read()
    if "function loadActivity" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert OLD_ANCHOR in s, f"{path}: account anchor not found"
    s = s.replace(OLD_ANCHOR, UI + OLD_ANCHOR, 1); n += 1
    assert OLD_ACT in s, f"{path}: action anchor not found"
    s = s.replace(OLD_ACT, NEW_ACT, 1); n += 1
    anchor = "async function loadMyLogs(){"
    assert anchor in s, f"{path}: loadMyLogs not found"
    s = s.replace(anchor, LOADER + anchor, 1); n += 1
    if OLD_SAVE in s:
        s = s.replace(OLD_SAVE, NEW_SAVE, 1); n += 1
    else:
        print(f"    note: save anchor not found in {path}; lastShowAt will stay empty")
    assert "  dead: false, ask: null," in s
    s = s.replace("  dead: false, ask: null,", "  dead: false, ask: null, activity: null,", 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
