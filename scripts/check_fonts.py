"""Check a finished build before it is released; exits 1 on any problem.

  * statics: Latin hints present, gasp 0x000F, win metrics 1160/341
  * default figures are the tabular curved 1, round 3, closed 4, open 6 and 9
    (600 units wide); cv01/cv03/cv04 give the straight 1 and closed 6, 9
  * variable fonts: no hints, 9 named instances, same figures at several weights,
    punctuation spacing (palt) as in the static Regular and Bold, and OTS (the
    browsers' font sanitizer) accepts them

Usage: python3 -I check_fonts.py [REGION ...]
"""
import os
import sys
import tempfile

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from naming import WEIGHTS, ps_family, ps_name  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "fonts")
DEFAULT = [("one.tf", 600), ("three.tf", 600), ("four.tf", 600), ("six.tf", 600), ("nine.tf", 600)]
SWAPPED = ["one.tf.ss01", "three.tf", "four.tf", "six.tf.ss01", "nine.tf.ss01"]


def shape(path, text, features=None, variations=None):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    if variations:
        font.set_variations(variations)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    return [(font.glyph_to_string(i.codepoint), p.x_advance, p.x_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def figures(path, features=None, variations=None):
    return [(g, adv) for g, adv, _ in shape(path, "13469", features, variations)]


def check_static(path, problems):
    font = TTFont(path, lazy=True)
    if "fpgm" not in font:
        problems.append(f"{path}: no Latin hints")
    if font["gasp"].gaspRange != {0xFFFF: 0x000F}:
        problems.append(f"{path}: gasp {font['gasp'].gaspRange}")
    if (font["OS/2"].usWinAscent, font["OS/2"].usWinDescent) != (1160, 341):
        problems.append(f"{path}: win metrics")
    if figures(path) != DEFAULT:
        problems.append(f"{path}: default figures {figures(path)}")
    swapped = [g for g, _ in figures(path, {"cv01": True, "cv03": True, "cv04": True})]
    if swapped != SWAPPED:
        problems.append(f"{path}: cv01/cv03/cv04 figures {swapped}")


PUNCTUATION = "，、。：「」（）《》"


def check_variable(path, statics, problems):
    font = TTFont(path, lazy=True)
    if "fpgm" in font:
        problems.append(f"{path}: variable font has hints")
    if len(font["fvar"].instances) != 9:
        problems.append(f"{path}: {len(font['fvar'].instances)} named instances")
    for w in (100, 400, 650, 900):
        if figures(path, variations={"wght": w}) != DEFAULT:
            problems.append(f"{path} @ wght {w}: figures {figures(path, variations={'wght': w})}")
    for w, static in statics.items():
        got = shape(path, PUNCTUATION, {"palt": True}, {"wght": w})
        want = shape(static, PUNCTUATION, {"palt": True})
        if [x[1:] for x in got] != [x[1:] for x in want]:
            problems.append(f"{path} @ wght {w}: palt differs from {os.path.basename(static)}")
    with tempfile.TemporaryDirectory() as tmp:
        result = ots.sanitize(path, os.path.join(tmp, "out.ttf"), capture_output=True)
        if result.returncode:
            problems.append(f"{path}: OTS rejects it: {result.stderr.decode()[-300:]}")


def main(regions):
    problems = []
    for region in regions:
        for rounded in (False, True):
            static = {style: os.path.join(ROOT, region, ps_name(region, style, rounded) + ".ttf")
                      for style, _ in WEIGHTS}
            for path in static.values():
                check_static(path, problems)
            check_variable(os.path.join(ROOT, region, ps_family(region, rounded, variable=True) + ".ttf"),
                           {400: static["Regular"], 700: static["Bold"]}, problems)
        print(f"{region}: checked", flush=True)
    for p in problems:
        print("  " + p)
    print(f"{len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["SC", "TC", "HK", "JP", "KR"]))
