"""Build AtlanYuey-Sans Rounded from a static AtlanYuey-Sans font (黑体为底的圆体).

The rounded style keeps the gothic skeleton and only softens corners. Its rules
come from two references:
  * the owner's earlier font (measured, outlines not used): semicircular stroke
    ends, outer corners about half a stroke width, inner corners nearly sharp;
  * Resource Han Rounded by Cyano Hao (MIT code, OFL fonts), whose method this is
    an independent Python re-implementation of, for TrueType outlines:
      - every contour is rounded on its own and overlaps are kept, so a stroke end
        hidden inside another stroke stays hidden and every weight keeps the same
        point structure (needed for the variable font later);
      - the rounding grows with the turning angle, r = R90 * (1 - cos θ): right
        angles get R90, sharp tips more, gentle bends almost nothing;
      - inner (concave) corners get a tiny fixed fillet;
      - a 横 of a 横折 that stops short inside the 竖 is first extended to the
        竖's outer edge, so the outer corner rounds cleanly.

R90 = END_RATIO x the vertical stem of 丨, so the two corners of a stroke end
meet halfway and the end becomes a semicircle.

Usage: python3 -I round_corners.py IN.ttf OUT.ttf REGION STYLE [--chars "subset"]
"""
import argparse
import math
import os
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from naming import set_names  # noqa: E402

END_RATIO = 0.5       # R90 / stem: 0.5 makes stroke ends semicircles
INNER_RATIO = 0.08    # inner fillet / stem
ANGLE_CAP = 1.6       # cap on (1 - cos θ) so sharp tips are not cut back too far
MIN_TURN = math.radians(6)
SKIP_RANGES = [(0x2500, 0x259F)]   # box drawing and block elements must stay square to connect


# ---------------------------------------------------------------- geometry helpers

def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def mul(a, k):
    return (a[0] * k, a[1] * k)


def length(v):
    return math.hypot(v[0], v[1])


def unit(v):
    d = length(v)
    return (v[0] / d, v[1] / d) if d else (0.0, 0.0)


def quad_point(p0, c, p1, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1])


def quad_tangent(p0, c, p1, t):
    return (2 * (1 - t) * (c[0] - p0[0]) + 2 * t * (p1[0] - c[0]), 2 * (1 - t) * (c[1] - p0[1]) + 2 * t * (p1[1] - c[1]))


class Seg:
    """Line (ctrl None) or quadratic from p0 to p1."""

    def __init__(self, p0, ctrl, p1):
        self.p0, self.ctrl, self.p1 = p0, ctrl, p1

    def point(self, t):
        if self.ctrl is None:
            return (self.p0[0] + (self.p1[0] - self.p0[0]) * t, self.p0[1] + (self.p1[1] - self.p0[1]) * t)
        return quad_point(self.p0, self.ctrl, self.p1, t)

    def tangent(self, t):
        if self.ctrl is None:
            return unit(sub(self.p1, self.p0))
        d = quad_tangent(self.p0, self.ctrl, self.p1, t)
        if length(d) < 1e-9:   # control on an end point
            d = sub(self.p1, self.p0)
        return unit(d)

    def t_at_distance(self, dist, from_end=False):
        """Parameter whose point lies `dist` (straight-line) from p0, or from p1."""
        if dist <= 0:
            return 1.0 if from_end else 0.0
        if self.ctrl is None:
            t = min(1.0, dist / max(length(sub(self.p1, self.p0)), 1e-9))
            return 1 - t if from_end else t
        base = self.p1 if from_end else self.p0
        lo, hi = 0.0, 1.0
        if length(sub(self.point(0.0 if from_end else 1.0), base)) <= dist:
            return 0.0 if from_end else 1.0
        for _ in range(30):
            mid = (lo + hi) / 2
            t = 1 - mid if from_end else mid
            if length(sub(self.point(t), base)) < dist:
                lo = mid
            else:
                hi = mid
        mid = (lo + hi) / 2
        return 1 - mid if from_end else mid

    def sub_control(self, t1, t2):
        """Control point of the piece between t1 and t2 (blossom of the quadratic)."""
        p0, c, p1 = self.p0, self.ctrl, self.p1
        a, b = (1 - t1) * (1 - t2), (1 - t1) * t2 + t1 * (1 - t2)
        d = t1 * t2
        return (a * p0[0] + b * c[0] + d * p1[0], a * p0[1] + b * c[1] + d * p1[1])


def to_segments(pts):
    """TrueType contour [(x, y, on)] -> list of Seg, implied on-curve points made explicit."""
    full = []
    n = len(pts)
    for i in range(n):
        full.append(pts[i])
        nxt = pts[(i + 1) % n]
        if not pts[i][2] and not nxt[2]:
            full.append(((pts[i][0] + nxt[0]) / 2, (pts[i][1] + nxt[1]) / 2, True))
    k = next((i for i, p in enumerate(full) if p[2]), None)
    if k is None:
        return []
    full = full[k:] + full[:k]
    segs, i, n = [], 0, len(full)
    while i < n:
        p0 = full[i][:2]
        nxt = full[(i + 1) % n]
        if nxt[2]:
            segs.append(Seg(p0, None, nxt[:2]))
            i += 1
        else:
            segs.append(Seg(p0, nxt[:2], full[(i + 2) % n][:2]))
            i += 2
    return segs


