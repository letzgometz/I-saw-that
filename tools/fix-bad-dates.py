#!/usr/bin/env python3
"""A date that does not describe a real day should not reach the log.

Eric's duplicate list showed "Keep Treasure Island undefined 2015" and "same
title, NaN years apart". Both come from one stored value: a date with a month
of 00, meaning "the year is known, the month is not".

Nothing checked it. "2015-00" is seven characters, so precisionOf calls it a
month; fmtDate then reads MONTHS[-1], which is undefined; and daysApart pads it
to "2015-00-15", which is an Invalid Date, so every comparison against it is
NaN. The reader can legitimately return that shape, and the one guard on the
path -- /^\\d{4}-\\d{2}$/ -- checks the shape and not the month.

Three changes:

  cleanDate   cuts any date back to the part that actually parses. A month
              outside 1-12 degrades to the year; a day that does not exist in
              its month degrades to the month. Applied where a date enters a
              draft and again where one is saved, so scans, typing, the date
              chips and restores all go through it.

  fmtDate and daysApart stop producing "undefined" and NaN even if something
              slips past, and a pair where one side has no date at all says so
              instead of claiming the 27 years the sentinel works out to.

  tidyDates   repairs what is already stored, once, writing only the records
              whose dates are actually malformed.

Idempotent. Run against either build.
"""
import re
import sys

CLEAN = '''// A date is only worth keeping if it parses. The programme reader can hand back
// "2015-00" for "the year is known, the month is not", and an unchecked month
// becomes an Invalid Date that renders as "undefined 2015" and compares as NaN.
// Anything that does not describe a real day is cut back to the part that does.
function cleanDate(v){
  if(!v) return "";
  const m = /^(\\d{4})(?:-(\\d{1,2}))?(?:-(\\d{1,2}))?/.exec(String(v).trim());
  if(!m) return "";
  const y = +m[1];
  if(y < 1800 || y > 2200) return "";
  const mo = m[2] ? +m[2] : 0;
  if(mo < 1 || mo > 12) return String(y);
  const mm = String(mo).padStart(2, "0");
  const da = m[3] ? +m[3] : 0;
  if(da < 1 || da > new Date(y, mo, 0).getDate()) return y + "-" + mm;
  return y + "-" + mm + "-" + String(da).padStart(2, "0");
}

'''

TIDY = '''
// Dates already stored before cleanDate existed. Only the malformed ones are
// written, so this is a no-op on every load after the first.
async function tidyDates(){
  const fix = [];
  for(const e of S.entries){
    const good = cleanDate(e.dateSeen);
    if(good !== (e.dateSeen || "")) fix.push(Object.assign({}, e,
      { dateSeen: good, datePrecision: precisionOf(good) || "" }));
  }
  if(!fix.length) return;
  try {
    const b = writeBatch(db);
    fix.forEach(r => b.set(SHOWDOC(r.id), clean(r)));
    await b.commit();
    say("Tidied the date on " + fix.length + (fix.length === 1 ? " entry." : " entries."));
  } catch(err){ if(deadClient(err)) { S.dead = true; render(); } }
}
'''


def patch(path):
    s = open(path).read()
    if "function cleanDate" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    # ---- the cleaner, in front of the first thing that formats a date ----
    anchor = "function precisionOf(v){"
    assert anchor in s, "precisionOf"
    s = s.replace(anchor, CLEAN + anchor, 1); n += 1

    # ---- never render "undefined" ----
    old = '''function fmtDate(v){
  const p = precisionOf(v); if(!p) return "Date not recorded";
  const a = v.split("-");
  if(p==="year") return a[0];
  if(p==="month") return MONTHS[+a[1]-1] + " " + a[0];
  return MONTHS[+a[1]-1] + " " + (+a[2]) + ", " + a[0];
}'''
    assert old in s, "fmtDate"
    s = s.replace(old, '''function fmtDate(v){
  const p = precisionOf(v); if(!p) return "Date not recorded";
  const a = v.split("-"), mon = MONTHS[+a[1]-1];
  if(p==="year" || !mon) return a[0];          // a month we cannot name is no month
  if(p==="month") return mon + " " + a[0];
  const day = +a[2];
  return mon + " " + (day || 1) + ", " + a[0];
}'''); n += 1

    # ---- never compare as NaN ----
    old = '''  return Math.abs((new Date(pa + "T00:00:00") - new Date(pb + "T00:00:00")) / 86400000);
}'''
    assert old in s, "daysApart"
    s = s.replace(old, '''  const d = Math.abs((new Date(pa + "T00:00:00") - new Date(pb + "T00:00:00")) / 86400000);
  return isFinite(d) ? d : 9999;   // an unparseable date is not close to anything
}'''); n += 1

    # ---- and do not invent 27 years when one side simply has no date ----
    old = '''      else if(same){
        const y = gap / 365.25;
        why = "same title, " + (y < 1.5 ? "about a year" : Math.round(y) + " years")
            + " apart \\u2014 probably two productions";
        strong = false; rank = 5; }'''
    assert old in s, "weak tier"
    s = s.replace(old, '''      else if(same){
        const y = gap / 365.25;
        why = (!a.dateSeen || !b.dateSeen)
          ? "same title, and one of them has no date"
          : "same title, " + (y < 1.5 ? "about a year" : Math.round(y) + " years")
            + " apart \\u2014 probably two productions";
        strong = false; rank = 5; }'''); n += 1

    # ---- clean on the way into a draft and on the way out ----
    old = "    city: base.city||\"\", dateSeen: ds, datePrecision: precisionOf(ds) || base.datePrecision || \"day\","
    assert old in s, "newDraft"
    s = s.replace(old, "    city: base.city||\"\", dateSeen: cleanDate(ds), datePrecision: precisionOf(cleanDate(ds)) || base.datePrecision || \"day\","); n += 1

    old = "    dateSeen:d.dateSeen, datePrecision:precisionOf(d.dateSeen) || d.datePrecision,"
    assert old in s, "saveDraft"
    s = s.replace(old, "    dateSeen:cleanDate(d.dateSeen), datePrecision:precisionOf(cleanDate(d.dateSeen)) || d.datePrecision,"); n += 1

    # ---- repair what is already there ----
    tidy = TIDY.replace("SHOWDOC(r.id)", "showDoc(r.id)" if "function showDoc(id)" in s else 'doc(db, "shows", r.id)')
    anchor = "async function tidyHouses(){"
    assert anchor in s, "tidyHouses"
    s = s.replace(anchor, tidy.strip() + "\n\n" + anchor, 1); n += 1

    old = "if (!replayed) { replayed = true; replayUnsent(); tidyHouses(); }"
    assert old in s, "sweep"
    s = s.replace(old, "if (!replayed) { replayed = true; replayUnsent(); tidyHouses(); tidyDates(); }"); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
