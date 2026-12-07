#!/usr/bin/env python3
"""Two things Eric asked for: a star rating, and who actually went.

The rating is simple -- one to five, above what you wrote about the evening,
and shown in the log so a long list can be scanned for the good nights.

Who went is the more interesting one. A shared log currently assumes both
people were there, which is true for Eric and Janine and wrong for John and
Kathleen, who see a great deal separately and want one log that still knows
who was in the room.

  - attendedBy holds the uids who were there. Absent means everyone, so every
    record filed before today keeps its existing meaning and nothing has to be
    migrated.
  - The control only appears in a log with more than one member. A log of one
    never sees a question it has no reason to answer.
  - It remembers the last choice on that device, because the two households
    have opposite habits: Eric and Janine will set it to both once and forget
    it, John will set it to himself.
  - You cannot untick everybody. An entry nobody attended is not a thing.
  - The log gets a "seen by" filter and Stats gets a count per person, which
    is the actual payoff: John can ask what he has seen this year.

Idempotent. The rating applies to both builds; who-went needs members, so it
applies only to the multi-user one.
"""
import sys

STYLE = """  .stars{display:flex;align-items:center;gap:2px}
  .star{background:none;border:0;padding:3px 3px;font-size:30px;line-height:1;cursor:pointer;
    color:var(--line);transition:color .12s}
  .star.on{color:var(--brass)}
  .star:focus-visible{outline:2px solid var(--brass);outline-offset:2px;border-radius:3px}
  .starclear{background:none;border:0;color:var(--muted);font-family:var(--text);font-size:13px;
    margin-left:12px;cursor:pointer;text-decoration:underline;padding:4px}
  .ratedot{color:var(--brass);letter-spacing:1px;font-size:13px}
  .whosaw{display:flex;flex-wrap:wrap;gap:8px}
  .who{background:none;border:1px solid var(--line);color:var(--muted);font-family:var(--text);
    font-size:15px;padding:9px 14px;cursor:pointer}
  .who.on{border-color:var(--brass);color:var(--brass);background:var(--stock)}
"""

HELPERS = '''/* ============ rating, and who was there ============ */
// Stars as text: five characters, the first n filled. Used in the log, where a
// row of buttons would be noise.
function ratingDots(n){
  n = Math.max(0, Math.min(5, +n || 0));
  return n ? '<span class="ratedot" title="' + n + ' of 5">' + "\\u2605".repeat(n) + "\\u2606".repeat(5-n) + '</span>' : "";
}

// Who attended, in words. An entry with no attendedBy predates the question, so
// it makes no claim and we say nothing rather than guessing.
function seenByText(e){
  const mem = S.members || [];
  if(mem.length < 2 || !e.attendedBy || !e.attendedBy.length) return "";
  const names = mem.filter(m => e.attendedBy.indexOf(m.uid) >= 0).map(m => m.name || m.email);
  if(!names.length) return "";
  return names.length >= mem.length ? "Both of you" : names.join(" and ");
}

// The two households have opposite habits -- always together, usually apart --
// so the last choice on this device is a better default than either guess.
function defaultAttended(){
  const mem = (S.members || []).map(m => m.uid);
  if(mem.length < 2) return mem;
  let last = [];
  try { last = JSON.parse(lsGet("cc:lastwho") || "[]"); } catch {}
  const kept = last.filter(u => mem.indexOf(u) >= 0);
  return kept.length ? kept : mem;
}

'''


