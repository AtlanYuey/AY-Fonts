"""Build AtlanYuey-Sans-R (rounded) from a static AtlanYuey-Sans font (黑体为底的圆体).

The rounded style keeps the gothic skeleton and only softens corners. Its rules
come from two references:
  * the owner's earlier font (measured, outlines not used): semicircular stroke
    ends, outer corners about half a stroke width, inner corners nearly sharp;
  * Resource Han Rounded by Cyano Hao (MIT code, OFL fonts), whose method this is
    an independent Python re-implementation of, for TrueType outlines:
      - every contour is rounded on its own (here: static fonts unite overlapping
        strokes first; the variable font cannot, and instead classifies the corners
        where strokes meet, see junction_corners);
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

import numpy as np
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
JUNCTION_RATIO = 0.15  # variable fonts: radius of the ink-share circle / stem (junction_corners)
TOUCH = 2.0            # variable fonts: a corner this close to another contour is at a junction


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

def extend_short_strokes(contours, stem, return_plan=False):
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
                ends.append((ci, i, (i + 1) % n, p[0], min(p[1], q[1]), max(p[1], q[1])))
            if (abs(p[1] - q[1]) <= 1 and 0.3 * stem <= abs(p[0] - q[0]) <= 1.6 * stem
                    and abs(prev[0] - p[0]) <= 1 and abs(nxt[0] - q[0]) <= 1
                    and prev[1] < p[1] - 1 and nxt[1] < q[1] - 1):
                tops.append((ci, i, (i + 1) % n, min(p[0], q[0]), max(p[0], q[0]), p[1]))
    plan = []
    polys = {}
    for ci, i, j, x, ybot, ytop in ends:
        for cj, a, b, xl, xr, yt in tops:
            if cj != ci and abs(yt - ytop) <= 1 and xl < x < xr:
                # the extension must stay inside the 竖: a short stroke whose top merely
                # lines up with the 横 would let it run out into a counter (憰 in Black),
                # and no outline may cross the extended area (the 22-unit counter of the
                # 口 in 驚 in Black lies between the samples of the grid)
                for k in range(len(contours)):
                    if k not in polys and len(contours[k]) >= 3:
                        polys[k] = _polygon(to_segments(contours[k]))
                grid = np.array([(x + (xr - x) * u, ybot + (ytop - ybot) * w)
                                 for u in (0.25, 0.5, 0.75) for w in (0.1, 0.5, 0.9)])
                if np.all(_winding(grid, polys[cj]) != 0) and not _white_inside(
                        [poly for k, poly in polys.items() if k != ci], x, xr, ybot, ytop):
                    plan.append((ci, i, j, cj, a, b))
                break
    apply_extension(contours, plan)
    return len(plan) if not return_plan else plan


_SMALL_RING = np.array([(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)])


def _white_inside(polys, x0, x1, y0, y1):
    """Whether an outline point strictly inside the box borders white: overlapping strokes
    put points inside the box too, but those are surrounded by ink."""
    for poly in polys:
        pts = poly[(poly[:, 0] > x0 + 1) & (poly[:, 0] < x1 - 1)
                   & (poly[:, 1] > y0 + 1) & (poly[:, 1] < y1 - 1)]
        if len(pts):
            ring = (pts[:, None, :] + 2.0 * _SMALL_RING[None]).reshape(-1, 2)
            if np.any(sum(_winding(ring, q) for q in polys) == 0):
                return True
    return False


def apply_extension(contours, plan):
    """Move the 横 end (points i, j of contour ci) to the right edge of the 竖 top
    (points a, b of contour cj), measured in these contours: works for every master."""
    for ci, i, j, cj, a, b in plan:
        xr = max(contours[cj][a][0], contours[cj][b][0])
        pts = contours[ci]
        pts[i] = (xr, pts[i][1], True)
        pts[j] = (xr, pts[j][1], True)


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


def write_contours(glyph, contours, optimize=True):
    from array import array
    from fontTools.ttLib.tables import ttProgram
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    overlap = glyph.flags[0] & 0x40 if len(glyph.flags) else 0   # keep OVERLAP_SIMPLE
    coords, flags, ends = [], [], []
    for pts in contours:
        pts = [(round(x), round(y), on) for x, y, on in pts]
        for x, y, on in (drop_redundant(pts) if optimize else pts):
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


# ------------------------------------------------- variable fonts: corners at stroke junctions
# The variable font cannot unite overlapping strokes (the union differs from master to master).
# A stroke whose end sits inside or flush against another stroke would then get its own round
# end there and leave a notch at the junction. Corners that touch another contour are therefore
# rounded the way the united outline of the static fonts is: the share of a small circle around
# the corner that is ink gives the union's angle there (share x 360 degrees inside the ink).
# Below one half it is an outer corner, rounded by that angle; above, an inner corner (small
# fillet); all ink means hidden and a share near one half a straight edge: both stay square.
SQUARE, CONCAVE, CONVEX = "square", "concave", "convex"


def _polygon(segs):
    pts = []
    for sg in segs:
        pts.append(sg.p0)
        if sg.ctrl is not None:
            pts += [sg.point(t) for t in (0.25, 0.5, 0.75)]
    return np.asarray(pts, float)


def _winding(v, poly):
    """Winding numbers of points v (n, 2) around the closed polygon poly (m, 2)."""
    a, b = poly, np.roll(poly, -1, axis=0)
    x, y = v[:, :1], v[:, 1:]
    cross = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])
    up = (a[:, 1] <= y) & (b[:, 1] > y) & (cross > 0)
    down = (a[:, 1] > y) & (b[:, 1] <= y) & (cross < 0)
    return up.sum(1) - down.sum(1)


def _distance(v, poly):
    a = poly
    ab = np.roll(poly, -1, axis=0) - a
    ap = v[:, None, :] - a[None, :, :]
    t = np.clip((ap * ab).sum(2) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1)
    return np.linalg.norm(ap - t[..., None] * ab, axis=2).min(1)


_RING = np.array([(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])


def junction_corners(contour_segs, rho, touch=TOUCH):
    """Per contour, {vertex index: (SQUARE | CONCAVE | CONVEX, turning angle)} for vertices
    (segment starts) that touch another contour (within `touch`, or inside it), from the ink
    share of a circle of radius rho around them."""
    polys = [_polygon(sg) if sg else None for sg in contour_segs]
    live = [ci for ci, p in enumerate(polys) if p is not None and len(p) >= 3]
    out = [{} for _ in contour_segs]
    if len(live) < 2:
        return out
    boxes = {ci: (polys[ci].min(0), polys[ci].max(0)) for ci in live}
    found = []  # (contour, vertex index, point)
    for ci in live:
        v = np.array([sg.p0 for sg in contour_segs[ci]], float)
        near = np.zeros(len(v), bool)
        for cj in live:
            if cj == ci:
                continue
            lo, hi = boxes[cj][0] - touch, boxes[cj][1] + touch
            m = ~near & np.all((v >= lo) & (v <= hi), axis=1)
            if m.any():
                near[m] |= (_winding(v[m], polys[cj]) != 0) | (_distance(v[m], polys[cj]) <= touch)
        found += [(ci, int(j), v[j]) for j in np.nonzero(near)[0]]
    if not found:
        return out
    pts = np.array([f[2] for f in found])
    rings = (pts[:, None, :] + rho * _RING[None]).reshape(-1, 2)
    wn = np.zeros(len(rings), int)
    for cj in live:
        lo, hi = boxes[cj][0] - rho, boxes[cj][1] + rho
        m = np.repeat(np.all((pts >= lo) & (pts <= hi), axis=1), len(_RING))
        if m.any():
            wn[m] += _winding(rings[m], polys[cj])
    shares = (wn != 0).reshape(len(pts), len(_RING)).mean(1)
    for (ci, j, _), share in zip(found, shares):
        turn = abs(math.pi - 2 * math.pi * float(share))
        if share >= 0.9 or turn < MIN_TURN:
            out[ci][j] = (SQUARE, 0.0)
        elif share > 0.5:
            out[ci][j] = (CONCAVE, turn)
        else:
            out[ci][j] = (CONVEX, turn)
    return out


def round_contour_masters(masters, r90s, r_ins, ink_right, default=0, junctions=None):
    """Round one contour in several point-compatible masters so that the results stay
    point-compatible. Each master gets its own radii (its stem, its angles, and, at vertices
    that touch another contour in that master, the junction class from junction_corners);
    a vertex gets a four-point fillet in every master if any master rounds it (radius 0
    elsewhere), and nothing is merged or dropped. Convexity of ordinary corners comes from
    the default master."""
    junctions = junctions or [{} for _ in masters]
    segs_m = [to_segments(p) for p in masters]
    n = len(segs_m[default])
    if n < 2 or any(len(sg) != n for sg in segs_m):
        return masters
    own_turn, convex = [False] * n, [False] * n
    for j in range(n):
        for m, segs in enumerate(segs_m):
            d_in, d_out = segs[j - 1].tangent(1.0), segs[j].tangent(0.0)
            cos_t = max(-1.0, min(1.0, d_in[0] * d_out[0] + d_in[1] * d_out[1]))
            if math.acos(cos_t) >= MIN_TURN:
                own_turn[j] = True
            if m == default:
                cross = d_in[0] * d_out[1] - d_in[1] * d_out[0]
                convex[j] = (cross < 0) == ink_right
    radii = []
    for segs, r90, r_in, junc in zip(segs_m, r90s, r_ins, junctions):
        radius = []
        for j in range(n):
            kind, union_turn = junc.get(j, (None, None))
            if kind == SQUARE:
                radius.append(0.0)
            elif kind == CONCAVE:
                radius.append(r_in)
            elif kind == CONVEX:      # the united outline turns by union_turn here
                radius.append(r90 * min(1 - math.cos(union_turn), ANGLE_CAP))
            elif own_turn[j]:
                d_in, d_out = segs[j - 1].tangent(1.0), segs[j].tangent(0.0)
                cos_t = max(-1.0, min(1.0, d_in[0] * d_out[0] + d_in[1] * d_out[1]))
                radius.append(r90 * min(1 - cos_t, ANGLE_CAP) if convex[j] else r_in)
            else:
                radius.append(0.0)
        radii.append(radius)
    turn = [any(r[j] > 0 for r in radii) for j in range(n)]
    results = []
    for segs, radius in zip(segs_m, radii):
        cuts = []
        for j, sg in enumerate(segs):
            t1 = sg.t_at_distance(radius[j])
            t2 = sg.t_at_distance(radius[(j + 1) % n], from_end=True)
            if t1 > t2:
                t1 = t2 = t1 / (t1 + (1 - t2))
            cuts.append((t1, t2))
        out = []
        for j, sg in enumerate(segs):
            prev, (pt1, pt2) = segs[j - 1], cuts[j - 1]
            t1, t2 = cuts[j]
            vertex = sg.p0
            if turn[j]:
                a, b = prev.point(pt2), sg.point(t1)
                da, db = prev.tangent(pt2), sg.tangent(t1)
                phi = math.acos(max(-1.0, min(1.0, da[0] * db[0] + da[1] * db[1])))
                if 1e-3 < phi < math.pi - 1e-3:
                    k = math.tan(phi / 4) / math.tan(phi / 2)
                else:
                    k = 0.5 if phi >= math.pi - 1e-3 else 0.0
                c1 = add(a, mul(da, length(sub(vertex, a)) * k))
                c2 = sub(b, mul(db, length(sub(vertex, b)) * k))
                out += [(a[0], a[1], True), (c1[0], c1[1], False), (c2[0], c2[1], False), (b[0], b[1], True)]
            else:
                out.append((vertex[0], vertex[1], True))
            if sg.ctrl is not None:
                c = sg.sub_control(t1, max(t1, t2))
                out.append((c[0], c[1], False))
        results.append(out)
    return results


def round_font_masters(fonts, default=0, names=None):
    """Round point-compatible masters of a variable font (see round_contour_masters).
    Overlapping stroke contours are kept; the 横折 extension is planned on the default
    master and applied to all; junctions (junction_corners) are found in each master."""
    stems = [stem_width(f) for f in fonts]
    r90s = [END_RATIO * st for st in stems]
    r_ins = [max(4.0, INNER_RATIO * st) for st in stems]
    base = fonts[default]
    glyf_d = base["glyf"]
    cmap = base.getBestCmap()
    skip = {g for cp, g in cmap.items() if any(lo <= cp <= hi for lo, hi in SKIP_RANGES)}
    todo = [nm for nm in (names or base.getGlyphOrder())
            if nm not in skip and glyf_d[nm].numberOfContours > 0]
    done = skipped = 0
    for name in todo:
        cs = [contours_of(f["glyf"][name], f["glyf"]) for f in fonts]
        shape = [[p[2] for p in c] for c in cs[default]]
        if any([[p[2] for p in c] for c in other] != shape for other in cs):
            skipped += 1
            continue
        plan = extend_short_strokes(cs[default], stems[default], return_plan=True)
        for m, c in enumerate(cs):
            if m != default:
                apply_extension(c, plan)
        largest = max(range(len(cs[default])), key=lambda i: abs(signed_area(cs[default][i])))
        ink_right = signed_area(cs[default][largest]) < 0
        if len(cs[default]) > 1:
            junctions = [junction_corners([to_segments(c) for c in cs[m]], JUNCTION_RATIO * stems[m])
                         for m in range(len(fonts))]
        else:
            junctions = [[{}] for _ in fonts]
        new = [[] for _ in fonts]
        for ci in range(len(cs[default])):
            rounded = round_contour_masters([c[ci] for c in cs], r90s, r_ins, ink_right, default,
                                            [junctions[m][ci] for m in range(len(fonts))])
            for m in range(len(fonts)):
                new[m].append(rounded[m])
        for m, f in enumerate(fonts):
            g = f["glyf"][name]
            write_contours(g, new[m], optimize=False)
            g.recalcBounds(f["glyf"])
            f["hmtx"][name] = (f["hmtx"][name][0], g.xMin)
        done += 1
    return done, skipped, stems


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
