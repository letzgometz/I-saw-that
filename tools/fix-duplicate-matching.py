#!/usr/bin/env python3
"""Same title should be enough to raise the question.

The matcher had a hole. Two entries with the same title were paired when the
dates were within a week, or within 45 days if one of them was approximate --
but two *precise* dates further apart than a week fell through every branch
and were never offered. That is exactly the calendar-stub-plus-scan case:
Rhinoceros, John at the Strand, La Ronde.

So same title now pairs at any distance. What it must not do is invite a
destructive merge, because the log really does hold shows seen twice years
apart -- La Boheme in 2017 and 2025, Rigoletto 2017 and 2025, Elektra 2017
and 2026, Hamilton 2017 and 2021. Those are two performances, not one record
written twice, and merging them would delete a night.

So the gap decides how a pair is presented, not whether it appears:
  within a run (120 days)  -> offered as a likely duplicate, gap stated
  further apart            -> still listed, labelled with the gap in years
                              and "probably two productions", behind the
                              existing less-likely toggle

Merging also now takes the sharper of the two dates, which is the whole point
of folding a scan into a calendar stub.

Idempotent. Run against either build.
"""
import re, sys

OLD = '''      let why = null, strong = true;
      // one performance recorded twice — the dates need not match to the day
      if((alike || sameStart) && gap <= 7) why = "same show, dates within a week";
      // a calendar stub may carry only a month, or no date at all
      else if((alike || sameStart) && coarse && gap <= 45) why = "same title, one date is approximate";
      // different titles for the same night in the same theatre
      else if(sameVenue && gap === 0 && !coarse) why = "same night, same venue";
      else if(loose && gap === 0 && !coarse){ why = "same night, different venue"; strong = false; }
      if(!why) continue;

      const keep = score(a) >= score(b) ? a : b;
      const drop = keep === a ? b : a;
      pairs.push({ keep, drop, strong, why });
    }
  }
  const rank = { "same show, dates within a week":0, "same night, same venue":1,
                 "same title, one date is approximate":2, "same night, different venue":3 };
  pairs.sort((x,y) => (rank[x.why]||9) - (rank[y.why]||9));
  return pairs;
}'''

NEW = '''      // A run is a couple of months at the outside; past that, two entries under
      // one title are far more likely two productions than one record twice.
      const RUN = 120;
      // On one night, a shared first word or most of the words is evidence enough.
      // Across months it is not: "Salonen Mahler" and "Salonen Firebird" are
      // different concerts, and three different silent films all end their titles
      // "San Francisco Silent Film Festival". So past a week the titles themselves
      // have to match, or one has to contain the other.
      // Containment has to earn it too. A one-word title swallowed by a longer one
      // is usually a different show: Manon inside Manon Lescaut, Bernstein inside
      // "Gershwin and Bernstein", and an entry titled just "Theatre" inside every
      // National Theatre night. So the shorter title needs two real words, or
      // enough length to be distinctive on its own.
      const ta = normTitle(a.title), tb = normTitle(b.title);
      const shortT = ta.length <= tb.length ? ta : tb, longT = ta.length <= tb.length ? tb : ta;
      const shortWords = shortT.split(" ").filter(w => w.length > 2).length;
      const titleSame = !!ta && !!tb && (ta === tb
        || (longT.includes(shortT) && (shortWords >= 2 || shortT.length >= 10)));

      let why = null, strong = true, rank = 9;
      if((alike || sameStart) && gap <= 7){ why = "same show, dates within a week"; rank = 0; }
      // a calendar stub may carry only a month, or no date at all
      else if(titleSame && coarse && gap <= RUN){ why = "same title, one date is approximate"; rank = 1; }
      // two precise dates inside one run: a stub and the programme that fills it
      else if(titleSame && gap <= RUN){
        why = "same title, " + Math.round(gap) + " days apart"; rank = 2; }
      // same title, far apart. Still worth showing — but say plainly what it
      // probably is, because merging these would delete a night he actually sat through.
      else if(titleSame){
        const y = gap / 365.25;
        why = "same title, " + (y < 1.5 ? "about a year" : Math.round(y) + " years")
            + " apart \\u2014 probably two productions";
        strong = false; rank = 5; }
      // different titles for the same night in the same theatre
      else if(sameVenue && gap === 0 && !coarse){ why = "same night, same venue"; rank = 3; }
      else if(loose && gap === 0 && !coarse){ why = "same night, different venue"; strong = false; rank = 6; }
      if(!why) continue;

      const keep = score(a) >= score(b) ? a : b;
      const drop = keep === a ? b : a;
      pairs.push({ keep, drop, strong, why, rank, gap });
    }
  }
  pairs.sort((x,y) => x.rank - y.rank || x.gap - y.gap);
  return pairs;
}'''

