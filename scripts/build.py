"""Build Kobza Mono from sources/*.ufo into fonts/.

    python scripts/build.py            (normally run through scripts/build.sh)

Steps per style: UFO -> TrueType (quadratic outlines kept as drawn, contour direction kept, no
cubic conversion) -> ttfautohint over the whole font, so Latin and Cyrillic get the same hinting ->
fonts/ttf/*.ttf and fonts/webfonts/*.woff2. Output is deterministic: fixed head timestamps.
"""
import io
import sys
from pathlib import Path

import ttfautohint
import ufoLib2
from fontTools.misc.timeTools import epoch_diff
from fontTools.ttLib import TTFont
from ufo2ft import compileTTF

ROOT = Path(__file__).resolve().parent.parent
STYLES = ("Regular", "Bold", "Italic")
EPOCH = 1_767_225_600 - epoch_diff  # 2026-01-01T00:00:00Z, in the 1904-based seconds of the head table


def compile_style(style: str) -> TTFont:
    ufo = ufoLib2.Font.open(ROOT / "sources" / f"KobzaMono-{style}.ufo")
    tt = compileTTF(ufo, reverseDirection=False, convertCubics=False, useProductionNames=False,
                    removeOverlaps=False)
    # Cyrillic code page / Unicode range bits
    os2 = tt["OS/2"]
    os2.ulUnicodeRange1 |= 1 << 9            # Cyrillic
    os2.ulCodePageRange1 |= 1 << 2           # 1251 Cyrillic
    os2.ulCodePageRange1 |= 1 << 0 | 1 << 1  # Latin 1, Latin 2 (as upstream)
    return tt


def autohint(tt: TTFont) -> TTFont:
    src = io.BytesIO()
    tt.save(src)
    out = ttfautohint.ttfautohint(
        in_buffer=src.getvalue(),
        hinting_range_min=8,
        hinting_range_max=50,
        hinting_limit=200,
        default_script="latn",
        fallback_script="latn",
        windows_compatibility=True,
        no_info=True,  # no version string with ttfautohint options in the name table
    )
    return TTFont(io.BytesIO(out), recalcTimestamp=False)


def finalize(tt: TTFont) -> TTFont:
    head = tt["head"]
    head.created = head.modified = EPOCH
    return tt


def main():
    ttf_dir = ROOT / "fonts" / "ttf"
    web_dir = ROOT / "fonts" / "webfonts"
    ttf_dir.mkdir(parents=True, exist_ok=True)
    web_dir.mkdir(parents=True, exist_ok=True)
    for style in STYLES:
        tt = finalize(autohint(compile_style(style)))
        path = ttf_dir / f"KobzaMono-{style}.ttf"
        tt.save(path, reorderTables=True)
        # reopen so the saved file (not the in-memory object) feeds the woff2
        w = TTFont(path, recalcTimestamp=False)
        w.flavor = "woff2"
        w.save(web_dir / f"KobzaMono-{style}.woff2")
        print("built", path.relative_to(ROOT))


if __name__ == "__main__":
    sys.exit(main())
