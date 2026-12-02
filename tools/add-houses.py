#!/usr/bin/env python3
"""A company that plays one room shouldn't need the room typed in.

SF Opera and SF Ballet both play the War Memorial; SF Symphony plays Davies;
SFJAZZ has two rooms in one building, so the building is as far as it goes.

San Francisco Opera is always at the War Memorial. So the venue follows from
the company: filled in on a new entry, canonicalized on old ones, and swept
through the existing log once.

What it must not do is flatten the exceptions. Eric's log has three West Bay
Opera nights in Palo Alto, an SF Opera Lab evening that wasn't in the main
house, and a Dido and Aeneas in Venice. "All opera goes to the War Memorial"
would wreck all five, so the rule keys off the company and off the room's own
aliases, never off the kind.

Idempotent. Run against either build.
"""
import re, sys

RULE = '''/* ============ a company's house ============ */
// Some companies play one room, always, so the room follows from the company
// rather than being retyped each time. Keyed on the company and on the room's
// own aliases — never on the kind of performance, because "all opera" would
// sweep up West Bay Opera in Palo Alto and a Dido and Aeneas seen in Venice.
const SF = /^\\s*(san francisco|sf|s\\.\\s*f\\.?)\\s*/i;
const HOUSES = [
  { who: /^\\s*(san francisco|sf|s\\.\\s*f\\.?)\\s*opera\\s*$/i,
    name: "San Francisco Opera", venue: "War Memorial Opera House", city: "San Francisco",
    // the same room as it turns up spelled across ten years of programmes
    room: /^\\s*(the\\s+)?(war memorial(\\s+opera house)?|(sf|san francisco)\\s+opera house|opera house)\\s*(,.*)?$/i },

  // the ballet shares the opera's room
  { who: /^\\s*(san francisco|sf|s\\.\\s*f\\.?)\\s*ballet\\s*$/i,
    name: "San Francisco Ballet", venue: "War Memorial Opera House", city: "San Francisco",
    room: /^\\s*(the\\s+)?war memorial(\\s+opera house)?\\s*(,.*)?$/i },

  { who: /^\\s*(san francisco|sf|s\\.\\s*f\\.?)\\s*symphony\\s*$/i,
    name: "San Francisco Symphony", venue: "Davies Symphony Hall", city: "San Francisco",
    room: /^\\s*(the\\s+)?(louise m\\.?\\s+)?davies(\\s+(symphony\\s+)?hall)?\\s*(,.*)?$/i },

  // SFJAZZ has two rooms in the one building — Miner and the Joe Henderson Lab —
  // so the building is as far as this can go. A named hall is more specific than
  // anything here and is left exactly as written.
  { who: /^\\s*sf\\s*jazz(\\s+center)?\\s*$/i,
    name: "SFJAZZ", venue: "SFJAZZ Center", city: "San Francisco",
    room: /^\\s*(the\\s+)?sf\\s*jazz(\\s+center)?\\s*(,.*)?$/i }
];

// What this entry should say, or null to leave it alone.
function houseFor(rec){
  const co = (rec.company || "").trim(), ve = (rec.venue || "").trim();
  for(const h of HOUSES){
    const inVenue = h.who.test(ve);          // the company typed into the venue box
    const byWho = h.who.test(co) || inVenue;
    // some of these aliases are short ("Davies", "Opera House") and would match a
    // room of the same name in another city, so a stated city has to agree first
    const byRoom = h.room.test(ve)
      && (!rec.city || rec.city.trim() === h.city || SF.test(rec.city.trim()));
    if(!byWho && !byRoom) continue;
    // a company can tour: a venue naming somewhere else is information, not a typo
    if(byWho && ve && !byRoom && !inVenue) return null;
    const out = { venue: h.venue, city: rec.city || h.city };
    // The venue box sometimes holds the company name instead ("San Francisco Opera").
    // Only then is there a company to recover — "SFJAZZ Center" is a real venue, and
    // SFJAZZ presents rather than performs, so it must not be stamped on Mavis Staples.
    if(inVenue && !byRoom && !co) out.company = h.name;
    if(ve === out.venue && (rec.city || "") === out.city && !out.company) return null;
    return out;
  }
  return null;
}

// The existing log, brought into line once. Only entries that would actually
// change are written, so this is a no-op on every load after the first.
async function tidyHouses(){
  const fix = [];
  for(const e of S.entries){
    const h = houseFor(e);
    if(h) fix.push(Object.assign({}, e, h));
  }
  if(!fix.length) return;
  try {
    const b = writeBatch(db);
    fix.forEach(r => b.set(showDocRef(r.id), clean(r)));
    await b.commit();
    say("Filled in the venue on " + fix.length + (fix.length === 1 ? " entry." : " entries."));
  } catch(err){ if(deadClient(err)) { S.dead = true; render(); } }
}

'''


def patch(path):
    s = open(path).read()
    if "HOUSES" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    rule = RULE
    # the two builds keep their shows in different places
    if "function showDoc(id)" in s:
        rule = rule.replace("showDocRef(r.id)", "showDoc(r.id)")
    else:
        rule = rule.replace("showDocRef(r.id)", 'doc(db, "shows", r.id)')

    anchor = "function saveDraft(){"
    assert anchor in s, "anchor"
    s = s.replace(anchor, rule + anchor); n += 1

    # going forward, (a) a scan shows the house straight away, in a field he can still edit
    old = """  return {
    id: base.id || newId(), title: base.title||"", kind: base.kind || "Theatre",
    director: base.director || directorFrom(base.creatives), company: base.company||"", venue: base.venue||"","""
    assert old in s, "newDraft"
    s = s.replace(old, """  const house = houseFor(base);
  if (house){ base = Object.assign({}, base, house); }
  return {
    id: base.id || newId(), title: base.title||"", kind: base.kind || "Theatre",
    director: base.director || directorFrom(base.creatives), company: base.company||"", venue: base.venue||"","""); n += 1

    # and (b) a company typed in by hand after the form is open still gets its house
    old = """  if(!isNew) rec.editedBy = firstName(S.user);"""
    assert old in s, "saveDraft rec"
    s = s.replace(old, """  Object.assign(rec, houseFor(rec) || {});
""" + old); n += 1

    # sweep the existing log once, alongside the replay of anything unsent
    old = "if (!replayed) { replayed = true; replayUnsent(); }"
    assert old in s, "sweep"
    s = s.replace(old, "if (!replayed) { replayed = true; replayUnsent(); tidyHouses(); }"); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
