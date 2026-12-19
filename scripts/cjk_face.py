"""Tighter CJK face: shrink ideographs, kana and hangul inside their em box.

Source Han Sans draws a large face (the average ideograph's bounding box is about
905 x 915 of the 1000-unit em). Measured over 500 common characters, the rounded
font the project owner used before kept the same skeletons but narrowed them to
96.5 %, shortened them to 97.2 % and set them 20 units lower; side by side it
reads crisper, with more air between characters. A per-glyph, size-dependent
scale fitted the reference no better than this uniform one.

Stroke thickness is kept: each weight is instanced a little heavier, so that
after the horizontal shrink its vertical stems are as thick as before. The Latin
weight match (match_weights.py) therefore stays valid.

Punctuation, box drawing, circled numbers and other symbols are not touched: they
keep Source Han's positions in the em box and box drawing must still connect.
"""
from fontTools.pens.boundsPen import BoundsPen

SX, SY, DY = 0.965, 0.972, -20      # horizontal scale, vertical scale, vertical shift
CX, CY = 500, 380                   # centre of the ideographic em box (-120 .. 880)

RANGES = [
    (0x1100, 0x11FF),   # Hangul Jamo
    (0x2E80, 0x2FDF),   # CJK radicals, Kangxi radicals
    (0x3005, 0x3007),   # 々 〆 〇
    (0x3021, 0x3029),   # Hangzhou numerals
    (0x3038, 0x303B),
    (0x3040, 0x30FF),   # Hiragana, Katakana
    (0x3100, 0x312F),   # Bopomofo
    (0x3130, 0x318F),   # Hangul compatibility jamo
    (0x31A0, 0x31BF),   # Bopomofo extended
    (0x31C0, 0x31FF),   # CJK strokes, Katakana phonetic extensions
    (0x3400, 0x4DBF),   # Ext A
    (0x4E00, 0x9FFF),   # Unified ideographs
    (0xAC00, 0xD7AF),   # Hangul syllables
    (0xF900, 0xFAFF),   # Compatibility ideographs
    (0x20000, 0x3FFFF), # Ext B and later, compatibility supplement
]


def in_ranges(cp):
    return any(lo <= cp <= hi for lo, hi in RANGES)


def _single_like_maps(gsub):
    """Yield (input glyph -> output glyphs) from single, multiple and alternate lookups."""
    for lookup in gsub.table.LookupList.Lookup:
        for st in lookup.SubTable:
            if lookup.LookupType == 7:
                st = st.ExtSubTable
            mapping = getattr(st, "mapping", None)          # type 1 (single), 2 (multiple)
            if mapping:
                for k, v in mapping.items():
                    yield k, v if isinstance(v, list) else [v]
            alts = getattr(st, "alternates", None)          # type 3 (alternate)
            if alts:
                for k, v in alts.items():
                    yield k, v


def face_glyphs(font):
    """Glyphs to transform: those mapped from RANGES, plus their GSUB alternates
    (vertical kana, regional variants), minus anything other code points map to."""
    cmap = font.getBestCmap()
    keep = {g for cp, g in cmap.items() if in_ranges(cp)}
    other = {g for cp, g in cmap.items() if not in_ranges(cp)}
    if "GSUB" in font:
        pairs = list(_single_like_maps(font["GSUB"]))
        while True:
            new = {o for k, outs in pairs if k in keep for o in outs} - keep - other
            if not new:
                break
            keep |= new
    return keep - other


def stem_width(font, wght):
    """Width of 丨 (a plain vertical stroke) at this wght of a variable CJK font."""
    gs = font.getGlyphSet(location={"wght": wght})
    p = BoundsPen(gs)
    gs[font.getBestCmap()[0x4E28]].draw(p)
    return p.bounds[2] - p.bounds[0]


def compensated_wght(cjk_vf, wght):
    """The wght whose 丨, once scaled by SX, is as thick as 丨 at `wght`."""
    lo_w, hi_w = cjk_vf["fvar"].axes[0].minValue, cjk_vf["fvar"].axes[0].maxValue
    target = stem_width(cjk_vf, wght) / SX
    lo, hi = wght, hi_w
    if stem_width(cjk_vf, hi) <= target:
        return hi
    for _ in range(25):
        mid = (lo + hi) / 2
        if stem_width(cjk_vf, mid) < target:
            lo = mid
        else:
            hi = mid
    return max(lo_w, round((lo + hi) / 2, 1))


def _tx(x):
    return CX + (x - CX) * SX


def _ty(y):
    return CY + (y - CY) * SY + DY


def tighten(font):
    """Apply the transform to face_glyphs(font) in place (TrueType outlines)."""
    names = face_glyphs(font)
    glyf, hmtx = font["glyf"], font["hmtx"]
    vmtx = font["vmtx"] if "vmtx" in font else None
    done = 0
    for name in names:
        g = glyf[name]
        if g.numberOfContours == 0:
            continue
        y_max_before = g.yMax
        if g.isComposite():
            # composite = components + offsets: components are transformed on their own
            # only if they are in `names`; scale the offsets so the parts stay together
            for comp in g.components:
                comp.x, comp.y = round(comp.x * SX), round(comp.y * SY)
        else:
            g.coordinates = type(g.coordinates)(
                [(round(_tx(x)), round(_ty(y))) for x, y in g.coordinates])
        g.recalcBounds(glyf)
        hmtx[name] = (hmtx[name][0], g.xMin)
        if vmtx is not None and name in vmtx.metrics:
            adv, tsb = vmtx[name]
            vmtx[name] = (adv, tsb + (y_max_before - g.yMax))   # vertical origin stays put
        done += 1
    if "BASE" in font:
        _update_base(font["BASE"].table)
    return done


def _update_base(base):
    """Ideographic character face bounds (icfb / icft) follow the transform."""
    for axis, conv in ((base.HorizAxis, _ty), (base.VertAxis, _tx)):
        if axis is None or axis.BaseTagList is None:
            continue
        tags = axis.BaseTagList.BaselineTag
        for rec in axis.BaseScriptList.BaseScriptRecord:
            values = rec.BaseScript.BaseValues
            if values is None:
                continue
            for tag, coord in zip(tags, values.BaseCoord):
                if tag in ("icfb", "icft"):
                    coord.Coordinate = round(conv(coord.Coordinate))