def signed_area(pts):
    return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) / 2


# ---------------------------------------------------------------- 横折: extend short 横

def extend_short_strokes(contours, stem):
    """A 横 whose right end stops inside the top of a 竖 (same top line) is pushed to
    the 竖's right edge, so the outer corner of the 横折 is one clean corner."""
    ends, tops = [], []
    for ci, pts in enumerate(contours):
        n = len(pts)
        if n < 4:
            continue
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            prev, nxt = pts[i - 1], pts[(i + 2) % n]
            if not (p[2] and q[2] and prev[2] and nxt[2]):
                continue
            if (abs(p[0] - q[0]) <= 1 and 0.3 * stem <= abs(p[1] - q[1]) <= 1.4 * stem
                    and abs(prev[1] - p[1]) <= 1 and abs(nxt[1] - q[1]) <= 1
                    and prev[0] < p[0] - 1 and nxt[0] < q[0] - 1):
                ends.append((ci, i, (i + 1) % n, p[0], max(p[1], q[1])))
            if (abs(p[1] - q[1]) <= 1 and 0.3 * stem <= abs(p[0] - q[0]) <= 1.6 * stem
                    and abs(prev[0] - p[0]) <= 1 and abs(nxt[0] - q[0]) <= 1
                    and prev[1] < p[1] - 1 and nxt[1] < q[1] - 1):
                tops.append((ci, min(p[0], q[0]), max(p[0], q[0]), p[1]))
    changed = 0
    for ci, i, j, x, ytop in ends:
        for cj, xl, xr, yt in tops:
            if cj != ci and abs(yt - ytop) <= 1 and xl < x < xr:
                pts = contours[ci]
                pts[i] = (xr, pts[i][1], True)
                pts[j] = (xr, pts[j][1], True)
                changed += 1
                break
    return changed


# ---------------------------------------------------------------- rounding

def round_contour(pts, r90, r_in, ink_right):
    segs = to_segments(pts)
    n = len(segs)
    if n < 2:
        return pts
    # radius wanted at each vertex j (start of segs[j], end of segs[j-1])
    radius = []
    for j in range(n):
        d_in, d_out = segs[j - 1].tangent(1.0), segs[j].tangent(0.0)
        cos_t = max(-1.0, min(1.0, d_in[0] * d_out[0] + d_in[1] * d_out[1]))
        theta = math.acos(cos_t)
        if theta < MIN_TURN:
            radius.append(0.0)
            continue
        cross = d_in[0] * d_out[1] - d_in[1] * d_out[0]
        convex = (cross < 0) == ink_right
        radius.append(r90 * min(1 - cos_t, ANGLE_CAP) if convex else r_in)
    # how much of each segment the fillets at its two ends take
    cuts = []
    for j, s in enumerate(segs):
        t1 = s.t_at_distance(radius[j])
        t2 = s.t_at_distance(radius[(j + 1) % n], from_end=True)
        if t1 > t2:                  # both fillets do not fit: share the segment in proportion
            t1 = t2 = t1 / (t1 + (1 - t2))
        cuts.append((t1, t2))

    out = []
    for j, s in enumerate(segs):
        prev, (pt1, pt2) = segs[j - 1], cuts[j - 1]
        t1, t2 = cuts[j]
        vertex = s.p0
        a, b = prev.point(pt2), s.point(t1)
        if radius[j] > 0 and (length(sub(a, vertex)) > 0.5 or length(sub(b, vertex)) > 0.5):
            da, db = prev.tangent(pt2), s.tangent(t1)
            phi = math.acos(max(-1.0, min(1.0, da[0] * db[0] + da[1] * db[1])))
            out.append((a[0], a[1], True))
            if phi > 1e-3:
                k = math.tan(phi / 4) / math.tan(phi / 2) if phi < math.pi - 1e-3 else 0.5
                c1 = add(a, mul(da, length(sub(vertex, a)) * k))
                c2 = sub(b, mul(db, length(sub(vertex, b)) * k))
                out.append((c1[0], c1[1], False))
                out.append((c2[0], c2[1], False))
            out.append((b[0], b[1], True))
        else:
            out.append((vertex[0], vertex[1], True))
        if s.ctrl is not None and t2 > t1:
            c = s.sub_control(t1, t2)
            out.append((c[0], c[1], False))
    # drop on-curve duplicates left by fully consumed segments
    clean = []
    for p in out:
        if clean and p[2] and clean[-1][2] and abs(p[0] - clean[-1][0]) < 0.5 and abs(p[1] - clean[-1][1]) < 0.5:
            continue
        clean.append(p)
    if len(clean) > 1 and clean[0][2] and clean[-1][2] and abs(clean[0][0] - clean[-1][0]) < 0.5 \
            and abs(clean[0][1] - clean[-1][1]) < 0.5:
        clean.pop()
    return clean


