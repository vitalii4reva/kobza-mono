"""Naming and licence metadata shared by the import and build scripts.

Kobza Mono is a Modified Version of Envy Code R (SIL OFL 1.1). The OFL forbids the upstream Reserved
Font Name "Envy Code R" in the names of a Modified Version, so it appears only in the copyright and
description strings, never in a name field. Kobza Mono reserves no name of its own.
"""

FAMILY = "Kobza Mono"
PS_FAMILY = "KobzaMono"
VERSION_MAJOR, VERSION_MINOR = 0, 100
URL = "https://github.com/vitalii4reva/kobza-mono"
COPYRIGHT = (
    'Copyright (c) 2006-2023, Damien Guard https://damieng.com, with Reserved Font Name "Envy Code R". '
    f"Cyrillic additions Copyright (c) 2026, The Kobza Mono Authors ({URL})"
)
DESCRIPTION = (
    "Kobza Mono is a Modified Version of Envy Code R by Damien Guard (release PR7, 0.079), "
    "extended with Ukrainian and basic Cyrillic (U+0400-U+045F, U+0490-U+0491)."
)
LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)
LICENSE_URL = "https://openfontlicense.org"

STYLE_MAP = {
    "Regular": ("regular", 400),
    "Bold": ("bold", 700),
    "Italic": ("italic", 400),
}


def apply_names(info, style):
    smap, weight = STYLE_MAP[style]
    info.familyName = FAMILY
    info.styleName = style
    info.styleMapFamilyName = FAMILY
    info.styleMapStyleName = smap
    info.openTypeNamePreferredFamilyName = FAMILY
    info.openTypeNamePreferredSubfamilyName = style
    info.postscriptFontName = f"{PS_FAMILY}-{style}"
    info.postscriptFullName = f"{FAMILY} {style}"
    info.openTypeNameUniqueID = f"{PS_FAMILY}-{style};{VERSION_MAJOR}.{VERSION_MINOR:03d}"
    info.versionMajor = VERSION_MAJOR
    info.versionMinor = VERSION_MINOR
    info.openTypeNameVersion = f"Version {VERSION_MAJOR}.{VERSION_MINOR:03d}"
    info.copyright = COPYRIGHT
    info.trademark = None
    info.openTypeNameDescription = DESCRIPTION
    info.openTypeNameDesigner = "Damien Guard (Envy Code R); Cyrillic: The Kobza Mono Authors"
    info.openTypeNameDesignerURL = URL
    info.openTypeNameManufacturer = "The Kobza Mono Authors"
    info.openTypeNameManufacturerURL = URL
    info.openTypeNameLicense = LICENSE
    info.openTypeNameLicenseURL = LICENSE_URL
    info.openTypeOS2VendorID = "NONE"
    info.openTypeOS2WeightClass = weight
    info.openTypeOS2Selection = []
    info.year = 2026
