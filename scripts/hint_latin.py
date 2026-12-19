"""Hint the Latin glyphs of static fonts with ttfautohint, in place.

Only the Latin script is hinted (default script latn, no fallback script), so
Han, kana and Hangul stay unhinted: ttfautohint has no CJK module, and hinting
them with its generic module made stroke weights uneven at 12-16 px and doubled
the file size. The Latin hints sharpen letters and figures at small sizes on
Windows (GDI and DirectWrite) and anywhere else TrueType hints are used.

The gasp table stays at "grid-fit and smooth at every size" (0x000F).
Composites are hinted through their components (no --composites): with that
option ttfautohint adds a glyph that vmtx does not cover, and browsers' font
sanitizer (OTS) then rejects the whole font. Each hinted font is checked with OTS.
Variable fonts are not hinted (ttfautohint does not support them); build_vf.py
removes these hints from the statics it uses as masters.

Usage: python3 -I hint_latin.py FONT.ttf [FONT.ttf ...]
"""
import io
import os
import sys
import tempfile

import ots
from fontTools.ttLib import TTFont
from ttfautohint import ttfautohint

OPTIONS = dict(
    default_script="latn",
    fallback_script="none",
    fallback_scaling=True,
    windows_compatibility=True,   # blue zones at usWinAscent/Descent: no GDI clipping
    no_info=True,                 # keep the version string as it is
)


def font_glyphs(data):
    return TTFont(io.BytesIO(data), lazy=True)["maxp"].numGlyphs


def hint(path):
    with open(path, "rb") as f:
        data = f.read()
    font = TTFont(io.BytesIO(data), lazy=True)
    if "fvar" in font:
        print(f"{path}: variable font, left unhinted")
        return
    if "fpgm" in font:
        print(f"{path}: already hinted, skipped")
        return
    out = ttfautohint(in_buffer=data, **OPTIONS)
    font = TTFont(io.BytesIO(out), lazy=True)
    if font["gasp"].gaspRange != {0xFFFF: 0x000F}:
        font["gasp"].gaspRange = {0xFFFF: 0x000F}
        buf = io.BytesIO()
        font.save(buf)
        out = buf.getvalue()
    if TTFont(io.BytesIO(out), lazy=True)["maxp"].numGlyphs != font_glyphs(data):
        raise SystemExit(f"{path}: ttfautohint changed the glyph count")
    with tempfile.TemporaryDirectory() as tmp:
        hinted = os.path.join(tmp, "hinted.ttf")
        with open(hinted, "wb") as f:
            f.write(out)
        check = ots.sanitize(hinted, os.path.join(tmp, "ots.ttf"), capture_output=True)
        if check.returncode:
            raise SystemExit(f"{path}: OTS rejects the hinted font:\n{check.stderr.decode()[-800:]}")
    with open(path, "wb") as f:
        f.write(out)
    print(f"{path}: hinted, {len(data) / 1e6:.1f} -> {len(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        hint(p)
