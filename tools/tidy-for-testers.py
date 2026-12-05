#!/usr/bin/env python3
"""Make the app legible to someone who did not build it.

Three things Eric asked for after looking at it as a tester would:

1. The guide was linked from inside the Stats tab, which is the last place a
   new person looks. It now sits at the top of the log, where they land, and
   can be put away once read.

2. The Claude API key, the model field and the explanation of how billing
   works were sitting in the open. A tester does not need any of it -- they
   are reading programmes on the shared allowance -- but it has to stay
   reachable, because the message they get when they hit the daily limit tells
   them to come here. So it folds away behind "Advanced".

3. "Season" is a nice theatre word that tells you nothing. The tab is where
   the totals, the venues, the performers and the housekeeping live, so it is
   called Stats, with the season flourish kept as the heading inside.

Idempotent. The guide link and the folded settings apply only to the build
that has them; the rename applies to both.
"""
import sys

GUIDE_CARD = """  // A new tester lands here. The guide was linked from inside Stats, which is the
  // last place anybody looks, so it goes at the top of the log instead -- with a
  // way to put it away, because a banner that never leaves becomes furniture.
  if (!lsGet("cc:guideread")) h += '<div class="guidecard">'
    + '<div><b>New here?</b> <a href="guide.html">Read the short guide</a> \\u2014 what to try, '
    + 'what is already known to be rough, and where to send a bug.</div>'
    + '<button class="btn sm ghost" data-act="guideread">Hide</button></div>';
"""

GUIDE_STYLE = """  .guidecard{display:flex;gap:12px;align-items:flex-start;justify-content:space-between;
    background:var(--stock);border:1px solid var(--brassDim);border-left:3px solid var(--brass);
    padding:14px 16px;margin:0 0 16px;font-size:15px;line-height:1.5}
  .guidecard a{color:var(--brass)}
  .guidecard .btn{margin:0;flex:0 0 auto;width:auto;padding:7px 12px}
  details.adv{margin-top:6px}
  details.adv > summary{cursor:pointer;font-family:var(--display);font-size:15px;
    color:var(--muted);padding:8px 0;list-style:none}
  details.adv > summary::-webkit-details-marker{display:none}
  details.adv > summary::before{content:"\\u203A  ";display:inline-block;transition:transform .15s}
  details.adv[open] > summary::before{transform:rotate(90deg)}
"""


def patch(path):
    s = open(path).read()
    n = 0

    # ---- 3. the tab, in both builds ----
    old = '''const tabs = [["log","The log"],["add","Add a show"],["season","Season"]].map(t =>'''
    if old in s:
        s = s.replace(old, '''const tabs = [["log","The log"],["add","Add a show"],["season","Stats"]].map(t =>''')
        n += 1

    # ---- 1 and 2 apply to the build that has a guide beside it ----
    if 'href="guide.html"' in s:
        # the card, at the very top of the log
        anchor = '''  let h = "";
  const legacy = legacyLog();'''
        assert anchor in s, "viewLog"
        s = s.replace(anchor, '  let h = "";\n' + GUIDE_CARD + "  const legacy = legacyLog();"); n += 1

        # its styles
        anchor = '  .hr{height:0;border-top:1px solid var(--line);margin:18px 0}'
        assert anchor in s, "style anchor"
        s = s.replace(anchor, GUIDE_STYLE + anchor); n += 1

        # remembering that it was read
        anchor = '  if(act==="clearerr"){ S.error = ""; return render(); }'
        assert anchor in s, "act anchor"
        s = s.replace(anchor, anchor + '''
  if(act==="guideread"){ lsSet("cc:guideread", "1"); return render(); }'''); n += 1

        # ---- 2. fold the API settings away ----
        old = """  h += '<div class="hr"></div><div class="eyebrow">Settings</div>'
    + '<p class="small muted" style="margin-top:0">Reading playbills uses a Claude API key, billed to that Anthropic account. It is stored in your shared database, so you enter it once and it works on every device for both of you.</p>'
    + '<p class="small" style="color:'+(apiKey()?'var(--brass)':'var(--muted)')+'">'
    + (apiKey() ? 'A key is saved, ending ' + esc(apiKey().slice(-6)) + '.' : 'No key of your own — a few programme reads a day are shared between testers. Add a key to read without limit.') + '</p>'
    + '<label><span>Claude API key</span><input type="text" data-field="apikey" placeholder="sk-ant-..." autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" value="'+esc(S.keyDraft === null ? apiKey() : S.keyDraft)+'"></label>'
    + '<label><span>Model</span><input type="text" data-field="model" autocapitalize="off" autocorrect="off" spellcheck="false" value="'+esc(S.modelDraft === null ? apiModel() : S.modelDraft)+'"></label>'
    + '<button class="btn" data-act="savekey">Save key for both of us</button>'
    + '<p class="tiny muted" style="margin-top:14px">Signed in as '+esc(S.user && S.user.email)+'</p>'
    + '<button class="btn ghost" data-act="signout">Sign out</button></div>';"""
        assert old in s, "settings block"
        s = s.replace(old, """  // Nobody needs a key to use this: programme reading runs on the shared
  // allowance. The field stays reachable, because the message shown when the
  // allowance runs out sends people here \\u2014 but folded, not in the way.
  h += '<div class="hr"></div><div class="eyebrow">Your account</div>'
    + '<p class="small muted" style="margin-top:0">Signed in as ' + esc(S.user && S.user.email) + '.</p>'
    + '<button class="btn ghost" data-act="signout">Sign out</button>'
    + '<details class="adv"><summary>Read programmes without a daily limit</summary>'
    + '<p class="small muted">Programme reading is shared between testers, with a few each per day. '
    + 'If you run out and would rather not wait, you can put in your own Claude API key from '
    + 'console.anthropic.com and read as much as you like, billed to you.</p>'
    + '<p class="small" style="color:'+(apiKey()?'var(--brass)':'var(--muted)')+'">'
    + (apiKey() ? 'Your own key is saved, ending ' + esc(apiKey().slice(-6)) + '.' : 'No key of your own \\u2014 using the shared allowance.') + '</p>'
    + '<label><span>Claude API key</span><input type="text" data-field="apikey" placeholder="sk-ant-..." autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" value="'+esc(S.keyDraft === null ? apiKey() : S.keyDraft)+'"></label>'
    + '<label><span>Model</span><input type="text" data-field="model" autocapitalize="off" autocorrect="off" spellcheck="false" value="'+esc(S.modelDraft === null ? apiModel() : S.modelDraft)+'"></label>'
    + '<button class="btn" data-act="savekey">Save this key</button>'
    + '</details></div>';"""); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
