#!/usr/bin/env python3
"""'I couldn't get a cursor to appear in that box.'

Pressing Join with an empty code called fail(), which renders a notice at the
TOP of the page -- and since v52 also scrolls to it. The code box lives 1,411px
down the Stats tab. So the one action that tells you to type something threw
you away from the thing you were meant to type in, focused nothing, and left
the box off-screen. Measured: boxTop 1482, boxOnScreen false, activeElement
BODY. The input itself was always fine; it could not be reached.

A complaint about a particular field belongs AT that field. failAt() puts the
message under the input, scrolls the input into view and puts the cursor in it.
No top banner, because the banner is the thing that caused this.

Also: the colophon rendered 'v53-testsign out' with no space between the build
and the sign-out control.

Idempotent. Multi-user build only.
"""
import sys

FAILAT = """// A complaint about one field belongs at that field, not in a banner at the top
// of a 2,700px page. Scroll to the input and put the cursor in it.
function failAt(msg, field){
  S.fieldError = { field, msg };
  S.error = "";
  render();
  requestAnimationFrame(() => {
    try {
      const el = document.querySelector('[data-field="' + field + '"]');
      if(!el) return;
      el.scrollIntoView({ block:"center", behavior:"smooth" });
      el.focus({ preventScroll:true });
    } catch {}
  });
}

"""

OLD_ACT = """    if(!(S.joinCode || "").trim()) return fail("Type the invitation code first.");"""
NEW_ACT = """    if(!(S.joinCode || "").trim()) return failAt("Type the invitation code first.", "joincode");"""

# clear the field complaint as soon as they type
OLD_FIELD = """  if(f==="joincode"){ S.joinCode = val; return; }"""
NEW_FIELD = """  if(f==="joincode"){ S.joinCode = val;
    if(S.fieldError && S.fieldError.field === "joincode"){ S.fieldError = null; render(); }
    return; }"""

OLD_BOX = """    + '<button class="btn" data-act="joinhere"' + (S.busyNote ? ' disabled' : '') + '>Join</button></div>';"""
NEW_BOX = """    + '<button class="btn" data-act="joinhere"' + (S.busyNote ? ' disabled' : '') + '>Join</button></div>'
    + (S.fieldError && S.fieldError.field === "joincode"
       ? '<p class="small" style="margin:6px 0 0;color:var(--brass)">' + esc(S.fieldError.msg) + '</p>' : '');"""

# the sign-out control ran straight on from the build number
OLD_COLO = """    + '<button class="colosign" data-act="signout">sign out</button></div>'"""
NEW_COLO = """    + '</div><button class="colosign" data-act="signout">sign out</button>'"""

OLD_CSS = """  .colosign{background:none;border:0;font-family:var(--text);font-size:inherit;color:var(--muted);
    cursor:pointer;padding:0;text-decoration:underline;text-underline-offset:2px}"""
NEW_CSS = """  .colosign{background:none;border:0;font-family:var(--text);font-size:11px;color:var(--muted);
    cursor:pointer;padding:0;margin:4px auto 0;display:block;text-decoration:underline;text-underline-offset:2px}"""


def patch(path):
    s = open(path).read()
    if "function failAt" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_ACT, NEW_ACT, "joinhere"),
                            (OLD_FIELD, NEW_FIELD, "field handler"),
                            (OLD_BOX, NEW_BOX, "join box"),
                            (OLD_COLO, NEW_COLO, "colophon"),
                            (OLD_CSS, NEW_CSS, "colophon css")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    anchor = "function say(msg){"
    assert anchor in s, f"{path}: say() not found"
    s = s.replace(anchor, FAILAT + anchor, 1); n += 1
    assert "  dead: false, ask: null," in s
    s = s.replace("  dead: false, ask: null,", "  dead: false, ask: null, fieldError: null,", 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
