"""Build one static weight of AtlanYuey-Sans: baked Inter Latin + Noto Sans CJK (Source Han Sans).

Steps
  1. instance both variable fonts at matched weights (see match_weights.py)
  2. replace Inter's tabular 1 (which has a foot) by the footless proportional 1,
     placed so its stem sits where the tabular 1's stem was
  3. narrow the tabular figures from 0.647 to 0.600 em: outlines from a heavier Inter
     instance, condensed 8 %, so stems keep their thickness; scale Inter to 1000 upm
  4. Latin/Greek/Cyrillic/etc. come from Inter, except code points the CJK font
     draws full-width (CJK punctuation, arrows, ...), which stay CJK
  5. tighten the CJK face (cjk_face.py): ideographs/kana/hangul at 96.5 % x 97.2 %,
     20 units lower, instanced a little heavier so stems keep their thickness
  6. merge, then restore the CJK font's vertical metrics and write new names

Usage:
  python3 -I build_static.py CJK-VF.ttf Inter-baked-VF.ttf CJK_WGHT INTER_WGHT STYLE OUT.ttf
      [--region SC] [--source-face]   (--source-face keeps Source Han's original face size)
"""
import argparse
import copy
import os
import sys
import tempfile
import unicodedata

from fontTools import subset
from fontTools.merge import Merger
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib import instancer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cjk_face  # noqa: E402
from naming import DESIGN_SCRIPT, set_names  # noqa: E402

FULL_WIDTH = 1000


def instance(path, wght):
    font = TTFont(path)
    return instancer.instantiateVariableFont(font, {"wght": wght}, updateFontNames=False)


# Always drawn by Inter even where the CJK font has a full-width form: they sit
# next to (tabular) digits in sizes, scores and formulas, e.g. 1920×1080, ±5, ≤ 3.
ALWAYS_LATIN = {0x00B1, 0x00D7, 0x00F7, 0x2212, 0x2248, 0x2260, 0x2264, 0x2265}

# Punctuation that stays full-width (CJK) by default but must be Inter's in Latin,
# Greek and Cyrillic text: “quotes”, l·l, ellipsis… A `locl` substitution in those
# scripts swaps them; Chinese, Japanese and Korean text keeps the full-width forms.
LATIN_CONTEXT = [0x00A7, 0x00B6, 0x00B7, 0x2010, 0x2018, 0x2019, 0x201C, 0x201D,
                 0x2020, 0x2021, 0x2022, 0x2026, 0x2030]
LATIN_SCRIPTS = ("latn", "grek", "cyrl")


def pick_latin_codepoints(cjk, inter):
    cjk_cmap, cjk_hmtx = cjk.getBestCmap(), cjk["hmtx"]
    take, kept_cjk = set(), []
    for cp in inter.getBestCmap():
        if cp >= 0x2E80:                       # CJK blocks and beyond: never from Inter
            continue
        is_letter = cp < 0x2100 and unicodedata.category(chr(cp)).startswith("L")
        g = cjk_cmap.get(cp)
        # full-width forms are exact multiples of the em at every weight; proportional
        # CJK glyphs (№ ...) change width with weight and must not decide per weight
        full = cjk_hmtx[g][0] >= FULL_WIDTH and cjk_hmtx[g][0] % FULL_WIDTH == 0 if g else False
        if full and not is_letter and cp not in ALWAYS_LATIN:
            kept_cjk.append(cp)                # CJK font draws it full-width: keep CJK form
            continue
        take.add(cp)
    return take, kept_cjk