def contours_of(glyph, glyf):
    coords, ends, flags = glyph.getCoordinates(glyf)
    out, start = [], 0
    for end in ends:
        out.append([(coords[i][0], coords[i][1], bool(flags[i] & 1)) for i in range(start, end + 1)])
        start = end + 1
    return out


def drop_redundant(pts):
    """Remove on-curve points that add nothing: exact midpoints between two
    off-curve points (TrueType implies them) and points in the middle of a
    straight line. Repeats until stable; keeps at least three points."""
    changed = True
    while changed and len(pts) > 3:
        changed = False
        n = len(pts)
        for i in range(n):
            (ax, ay, aon), (x, y, on), (bx, by, bon) = pts[i - 1], pts[i], pts[(i + 1) % n]
            if not on:
                continue
            implied = not aon and not bon and 2 * x == ax + bx and 2 * y == ay + by
            straight = aon and bon and (x - ax) * (by - y) == (y - ay) * (bx - x) \
                and (x - ax) * (bx - x) + (y - ay) * (by - y) >= 0
            duplicate = (x, y) == (bx, by) and bon
            if implied or straight or duplicate:
                del pts[i]
                changed = True
                break
    return pts


def write_contours(glyph, contours):
    from array import array
    from fontTools.ttLib.tables import ttProgram
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    overlap = glyph.flags[0] & 0x40 if len(glyph.flags) else 0   # keep OVERLAP_SIMPLE
    coords, flags, ends = [], [], []
    for pts in contours:
        for x, y, on in drop_redundant([(round(x), round(y), on) for x, y, on in pts]):
            coords.append((x, y))
            flags.append(1 if on else 0)
        ends.append(len(coords) - 1)
    if flags:
        flags[0] |= overlap
    glyph.coordinates = GlyphCoordinates(coords)
    glyph.flags = array("B", flags)
    glyph.endPtsOfContours = ends
    glyph.numberOfContours = len(ends)
    glyph.program = ttProgram.Program()
    glyph.program.fromBytecode(b"")


def stem_width(font):
    gs = font.getGlyphSet()
    p = BoundsPen(gs)
    gs[font.getBestCmap()[ord("丨")]].draw(p)
    return p.bounds[2] - p.bounds[0]


def round_font(font, names=None, merge=True):
    """Round every simple glyph.

    merge=True (static fonts): stroke contours are first united into one outline, so
    a 横 that runs into a slanted 撇 (及, 永) leaves a single corner instead of two
    rounded ends with a notch between them. merge=False keeps the overlapping stroke
    contours point-compatible, which a variable rounded font will need later.
    """
    stem = stem_width(font)
    r90, r_in = END_RATIO * stem, max(4.0, INNER_RATIO * stem)
    glyf, hmtx = font["glyf"], font["hmtx"]
    cmap = font.getBestCmap()
    skip = {g for cp, g in cmap.items() if any(lo <= cp <= hi for lo, hi in SKIP_RANGES)}
    todo = [n for n in (names or font.getGlyphOrder())
            if n not in skip and glyf[n].numberOfContours > 0]  # skip empty and composites
    extended = 0
    for name in todo:
        g = glyf[name]
        contours = contours_of(g, glyf)
        n = extend_short_strokes(contours, stem)
        if n:
            extended += n
            write_contours(g, contours)
    if merge:
        removeOverlaps(font, todo, removeHinting=False, ignoreErrors=True)
    for name in todo:
        g = glyf[name]
        if g.numberOfContours <= 0:
            continue
        contours = contours_of(g, glyf)
        largest = max(contours, key=lambda c: abs(signed_area(c)))
        ink_right = signed_area(largest) < 0
        write_contours(g, [round_contour(c, r90, r_in, ink_right) for c in contours])
        g.recalcBounds(glyf)
        hmtx[name] = (hmtx[name][0], g.xMin)
    return stem, r90, r_in, extended


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("region")
    ap.add_argument("style")
    ap.add_argument("--chars", help="only these characters (quick tests)")
    ap.add_argument("--keep-overlaps", action="store_true",
                    help="do not unite stroke contours (keeps variable-font compatibility)")
    a = ap.parse_args()
    font = TTFont(a.src)
    names = None
    if a.chars:
        cmap = font.getBestCmap()
        names = sorted({cmap[ord(c)] for c in a.chars if ord(c) in cmap})
    stem, r90, r_in, extended = round_font(font, names, merge=not a.keep_overlaps)
    set_names(font, a.region, a.style, font["OS/2"].usWeightClass, rounded=True)
    font.save(a.dst)
    print(f"wrote {a.dst}: stem {stem:.0f}, R90 {r90:.0f}, inner {r_in:.1f}, "
          f"{extended} 横折 ends extended")


if __name__ == "__main__":
    main()
