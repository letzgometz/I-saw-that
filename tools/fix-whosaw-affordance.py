#!/usr/bin/env python3
"""'Who saw it? doesn't allow me to click both people.' It already did.

Both names are on when the form opens, and both can be on at once. Nothing
said so. The off state is a grey outline and the on state a brass one, which
on a quick look are just two buttons, so the row reads like a choice between
two people rather than two independent ticks.

Then the dead click seals it: the last remaining person cannot be turned off,
because a show nobody attended is not a thing -- but that guard did nothing
silently. Tap one name off, tap the other, nothing happens, and the obvious
conclusion is that it will not let you have both.

  - A selected name now carries a tick, so on and off are not a matter of
    discerning two shades of outline.
  - A line under the row says both can be on.
  - The last-person guard says why instead of ignoring the tap.

No change to what the control does. Only to whether you can tell.

Idempotent. Multi-user build only.
"""
import sys

OLD_UI = """    + ((S.members||[]).length > 1 ? '<label><span>Who saw it?</span><div class="whosaw">'
    + (S.members||[]).map(function(m){ return '<button type="button" class="who'
        + ((d.attendedBy||[]).indexOf(m.uid) >= 0 ? ' on' : '')
        + '" data-act="who:' + m.uid + '">' + esc(m.name || m.email) + '</button>'; }).join('')
    + '</div></label>' : '')"""

NEW_UI = """    + ((S.members||[]).length > 1 ? '<label><span>Who saw it?</span><div class="whosaw">'
    + (S.members||[]).map(function(m){
        var on = (d.attendedBy||[]).indexOf(m.uid) >= 0;
        // a tick, because two shades of outline is not a readable difference
        return '<button type="button" class="who' + (on ? ' on' : '')
          + '" aria-pressed="' + (on ? 'true' : 'false')
          + '" data-act="who:' + m.uid + '">'
          + (on ? '\\u2713 ' : '') + esc(m.name || m.email) + '</button>'; }).join('')
    + '</div>'
    + '<p class="tiny muted" style="margin:6px 0 0">Tap a name to add or remove it. '
    + 'Both can be on \\u2014 that is a show you saw together.</p>'
    + '</label>' : '')"""

OLD_ACT = """    const on = S.draft.attendedBy || [], i = on.indexOf(arg);
    // an entry nobody went to is not a thing, so the last one cannot be turned off
    if(i >= 0){ if(on.length > 1) on.splice(i, 1); } else on.push(arg);"""

NEW_ACT = """    const on = S.draft.attendedBy || [], i = on.indexOf(arg);
    // An entry nobody went to is not a thing, so the last one cannot be turned
    // off -- but say so. Ignoring the tap is what made this look broken.
    if(i >= 0){
      if(on.length > 1) on.splice(i, 1);
      else { say("Someone has to have gone. Tap the other name to add them."); return; }
    } else on.push(arg);"""


def patch(path):
    s = open(path).read()
    if "Tap a name to add or remove it" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    for old, new, label in [(OLD_UI, NEW_UI, "control"), (OLD_ACT, NEW_ACT, "toggle")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