# the merge should end up with the better of the two dates, not whichever record won
MERGE_OLD = '''  const merged = Object.assign({}, keep);
  // take anything the kept record is missing
  ["venue","city","company","director","kind"].forEach(f => { if(!merged[f] && drop[f]) merged[f] = drop[f]; });'''
MERGE_NEW = '''  const merged = Object.assign({}, keep);
  // take anything the kept record is missing
  ["venue","city","company","director","kind"].forEach(f => { if(!merged[f] && drop[f]) merged[f] = drop[f]; });
  // The kept record is the fuller one, but a programme often gives only a month
  // while the calendar had the night itself. Keep the sharper of the two.
  const sharp = x => { const d = (x.dateSeen || "").length; return d >= 10 ? 3 : d === 7 ? 2 : d === 4 ? 1 : 0; };
  if(sharp(drop) > sharp(keep)){
    merged.dateSeen = drop.dateSeen;
    merged.datePrecision = drop.datePrecision || precisionOf(drop.dateSeen) || "day";
    merged.dateInfo = drop.dateInfo || merged.dateInfo;
  }'''

COPY = [
    # the heading copy was written when every pair shared a date
    ('\'<p class="small muted" style="margin-top:0">Nothing on the same night looks doubled up.</p>\'',
     '\'<p class="small muted" style="margin-top:0">Nothing in the log looks doubled up.</p>\''),

    ("""    h += '<p class="small muted" style="margin-top:0">' + dups.length + ' pair' + (dups.length===1?"":"s")
       + ' land on the same night. Merging keeps the fuller record and folds in anything the other one had.</p>';""",
     """    h += '<p class="small muted" style="margin-top:0">' + dups.length + ' pair' + (dups.length===1?"":"s")
       + ' may be one performance recorded twice. Merging keeps the fuller record, folds in anything '
       + 'the other one had, and takes the more exact of the two dates.</p>';"""),

    ("""    h += '<button class="btn ghost" style="margin-top:6px" data-act="duploose">Also show ' + hiddenWeak
       + ' other pair' + (hiddenWeak===1?"":"s") + ' that share a date</button>';""",
     """    h += '<button class="btn ghost" style="margin-top:6px" data-act="duploose">Also show ' + hiddenWeak
       + ' less likely pair' + (hiddenWeak===1?"":"s") + ' \\u2014 same title years apart, or the same night elsewhere</button>';"""),
]