def subset_font(font, unicodes, glyphs=()):
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.layout_scripts = ["*"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.glyph_names = True
    opts.notdef_outline = True
    opts.hinting = False
    opts.drop_tables += ["DSIG"]
    opts.passthrough_tables = True
    s = subset.Subsetter(opts)
    s.populate(unicodes=unicodes, glyphs=list(glyphs))
    s.subset(font)
    return font


# Code points that share a glyph with a LATIN_CONTEXT one in Source Han but must
# not follow it in Latin text: • would turn into ·, ⋯ (math) into a baseline ….
UNSHARE = {0x2022: "bullet.cjk", 0x22EF: "uni22EF.cjk"}

# Windows (GDI) line height is usWinAscent + usWinDescent, so they are the same in every
# weight: Noto's ascent, and the deepest Latin descender at the heaviest weight (Black uses
# Inter 828, -341). The CJK font's own win metrics deliberately ignore a few tall glyphs;
# widening to head.yMin/yMax would nearly triple the line height in GDI apps.
WIN_ASCENT, WIN_DESCENT = 1160, 341


def unshare_cjk_glyphs(cjk):
    """Give UNSHARE code points their own copy of the shared CJK glyph."""
    cmap = cjk.getBestCmap()
    order = cjk.getGlyphOrder()
    glyf, hmtx = cjk["glyf"], cjk["hmtx"]
    for cp, new in UNSHARE.items():
        old = cmap.get(cp)
        if old is None or new in order:
            continue
        order.append(new)
        cjk.setGlyphOrder(order)
        glyf[new] = copy.deepcopy(glyf[old])
        hmtx[new] = hmtx[old]
        if "vmtx" in cjk:
            cjk["vmtx"][new] = cjk["vmtx"][old]
        gdef = cjk["GDEF"].table if "GDEF" in cjk else None
        if gdef is not None and gdef.GlyphClassDef and old in gdef.GlyphClassDef.classDefs:
            gdef.GlyphClassDef.classDefs[new] = gdef.GlyphClassDef.classDefs[old]
        for table in cjk["cmap"].tables:
            if cp in table.cmap:
                table.cmap[cp] = new


def _single_map(lookup):
    if lookup.LookupType == 1:
        return [st.mapping for st in lookup.SubTable]
    if lookup.LookupType == 7 and all(st.ExtensionLookupType == 1 for st in lookup.SubTable):
        return [st.ExtSubTable.mapping for st in lookup.SubTable]
    return None


def add_latin_context_punctuation(font, pairs):
    """pairs: [(cjk_glyph, latin_glyph)]. Give every LangSys of LATIN_SCRIPTS its own
    `locl` that ends with one lookup making these substitutions. Single-substitution
    lookups of the old `locl` that touch the same glyphs (Source Han maps … to its
    own proportional ellipsis in Latin text) are left out, their other entries
    folded into the new lookup, so Inter's forms win and nothing else is lost."""
    from fontTools.otlLib.builder import buildSingleSubstSubtable
    from fontTools.ttLib.tables import otTables as ot
    gsub = font["GSUB"].table
    lookups, records = gsub.LookupList.Lookup, gsub.FeatureList.FeatureRecord
    ours = dict(pairs)

    def target_langsys():
        for srec in gsub.ScriptList.ScriptRecord:
            if srec.ScriptTag in LATIN_SCRIPTS:
                for ls in [srec.Script.DefaultLangSys] + [r.LangSys for r in srec.Script.LangSysRecord]:
                    if ls is not None:
                        yield ls

    def old_locl(ls):
        return next((i for i in ls.FeatureIndex if records[i].FeatureTag == "locl"), None)

    conflicting, extra = set(), {}
    for ls in target_langsys():
        old = old_locl(ls)
        for li in (records[old].Feature.LookupListIndex if old is not None else []):
            maps = _single_map(lookups[li])
            if maps and any(k in ours for m in maps for k in m):
                conflicting.add(li)
                for m in maps:
                    extra.update({k: v for k, v in m.items() if k not in ours})
    mapping = {**extra, **ours}
    lookup = ot.Lookup()
    lookup.LookupType, lookup.LookupFlag = 1, 0
    lookup.SubTable = [buildSingleSubstSubtable(mapping)]
    lookup.SubTableCount = 1
    lookups.append(lookup)
    gsub.LookupList.LookupCount = len(lookups)
    new_index = len(lookups) - 1

    replacement = {}            # old locl feature index (or None) -> new feature index
    touched = 0
    for ls in target_langsys():
        old = old_locl(ls)
        if old not in replacement:
            rec = ot.FeatureRecord()
            rec.FeatureTag = "locl"
            rec.Feature = ot.Feature()
            base = [i for i in (records[old].Feature.LookupListIndex if old is not None else [])
                    if i not in conflicting]
            rec.Feature.LookupListIndex = base + [new_index]
            rec.Feature.LookupCount = len(rec.Feature.LookupListIndex)
            rec.Feature.FeatureParams = None
            records.append(rec)
            replacement[old] = len(records) - 1
        idx = list(ls.FeatureIndex)
        ls.FeatureIndex = ([replacement[old] if i == old else i for i in idx]
                           if old is not None else idx + [replacement[old]])
        ls.FeatureCount = len(ls.FeatureIndex)
        touched += 1
    gsub.FeatureList.FeatureCount = len(records)
    return touched


def finish_os2_and_tables(font, region):
    """Windows code pages (font lists group fonts by them), unhinted smoothing, meta."""
    os2 = font["OS/2"]
    os2.recalcUnicodeRanges(font)
    os2.recalcCodePageRanges(font)
    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000F}       # no hinting: smooth at every size
    font["gasp"] = gasp
    meta = newTable("meta")
    script = DESIGN_SCRIPT[region]
    extra = {"Hans": "Hant", "Hant": "Hans", "Jpan": "Hani", "Kore": "Hani"}[script]
    meta.data = {"dlng": f"{script}, Latn, Grek, Cyrl",
                 "slng": f"{script}, {extra}, Hira, Kana, Latn, Grek, Cyrl"
                         + (", Hang" if region == "KR" else "")}
    font["meta"] = meta


