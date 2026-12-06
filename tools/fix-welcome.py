#!/usr/bin/env python3
"""Make the first screen look like the app, and say what the app is.

Eric looked at the Welcome screen the way a tester arriving from an email
would, and he is right that it does not work.

  - No wordmark. The yellow marquee that defines the app is on every screen
    except the two a new person sees first, so they land somewhere anonymous
    and cannot tell they are in the right place.
  - No statement of what it is. Three mechanical choices and no sentence
    explaining what they are choosing between.
  - Three cards of equal weight, when almost every tester wants the middle
    one. Joining with a code is for the few who were invited by a partner, so
    it folds away.
  - "Signed in as..." was the second line on the page: plumbing before
    purpose. It moves down beside Sign out, where it belongs.

Eric's own archive card stays first when it applies, because for him copying
618 shows across really is the main action -- but a tester never sees it.

Idempotent. Run against the multi-user build.
"""
import sys

OLD_SETUP_HEAD = '''function viewSetup(){
  let h = '<div class="gate" style="max-width:520px;margin:0 auto;text-align:left">';
  h += '<h1 style="margin-bottom:6px">Welcome</h1>'
     + '<p class="small muted">Signed in as ' + esc(S.user.email) + '</p>'
     + '<p class="small" style="margin-top:14px"><a href="guide.html" style="color:var(--brass)">'
     + 'Read the short guide for testers</a> \\u2014 what to try, and how to tell me what broke.</p>';
'''

NEW_SETUP_HEAD = '''function viewSetup(){
  let h = '<div class="gate" style="max-width:520px;margin:0 auto;text-align:left;padding-top:4px">';
  h += '<p class="small" style="margin:0 0 22px;line-height:1.6">'
     + 'A permanent, searchable record of every performance you go to. Photograph the program '
     + 'and it reads the cast, the venue and the date, and files it. Years later you can look up '
     + 'an actor and find every production you have seen them in.'
     + '<br><a href="guide.html" style="color:var(--brass)">Read the short guide</a> '
     + '\\u2014 what to try, and how to tell me what broke.</p>';
'''

OLD_JOIN = '''  h += '<div class="card" style="margin-top:16px">'
    + '<div class="eyebrow">Join someone else\\'s</div>'
    + '<p class="small" style="margin-top:0">If someone shared their log with you, put their invitation code in here.</p>'
    + '<label><span>Invitation code</span><input type="text" data-field="joincode" placeholder="ABC123" '
    + 'autocapitalize="characters" autocorrect="off" spellcheck="false" value="' + esc(S.joinCode || "") + '"></label>'
    + '<button class="btn ghost" data-act="setupjoin"' + (S.busyNote ? ' disabled' : '') + '>Join that log</button>'
    + '</div>';
'''

NEW_JOIN = '''  // Almost nobody arrives with a code. Folded, so the one obvious action above
  // is not sitting between two alternatives of equal weight.
  h += '<details class="adv" style="margin-top:14px"' + (S.joinCode ? ' open' : '') + '>'
    + '<summary>Someone sent me an invitation code</summary>'
    + '<p class="small muted">If someone has shared their log with you, put their code in here '
    + 'and you will both be writing to the same one.</p>'
    + '<label><span>Invitation code</span><input type="text" data-field="joincode" placeholder="ABC123" '
    + 'autocapitalize="characters" autocorrect="off" spellcheck="false" value="' + esc(S.joinCode || "") + '"></label>'
    + '<button class="btn ghost" data-act="setupjoin"' + (S.busyNote ? ' disabled' : '') + '>Join that log</button>'
    + '</details>';
'''

OLD_TAIL = '''  h += '<button class="btn ghost" style="margin-top:16px" data-act="signout">Sign out</button></div>';
  return h;
}'''

NEW_TAIL = '''  // Who you are is housekeeping, not the headline. It sits at the bottom now.
  h += '<p class="tiny muted" style="margin:26px 0 0;text-align:center">Signed in as '
    + esc(S.user.email) + '</p>'
    + '<button class="btn ghost" style="margin-top:8px" data-act="signout">Sign out</button></div>';
  return h;
}'''


def patch(path):
    s = open(path).read()
    if "A permanent, searchable record of every performance you go to" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    # ---- the wordmark belongs on the screens a new person sees first ----
    old = "function viewGate(){"
    assert old in s, "viewGate"
    s = s.replace(old, '''// Every screen but these two carried the marquee, so a new arrival landed
// somewhere anonymous. The wordmark goes on the gate as well.
const GATEMARK = '<div class="marquee"><span>I Saw That</span></div>';

function viewGate(){''', 1); n += 1

    old = '  if (S.phase === "newlog") return viewSetup();'
    assert old in s, "newlog branch"
    s = s.replace(old, '  if (S.phase === "newlog") return GATEMARK + viewSetup();'); n += 1

    old = '''  if (S.phase === "signin") return '<div class="gate"><h1 style="margin-bottom:14px">I Saw That</h1>'
    + '<p class="muted">A shared log of every show you have seen. Sign in to open it.</p>'''
    assert old in s, "signin branch"
    s = s.replace(old, '''  if (S.phase === "signin") return GATEMARK + '<div class="gate" style="padding-top:18px">'
    + '<p class="muted">A permanent, searchable record of every performance you go to \\u2014 '
    + 'scanned from the program, searchable by actor, kept for good.</p>'''); n += 1

    old = '''  if (S.phase === "denied") return '<div class="gate"><h1 style="margin-bottom:14px">I Saw That</h1>'
    + '<p class="muted">You are signed in as '''
    assert old in s, "denied branch"
    s = s.replace(old, '''  if (S.phase === "denied") return GATEMARK + '<div class="gate" style="padding-top:18px">'
    + '<p class="muted">You are signed in as '''); n += 1

    # ---- the three edits to the Welcome screen itself ----
    for old, new, label in [(OLD_SETUP_HEAD, NEW_SETUP_HEAD, "head"),
                            (OLD_JOIN, NEW_JOIN, "join"),
                            (OLD_TAIL, NEW_TAIL, "tail")]:
        assert old in s, label
        s = s.replace(old, new); n += 1

    # ---- the primary action should read as the primary action ----
    old = """    + '<div class="eyebrow">Start fresh</div>'
    + '<p class="small" style="margin-top:0">A new, empty log of your own. You can invite someone to share it later.</p>'"""
    assert old in s, "start fresh"
    s = s.replace(old, """    + '<div class="eyebrow">Start your log</div>'
    + '<p class="small" style="margin-top:0">Empty to begin with. You can invite someone to share it with you later.</p>'"""); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
