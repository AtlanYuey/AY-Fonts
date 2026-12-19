"""Check that rounding neither fills a counter (enclosed white area) nor opens a new one:
compare each gothic glyph with the rounded glyph made from it.

    python3 -I check_counters.py GOTHIC.ttf ROUNDED.ttf [--px 300] [--min-area 400] [--chars ...]

Both are rasterised at --px pixels per em. A gothic counter of at least --min-area square
units (default 400, a 20 x 20 square) counts as filled when more than three quarters of it
is ink in the rounded glyph; inner fillets make small counters smaller, which is expected,
and a counter closed only by two strokes touching at a point is opened by rounding those
corners, which is expected too. A rounded counter of that size inside gothic ink counts as
new. Smaller pinholes where strokes cross or nearly touch are ignored.
"""
import argparse
import sys

import numpy as np
from fontTools.pens.freetypePen import FreeTypePen
from fontTools.ttLib import TTFont
from scipy import ndimage


def enclosed(glyph_set, name, px):
    """Ink mask and labelled enclosed white areas (0 = ink or open to the outside)."""
    pen = FreeTypePen(glyph_set)
    glyph_set[name].draw(pen)
    s = px / 1000
    ink = pen.array(width=int(1.3 * px), height=int(1.5 * px),
                    transform=(s, 0, 0, s, 0.15 * px, 0.35 * px), contain=False) > 0.5
    labels, n = ndimage.label(~ink)
    for edge in (labels[0], labels[-1], labels[:, 0], labels[:, -1]):
        for i in np.unique(edge):
            labels[labels == i] = 0
    return ink, labels


def compare(labels, other_ink, min_px):
    """Counters (at least min_px) that are mostly ink in the other glyph."""
    out = 0
    for i in np.unique(labels[labels > 0]):
        m = labels == i
        size = m.sum()
        if size >= min_px and (other_ink & m).sum() > 0.75 * size:
            out += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gothic")
    ap.add_argument("rounded")
    ap.add_argument("--px", type=int, default=300)
    ap.add_argument("--min-area", type=float, default=400)
    ap.add_argument("--chars", help="only these characters")
    a = ap.parse_args()
    g, r = TTFont(a.gothic, lazy=True), TTFont(a.rounded, lazy=True)
    ggs, rgs = g.getGlyphSet(), r.getGlyphSet()
    rev = {}
    for cp, name in g.getBestCmap().items():
        rev.setdefault(name, cp)
    names = [n for n in g.getGlyphOrder() if n in rev and (not a.chars or chr(rev[n]) in a.chars)]
    min_px = a.min_area * (a.px / 1000) ** 2
    bad = []
    for name in names:
        (ig, lg), (ir, lr) = enclosed(ggs, name, a.px), enclosed(rgs, name, a.px)
        filled, opened = compare(lg, ir, min_px), compare(lr, ig, min_px)
        if filled or opened:
            bad.append((chr(rev[name]), filled, opened))
    print(f"{len(names)} glyphs, {len(bad)} with a filled or new counter")
    for ch, f_, o_ in bad[:60]:
        print(f"  {ch} U+{ord(ch):04X}: {f_} filled, {o_} new")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
