"""Make a rounded (圆体) test font from a ProtoSans static font.

The rounded style keeps the gothic skeleton (黑体为底) and only softens corners:
  * convex corners get a tangent length of ROUND_RATIO x the vertical stem of 丨;
    on a short edge (a stroke end) the two corners meet halfway, which gives a
    semicircular stroke end; each corner is a true circular arc drawn as two
    quadratic segments
  * concave corners (stroke joins) get a small fillet, INNER_RATIO x R
Overlaps are removed first so stroke joins become real corners and hidden
stroke ends inside other strokes disappear instead of leaving notches.

M0 prototype: works on a subset of characters, static fonts only. Point
compatibility between weights (needed for the variable rounded font) is an M3 task.

Usage: python3 -I round_corners.py IN.ttf OUT.ttf "characters to keep"
"""
import math
import sys

from fontTools import subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps

ROUND_RATIO = 1.0
INNER_RATIO = 0.15
CORNER_DEG = 28          # tangent turn above this counts as a corner


def decompose_all(font):
    glyf = font["glyf"]
    gs = font.getGlyphSet()
    for name in font.getGlyphOrder():
        if glyf[name].isComposite():
            rec = DecomposingRecordingPen(gs)
            gs[name].draw(rec)
            pen = TTGlyphPen(None)
            rec.replay(pen)
            glyf[name] = pen.glyph()


def contours_of(glyph, glyf):
    coords, ends, flags = glyph.getCoordinates(glyf)
    out, start = [], 0
    for end in ends:
        out.append([(coords[i][0], coords[i][1], bool(flags[i] & 1)) for i in range(start, end + 1)])
        start = end + 1
    return out


def unit(dx, dy):
    d = math.hypot(dx, dy)
    return (dx / d, dy / d, d) if d else (0.0, 0.0, 0.0)


def signed_area(pts):
    """Shoelace area: positive for counter-clockwise contours."""
    return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) / 2


def round_contour(pts, radius, ink_right=True):
    """Round the corners of one closed TrueType contour.

    Convex/concave is judged from the ink's side, not the contour's own winding:
    with TrueType direction (outer contours clockwise, counters anticlockwise)
    the ink is always to the right of travel, so a right turn is a convex corner
    for outer contours and counters alike.
    """
    n = len(pts)
    if n < 3:
        return pts
    out = []
    for i, (x, y, on) in enumerate(pts):
        if not on:
            out.append((x, y, on))
            continue
        px, py, pon = pts[i - 1]
        nx, ny, non = pts[(i + 1) % n]
        ux_in, uy_in, d_in = unit(x - px, y - py)
        ux_out, uy_out, d_out = unit(nx - x, ny - y)
        if not d_in or not d_out:
            out.append((x, y, on))
            continue
        turn = math.degrees(math.acos(max(-1.0, min(1.0, ux_in * ux_out + uy_in * uy_out))))
        if turn < CORNER_DEG:
            out.append((x, y, on))
            continue
        cross = ux_in * uy_out - uy_in * ux_out
        convex = (cross < 0) == ink_right
        r = radius if convex else radius * INNER_RATIO
        # along a straight edge use at most half of it (two corners share the edge);
        # along a curve stay within a third of the handle so the curve keeps its shape
        r = min(r, d_in * (0.5 if pon else 0.33), d_out * (0.5 if non else 0.33))
        if r < 2:
            out.append((x, y, on))
            continue
        # circular arc tangent to both edges at distance r from the corner,
        # as two quadratic segments (implied on-curve point at the arc midpoint)
        phi = math.radians(turn)
        rho = r / math.tan(phi / 2)
        h = rho * math.tan(phi / 4)
        ax, ay = x - ux_in * r, y - uy_in * r
        bx, by = x + ux_out * r, y + uy_out * r
        out.extend([(ax, ay, True), (ax + ux_in * h, ay + uy_in * h, False),
                    (bx - ux_out * h, by - uy_out * h, False), (bx, by, True)])
    return out


def draw_contours(contours):
    pen = TTGlyphPen(None)
    for pts in contours:
        if not pts:
            continue
        # start at an on-curve point
        k = next((i for i, p in enumerate(pts) if p[2]), None)
        if k is None:
            continue
        pts = pts[k:] + pts[:k]
        pen.moveTo(pts[0][:2])
        buf = []
        for x, y, on in pts[1:] + [pts[0]]:
            if on:
                if buf:
                    pen.qCurveTo(*buf, (x, y))
                    buf = []
                else:
                    pen.lineTo((x, y))
            else:
                buf.append((x, y))
        pen.closePath()
    return pen.glyph()


def stem_of(font, char):
    gs = font.getGlyphSet()
    p = BoundsPen(gs)
    gs[font.getBestCmap()[ord(char)]].draw(p)
    return p.bounds[2] - p.bounds[0]


def main(src, dst, chars):
    font = TTFont(src)
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.glyph_names = True
    opts.notdef_outline = True
    s = subset.Subsetter(opts)
    s.populate(text=chars + "丨")
    s.subset(font)

    radius = ROUND_RATIO * stem_of(font, "丨")
    decompose_all(font)
    removeOverlaps(font)
    glyf, hmtx = font["glyf"], font["hmtx"]
    for name in font.getGlyphOrder():
        g = glyf[name]
        if g.numberOfContours <= 0:
            continue
        contours = contours_of(g, glyf)
        # TrueType direction puts the largest (outer) contour clockwise; if a glyph
        # comes the other way round, the ink is on the left of travel instead
        ink_right = signed_area(max(contours, key=lambda c: abs(signed_area(c)))) < 0
        new = draw_contours([round_contour(c, radius, ink_right) for c in contours])
        new.recalcBounds(glyf)
        glyf[name] = new
        hmtx[name] = (hmtx[name][0], new.xMin)

    name = font["name"]
    for rec in name.names:
        t = rec.toUnicode()
        if rec.nameID in (1, 3, 4, 6, 16):
            t = t.replace("ProtoSans SC", "ProtoSans Rounded SC Test").replace("ProtoSansSC", "ProtoSansRoundedSCTest")
            rec.string = t
    font.save(dst)
    print(f"wrote {dst}: radius {radius:.0f} units, {len(font.getGlyphOrder())} glyphs")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
