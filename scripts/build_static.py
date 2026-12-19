"""Build one static weight of ProtoSans: baked Inter Latin + Noto Sans CJK (Source Han Sans).

Steps
  1. instance both variable fonts at matched weights (see match_weights.py)
  2. scale Inter from 2048 to 1000 units per em
  3. Latin/Greek/Cyrillic/etc. come from Inter, except code points the CJK font
     draws full-width (CJK punctuation, arrows, ...), which stay CJK
  4. merge, then restore the CJK font's vertical metrics and write new names

Usage:
  python3 -I build_static.py CJK-VF.ttf Inter-baked-VF.ttf CJK_WGHT INTER_WGHT STYLE OUT.ttf [--region SC]
"""
import argparse
import os
import sys
import tempfile
import unicodedata

from fontTools import subset
from fontTools.merge import Merger
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib import instancer

FAMILY = "ProtoSans"          # placeholder code name until the real name is chosen
VERSION = 0.1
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
        if g is not None and cjk_hmtx[g][0] >= FULL_WIDTH and not is_letter and cp not in ALWAYS_LATIN:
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


def set_names(font, region, style, weight_class):
    family = f"{FAMILY} {region}"
    ribbi = style in ("Regular", "Bold")
    name = font["name"]
    keep = {}
    copyright_text = ("Copyright 2016 The Inter Project Authors (https://github.com/rsms/inter). "
                      "(c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.")
    keep[0] = copyright_text
    keep[1] = family if ribbi else f"{family} {style}"
    keep[2] = style if ribbi else "Regular"
    keep[3] = f"{VERSION:.3f};NONE;{FAMILY}{region}-{style}"
    keep[4] = f"{family} {style}"
    keep[5] = f"Version {VERSION:.3f}; M0 prototype"
    keep[6] = f"{FAMILY}{region}-{style}"
    keep[13] = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
                "This license is available with a FAQ at: https://openfontlicense.org")
    keep[14] = "https://openfontlicense.org"
    if not ribbi:
        keep[16] = family
        keep[17] = style
    name.names = []
    for nid, text in keep.items():
        name.setName(text, nid, 3, 1, 0x409)
        name.setName(text, nid, 1, 0, 0)
    os2 = font["OS/2"]
    os2.usWeightClass = weight_class
    os2.achVendID = "NONE"
    os2.fsSelection &= ~0b1100001            # clear ITALIC, BOLD, REGULAR
    os2.fsSelection |= (1 << 5) if style == "Bold" else (1 << 6) if style == "Regular" else 0
    font["head"].macStyle = 1 if style == "Bold" else 0
    font["head"].fontRevision = VERSION
    font["post"].formatType = 2.0


def build(cjk_vf, inter_vf, cjk_w, inter_w, style, out, region="SC", weight_class=None):
    print(f"[{style}] instancing CJK at {cjk_w}, Inter at {inter_w}", file=sys.stderr)
    cjk = instance(cjk_vf, cjk_w)
    latin = instance(inter_vf, inter_w)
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
    a = ap.parse_args()
    build(a.cjk_vf, a.inter_vf, a.cjk_wght, a.inter_wght, a.style, a.out, a.region, a.weight_class)
