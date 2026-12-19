"""Bake the project's glyph rules into Inter's default glyphs.

Rules (see README):
  * lowercase l uses Inter's cv05 "l with tail" form (and every l-derived letter)
  * the ten ASCII digits are tabular (Inter's tnum forms); punctuation stays
    proportional, so prose spacing is unchanged
  * 1 uses Inter's curved-flag form (cv01), 6 and 9 the open forms (cv03, cv04);
    4 stays closed and 3 keeps its round top (Inter defaults). cv01/cv03/cv04 now
    give back Inter's straight 1 and closed 6, 9
  * I stays a plain bar, g stays single-storey, a stays double-storey (Inter defaults)

Method: point the cmap at the alternate glyphs, then make every GSUB lookup that
reads the original glyph also read its replacement ("alias"), so fractions,
superscripts, slashed zero, locl etc. keep working. The 'pnum' feature that
Inter already ships turns the digits back to proportional.

Usage: python3 -I bake_inter.py InterVariable.ttf out.ttf
The opsz axis is pinned to 14 (Inter's text optical size); wght stays variable.
"""
import io
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib import instancer

DIGITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


def feature_single_map(font, tag):
    gsub = font["GSUB"].table
    mapping = {}
    for rec in gsub.FeatureList.FeatureRecord:
        if rec.FeatureTag == tag:
            for li in rec.Feature.LookupListIndex:
                for st in gsub.LookupList.Lookup[li].SubTable:
                    st = getattr(st, "ExtSubTable", st)
                    mapping.update(getattr(st, "mapping", {}))
    return mapping


def add_aliases(obj, aliases, gid, depth=0):
    """Wherever a lookup reads glyph X but not aliases[X], let it read aliases[X] too.

    gid maps a glyph name to its glyph id; coverages are kept sorted by it.
    """
    if obj is None or depth > 8:
        return
    if isinstance(obj, (ot.ContextSubst, ot.ChainContextSubst)) and obj.Format == 1:
        # Format 1: rule set i belongs to coverage glyph i, so they must move together.
        sets_attr = "ChainSubRuleSet" if isinstance(obj, ot.ChainContextSubst) else "SubRuleSet"
        pairs = list(zip(obj.Coverage.glyphs, getattr(obj, sets_attr)))
        have = {g for g, _ in pairs}
        pairs += [(aliases[g], rs) for g, rs in list(pairs) if g in aliases and aliases[g] not in have]
        pairs.sort(key=lambda p: gid[p[0]])
        obj.Coverage.glyphs = [g for g, _ in pairs]
        setattr(obj, sets_attr, [rs for _, rs in pairs])
        setattr(obj, sets_attr.replace("Set", "SetCount"), len(pairs))
        return
    if isinstance(obj, ot.Coverage):
        have = set(obj.glyphs)
        obj.glyphs = sorted(set(obj.glyphs) | {a for g, a in aliases.items() if g in have}, key=gid.__getitem__)
        return
    if isinstance(obj, ot.ClassDef):
        cd = obj.classDefs
        for g, a in aliases.items():
            if g in cd and a not in cd:
                cd[a] = cd[g]
        return
    if isinstance(obj, list):
        for x in obj:
            add_aliases(x, aliases, gid, depth + 1)
        return
    if isinstance(obj, (ot.SingleSubst, ot.MultipleSubst)):
        m = obj.mapping
        for g, a in aliases.items():
            if g in m and a not in m and m[g] != a:
                m[a] = m[g]
        return
    if isinstance(obj, ot.AlternateSubst):
        m = obj.alternates
        for g, a in aliases.items():
            if g in m and a not in m:
                m[a] = list(m[g])
        return
    if isinstance(obj, ot.LigatureSubst):
        ligs = obj.ligatures
        for first in list(ligs):
            for lig in list(ligs[first]):
                for i, comp in enumerate(lig.Component):
                    if comp in aliases:
                        new = ot.Ligature()
                        new.LigGlyph = lig.LigGlyph
                        new.Component = lig.Component[:i] + [aliases[comp]] + lig.Component[i + 1:]
                        ligs[first].append(new)
        for g, a in aliases.items():
            if g in ligs and a not in ligs:
                ligs[a] = list(ligs[g])
        return
    if hasattr(obj, "__dict__"):
        for v in vars(obj).values():
            add_aliases(v, aliases, gid, depth + 1)


