"""Variable fonts from the static weights.

    python3 -I build_vf.py REGION [--rounded]

Masters are the nine static gothic weights in build/fonts/REGION/ (built by build_one.sh).
They are point-compatible because every weight goes through the same steps, so each named
instance of the variable font matches its static font to about one unit. To keep the file
small, glyphs that interpolate in a straight line (all CJK) keep only a few masters; see
straight_glyphs and ROUNDED_KEEP.

Rounded: the gothic masters are rounded together with round_font_masters, which keeps
them compatible. Unlike the static rounded fonts, overlapping stroke contours are not
united first (a union would differ from master to master); corners where strokes meet are
classified by the ink around them instead (round_corners.junction_corners), so the result
matches the united static fonts closely.
"""
import argparse
import copy
import os
import sys

import fontTools.subset  # noqa: F401  (adds GPOS.subset_lookups)
import numpy as np
from fontTools import varLib
from fontTools.designspaceLib import (AxisDescriptor, DesignSpaceDocument, InstanceDescriptor,
                                      SourceDescriptor)
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.varLib.featureVars import (buildConditionTable, buildFeatureTableSubstitutionRecord,
                                          buildFeatureVariationRecord, buildFeatureVariations)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from naming import WEIGHTS, ps_family, ps_name, set_vf_names  # noqa: E402
from round_corners import round_font_masters  # noqa: E402

MASTERS = [100, 200, 300, 400, 500, 600, 700, 800, 900]
DEFAULT = 400

# Noto Sans CJK adds a second palt and vpal lookup from about Bold upwards (a
# FeatureVariations record in the source). The static fonts keep whatever was active at
# their weight, so the heavy masters have two lookups in these features and the light ones
# one. varLib needs the same layout in every master: the extra lookups are taken out of the
# masters and put back in the variable font behind the same kind of switch.
HEAVY_FEATURES = ("palt", "vpal")

# The CJK glyphs all come from Noto Sans CJK, whose outlines move along one straight line
# from Thin to Black. The weight axis is mapped (avar) so that it follows that line: then a
# CJK glyph needs only the Thin and Black deltas, and its in-between masters are dropped
# (left empty, which varLib reads as a sparse master). A glyph counts as straight when every
# in-between gothic master is within STRAIGHT_TOLERANCE units of the line. Inter has its own
# weight curve, so Latin glyphs keep all nine masters.
SAMPLE = range(0x4E00, 0x9FA0, 97)
STRAIGHT_TOLERANCE = 1.0

# Rounding is not linear in weight: where strokes thicken, short segments shrink until the
# fillets on both ends have to share them. For straight glyphs the rounded variable font
# keeps the rounded Thin, Regular, Bold and Black masters and interpolates the rest. Checked
# on rasterised glyphs: the visible difference from rounding each weight directly is 1-3
# units (of 1000) typically and at most about 8.
ROUNDED_KEEP = (700,)


def _coords(font, name):
    glyph = font["glyf"][name]
    if glyph.numberOfContours <= 0:
        return None
    return np.asarray(glyph.coordinates, dtype=float)


def design_positions(region, out_dir, fonts):
    """Where each named weight sits on Noto's Thin-Black line, as 100 + 800 * fraction."""
    cmap = fonts[DEFAULT].getBestCmap()
    names = [cmap[c] for c in SAMPLE if c in cmap]

    def stack(font):
        return np.concatenate([_coords(font, n).ravel() for n in names])
    lo, hi = stack(fonts[MASTERS[0]]), stack(fonts[MASTERS[-1]])
    span = hi - lo
    pos, worst = {}, 0.0
    for style, w in WEIGHTS:
        f = fonts.get(w) or TTFont(os.path.join(out_dir, ps_name(region, style) + ".ttf"), lazy=True)
        a = stack(f)
        frac = float(np.dot(a - lo, span) / np.dot(span, span))
        worst = max(worst, float(np.abs(lo + frac * span - a).max()))
        pos[w] = 100 + 800 * frac
    return pos, worst


