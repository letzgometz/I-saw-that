#!/usr/bin/env python3
"""The rest of a house program page: additional roles, chorus, a full orchestra.

The LA Opera Candide page carries three lists the app could not hold:

  ADDITIONAL ROLES   twelve singers with named parts -- Erin Alford as Nurse
                     and Sheep, Gibran Mahmud as Grand Inquisitor and King of
                     El Dorado. These are cast; the prompt just never said so,
                     and a reader shown PRINCIPAL CAST at the top tends to
                     stop there.
  LA OPERA CHORUS    fourteen singers by voice part. Performers, but with no
                     character to put in the role column, so folding them into
                     the cast would bury the principals.
  LA OPERA ORCHESTRA about 53 players across sixteen sections, each with a
                     chair. The orchestra field shipped an hour ago with a cap
                     of 40, which this page alone overruns.

So: a chorus field of its own, the cast told to take in additional-roles
lists, and the orchestra raised to 80 with the section and chair kept together
in the role, and the non-playing staff -- librarian, personnel manager --
left out, since they are not musicians.

Worth noting the budget: cast, chorus, orchestra and credits together come to
about 110 entries here, roughly 2,700 tokens against the 8,000 the request
allows, so there is room. A reading cut short is already repaired and
reported.

Idempotent. Applies to both builds.
"""
import sys

# ---- the field ----
OLD_FIELD = """    + '<label><span>Orchestra — one per line, “Musician as Instrument”</span><textarea rows="5" data-field="orchestraText">'+esc(d.orchestraText||"")+'</textarea></label>'"""
NEW_FIELD = OLD_FIELD + """
    + '<label><span>Chorus and ensemble — one per line, “Singer as Voice part”</span><textarea rows="5" data-field="chorusText">'+esc(d.chorusText||"")+'</textarea></label>'"""

OLD_DRAFT = """    orchestraText: castToText(base.orchestra), notes: base.notes||"","""
NEW_DRAFT = """    orchestraText: castToText(base.orchestra), chorusText: castToText(base.chorus),
    notes: base.notes||"","""

OLD_SAVE = """orchestra:textToCast(d.orchestraText||""), notes:d.notes,"""
NEW_SAVE = """orchestra:textToCast(d.orchestraText||""), chorus:textToCast(d.chorusText||""), notes:d.notes,"""

OLD_PARSE = """      orchestra:(parsed.orchestra||[]).filter(c => c && c.actor),"""
NEW_PARSE = """      orchestra:(parsed.orchestra||[]).filter(c => c && c.actor),
      chorus:(parsed.chorus||[]).filter(c => c && c.actor),"""

OLD_RESCAN = """    if((parsed.orchestra||[]).length) d.orchestraText = castToText(parsed.orchestra);"""
NEW_RESCAN = """    if((parsed.orchestra||[]).length) d.orchestraText = castToText(parsed.orchestra);
    if((parsed.chorus||[]).length) d.chorusText = castToText(parsed.chorus);"""

OLD_WAS = """      understudies: d.understudyText, orchestra: d.orchestraText,
    };"""
NEW_WAS = """      understudies: d.understudyText, orchestra: d.orchestraText, chorus: d.chorusText,
    };"""

OLD_GREW = """    if(count(d.orchestraText) > count(was.orchestra)) grew.push("orchestra");"""
NEW_GREW = """    if(count(d.orchestraText) > count(was.orchestra)) grew.push("orchestra");
    if(count(d.chorusText) > count(was.chorus)) grew.push("chorus");"""

# ---- the card ----
OLD_DISPLAY = """  if((e.orchestra||[]).length) h += '<div class="hr"></div><div class="eyebrow">Orchestra</div>'
    + groupCast(e.orchestra).map(c => '<div class="kv"><span class="muted">'+esc(c.actor)+'</span><i class="lead"></i><span>'+esc(c.role)+'</span></div>').join("");"""
NEW_DISPLAY = OLD_DISPLAY + """
  if((e.chorus||[]).length) h += '<div class="hr"></div><div class="eyebrow">Chorus and ensemble</div>'
    + groupCast(e.chorus).map(c => '<div class="kv"><span class="muted">'+esc(c.actor)+'</span><i class="lead"></i><span>'+esc(c.role)+'</span></div>').join("");"""