def patch(path):
    s = open(path).read()
    if "const RUN = 120" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    assert OLD in s, "matcher"
    s = s.replace(OLD, NEW); n += 1

    assert MERGE_OLD in s, "mergePair"
    s = s.replace(MERGE_OLD, MERGE_NEW); n += 1

    for old, new in COPY:
        assert old in s, "copy: " + old[:40]
        s = s.replace(old, new); n += 1

    # the detail line shows only the kept record's date; with pairs now months or
    # years apart, both dates have to be visible or the choice can't be made
    old = """        + '<div class="tiny muted">' + esc(fmtDate(pr.keep.dateSeen)) + ' &middot; ' + esc(pr.why) + '</div>'"""
    assert old in s, "pair header"
    s = s.replace(old, """        + '<div class="tiny muted">' + esc(pr.why) + '</div>'"""); n += 1

    old = """        + '<div class="kv" style="margin-top:6px"><span><b>Keep</b> ' + esc(pr.keep.title) + '</span><i class="lead"></i><span>'
        + ((pr.keep.cast||[]).length ? (pr.keep.cast.length + ' in cast') : 'no cast')
        + ((pr.keep.pageCount||0) ? ', ' + pr.keep.pageCount + ' pages' : '') + '</span></div>'
        + '<div class="kv"><span><b>Fold in</b> ' + esc(pr.drop.title) + '</span><i class="lead"></i><span>'
        + ((pr.drop.cast||[]).length ? (pr.drop.cast.length + ' in cast') : 'no cast')
        + ((pr.drop.pageCount||0) ? ', ' + pr.drop.pageCount + ' pages' : '') + '</span></div>'"""
    assert old in s, "pair rows"
    s = s.replace(old, """        + '<div class="kv" style="margin-top:6px"><span><b>Keep</b> ' + esc(pr.keep.title)
        + ' <span class="muted">' + esc(fmtDate(pr.keep.dateSeen) || "no date") + '</span>'
        + (pr.keep.venue ? ' <span class="muted">' + esc(pr.keep.venue) + '</span>' : '')
        + '</span><i class="lead"></i><span>'
        + ((pr.keep.cast||[]).length ? (pr.keep.cast.length + ' in cast') : 'no cast')
        + ((pr.keep.pageCount||0) ? ', ' + pr.keep.pageCount + ' pages' : '') + '</span></div>'
        + '<div class="kv"><span><b>Fold in</b> ' + esc(pr.drop.title)
        + ' <span class="muted">' + esc(fmtDate(pr.drop.dateSeen) || "no date") + '</span>'
        + (pr.drop.venue ? ' <span class="muted">' + esc(pr.drop.venue) + '</span>' : '')
        + '</span><i class="lead"></i><span>'
        + ((pr.drop.cast||[]).length ? (pr.drop.cast.length + ' in cast') : 'no cast')
        + ((pr.drop.pageCount||0) ? ', ' + pr.drop.pageCount + ' pages' : '') + '</span></div>'"""); n += 1

    # "Keep both" only lived in memory, so every reload asked again. With the list
    # now longer, that is the difference between a one-time pass and a chore.
    old = 'const LK = { key: "cc:apikey", model: "cc:model", legacy: "cc:entries", legacyPages: "cc:pages:", moved: "cc:moved" };'
    assert old in s, "LK"
    s = s.replace(old, old.replace(' };', ', dupKeep: "cc:dupkeep" };')); n += 1

    old = """  if(act==="dupkeep"){
    S.dupDismissed = S.dupDismissed || {};
    S.dupDismissed[arg] = true;
    return render();
  }"""
    assert old in s, "dupkeep"
    s = s.replace(old, """  if(act==="dupkeep"){
    S.dupDismissed = S.dupDismissed || {};
    S.dupDismissed[arg] = true;
    lsSet(LK.dupKeep, JSON.stringify(Object.keys(S.dupDismissed)));
    return render();
  }
  if(act==="dupaskagain"){
    S.dupDismissed = {}; lsSet(LK.dupKeep, "[]"); return render();
  }"""); n += 1

    # read them back at startup
    # the two builds set this up in different functions, so match it by shape
    m = re.search(r'^([ \t]*)S\.cfg = \{ key: lsGet\(LK\.key\).*$', s, re.M)
    assert m, "startup"
    ind = m.group(1)
    s = s[:m.end()] + "\n" + ind + 'try { S.dupDismissed = Object.fromEntries((JSON.parse(lsGet(LK.dupKeep) || "[]")).map(k => [k, true])); }\n' \
       + ind + "catch { S.dupDismissed = {}; }" + s[m.end():]; n += 1

    # and a way back if he dismisses one by mistake
    old = """  } else if(S.dupLoose){
    h += '<button class="btn ghost" style="margin-top:6px" data-act="duptight">Only show the likely ones</button>';
  }"""
    assert old in s, "toggle tail"
    s = s.replace(old, """  } else if(S.dupLoose){
    h += '<button class="btn ghost" style="margin-top:6px" data-act="duptight">Only show the likely ones</button>';
  }
  const setAside = Object.keys(S.dupDismissed || {}).length;
  if(setAside) h += '<p class="tiny muted">' + setAside + ' pair' + (setAside===1?"":"s")
    + ' set aside as "keep both". <a href="#" data-act="dupaskagain">Ask about them again</a></p>';"""); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
