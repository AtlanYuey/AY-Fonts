"""Bake the project's glyph rules into Inter's default glyphs.

Rules (see README):
  * lowercase l uses Inter's cv05 "l with tail" form (and every l-derived letter)
  * the ten ASCII digits are tabular (Inter's tnum forms); punctuation stays
    proportional, so prose spacing is unchanged
  * I stays a plain bar, g stays single-storey, a stays double-storey (Inter defaults)

Method: point the cmap at the alternate glyphs, then make every GSUB lookup that
reads the original glyph also read its replacement ("alias"), so fractions,
superscripts, slashed zero, locl etc. keep working. The 'pnum' feature that
Inter already ships turns the digits back to proportional.

Usage: python3 -I bake_inter.py InterVariable.ttf out.ttf
The opsz axis is pinned to 14 (Inter's text optical size); wght stays variable.
"""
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


def bake(src, dst):
    font = TTFont(src)
    font = instancer.instantiateVariableFont(font, {"opsz": 14})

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
    print(f"baked {len(remapped)} glyphs into defaults: {', '.join(remapped)}")


if __name__ == "__main__":
    bake(sys.argv[1], sys.argv[2])
