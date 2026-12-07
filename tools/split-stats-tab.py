#!/usr/bin/env python3
"""Split Stats in two. Stats are stats; the rest is the rest.

One tab had grown to about 2,700px: totals and league tables, then backups,
duplicates, sharing, joining, the original-log copy and the account. Three
separate bugs this session were really the same bug -- a control buried so far
down that it may as well not have existed. The join box sat 1,411px from the
top; the sign-out and the backup receipts were off-screen when they spoke.

So:

  Stats            what you have seen -- totals, who saw what, by kind, and
                   the league tables. Nothing to configure.
  Sharing & backup backups and restore, possible duplicates, who shares this
                   log, joining another, and your account.

viewSeason takes the section rather than being cut in half, because the two
halves share helpers and state; only the markup is partitioned. Everything
that re-rendered on "season" now also re-renders on "share".

Idempotent. Multi-user build only.
"""
import sys

SPLIT_ANCHOR = """  h += '<div style="margin-top:32px;padding-top:20px;border-top:1px solid var(--line)"><div class="eyebrow">The archive</div>'"""


def patch(path):
    s = open(path).read()
    if 'data-act="tab:share"' in s:
        print(f"  {path}: already applied")
        return False
    n = 0

    # ---- viewSeason becomes two sections of one function ----
    assert "function viewSeason(){" in s, "viewSeason"
    s = s.replace("function viewSeason(){\n  let h = \"\";",
                  "function viewSeason(section){\n  let h = \"\";\n"
                  "  const wantStats = section !== \"share\";\n"
                  "  const wantShare = section === \"share\";\n"
                  "  if(wantShare) h = \"\";", 1); n += 1

    assert SPLIT_ANCHOR in s, "split anchor"
    s = s.replace(SPLIT_ANCHOR,
                  "  // everything above is what you have seen; everything below is what you\n"
                  "  // do with it. They are separate tabs now.\n"
                  "  if(!wantShare) return h;\n"
                  "  h = \"\";\n\n"
                  + SPLIT_ANCHOR, 1); n += 1

    # ---- the tab row ----
    old_tabs = """  const tabs = [["log","The log"],["add","Add a show"],["season","Stats"]].map(t =>"""
    assert old_tabs in s, "tab row"
    s = s.replace(old_tabs,
                  """  const tabs = [["log","The log"],["add","Add a show"],["season","Stats"],
                 ["share","Sharing & backup"]].map(t =>""", 1); n += 1

    # ---- routing ----
    old_route = """  else body = viewSeason();"""
    if old_route in s:
        s = s.replace(old_route,
                      """  else body = viewSeason(S.tab === "share" ? "share" : "stats");""", 1); n += 1
    else:
        old_route = "viewSeason()"
        assert old_route in s, "route"
        s = s.replace(old_route, 'viewSeason(S.tab === "share" ? "share" : "stats")', 1); n += 1

    # ---- anything that re-rendered on season must also do so on share ----
    s = s.replace('S.tab === "season") render()', '(S.tab === "season" || S.tab === "share")) render()')
    s = s.replace('if(S.tab === "season") head +=', 'if(S.tab === "season" || S.tab === "share") head +=')
    s = s.replace('if (S.tab === "season" && S.keyDraft === null) render();',
                  'if ((S.tab === "season" || S.tab === "share") && S.keyDraft === null) render();')
    s = s.replace('!(S.tab === "season" && (S.keyDraft !== null || S.modelDraft !== null))',
                  '!((S.tab === "season" || S.tab === "share") && (S.keyDraft !== null || S.modelDraft !== null))')
    n += 1

    # ---- send people to the right tab ----
    s = s.replace('S.tab = "season"; S.openId = null;', 'S.tab = "share"; S.openId = null;')
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
