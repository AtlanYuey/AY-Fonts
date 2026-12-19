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
from naming import set_names  # noqa: E402

FULL_WIDTH = 1000


def instance(path, wght):
    font = TTFont(path)
    return instancer.instantiateVariableFont(font, {"wght": wght}, updateFontNames=False)


# Always drawn by Inter even where the CJK font has a full-width form: they sit
# next to (tabular) digits in sizes, scores and formulas, e.g. 1920×1080, ±5, ≤ 3.
ALWAYS_LATIN = {0x00B1, 0x00D7, 0x00F7, 0x2212, 0x2248, 0x2260, 0x2264, 0x2265}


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


def subset_font(font, unicodes):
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
    s.populate(unicodes=unicodes)
    s.subset(font)
    return font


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

    cjk_unicodes = set(cjk.getBestCmap()) - take
    subset_font(cjk, cjk_unicodes)
    subset_font(latin, take)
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
    # Windows clips outside the win metrics: widen them only as far as the Latin
    # needs (the CJK font's own win metrics deliberately ignore a few tall glyphs,
    # and widening to head.yMax would nearly triple the line height in GDI apps).
    os2.usWinAscent = max(os2.usWinAscent, latin_ymax)
    os2.usWinDescent = max(os2.usWinDescent, -latin_ymin)
    if base is not None and "BASE" not in merged:
        merged["BASE"] = base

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
