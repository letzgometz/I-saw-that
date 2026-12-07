#!/usr/bin/env python3
"""Two confirmation dialogs I wired up wrong.

ask(question, detail, verb, go) is callback-based and returns undefined. I
called it as though it returned a promise:

    if(!await ask("Remove the programme images...", "Remove them")) return;

which passes the button label as the DETAIL, leaves verb and go undefined, and
then -- because undefined is falsy -- returns immediately. So the dialog
appeared with a button labelled 'undefined' and the action never ran. Shipped
in v50: 'Remove programme images from this log' has been dead since.

The same mistake was about to ship in the bring-shows action.

askYesNo() is the promise form, resolving true on confirm and false on cancel,
so 'if(!await askYesNo(...)) return' means what it looks like. Cancel now
resolves rather than leaving the caller waiting for ever.

Idempotent. Multi-user build only.
"""
import sys

WRAP = """// The promise form of ask(). ask() itself takes a callback and returns
// undefined, so 'await ask(...)' is always falsy -- a mistake that silently
// disabled two buttons. Cancel resolves false rather than hanging the caller.
function askYesNo(question, detail, verb){
  return new Promise(resolve => {
    S.askCancel = () => resolve(false);
    ask(question, detail, verb, async () => resolve(true));
  });
}

"""

OLD_NO = """  if(act==="askno"){ S.ask = null; return render(); }"""
NEW_NO = """  if(act==="askno"){
    const cancel = S.askCancel; S.ask = null; S.askCancel = null; render();
    if(cancel) cancel();
    return;
  }"""

OLD_YES = """  if(act==="askyes"){
    const go = S.ask && S.ask.go; S.ask = null; render();
    if(go) await go();
    return;
  }"""
NEW_YES = """  if(act==="askyes"){
    const go = S.ask && S.ask.go; S.ask = null; S.askCancel = null; render();
    if(go) await go();
    return;
  }"""

OLD_DROP = """    if(!await ask("Remove the programme images from this log? The original log keeps its own.",
                  "Remove them")) return;"""
NEW_DROP = """    if(!await askYesNo("Remove the programme images from this log?",
          "The original log keeps its own. Only this log is touched.",
          "Remove them")) return;"""

OLD_BRING = """    if(!await ask("Copy the shows from \\u201c" + ((from && from.name) || "that log")
        + "\\u201d into \\u201c" + into + "\\u201d? They will be marked as seen by you. "
        + "Nothing is removed from the other log.", "Bring them across")) return;"""
NEW_BRING = """    if(!await askYesNo("Copy the shows from \\u201c" + ((from && from.name) || "that log")
          + "\\u201d into \\u201c" + into + "\\u201d?",
          "They will be marked as seen by you. Nothing is removed from the other log.",
          "Bring them across")) return;"""


def patch(path):
    s = open(path).read()
    if "function askYesNo" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_NO, NEW_NO, "askno"),
                            (OLD_YES, NEW_YES, "askyes"),
                            (OLD_DROP, NEW_DROP, "droppages"),
                            (OLD_BRING, NEW_BRING, "bringshows")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    anchor = "function ask(question, detail, verb, go){"
    assert anchor in s, f"{path}: ask() not found"
    s = s.replace(anchor, WRAP + anchor, 1); n += 1
    assert "  dead: false, ask: null," in s
    s = s.replace("  dead: false, ask: null,", "  dead: false, ask: null, askCancel: null,", 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