def add_vertical_metrics(latin, cjk):
    """Latin glyphs need vmtx entries to sit in a font with vertical layout."""
    ascent = cjk["OS/2"].sTypoAscender
    gs = latin.getGlyphSet()
    vmtx = newTable("vmtx")
    vmtx.metrics = {}
    for name in latin.getGlyphOrder():
        p = BoundsPen(gs)
        gs[name].draw(p)
        ymax = p.bounds[3] if p.bounds else ascent
        vmtx.metrics[name] = (FULL_WIDTH, int(round(ascent - ymax)))
    latin["vmtx"] = vmtx
    vhea = newTable("vhea")
    for attr, val in vars(cjk["vhea"]).items():
        setattr(vhea, attr, val)
    latin["vhea"] = vhea


def stem_center(glyph_set, name, y):
    """x centre of the leftmost dark run at height y (simple scanline over the outline)."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    rec = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(rec)
    xs, prev, start = [], None, None
    for op, args in rec.value:
        if op == "moveTo":
            start = prev = args[0]
            continue
        pts = [p for p in args if p is not None] if op != "closePath" else [start]
        for pt in pts:
            (x0, y0), (x1, y1) = prev, pt
            if (y0 - y) * (y1 - y) < 0:
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            prev = pt
    xs.sort()
    return (xs[0] + xs[1]) / 2


def footless_tabular_one(latin):
    """Tabular 1 without the foot: the proportional 1, moved so that its stem sits
    exactly where Inter put the stem of its tabular 1 (keeps Inter's optical centring)."""
    glyf, hmtx = latin["glyf"], latin["hmtx"]
    gs = latin.getGlyphSet()
    cap = latin["OS/2"].sCapHeight
    for prop, tab in (("one", "one.tf"), ("one.ss01", "one.tf.ss01")):
        if prop not in glyf or tab not in glyf:
            continue
        dx = round(stem_center(gs, tab, cap * 0.5) - stem_center(gs, prop, cap * 0.5))
        new = copy.deepcopy(glyf[prop])
        if new.isComposite():
            for comp in new.components:
                comp.x += dx
        else:
            coords = new.coordinates
            for i in range(len(coords)):
                coords[i] = (coords[i][0] + dx, coords[i][1])
        new.recalcBounds(glyf)
        glyf[tab] = new
        hmtx[tab] = (hmtx[tab][0], new.xMin)


TABULAR_EM = 0.600       # tabular figure width (Inter's own is 0.647 em)
TABULAR_CONDENSE = 0.92  # horizontal scale of the figure outlines


def stem_width_at(glyph_set, name, y):
    """Width of the leftmost dark run of a glyph at height y."""
    rec = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(rec)
    xs, prev, start = [], None, None
    for op, args in rec.value:
        if op == "moveTo":
            start = prev = args[0]
            continue
        pts = [p for p in args if p is not None] if op != "closePath" else [start]
        for pt in pts:
            (x0, y0), (x1, y1) = prev, pt
            if (y0 - y) * (y1 - y) < 0:
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            prev = pt
    xs.sort()
    return xs[1] - xs[0]


def heavier_for_condense(inter_vf, wght, condense):
    """Inter wght whose stems, scaled by `condense`, are as thick as at `wght`."""
    font = TTFont(inter_vf)
    y = font["OS/2"].sCapHeight / 2
    stem = lambda w: stem_width_at(font.getGlyphSet(location={"wght": w}), "one", y)
    target = stem(wght) / condense
    lo, hi = wght, font["fvar"].axes[0].maxValue
    if stem(hi) <= target:
        return hi
    for _ in range(25):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if stem(mid) < target else (lo, mid)
    return round((lo + hi) / 2, 1)


def narrow_tabular_figures(latin, inter_vf, inter_w):
    """Inter's tabular figures are 0.647 em wide, which spreads dates and prices out.
    Rebuild every glyph that shares that width (figures, tabular operators) from a
    heavier instance, condensed horizontally and centred in TABULAR_EM. The heavier
    source cancels the thinning of vertical stems; spacing tightens only a little."""
    hmtx, glyf = latin["hmtx"], latin["glyf"]
    upm = latin["head"].unitsPerEm
    old_adv = hmtx["zero.tf"][0]
    new_adv = round(TABULAR_EM * upm)
    group = [g for g in latin.getGlyphOrder() if ".tf" in g and hmtx[g][0] == old_adv]
    heavy_w = heavier_for_condense(inter_vf, inter_w, TABULAR_CONDENSE)
    heavy = instance(inter_vf, heavy_w)
    footless_tabular_one(heavy)
    heavy_gs = heavy.getGlyphSet()
    c = TABULAR_CONDENSE
    for name in group:
        rec = DecomposingRecordingPen(heavy_gs)      # composites (two.tf -> two) are
        heavy_gs[name].draw(rec)                     # decomposed: `two` stays untouched
        pen = TTGlyphPen(None)
        rec.replay(TransformPen(pen, (c, 0, 0, 1, new_adv / 2 - old_adv / 2 * c, 0)))
        g = pen.glyph()
        g.recalcBounds(glyf)
        glyf[name] = g
        hmtx[name] = (new_adv, g.xMin if g.numberOfContours else 0)
    return heavy_w, len(group)


def build(cjk_vf, inter_vf, cjk_w, inter_w, style, out, region="SC", weight_class=None,
          source_face=False):
    cjk_inst_w = cjk_w if source_face else cjk_face.compensated_wght(TTFont(cjk_vf), cjk_w)
    print(f"[{style}] instancing CJK at {cjk_inst_w} (nominal {cjk_w}), Inter at {inter_w}",
          file=sys.stderr)
    cjk = instance(cjk_vf, cjk_inst_w)
    if not source_face:
        n = cjk_face.tighten(cjk)
        print(f"[{style}] tightened {n} CJK glyphs to {cjk_face.SX:.1%} x {cjk_face.SY:.1%}, "
              f"{cjk_face.DY:+d} units", file=sys.stderr)
    latin = instance(inter_vf, inter_w)
    footless_tabular_one(latin)
    heavy_w, n = narrow_tabular_figures(latin, inter_vf, inter_w)
    print(f"[{style}] {n} tabular glyphs narrowed to {TABULAR_EM} em "
          f"(outlines from Inter {heavy_w}, condensed {TABULAR_CONDENSE:.0%})", file=sys.stderr)
    scale_upem(latin, cjk["head"].unitsPerEm)

    take, kept = pick_latin_codepoints(cjk, latin)
    print(f"[{style}] {len(take)} code points from Inter; kept CJK full-width forms for: "
          + " ".join(chr(c) for c in kept if c > 0x7F), file=sys.stderr)

    latin_cmap = latin.getBestCmap()
    context_alts = {cp: latin_cmap[cp] for cp in LATIN_CONTEXT if cp in kept and cp in latin_cmap}
    unshare_cjk_glyphs(cjk)
    cjk_unicodes = set(cjk.getBestCmap()) - take
    subset_font(cjk, cjk_unicodes)
    subset_font(latin, take, glyphs=context_alts.values())
    for table in latin["cmap"].tables:      # unencoded: reached only through `locl`, and
        for cp in context_alts:             # no cmap clash for the merger to "fix" itself
            table.cmap.pop(cp, None)
    add_vertical_metrics(latin, cjk)
    latin["head"].recalcBBoxes = True
    latin_gs = latin.getGlyphSet()
    latin_ymax, latin_ymin = 0, 0
    for g in latin.getGlyphOrder():
        p = BoundsPen(latin_gs)
        latin_gs[g].draw(p)
        if p.bounds:
            latin_ymax, latin_ymin = max(latin_ymax, p.bounds[3]), min(latin_ymin, p.bounds[1])
    latin_ymax, latin_ymin = int(round(latin_ymax)), int(round(latin_ymin))
    print(f"[{style}] Latin vertical extent {latin_ymin}..{latin_ymax}", file=sys.stderr)

    metrics = {
        "hhea": {k: getattr(cjk["hhea"], k) for k in ("ascent", "descent", "lineGap")},
        "OS/2": {k: getattr(cjk["OS/2"], k) for k in (
            "sTypoAscender", "sTypoDescender", "sTypoLineGap", "usWinAscent", "usWinDescent",
            "sxHeight", "sCapHeight")},
    }
    base = cjk["BASE"] if "BASE" in cjk else None

    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, "cjk.ttf"), os.path.join(tmp, "latin.ttf")
        cjk.save(a)
        latin.save(b)
        merged = Merger().merge([a, b])
    # Merger concatenates glyph orders (renaming duplicates), so Inter's glyph i is
    # merged glyph len(cjk) + i
    offset, latin_order = len(cjk.getGlyphOrder()), latin.getGlyphOrder()
    merged_order, merged_cmap = merged.getGlyphOrder(), merged.getBestCmap()
    pairs = [(merged_cmap[cp], merged_order[offset + latin_order.index(g)])
             for cp, g in context_alts.items()]
    n = add_latin_context_punctuation(merged, pairs)
    print(f"[{style}] Latin-context punctuation for {len(pairs)} code points in {n} LangSys",
          file=sys.stderr)

    for tag, vals in metrics.items():
        for k, v in vals.items():
            setattr(merged[tag], k, v)
    # Latin x-height/cap height are Inter's now
    os2 = merged["OS/2"]
    gs = merged.getGlyphSet()
    cmap = merged.getBestCmap()
    for attr, ch in (("sxHeight", "x"), ("sCapHeight", "H")):
        p = BoundsPen(gs)
        gs[cmap[ord(ch)]].draw(p)
        setattr(os2, attr, int(round(p.bounds[3])))
    # Windows clips outside the win metrics (see WIN_ASCENT)
    if latin_ymax > WIN_ASCENT or -latin_ymin > WIN_DESCENT:
        raise SystemExit(f"Latin extent {latin_ymin}..{latin_ymax} exceeds the win metrics")
    os2.usWinAscent, os2.usWinDescent = WIN_ASCENT, WIN_DESCENT
    if base is not None and "BASE" not in merged:
        merged["BASE"] = base

    finish_os2_and_tables(merged, region)
    set_names(merged, region, style, weight_class or round(cjk_w))
    merged["post"].formatType = 2.0
    merged.save(out)
    print(f"[{style}] wrote {out}: {len(merged.getGlyphOrder())} glyphs", file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cjk_vf")
    ap.add_argument("inter_vf")
    ap.add_argument("cjk_wght", type=float)
    ap.add_argument("inter_wght", type=float)
    ap.add_argument("style")
    ap.add_argument("out")
    ap.add_argument("--region", default="SC")
    ap.add_argument("--weight-class", type=int)
    ap.add_argument("--source-face", action="store_true",
                    help="keep Source Han's original (larger) CJK face")
    a = ap.parse_args()
    build(a.cjk_vf, a.inter_vf, a.cjk_wght, a.inter_wght, a.style, a.out, a.region, a.weight_class,
          a.source_face)
