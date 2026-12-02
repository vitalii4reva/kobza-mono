"""One-time import: Envy Code R release PR7 (0.079) TTFs -> base UFO sources for Kobza Mono.

Upstream (https://github.com/damieng/envy-code-r) ships a UFO only for Regular; Bold and Italic exist
only as the PR7 TrueType release. To keep the three styles consistent with each other (and with the
Envy Code R the terminal shows today), all three base UFOs are made from the PR7 TTFs here. Outlines
stay quadratic exactly as in the TTF; TrueType instructions are dropped (the build re-hints the whole
font with ttfautohint so Latin and Cyrillic are hinted the same way).

usage: python import_upstream.py <Envy Code R.ttf> <Envy Code R Bold.ttf> <Envy Code R Italic.ttf> <out_dir>
"""
import sys
from pathlib import Path

import ufoLib2
from fontTools.ttLib import TTFont

from fontinfo import apply_names

STYLES = ["Regular", "Bold", "Italic"]


def ttf_to_ufo(path: str, style: str) -> ufoLib2.Font:
    tt = TTFont(path)
    gs = tt.getGlyphSet()
    glyf = tt["glyf"]
    hmtx = tt["hmtx"]
    cmap = {}
    for uv, gn in tt.getBestCmap().items():
        cmap.setdefault(gn, []).append(uv)
    ufo = ufoLib2.Font()
    order = tt.getGlyphOrder()
    for gn in order:
        g = ufo.newGlyph(gn)
        g.width = hmtx[gn][0]
        g.unicodes = sorted(cmap.get(gn, []))
        tg = glyf[gn]
        if tg.isComposite():
            pen = g.getPointPen()
            for c in tg.components:
                t = (1, 0, 0, 1, c.x, c.y)
                if hasattr(c, "transform"):
                    (a, b), (cc, d) = c.transform
                    t = (a, b, cc, d, c.x, c.y)
                pen.addComponent(c.glyphName, t)
        else:
            # TTGlyph -> point pen keeps the quadratic on/off-curve structure exactly
            gs[gn].drawPoints(g.getPointPen())
    ufo.lib["public.glyphOrder"] = order

    head, hhea, os2, post = tt["head"], tt["hhea"], tt["OS/2"], tt["post"]
    i = ufo.info
    i.unitsPerEm = head.unitsPerEm
    i.ascender = 1422
    i.descender = -474
    i.capHeight = 1422
    i.xHeight = 1106
    i.italicAngle = 0
    i.openTypeHheaAscender = hhea.ascent
    i.openTypeHheaDescender = hhea.descent
    i.openTypeHheaLineGap = hhea.lineGap
    i.openTypeOS2TypoAscender = os2.sTypoAscender
    i.openTypeOS2TypoDescender = os2.sTypoDescender
    i.openTypeOS2TypoLineGap = os2.sTypoLineGap
    i.openTypeOS2WinAscent = os2.usWinAscent
    i.openTypeOS2WinDescent = os2.usWinDescent
    i.openTypeOS2WeightClass = os2.usWeightClass
    i.openTypeOS2WidthClass = os2.usWidthClass
    i.openTypeOS2Panose = [getattr(os2.panose, k) for k in (
        "bFamilyType", "bSerifStyle", "bWeight", "bProportion", "bContrast", "bStrokeVariation",
        "bArmStyle", "bLetterForm", "bMidline", "bXHeight")]
    i.openTypeOS2FamilyClass = [os2.sFamilyClass >> 8, os2.sFamilyClass & 0xFF]
    i.openTypeOS2Type = []
    i.postscriptUnderlinePosition = post.underlinePosition
    i.postscriptUnderlineThickness = post.underlineThickness
    i.postscriptIsFixedPitch = True
    i.openTypeOS2StrikeoutPosition = os2.yStrikeoutPosition
    i.openTypeOS2StrikeoutSize = os2.yStrikeoutSize
    apply_names(i, style)
    return ufo


def main():
    *ttfs, out = sys.argv[1:]
    assert len(ttfs) == 3, __doc__
    Path(out).mkdir(parents=True, exist_ok=True)
    for path, style in zip(ttfs, STYLES):
        ufo = ttf_to_ufo(path, style)
        dest = Path(out) / f"KobzaMono-{style}.ufo"
        ufo.save(dest, overwrite=True)
        print("wrote", dest, len(ufo), "glyphs")


if __name__ == "__main__":
    main()
