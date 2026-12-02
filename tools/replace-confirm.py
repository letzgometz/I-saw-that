#!/usr/bin/env python3
"""Stop asking through a dialog the browser is allowed to switch off.

Eric reported that "Remove both" does nothing. The code behind it is fine --
accepting the dialog removes both records correctly. The dialog is the problem.
Safari and Chrome both offer to stop a page creating further dialogs once it
has shown a few, and after a session of bulk deletes and merges that is an easy
box to tick. Once it is ticked, window.confirm() returns false immediately and
for ever, so every destructive button in the app silently does nothing, with no
error and no way to tell.

All four confirms move into the page, where nothing can suppress them. They
also read better than a system alert and can show more than one line.

Idempotent. Run against either build.
"""
import sys

ASK = '''/* ============ asking, without a system dialog ============ */
// window.confirm can be switched off by the browser -- Safari and Chrome both
// offer "stop this page creating dialogs" after a few, and once that is ticked
// confirm() returns false for ever, so a destructive button silently does
// nothing. Asking inside the page cannot be suppressed, and can say more.
function ask(question, detail, verb, go){
  S.ask = { question, detail, verb, go };
  render();
}
function viewAsk(){
  const a = S.ask;
  return '<div class="scrim"><div class="askbox">'
    + '<div class="eyebrow">' + esc(a.question) + '</div>'
    + (a.detail ? '<p class="small" style="margin:10px 0 0;white-space:pre-line">' + esc(a.detail) + '</p>' : '')
    + '<div style="display:flex;gap:8px;margin-top:18px;flex-wrap:wrap">'
    + '<button class="btn" style="margin:0;flex:1 1 140px" data-act="askyes">' + esc(a.verb) + '</button>'
    + '<button class="btn ghost" style="margin:0;width:auto;padding:14px 18px" data-act="askno">Cancel</button>'
    + '</div></div></div>';
}

'''

STYLE = '''  .scrim{position:fixed;inset:0;background:rgba(18,14,12,.78);display:flex;align-items:center;
    justify-content:center;padding:18px;z-index:60}
  .askbox{background:var(--house);border:1px solid var(--brassDim);padding:20px;max-width:34rem;width:100%}
'''

SITES = [
    # one show, from its own page
    ('''  if(act==="del"){
    if(!confirm("Remove this show from the shared log? It disappears for both of you.")) return;
    const id = S.openId; S.openId = null; S.openPages = null;
    say("Removed");
    removeShow(id).catch(err => fail("Could not remove it: " + (err.message || err.code)));
    return;
  }''',
     '''  if(act==="del"){
    const id = S.openId;
    const e = S.entries.find(x => x.id === id) || {};
    return ask("Remove this show from the shared log?", (e.title || "") + "\\nIt disappears for both of you.",
      "Remove it", () => {
        S.openId = null; S.openPages = null;
        say("Removed");
        removeShow(id).catch(err => fail("Could not remove it: " + (err.message || err.code)));
      });
  }'''),

    # both halves of a duplicate pair
    ('''    if(!confirm("Remove both of these for good?\\n\\n" + a.title + "\\n" + b.title
      + "\\n\\nAny programme pages on them go too.")) return;
    S.busyNote = "Removing both\\u2026"; render();
    try { await removeShow(dropId); await removeShow(keepId); }
    catch(err){ S.busyNote = ""; return fail("Could not remove: " + (err.message || err.code)); }
    S.busyNote = ""; say("Removed both");
    return;''',
     '''    return ask("Remove both of these for good?",
      a.title + "\\n" + b.title + "\\n\\nAny programme pages on them go too.", "Remove both", async () => {
        S.busyNote = "Removing both\\u2026"; render();
        try { await removeShow(dropId); await removeShow(keepId); }
        catch(err){ S.busyNote = ""; return fail("Could not remove: " + (err.message || err.code)); }
        S.busyNote = ""; say("Removed both");
      });'''),

    # merging two picked by hand
    ('''    if(!confirm("Merge these into one?\\n\\nKeep: " + keep.title + "  (" + fmtDate(keep.dateSeen) + ")"
      + "\\nFold in: " + drop.title + "  (" + fmtDate(drop.dateSeen) + ")")) return;
    S.busyNote = "Merging\\u2026"; render();
    try { await mergePair(keep.id, drop.id); }
    catch(err){ S.busyNote = ""; return fail("Could not merge: " + (err.message || err.code)); }
    S.busyNote = ""; S.picked = {}; S.selectMode = false;
    say("Merged");
    return;''',
     '''    return ask("Merge these into one?",
      "Keep: " + keep.title + "  (" + fmtDate(keep.dateSeen) + ")"
      + "\\nFold in: " + drop.title + "  (" + fmtDate(drop.dateSeen) + ")", "Merge them", async () => {
        S.busyNote = "Merging\\u2026"; render();
        try { await mergePair(keep.id, drop.id); }
        catch(err){ S.busyNote = ""; return fail("Could not merge: " + (err.message || err.code)); }
        S.busyNote = ""; S.picked = {}; S.selectMode = false;
        say("Merged");
      });'''),

    # the bulk remove
    ('''    if(!confirm("Remove " + ids.length + " show" + (ids.length===1?"":"s") + " for good?\\n\\n"
        + titles.join("\\n") + (ids.length > 6 ? "\\n…and " + (ids.length - 6) + " more" : ""))) return;
    let done = 0;''',
     '''    return ask("Remove " + ids.length + " show" + (ids.length===1?"":"s") + " for good?",
      titles.join("\\n") + (ids.length > 6 ? "\\n…and " + (ids.length - 6) + " more" : ""),
      "Remove " + ids.length, () => removePicked(ids));
  }
  if(act==="askno"){ S.ask = null; return render(); }
  if(act==="askyes"){
    const go = S.ask && S.ask.go; S.ask = null; render();
    if(go) await go();
    return;
  }
  if(act==="__removepicked_body"){
    const ids = [];
    let done = 0;'''),
]


