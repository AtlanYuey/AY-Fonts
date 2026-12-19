"""Shape test strings with HarfBuzz and print glyph names + advances."""
import sys
import uharfbuzz as hb

def shape(path, text, features=None, variations=None):
    blob = hb.Blob.from_file_path(path)
    font = hb.Font(hb.Face(blob))
    if variations:
        font.set_variations(variations)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    names = [font.glyph_to_string(i.codepoint) for i in buf.glyph_infos]
    return list(zip(names, [p.x_advance for p in buf.glyph_positions]))

if __name__ == "__main__":
    path = sys.argv[1]
    cases = [("Il1 0123", {}), ("1/2", {"frac": True}), ("x2 l", {"sups": True}),
             ("0", {"zero": True}), ("0123", {"pnum": True}), ("l", {"cv05": True}),
             ("Hello, 12:30", {}), ("Hello, 12:30", {"tnum": True}),
             ("1369", {}), ("1369", {"cv01": True, "cv03": True, "cv04": True}),
             ("13469", {"ss01": True}), ("\u2460\u2465\u2468", {}), ("1/6", {"frac": True})]
    for text, feats in cases:
        print(f"{text!r:16} {feats!s:18} -> {shape(path, text, feats)}")
