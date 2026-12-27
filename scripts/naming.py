"""Font naming shared by all build scripts.

Family names use spaces, with the region code last, as Source Han Sans SC,
Noto Sans SC and Resource Han Rounded SC do; every region carries its code, so all
of them can be installed side by side. PostScript and file names drop the spaces:

    AtlanYuey Sans SC / TC / HK / JP / KR    AtlanYueySansSC-Regular.ttf ...
    AtlanYuey Sans R SC ...      (rounded)   AtlanYueySansRSC-Regular.ttf ...
    AtlanYuey Sans SC Variable ...           AtlanYueySansSCVariable.ttf ...
    AtlanYuey Sans R SC Variable ...         AtlanYueySansRSCVariable.ttf ...
"""

FAMILY = "AtlanYuey Sans"
PS_FAMILY = "AtlanYueySans"
ROUNDED = "R"             # the rounded family is AtlanYuey Sans R <region> (short to write)
VENDOR_ID = "ATLY"
VERSION = 1.0
VERSION_NOTE = "SC TC HK JP KR, 9 weights, variable"
RIBBI = ("Regular", "Bold")
DEFAULT_REGION = "SC"
REGIONS = ["SC", "TC", "HK", "JP", "KR"]
WEIGHTS = [("Thin", 100), ("ExtraLight", 200), ("Light", 300), ("Regular", 400),
           ("Medium", 500), ("SemiBold", 600), ("Bold", 700), ("ExtraBold", 800), ("Black", 900)]
# OpenType script tags the regional build is designed for (meta table)
DESIGN_SCRIPT = {"SC": "Hans", "TC": "Hant", "HK": "Hant", "JP": "Jpan", "KR": "Kore"}

COPYRIGHT = (
    "Copyright 2026 The AtlanYuey Sans Project Authors (https://github.com/AtlanYuey/AY-Fonts), "
    "with Reserved Font Name 'AtlanYuey'. "
    "Copyright 2016 The Inter Project Authors (https://github.com/rsms/inter). "
    "(c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'."
)
LICENSE = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
           "This license is available with a FAQ at: https://openfontlicense.org")
LICENSE_URL = "https://openfontlicense.org"


def family_name(region, rounded=False, variable=False):
    return " ".join([FAMILY] + ([ROUNDED] if rounded else []) + [region]
                    + (["Variable"] if variable else []))


def ps_family(region, rounded=False, variable=False):
    return PS_FAMILY + (ROUNDED if rounded else "") + region + ("Variable" if variable else "")


def ps_name(region, style, rounded=False):
    return f"{ps_family(region, rounded)}-{style.replace(' ', '')}"


def _write(font, names, keep_from=None):
    """Replace the name table; with keep_from, keep records with nameID >= keep_from
    (a variable font's instance and STAT names)."""
    table = font["name"]
    table.names = [n for n in table.names if keep_from is not None and n.nameID >= keep_from]
    for nid, text in names.items():
        table.setName(text, nid, 3, 1, 0x409)
        table.setName(text, nid, 1, 0, 0)


def _common(font, weight_class):
    os2 = font["OS/2"]
    os2.usWeightClass = weight_class
    os2.achVendID = VENDOR_ID
    os2.fsType = 0                            # installable embedding (OFL)
    font["head"].fontRevision = VERSION


def set_names(font, region, style, weight_class, rounded=False):
    family = family_name(region, rounded)
    ribbi = style in RIBBI
    names = {
        0: COPYRIGHT,
        1: family if ribbi else f"{family} {style}",
        2: style if ribbi else "Regular",
        3: f"{VERSION:.3f};{VENDOR_ID};{ps_name(region, style, rounded)}",
        4: f"{family} {style}",
        5: f"Version {VERSION:.3f}; {VERSION_NOTE}",
        6: ps_name(region, style, rounded),
        13: LICENSE,
        14: LICENSE_URL,
    }
    if not ribbi:
        names[16] = family
        names[17] = style
    _write(font, names)
    _common(font, weight_class)
    os2 = font["OS/2"]
    os2.fsSelection &= ~0b1100001            # clear ITALIC, BOLD, REGULAR
    os2.fsSelection |= (1 << 5) if style == "Bold" else (1 << 6) if style == "Regular" else 0
    font["head"].macStyle = 1 if style == "Bold" else 0


def set_vf_names(font, region, rounded=False):
    """Names for a variable font whose default instance is Regular (wght 400)."""
    family = family_name(region, rounded, variable=True)
    psf = ps_family(region, rounded, variable=True)
    _write(font, {
        0: COPYRIGHT, 1: family, 2: "Regular", 3: f"{VERSION:.3f};{VENDOR_ID};{psf}",
        4: f"{family} Regular", 5: f"Version {VERSION:.3f}; {VERSION_NOTE}",
        6: f"{psf}-Regular", 13: LICENSE, 14: LICENSE_URL, 25: psf,
    }, keep_from=256)
    _common(font, 400)
    os2 = font["OS/2"]
    os2.fsSelection &= ~0b1100001
    os2.fsSelection |= 1 << 6
    font["head"].macStyle = 0


if __name__ == "__main__":
    # shell helper: python3 naming.py psname REGION STYLE [rounded]
    import sys
    if sys.argv[1] == "psname":
        print(ps_name(sys.argv[2], sys.argv[3], len(sys.argv) > 4 and sys.argv[4] == "rounded"))
    elif sys.argv[1] == "vfname":
        print(ps_family(sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "rounded", variable=True))
