"""Match Inter's weight axis to the CJK font by stroke thickness, not by weight name.

Yardstick: the Latin that Adobe drew into Source Han Sans / Noto Sans CJK was
weight-matched to its CJK by the original designers. We measure that Latin's
stems at each CJK weight, then find the Inter wght whose stems (scaled to the
same em) are equally thick.

Stems measured: vertical stem of 'I' and of 'n' (left stem), averaged.

Usage: python3 -I match_weights.py NotoSansSC-VF.ttf Inter-baked-VF.ttf
Prints a JSON mapping {cjk_wght: inter_wght}.
"""
import json
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

CJK_WEIGHTS = [100, 200, 300, 350, 400, 500, 600, 700, 800, 900]


def glyph_bounds(gs, name):
    p = BoundsPen(gs)
    gs[name].draw(p)
    return p.bounds


def stem_at_height(gs, name, y):
    """Width of the leftmost dark run of the glyph at height y (simple scanline)."""
    rec = DecomposingRecordingPen(gs)
    gs[name].draw(rec)
    xs = []
    pts_prev = None
    # flatten curves coarsely: collect line segments between consecutive points
    segs = []
    for op, args in rec.value:
        if op == "moveTo":
            start = pts_prev = args[0]
        elif op in ("lineTo", "qCurveTo", "curveTo"):
            for pt in args:
                if pt is None:
                    continue
                segs.append((pts_prev, pt))
                pts_prev = pt
        elif op == "closePath":
            segs.append((pts_prev, start))
    for (x0, y0), (x1, y1) in segs:
        if (y0 - y) * (y1 - y) < 0:
            xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    xs.sort()
    return xs[1] - xs[0] if len(xs) >= 2 else None


def stems(font, wght, upm_scale):
    gs = font.getGlyphSet(location={"wght": wght})
    cmap = font.getBestCmap()
    b = glyph_bounds(gs, cmap[ord("I")])
    stem_I = b[2] - b[0]
    stem_n = stem_at_height(gs, cmap[ord("n")], 200 / upm_scale)
    return (stem_I + stem_n) / 2 * upm_scale


def inter_wght_for(target, inter, scale):
    lo, hi = 100.0, 900.0
    if target <= stems(inter, lo, scale):
        return lo
    if target >= stems(inter, hi, scale):
        return hi
    for _ in range(30):
        mid = (lo + hi) / 2
        if stems(inter, mid, scale) < target:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2)


def main(cjk_path, inter_path):
    cjk, inter = TTFont(cjk_path), TTFont(inter_path)
    s_cjk = 1000 / cjk["head"].unitsPerEm
    s_int = 1000 / inter["head"].unitsPerEm
    result = {}
    for w in CJK_WEIGHTS:
        target = stems(cjk, w, s_cjk)
        iw = inter_wght_for(target, inter, s_int)
        result[w] = iw
        print(f"CJK wght {w:3d}: Latin stem {target:6.1f}/1000 em -> Inter wght {iw}"
              f" (Inter at same nominal weight: {stems(inter, w, s_int):6.1f})", file=sys.stderr)
    print(json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
