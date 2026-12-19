"""Font naming shared by all build scripts.

Family names carry the region, like Source Han Sans does, so that the five
regional builds can be installed side by side:
    AtlanYuey-Sans SC            PostScript: AtlanYueySansSC-Regular
    AtlanYuey-Sans Rounded SC    PostScript: AtlanYueySansRoundedSC-Regular
"""

FAMILY = "AtlanYuey-Sans"
PS_FAMILY = "AtlanYueySans"
VENDOR_ID = "ATLY"
VERSION = 0.2
VERSION_NOTE = "M0 prototype"
RIBBI = ("Regular", "Bold")

COPYRIGHT = (
    "Copyright 2026 The AtlanYuey-Sans Project Authors (https://github.com/AtlanYuey/AY-Fonts). "
    "Copyright 2016 The Inter Project Authors (https://github.com/rsms/inter). "
    "(c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'."
)
LICENSE = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
           "This license is available with a FAQ at: https://openfontlicense.org")
LICENSE_URL = "https://openfontlicense.org"


def family_name(region, rounded=False):
    return f"{FAMILY} {'Rounded ' if rounded else ''}{region}"


def ps_name(region, style, rounded=False):
    return f"{PS_FAMILY}{'Rounded' if rounded else ''}{region}-{style.replace(' ', '')}"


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
    table = font["name"]
    table.names = []
    for nid, text in names.items():
        table.setName(text, nid, 3, 1, 0x409)
        table.setName(text, nid, 1, 0, 0)

    os2 = font["OS/2"]
    os2.usWeightClass = weight_class
    os2.achVendID = VENDOR_ID
    os2.fsSelection &= ~0b1100001            # clear ITALIC, BOLD, REGULAR
    os2.fsSelection |= (1 << 5) if style == "Bold" else (1 << 6) if style == "Regular" else 0
    font["head"].macStyle = 1 if style == "Bold" else 0
    font["head"].fontRevision = VERSION
