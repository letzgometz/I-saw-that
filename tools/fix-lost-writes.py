#!/usr/bin/env python3
"""Never lose something somebody typed.

Two faults, one cause. On iOS the page gets suspended; Firestore's local
store goes with it and the client shuts itself down. After that every write
fails with "The client has already been terminated" and there is no way back
without a reload.

The worse half is ours: saveDraft cleared the form and said "updated" before
the write was confirmed, so a failed write took the entry with it.

So: (1) a save is written to this browser before it is sent, and only cleared
once Firestore confirms it; (2) a failed save puts the entry back on screen
instead of swallowing it; (3) a dead client is named for what it is and offers
a reconnect; (4) anything still unsent is replayed on the next load, even if
the page was killed outright.

Idempotent. Run against either build.
"""
import re, sys

def patch(path):
    s = open(path).read()
    if "cc:unsent" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    # ---- state ----
    old = '  kindFilter: "All", sort: "new", mergeWith: null, mergeChecked: false,'
    assert old in s, "state"
    s = s.replace(old, '  dead: false,\n' + old); n += 1

    # ---- the journal: a save is on disk here before it is sent ----
    anchor = 'function apiKey(){ return (S.cfg.key || lsGet(LK.key) || "").trim(); }'
    assert anchor in s, "journal anchor"
    s = s.replace(anchor, """/* ============ nothing typed is lost ============ */
// Firestore is told to save, but iOS can suspend this page before that reaches
// Google, and a suspended page loses the local store. So the record is written
// here first and only cleared once Firestore confirms it. Program photographs
// are too big for this store; the typed record is the part that can't be retyped.
const UNSENT = "cc:unsent";
function unsentPut(rec){ try { localStorage.setItem(UNSENT, JSON.stringify(rec)); } catch {} }
function unsentGet(){ try { return JSON.parse(localStorage.getItem(UNSENT) || "null"); } catch { return null; } }
function unsentClear(){ try { localStorage.removeItem(UNSENT); } catch {} }

// After a suspend, Firestore's client has shut itself down and stays down:
// every call fails the same way until the page is reloaded.
function deadClient(err){
  const m = String((err && (err.message || err.code)) || "").toLowerCase();
  return m.includes("already been terminated") || m.includes("client has been terminated")
      || m.includes("client has already been") || m.includes("indexeddb");
}

""" + anchor); n += 1

    # ---- saveDraft: hold the draft until the write lands ----
    old = """  const pages = d.pagesNew ? (d.pageViews || []) : null;
  S.draft = null; S.tab = "log";
  say(rec.title + (isNew ? " filed" : " updated"));
  // Firestore shows the change locally at once and syncs in the background, even offline.
  writeShow(rec, pages)
    .catch(err => fail("That change did not reach the shared log: " + (err.message || err.code)));
}"""
    assert old in s, "saveDraft"
    s = s.replace(old, """  const pages = d.pagesNew ? (d.pageViews || []) : null;
  unsentPut(rec);                       // on disk before it is sent anywhere
  const held = d;                       // and still in hand if the send fails
  S.draft = null; S.tab = "log";
  say(rec.title + (isNew ? " filed" : " updated"));
  // Firestore shows the change locally at once and syncs in the background, even offline.
  writeShow(rec, pages)
    .then(() => unsentClear())
    .catch(err => saveFailed(err, held, rec));
}

// A save that didn't land hands the entry back rather than quietly dropping it.
function saveFailed(err, draft, rec){
  S.draft = draft; S.tab = "add"; S.mergeChecked = true;
  if(deadClient(err)){
    S.dead = true; S.error = "";
  } else {
    S.dead = false;
    S.error = "That change did not reach the shared log \\u2014 " + (err.message || err.code)
      + ". Nothing was lost: the entry is back below. Try Save again.";
  }
  render();
}

// Whatever happened last time — failed write, closed tab, phone killing the page —
// anything still unsent goes up as soon as the log is open.
async function replayUnsent(){
  const rec = unsentGet();
  if(!rec || !rec.id) return;
  const live = S.entries.find(e => e.id === rec.id);
  if(live && (live.updatedAt || 0) >= (rec.updatedAt || 0)) return unsentClear();
  try {
    await writeShow(rec, null);
    unsentClear();
    say("Filed the change to " + rec.title + " that didn\\u2019t get through last time.");
  } catch(err){ if(deadClient(err)) { S.dead = true; render(); } }
}"""); n += 1

    # ---- say what happened, and offer the one thing that fixes it ----
    old = """  if(S.error) head += '<div class="notice"><div class="row"><span>'+esc(S.error)+'</span><button class="btn sm ghost" data-act="clearerr">Dismiss</button></div></div>';"""
    assert old in s, "head"
    s = s.replace(old, """  if(S.dead){
    const held = unsentGet();
    head += '<div class="notice"><div class="row"><span>'
      + 'This page lost its connection to the shared log \\u2014 phones do this when an app has '
      + 'sat in the background a while. '
      + (held ? 'Your change to <b>'+esc(held.title)+'</b> is saved here on this device and files '
              + 'itself as soon as you reconnect.'
             : 'Nothing has been lost. Reconnect to carry on.')
      + '</span><button class="btn sm" data-act="reconnect">Reconnect</button></div></div>';
  }
""" + old); n += 1

    # ---- the button ----
    old = '  if(act==="clearerr"){ S.error = ""; return render(); }'
    assert old in s, "act"
    s = s.replace(old, old + """
  if(act==="reconnect"){ location.reload(); return; }"""); n += 1

    # ---- replay once the log is open; a listener that dies says so properly ----
    # The two builds nest this differently, so match the statement and keep its indent.
    def after(pattern, addition, label):
        nonlocal s, n
        m = re.search(r"^([ \t]*)" + re.escape(pattern) + r"$", s, re.M)
        assert m, label
        s = s[:m.end()] + "\n" + m.group(1) + addition + s[m.end():]; n += 1

    def before(pattern, addition, label):
        nonlocal s, n
        m = re.search(r"^([ \t]*)" + re.escape(pattern) + r"$", s, re.M)
        assert m, label
        s = s[:m.start()] + m.group(1) + addition + "\n" + s[m.start():]; n += 1

    after('if (!(S.tab === "add" && S.draft) && !(S.tab === "season" && (S.keyDraft !== null || S.modelDraft !== null))) render();',
          'if (!replayed) { replayed = true; replayUnsent(); }', "snapshot")

    # a dead client is not a permissions problem and must not look like one
    before('if (err.code === "permission-denied") { S.phase = "denied"; render(); }',
           'if (deadClient(err)) { S.dead = true; S.phase = "app"; return render(); }', "listener error")

    m = re.search(r"^([ \t]*)S\.user = user;.*S\.draft = null;$", s, re.M)
    assert m, "replayed flag"
    s = s[:m.end()] + "\n" + m.group(1) + "replayed = false;" + s[m.end():]; n += 1

    m = re.search(r"^let db = null,.*toastTimer = null;$", s, re.M)
    assert m, "globals"
    s = s[:m.end()-1] + ", replayed = false;" + s[m.end():]; n += 1

    # The live listener is the free, always-on version of a connection check: when
    # the client shuts down it errors out whether or not anybody is looking, and the
    # handler above now raises the banner. No polling needed.

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True

for p in sys.argv[1:]:
    patch(p)