def swap_shapes(font, features):
    """Swap the outlines reached by default with those of the given single
    substitution features (cv01: one -> one.ss01, uni2460 -> one.ss01.circled ...).

    Done by renaming: every table except cmap and GSUB is decompiled with the two
    names of each pair exchanged, so outlines, variations, metrics, kerning and the
    components of composites move together, while cmap and GSUB still name the
    glyphs they named before. Returns the reloaded font and the swapped pairs."""
    buf = io.BytesIO()
    font.save(buf)
    font = TTFont(io.BytesIO(buf.getvalue()), lazy=False)
    pairs = {}
    for tag in features:
        pairs.update(feature_single_map(font, tag))
    font["cmap"], font["GSUB"]            # decompile these two with the real names
    order = list(font.getGlyphOrder())
    index = {g: i for i, g in enumerate(order)}
    for a, b in pairs.items():
        order[index[a]], order[index[b]] = b, a
    font.setGlyphOrder(order)
    for tag in font.reader.keys():
        if tag != "GlyphOrder":
            font[tag]
    # GSUB still uses the old names, which now have other glyph ids: re-sort its
    # coverages (and Format 1 rule sets with them) by the new ids
    gid = {g: i for i, g in enumerate(order)}
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for st in lookup.SubTable:
            add_aliases(getattr(st, "ExtSubTable", st), {}, gid)
    buf = io.BytesIO()
    font.save(buf)
    return TTFont(io.BytesIO(buf.getvalue())), pairs


FLAG_STEP = 8   # in each contour of the curved 1: the short flat after the flag's end


def drop_flag_step(font, names):
    """Inter's curved 1 has a 1-18 unit horizontal step where the flag's lower edge
    meets its top edge (in sups/dnom it even points backwards). Rounding turns it
    into a sliver, so remove that point from the outline and from every variation."""
    glyf, gvar, hmtx = font["glyf"], font["gvar"], font["hmtx"].metrics
    for name in names:
        g = glyf[name]
        start = g.endPtsOfContours[-2] + 1 if g.numberOfContours > 1 else 0
        i = start + FLAG_STEP
        (x0, y0), (x1, y1) = g.coordinates[i - 1], g.coordinates[i]
        assert g.flags[i - 1] & 1 and g.flags[i] & 1 and y0 == y1 and abs(x1 - x0) < 40, name
        coords, controls = glyf._getCoordinatesAndControls(name, hmtx, None)
        for var in gvar.variations.get(name, []):
            var.calcInferredDeltas(coords, controls.endPts)
            del var.coordinates[i]
        del g.coordinates[i]
        del g.flags[i]
        g.endPtsOfContours = [e - 1 if e >= i else e for e in g.endPtsOfContours]
        g.recalcBounds(glyf)


def bake(src, dst):
    font = TTFont(src)
    font = instancer.instantiateVariableFont(font, {"opsz": 14})
    font, swapped = swap_shapes(font, ["cv01", "cv03", "cv04"])
    drop_flag_step(font, ["one", "one.tf", "one.sups", "one.dnom"])

    l_map = feature_single_map(font, "cv05")             # l -> l.ss02 and l-derived letters
    tnum = feature_single_map(font, "tnum")
    d_map = {d: tnum[d] for d in DIGITS}                  # digits only, not punctuation
    aliases = {**l_map, **d_map}

    for table in font["cmap"].tables:
        for cp, g in list(table.cmap.items()):
            if g in aliases:
                table.cmap[cp] = aliases[g]

    gid = {g: i for i, g in enumerate(font.getGlyphOrder())}
    gsub = font["GSUB"].table
    for lookup in gsub.LookupList.Lookup:
        for st in lookup.SubTable:
            add_aliases(getattr(st, "ExtSubTable", st), aliases, gid)

    font.save(dst)
    remapped = sorted(g for g in aliases)
    print(f"swapped {len(swapped)} digit shapes with cv01/cv03/cv04")
    print(f"baked {len(remapped)} glyphs into defaults: {', '.join(remapped)}")


if __name__ == "__main__":
    bake(sys.argv[1], sys.argv[2])
