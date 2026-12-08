#!/usr/bin/env python3
"""Three things from the Candide entry.

1. The slip note sat above everything -- 'Slip: Baroness and Vanderdendur
   played by Erin Alford, replacing Katie Trigg' was the first prose on the
   card, before the rating and long before the cast it is about. A note about
   a substitution only makes sense once you have seen the cast list, so it now
   sits between the cast and the standbys, which is what it explains.

2. A field for the orchestra, for anyone who photographs the musicians page.
   Same shape as the cast -- a name and what they played -- so it searches,
   edits and exports like everything else. The scan prompt asks for it too,
   otherwise the field would only ever be filled by hand.

3. 'File this show' -> 'Save / file this show'.

Idempotent. Applies to both builds.
"""
import sys

# ---- 1. the note moves below the cast ----
OLD_NOTE = """  if(e.notes) h += '<div class="small dim" style="margin-top:8px">'+esc(e.notes)+'</div>';
"""
OLD_CAST_TAIL = """  if((e.understudies||[]).length) h += '<div class="hr"></div><div class="eyebrow">Understudies and standbys</div>'
    + groupCast(e.understudies).map(c => '<div class="kv"><span class="muted">'+esc(c.actor)+'</span><i class="lead"></i><span>'+esc(c.role)+'</span></div>').join("");"""

NEW_CAST_TAIL = """  // A note is usually about the cast -- a slip, a substitution, a seat. It used
  // to open the card, above the rating and long before the cast it explains.
  if(e.notes) h += '<div class="hr"></div><div class="small dim">'+esc(e.notes)+'</div>';
  if((e.understudies||[]).length) h += '<div class="hr"></div><div class="eyebrow">Understudies and standbys</div>'
    + groupCast(e.understudies).map(c => '<div class="kv"><span class="muted">'+esc(c.actor)+'</span><i class="lead"></i><span>'+esc(c.role)+'</span></div>').join("");
  if((e.orchestra||[]).length) h += '<div class="hr"></div><div class="eyebrow">Orchestra</div>'
    + groupCast(e.orchestra).map(c => '<div class="kv"><span class="muted">'+esc(c.actor)+'</span><i class="lead"></i><span>'+esc(c.role)+'</span></div>').join("");"""

# ---- 2. the orchestra field ----
OLD_FIELD = """    + '<label><span>Understudies and standbys — “Actor as Role”</span><textarea rows="5" data-field="understudyText">'+esc(d.understudyText)+'</textarea></label>'"""
NEW_FIELD = OLD_FIELD + """
    + '<label><span>Orchestra — one per line, “Musician as Instrument”</span><textarea rows="5" data-field="orchestraText">'+esc(d.orchestraText||"")+'</textarea></label>'"""

OLD_DRAFT = """    castText: castToText(base.cast), understudyText: castToText(base.understudies), notes: base.notes||"","""
NEW_DRAFT = """    castText: castToText(base.cast), understudyText: castToText(base.understudies),
    orchestraText: castToText(base.orchestra), notes: base.notes||"","""

OLD_SAVE = """    understudies:textToCast(d.understudyText), notes:d.notes,"""
NEW_SAVE = """    understudies:textToCast(d.understudyText), orchestra:textToCast(d.orchestraText||""), notes:d.notes,"""

# ---- the scan has to look for it, or the field is hand-typed for ever ----
OLD_PROMPT = """understudies: up to 25 entries from the understudy, standby, swing or cover list, each with the performer and the role or roles they cover; leave empty if no such list is printed."""
NEW_PROMPT = """understudies: up to 25 entries from the understudy, standby, swing or cover list, each with the performer and the role or roles they cover; leave empty if no such list is printed. orchestra: up to 40 entries from the orchestra, band or musicians list, each with the player name as "actor" and the instrument or chair as "role", for example "Jane Doe" / "Principal Oboe"; opera, musical and concert programs usually print one, often several pages in, headed Orchestra, The Orchestra, Musicians or the name of the ensemble; leave empty if no such list is printed, and do not put conductors or music staff here -- a conductor belongs in creatives."""

OLD_SCHEMA = '"understudies":[{"actor":"","role":""}]'
NEW_SCHEMA = '"understudies":[{"actor":"","role":""}],"orchestra":[{"actor":"","role":""}]'

OLD_PARSE = """      understudies:(parsed.understudies||[]).filter(c => c && c.actor),"""
NEW_PARSE = """      understudies:(parsed.understudies||[]).filter(c => c && c.actor),
      orchestra:(parsed.orchestra||[]).filter(c => c && c.actor),"""

# ---- searchable and exportable like everything else ----
OLD_SEARCH = """    (e.understudies||[]).map(c => c.actor + (c.role?" as "+c.role:"")).join("; "), e.notes,"""
NEW_SEARCH = """    (e.understudies||[]).map(c => c.actor + (c.role?" as "+c.role:"")).join("; "),
    (e.orchestra||[]).map(c => c.actor + (c.role?" as "+c.role:"")).join("; "), e.notes,"""

# ---- 4. six creatives was not enough for Candide ----
# Its title page credits music, book adapted from Voltaire, a new version,
# lyrics, and additional lyrics by five more people. Six entries could not
# hold that, so Sondheim, La Touche, Hellman, Parker and Bernstein fell off
# the end and never reached the card.
OLD_CREATIVES = """creatives: up to 6 others (writer, composer, conductor, choreographer, designer); do not repeat the director there."""
NEW_CREATIVES = """creatives: up to 20 others (writer, book, composer, lyricist, conductor, choreographer, musical director, designers for set, costume, lighting and sound, and anyone else given a named credit); do not repeat the director there. Capture every name on the title page, including compound and secondary credits such as "book adapted from Voltaire by X, in a new version by Y", "additional lyrics by", "additional music by", "orchestrations by", "translated by" or "adapted by". When one credit names several people, give each person their OWN entry with the same role, for example five separate entries all with role "Additional lyrics", rather than packing the names into one line."""

# ---- 3. the button ----
OLD_BTN = """data-act="save">File this show</button>"""
NEW_BTN = """data-act="save">Save / file this show</button>"""


def patch(path):
    s = open(path).read()
    if "orchestraText" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    assert OLD_NOTE in s, f"{path}: note line not found"
    s = s.replace(OLD_NOTE, "", 1); n += 1
    assert OLD_CAST_TAIL in s, f"{path}: cast tail not found"
    s = s.replace(OLD_CAST_TAIL, NEW_CAST_TAIL, 1); n += 1
    for old, new, label in [(OLD_FIELD, NEW_FIELD, "orchestra field"),
                            (OLD_DRAFT, NEW_DRAFT, "draft"),
                            (OLD_SAVE, NEW_SAVE, "save"),
                            (OLD_BTN, NEW_BTN, "button")]:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    for old, new, label in [(OLD_PROMPT, NEW_PROMPT, "prompt"), (OLD_SCHEMA, NEW_SCHEMA, "schema"),
                            (OLD_PARSE, NEW_PARSE, "parse"), (OLD_SEARCH, NEW_SEARCH, "search"),
                            (OLD_CREATIVES, NEW_CREATIVES, "creatives cap")]:
        if old in s:
            s = s.replace(old, new, 1); n += 1
        else:
            print(f"    note: {label} not found in {path}, skipped")
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