def straight_glyphs(fonts, pos, tol=STRAIGHT_TOLERANCE):
    """Simple glyphs whose in-between masters lie on the Thin-Regular-Black line."""
    lo, hi = MASTERS[0], MASTERS[-1]
    between = [w for w in MASTERS if w not in (lo, DEFAULT, hi)]
    out = set()
    for name in fonts[DEFAULT].getGlyphOrder():
        arrays = {w: _coords(fonts[w], name) for w in MASTERS}
        if any(a is None or a.shape != arrays[DEFAULT].shape for a in arrays.values()):
            continue
        base = arrays[DEFAULT]
        for w in between:
            end = lo if w < DEFAULT else hi
            t = (pos[w] - pos[DEFAULT]) / (pos[end] - pos[DEFAULT])
            if np.abs(base + t * (arrays[end] - base) - arrays[w]).max() > tol:
                break
        else:
            out.add(name)
    return out


def drop_masters(fonts, names, keep=()):
    """Empty the in-between masters (except keep) of these glyphs: varLib then builds
    their variations from the remaining masters only."""
    drop = [w for w in MASTERS if w not in (MASTERS[0], DEFAULT, MASTERS[-1]) and w not in keep]
    for w in drop:
        glyf = fonts[w]["glyf"]
        for name in names:
            glyf[name] = Glyph()


def user_to_normalized(pos, w):
    """Normalized wght (after avar) for a user weight, with the piecewise-linear map."""
    pts = sorted(pos.items())
    d = float(np.interp(w, [u for u, _ in pts], [v for _, v in pts]))
    if d >= pos[DEFAULT]:
        return (d - pos[DEFAULT]) / (pos[900] - pos[DEFAULT])
    return (d - pos[DEFAULT]) / (pos[DEFAULT] - pos[100])


def feature_lookups(font, tag):
    t = font["GPOS"].table
    lists = {tuple(fr.Feature.LookupListIndex) for fr in t.FeatureList.FeatureRecord
             if fr.FeatureTag == tag}
    if len(lists) != 1:
        raise SystemExit(f"{tag}: expected one lookup list for every script, found {lists}")
    return list(lists.pop())


def heavy_extras(font):
    """{feature tag: index of the extra lookup} (empty below the switch)."""
    out = {}
    for tag in HEAVY_FEATURES:
        lookups = feature_lookups(font, tag)
        if len(lookups) == 2:
            out[tag] = lookups[1]
        elif len(lookups) != 1:
            raise SystemExit(f"{tag}: unexpected lookups {lookups}")
    return out


def single_pos_values(lookup):
    values = {}
    for st in lookup.SubTable:
        if st.LookupType == 9:
            st = st.ExtSubTable
        glyphs = st.Coverage.glyphs
        records = [st.Value] * len(glyphs) if st.Format == 1 else st.Value
        for g, v in zip(glyphs, records):
            values.setdefault(g, tuple(sorted(vars(v).items())))
    return values


def strip_heavy_extras(font):
    """Remove the extra lookups from a master; return {tag: Lookup}."""
    extras = heavy_extras(font)
    if not extras:
        return {}
    t = font["GPOS"].table
    saved = {tag: copy.deepcopy(t.LookupList.Lookup[i]) for tag, i in extras.items()}
    font["GPOS"].subset_lookups([i for i in range(len(t.LookupList.Lookup)) if i not in extras.values()])
    return saved


def heavy_switch_weight(region, out_dir):
    """Weight between the heaviest static font without the extra lookups and the lightest one with."""
    on, off = [], []
    for style, w in WEIGHTS:
        f = TTFont(os.path.join(out_dir, ps_name(region, style) + ".ttf"), lazy=True)
        (on if heavy_extras(f) else off).append(w)
        f.close()
    if not on:
        return None
    if off and max(off) > min(on):
        raise SystemExit(f"extra palt/vpal lookups are not confined to the heavy weights: on {on}")
    return (max(off) + min(on)) / 2 if off else min(on)


def add_heavy_switch(vf, extras, from_weight, pos):
    t = vf["GPOS"].table
    index = {}
    for tag, lookup in extras.items():
        t.LookupList.Lookup.append(lookup)
        index[tag] = len(t.LookupList.Lookup) - 1
    t.LookupList.LookupCount = len(t.LookupList.Lookup)
    subs = [buildFeatureTableSubstitutionRecord(fi, list(fr.Feature.LookupListIndex) + [index[fr.FeatureTag]])
            for fi, fr in enumerate(t.FeatureList.FeatureRecord) if fr.FeatureTag in index]
    axis = [a.axisTag for a in vf["fvar"].axes].index("wght")
    lo = user_to_normalized(pos, from_weight)
    t.FeatureVariations = buildFeatureVariations(
        [buildFeatureVariationRecord([buildConditionTable(axis, lo, 1.0)], subs)])
    t.Version = 0x00010001
    return len(subs)