def patch(path):
    s = open(path).read()
    if "function ratingDots" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0
    shared = "S.members" in s          # the multi-user build

    # ---- styles ----
    anchor = "  .hr{height:0;border-top:1px solid var(--line);margin:18px 0}"
    assert anchor in s, "style anchor"
    s = s.replace(anchor, STYLE + anchor, 1); n += 1

    # ---- helpers ----
    anchor = "function saveDraft(){"
    assert anchor in s, "helpers anchor"
    s = s.replace(anchor, HELPERS + anchor, 1); n += 1

    # ---- carried on the draft ----
    old = "    impressions: base.impressions||\"\","
    assert old in s, "draft"
    extra = "    rating: +base.rating || 0,\n"
    if shared:
        extra += "    attendedBy: (base.attendedBy && base.attendedBy.length) ? base.attendedBy.slice() : defaultAttended(),\n"
    s = s.replace(old, old + "\n" + extra.rstrip()); n += 1

    # ---- in the form, above what you wrote ----
    old = """    + '<label><span>What did you think?</span><textarea rows="6" data-field="impressions" """
    assert old in s, "form anchor"
    stars = """    + '<label><span>Your rating</span><div class="stars">'
    + [1,2,3,4,5].map(function(i){ return '<button type="button" class="star' + (i <= (d.rating||0) ? ' on' : '')
        + '" data-act="rate:' + i + '" aria-label="' + i + (i===1?' star':' stars') + '">\\u2605</button>'; }).join('')
    + ((d.rating||0) ? '<button type="button" class="starclear" data-act="rate:0">Clear</button>' : '')
    + '</div></label>'
"""
    who = """    + ((S.members||[]).length > 1 ? '<label><span>Who saw it?</span><div class="whosaw">'
    + (S.members||[]).map(function(m){ return '<button type="button" class="who'
        + ((d.attendedBy||[]).indexOf(m.uid) >= 0 ? ' on' : '')
        + '" data-act="who:' + m.uid + '">' + esc(m.name || m.email) + '</button>'; }).join('')
    + '</div></label>' : '')
""" if shared else ""
    s = s.replace(old, stars + who + old, 1); n += 1

    # ---- saved with the record ----
    old = "    understudies:textToCast(d.understudyText), notes:d.notes, impressions:(d.impressions||\"\").trim(),"
    assert old in s, "save"
    add = " rating:+d.rating||0,"
    if shared:
        add += " attendedBy:(d.attendedBy||[]).slice(),"
    s = s.replace(old, old + add); n += 1

    # ---- shown in the entry ----
    old = """  if(e.impressions) h += '<div class="impressions">'"""
    assert old in s, "detail"
    pre = """  if(e.rating) h += '<div style="margin-top:14px">' + ratingDots(e.rating) + '</div>';
"""
    if shared:
        pre += """  const seen = seenByText(e);
  if(seen) h += '<div class="small dim" style="margin-top:6px">Seen by ' + esc(seen) + '</div>';
"""
    s = s.replace(old, pre + old, 1); n += 1

    # ---- and in the log, so a long list can be scanned ----
    old = """      + (e.impressions ? '<span class="wrote">\\u201c</span>' : '')"""
    assert old in s, "stub"
    s = s.replace(old, """      + (e.rating ? '<span class="stubrate">' + ratingDots(e.rating) + '</span>' : '')
""" + old, 1); n += 1
    s = s.replace("  .ratedot{color:var(--brass);letter-spacing:1px;font-size:13px}",
                  "  .ratedot{color:var(--brass);letter-spacing:1px;font-size:13px}\n"
                  "  .stubrate{display:block;margin-top:3px}")

    # ---- the taps ----
    anchor = '  if(act==="clearerr"){ S.error = ""; return render(); }'
    assert anchor in s, "act anchor"
    acts = """
  if(act==="rate"){ if(S.draft){ S.draft.rating = +arg || 0; } return render(); }"""
    if shared:
        acts += """
  if(act==="who"){
    if(!S.draft) return;
    const on = S.draft.attendedBy || [], i = on.indexOf(arg);
    // an entry nobody went to is not a thing, so the last one cannot be turned off
    if(i >= 0){ if(on.length > 1) on.splice(i, 1); } else on.push(arg);
    S.draft.attendedBy = on;
    lsSet("cc:lastwho", JSON.stringify(on));
    return render();
  }
  if(act==="seenby"){ S.seenBy = (arg === "all" ? null : arg); return render(); }"""
    s = s.replace(anchor, anchor + acts); n += 1

    if shared:
        # ---- filter the log by who went ----
        old = "  kindFilter: \"All\", sort: \"new\","
        assert old in s, "state"
        s = s.replace(old, "  seenBy: null, " + old.strip() + "\n  "[:0] + ""); n += 1
        s = s.replace("  seenBy: null, kindFilter:", "  seenBy: null,\n  kindFilter:")

        old = '  if (S.kindFilter !== "All") list = list.filter(e => kindOf(e) === S.kindFilter);'
        assert old in s, "visibleLog"
        s = s.replace(old, old + """
  // an entry filed before the question existed makes no claim, so it matches anyone
  if (S.seenBy) list = list.filter(e => !e.attendedBy || !e.attendedBy.length
    || e.attendedBy.indexOf(S.seenBy) >= 0);"""); n += 1

        # the chips, under the kind row
        old = """    h += '<div class="row" style="margin-bottom:14px"><span class="tiny muted">'"""
        assert old in s, "filter row"
        s = s.replace(old, """    if((S.members||[]).length > 1){
      h += '<div style="margin-bottom:10px">'
        + '<button class="seg'+(S.seenBy?"":" on")+'" data-act="seenby:all">Seen by anyone</button>'
        + (S.members||[]).map(function(m){ return '<button class="seg'+(S.seenBy===m.uid?" on":"")
            + '" data-act="seenby:'+m.uid+'">'+esc(m.name||m.email)+'</button>'; }).join("")
        + '</div>';
    }
""" + old); n += 1

        # ---- and the count per person in Stats ----
        old = """    h += '<div style="margin-top:22px"><div class="eyebrow">By kind</div>'"""
        assert old in s, "stats anchor"
        s = s.replace(old, """    if((S.members||[]).length > 1){
      // "tally" is taken in this function; this one counts people, not names
      const seenCount = (S.members||[]).map(function(m){
        return { name: m.name || m.email,
          n: S.entries.filter(e => !e.attendedBy || !e.attendedBy.length
               || e.attendedBy.indexOf(m.uid) >= 0).length };
      });
      const both = S.entries.filter(e => !e.attendedBy
        || e.attendedBy.length >= (S.members||[]).length).length;
      h += '<div style="margin-top:22px"><div class="eyebrow">Who saw what</div>'
        + seenCount.map(function(t){ return '<div class="kv"><span>' + esc(t.name)
            + '</span><i class="lead"></i><span>' + t.n + '</span></div>'; }).join('')
        + '<div class="kv"><span>Together</span><i class="lead"></i><span>' + both + '</span></div>'
        + '</div>';
    }
""" + old); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied" + ("" if shared else " (rating only — no members in this build)"))
    return True


for p in sys.argv[1:]:
    patch(p)