def patch(path):
    s = open(path).read()
    if "function viewAsk" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    anchor = "function render(){"
    assert anchor in s, "anchor"
    s = s.replace(anchor, ASK + anchor); n += 1

    anchor = "  .lightbox{position:fixed;inset:0;"
    assert anchor in s, "style anchor"
    s = s.replace(anchor, STYLE + anchor); n += 1

    # the overlay rides alongside the lightbox
    old = '''  const light = S.lightbox ? '<div class="lightbox" data-act="closelight"><img src="'+S.lightbox+'" alt="Program page"></div>' : "";'''
    assert old in s, "light"
    s = s.replace(old, old + '''
  const asking = S.ask ? viewAsk() : "";'''); n += 1

    old = '''  app.innerHTML = head + '<div class="tabs">'+tabs+'</div>' + body + light;'''
    assert old in s, "innerHTML"
    s = s.replace(old, '''  app.innerHTML = head + '<div class="tabs">'+tabs+'</div>' + body + light + asking;'''); n += 1

    old = "  dead: false,"
    assert old in s, "state"
    s = s.replace(old, "  dead: false, ask: null,"); n += 1

    for old, new in SITES[:3]:
        assert old in s, "site: " + old.strip()[:50]
        s = s.replace(old, new); n += 1

    # the bulk remove keeps its loop; lift it into a function the confirmation calls
    old = '''  if(act==="removepicked"){
    const ids = Object.keys(S.picked);
    if(!ids.length) return;
    const titles = ids.slice(0,6).map(i => (S.entries.find(e => e.id === i)||{}).title).filter(Boolean);
    if(!confirm("Remove " + ids.length + " show" + (ids.length===1?"":"s") + " for good?\\n\\n"
        + titles.join("\\n") + (ids.length > 6 ? "\\n…and " + (ids.length - 6) + " more" : ""))) return;
    let done = 0;
    for(const id of ids){
      S.busyNote = "Removing \\u2014 " + (++done) + " of " + ids.length; render();
      await new Promise(r => setTimeout(r, 0));
      try { await removeShow(id); } catch(err){ /* keep going, report at the end */ }
    }
    S.busyNote = ""; S.picked = {}; S.selectMode = false;
    say("Removed " + ids.length + " show" + (ids.length===1?"":"s"));
    return;'''
    assert old in s, "removepicked"
    s = s.replace(old, '''  if(act==="askno"){ S.ask = null; return render(); }
  if(act==="askyes"){
    const go = S.ask && S.ask.go; S.ask = null; render();
    if(go) await go();
    return;
  }
  if(act==="removepicked"){
    const ids = Object.keys(S.picked);
    if(!ids.length) return;
    const titles = ids.slice(0,6).map(i => (S.entries.find(e => e.id === i)||{}).title).filter(Boolean);
    return ask("Remove " + ids.length + " show" + (ids.length===1?"":"s") + " for good?",
      titles.join("\\n") + (ids.length > 6 ? "\\n…and " + (ids.length - 6) + " more" : ""),
      "Remove " + ids.length, async () => {
        let done = 0;
        for(const id of ids){
          S.busyNote = "Removing \\u2014 " + (++done) + " of " + ids.length; render();
          await new Promise(r => setTimeout(r, 0));
          try { await removeShow(id); } catch(err){ /* keep going, report at the end */ }
        }
        S.busyNote = ""; S.picked = {}; S.selectMode = false;
        say("Removed " + ids.length + " show" + (ids.length===1?"":"s"));
      });'''); n += 1

    # the multi-user build has one of its own, on leaving a shared log
    leave = """  if(act==="leavelog"){
    if(!confirm("Leave this log? The shows stay with whoever else is in it, and you will need a new invitation to come back.")) return;
    try {
      await leaveLog();"""
    if leave in s:
        s = s.replace(leave, """  if(act==="leavelog"){
    return ask("Leave this log?",
      "The shows stay with whoever else is in it, and you will need a new invitation to come back.",
      "Leave it", async () => {
    try {
      await leaveLog();"""); n += 1
        tail = """      S.phase = "setup"; S.logId = null; S.log = null; S.members = []; S.entries = [];
      return render();
    } catch(err){ return fail("Could not leave: " + (err.message || err.code)); }
  }"""
        assert tail in s, "leavelog tail"
        s = s.replace(tail, """      S.phase = "setup"; S.logId = null; S.log = null; S.members = []; S.entries = [];
      return render();
    } catch(err){ return fail("Could not leave: " + (err.message || err.code)); }
      });
  }"""); n += 1

    assert 'confirm("' not in s, "a native confirm call survived"
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied, 0 native confirms left")
    return True


for p in sys.argv[1:]:
    patch(p)