def dehint(font):
    """Drop the Latin hints that hint_latin.py adds to the statics: the variable
    font is built unhinted (ttfautohint cannot hint variable fonts)."""
    if "fpgm" not in font:
        return font
    for tag in ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX"):
        if tag in font:
            del font[tag]
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        glyf[name].removeHinting()
    font["head"].flags &= ~0x4
    return font


def build(region, rounded, out_dir):
    style_of = {w: s for s, w in WEIGHTS}
    paths = {w: os.path.join(out_dir, ps_name(region, style_of[w]) + ".ttf") for w in MASTERS}
    fonts = {w: dehint(TTFont(p)) for w, p in paths.items()}
    pos, worst = design_positions(region, out_dir, fonts)
    straight = straight_glyphs(fonts, pos)
    print(f"[{region} VF] weight map " + ", ".join(f"{w}:{d:.1f}" for w, d in sorted(pos.items()))
          + f" (Han sample off the line by at most {worst:.2f} units)", file=sys.stderr)
    extras = {}
    for w in MASTERS:
        for tag, lookup in strip_heavy_extras(fonts[w]).items():
            if tag in extras and single_pos_values(extras[tag]) != single_pos_values(lookup):
                raise SystemExit(f"{tag}: the extra lookup differs between heavy masters")
            extras.setdefault(tag, lookup)
    if rounded:
        order = list(MASTERS)
        done, skipped, stems = round_font_masters([fonts[w] for w in order], order.index(DEFAULT))
        print(f"[{region} rounded VF] rounded {done} glyphs in {len(order)} masters "
              f"(stems {', '.join(f'{s:.0f}' for s in stems)}); {skipped} incompatible, left square",
              file=sys.stderr)

    keep = ROUNDED_KEEP if rounded else ()
    drop_masters(fonts, straight, keep)
    kept = [w for w in MASTERS if w in (MASTERS[0], DEFAULT, MASTERS[-1]) + keep]
    print(f"[{region}{' rounded' if rounded else ''} VF] {len(straight)} straight glyphs use masters "
          f"{', '.join(map(str, kept))}; the other glyphs (Latin, composites) all nine", file=sys.stderr)

    ds = DesignSpaceDocument()
    axis = AxisDescriptor()
    axis.tag, axis.name = "wght", "Weight"
    axis.minimum, axis.default, axis.maximum = 100, DEFAULT, 900
    axis.map = [(w, round(pos[w], 2)) for w in sorted(pos)]
    ds.addAxis(axis)
    for w in MASTERS:
        src = SourceDescriptor()
        src.font = fonts[w]
        src.name = f"master-{w}"
        src.location = {"Weight": round(pos[w], 2)}
        ds.addSource(src)
    psf = ps_family(region, rounded, variable=True)
    for style, w in WEIGHTS:
        inst = InstanceDescriptor()
        inst.styleName = style
        inst.userLocation = {"Weight": w}
        inst.postScriptFontName = f"{psf}-{style}"
        ds.addInstance(inst)

    vf, _, _ = varLib.build(ds)
    if extras:
        from_weight = heavy_switch_weight(region, out_dir)
        n = add_heavy_switch(vf, extras, from_weight, {w: round(d, 2) for w, d in pos.items()})
        print(f"[{region} VF] {'/'.join(extras)} extra lookups from wght {from_weight:g} "
              f"({n} feature records)", file=sys.stderr)
    set_vf_names(vf, region, rounded)
    buildStatTable(vf, [dict(tag="wght", name="Weight", values=[
        dict(value=w, name=style, flags=0x2 if w == DEFAULT else 0) for style, w in WEIGHTS])],
        elidedFallbackName="Regular")
    out = os.path.join(out_dir, psf + ".ttf")
    vf.save(out)
    print(f"[{region}{' rounded' if rounded else ''} VF] wrote {out}", file=sys.stderr)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("region")
    ap.add_argument("--rounded", action="store_true")
    ap.add_argument("--out-dir")
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    build(a.region, a.rounded, a.out_dir or os.path.join(here, "..", "build", "fonts", a.region))