OLD_SEARCH = """    (e.orchestra||[]).map(c => c.actor + (c.role?" as "+c.role:"")).join("; "), e.notes,"""
NEW_SEARCH = """    (e.orchestra||[]).map(c => c.actor + (c.role?" as "+c.role:"")).join("; "),
    (e.chorus||[]).map(c => c.actor + (c.role?" as "+c.role:"")).join("; "), e.notes,"""

# ---- what the reader is told ----
OLD_UNDER = """understudies: up to 25 entries from the understudy, standby, swing or cover list"""
NEW_UNDER = """understudies: up to 40 entries from the understudy, standby, swing or cover list"""

OLD_SCHEMA = '"orchestra":[{"actor":"","role":""}]'
NEW_SCHEMA = '"orchestra":[{"actor":"","role":""}],"chorus":[{"actor":"","role":""}]'

OLD_CAST = """cast: up to 40 performers who appeared, principals first, with the character each plays."""
NEW_CAST = """cast: up to 60 performers who appeared, principals first, with the character each plays. A house program often splits this across several headed lists -- PRINCIPAL CAST at the top, then ADDITIONAL ROLES, OTHER ROLES, ALSO APPEARING, or a principal-ensemble list further on. Take them ALL into cast, not just the first; a singer credited with minor parts, for example "Erin Alford / NURSE, SHEEP", belongs here with those roles. A performer listed with no character at all goes in chorus instead."""

OLD_ORCH = """orchestra: up to 40 entries from the orchestra, band or musicians list, each with the player name as "actor" and the instrument or chair as "role", for example "Jane Doe" / "Principal Oboe"; opera, musical and concert programs usually print one, often several pages in, headed Orchestra, The Orchestra, Musicians or the name of the ensemble; leave empty if no such list is printed, and do not put conductors or music staff here -- a conductor belongs in creatives."""
NEW_ORCH = """orchestra: up to 80 entries from the orchestra, band or musicians list, each with the player name as "actor" and the section together with any chair as "role", for example "First Violin, Concertmaster", "Cello, Principal", "Trumpet, Associate Principal" or just "Viola"; an opera or concert list is laid out in sections across columns -- read every section, strings through percussion, not only the first column. Leave empty if no such list is printed. Do not put a conductor there, nor non-playing staff such as a music librarian or orchestra personnel manager; a conductor belongs in creatives and the rest can be left out. chorus: up to 60 singers or dancers from a chorus or ensemble list, with the name as "actor" and the voice part or ensemble as "role", for example "Soprano", "Alto", "Tenor", "Bass" or "Ensemble"; use "" for the role if the list gives no voice part. These are performers with no named character -- anyone credited with a character goes in cast instead."""


def patch(path):
    s = open(path).read()
    if "chorusText" in s:
        print(f"  {path}: already applied")
        return False
    n = 0
    pairs = [(OLD_FIELD, NEW_FIELD, "field"), (OLD_DRAFT, NEW_DRAFT, "draft"),
             (OLD_SAVE, NEW_SAVE, "save"), (OLD_PARSE, NEW_PARSE, "parse"),
             (OLD_DISPLAY, NEW_DISPLAY, "card"), (OLD_SEARCH, NEW_SEARCH, "search"),
             (OLD_SCHEMA, NEW_SCHEMA, "schema"), (OLD_CAST, NEW_CAST, "cast rule"),
             (OLD_UNDER, NEW_UNDER, "understudy cap"),
             (OLD_ORCH, NEW_ORCH, "orchestra rule")]
    for old, new, label in pairs:
        assert old in s, f"{path}: {label} not found"
        s = s.replace(old, new, 1); n += 1
    for old, new, label in [(OLD_RESCAN, NEW_RESCAN, "rescan"), (OLD_WAS, NEW_WAS, "rescan was"),
                            (OLD_GREW, NEW_GREW, "rescan grew")]:
        if old in s:
            s = s.replace(old, new, 1); n += 1
        else:
            print(f"    note: {label} not present in {path}")
    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
