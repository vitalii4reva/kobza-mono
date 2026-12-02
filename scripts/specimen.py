"""Render specimen/specimen.png (14, 28 and 96 px; dark and light) and specimen/specimen-14px.png
(actual size, for judging pixel crispness) from fonts/ttf.

    python scripts/specimen.py [--envy DIR]   DIR holds the original "Envy Code R*.ttf" for a
                                              side-by-side row of the untouched upstream Latin.
PIL renders through FreeType with the font's (ttfautohint) hints; macOS/Ghostty uses CoreText,
which ignores hints, so on a Mac the outlines matter more than this file's pixel snapping.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TTF = ROOT / "fonts" / "ttf"
OUT = ROOT / "specimen"
STYLES = ("Regular", "Bold", "Italic")
DARK = ((30, 30, 30), (220, 220, 214), (120, 120, 120))
LIGHT = ((250, 250, 247), (28, 28, 28), (140, 140, 140))

UPPER = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"
LOWER = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
PANGRAM = "Чуєш їх, доцю, га? Кумедна ж ти, прощайся без ґольфів!"
CODE = 'let пісня = "Світанок"; // ґ є і ї ʼ № «» – — …'
OTHER = "ЁЂЃЅЈЉЊЋЌЎЏЪЫЭ ёђѓѕјљњћќўџъыэ"
PAIRS = [("HOBEKMPCTXAIJS", "НОВЕКМРСТХАІЈЅ"), ("aeopcyxsij", "аеорсухѕіј")]
TEXT_LINES = [UPPER, LOWER, PANGRAM, CODE, OTHER]


def font(style, size, d=TTF, name="KobzaMono-{}.ttf"):
    return ImageFont.truetype(str(d / name.format(style)), size)


def block(lines, size, theme, label=None, pad=16):
    """lines: list of (style, text, fontpath-or-None); returns an image."""
    bg, fg, dim = theme
    lh = round(size * 1.5)
    small = font("Regular", 13)
    w = pad * 2 + max(round(size * 1100 / 2048 * len(t)) for _, t, _ in lines) + 150
    h = pad * 2 + lh * len(lines) + (22 if label else 0)
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    y = pad
    if label:
        d.text((pad, y), label, font=small, fill=dim)
        y += 22
    for style, text, f in lines:
        f = f or font(style, size)
        d.text((pad, y + round(size * 0.15)), style[:3] if style else "", font=small, fill=dim)
        d.text((pad + 50, y), text, font=f, fill=fg)
        y += lh
    return im


def stack(images, bg=(128, 128, 128)):
    w = max(i.width for i in images)
    h = sum(i.height for i in images)
    out = Image.new("RGB", (w, h), bg)
    y = 0
    for i in images:
        canvas = Image.new("RGB", (w, i.height), i.getpixel((0, 0)))
        canvas.paste(i, (0, 0))
        out.paste(canvas, (0, y))
        y += i.height
    return out


def text_block(size, theme, label):
    return block([(s, t, None) for s in STYLES for t in TEXT_LINES], size, theme, label)


def main():
    envy = None
    if "--envy" in sys.argv:
        envy = Path(sys.argv[sys.argv.index("--envy") + 1])
    OUT.mkdir(exist_ok=True)

    big = block([(s, "ҐґЄєЇїЖжЩщЮюЯя", None) for s in STYLES], 96, DARK, "96 px")
    pairs = []
    for s in STYLES:
        for lat, cyr in PAIRS:
            pairs.append((s, f"{lat}  {cyr}", None))
    if envy:
        names = {"Regular": "Envy Code R.ttf", "Bold": "Envy Code R Bold.ttf", "Italic": "Envy Code R Italic.ttf"}
        for s in STYLES:
            f = ImageFont.truetype(str(envy / names[s]), 28)
            pairs.append((f"{s} (Envy Code R original)"[:3], f"{PAIRS[0][0]}  {PAIRS[1][0]}", f))
    side = block(pairs, 28, LIGHT, "Latin of the original next to the Cyrillic built from it (28 px)"
                 + ("; last rows: untouched Envy Code R PR7" if envy else ""))
    parts = [big, side,
             text_block(28, DARK, "28 px, light on dark"), text_block(28, LIGHT, "28 px, dark on light"),
             text_block(14, DARK, "14 px, light on dark"), text_block(14, LIGHT, "14 px, dark on light")]
    stack(parts).save(OUT / "specimen.png", optimize=True)
    stack([text_block(14, DARK, "14 px actual size, light on dark"),
           text_block(14, LIGHT, "14 px actual size, dark on light")]).save(OUT / "specimen-14px.png", optimize=True)
    print("wrote", OUT / "specimen.png", OUT / "specimen-14px.png")


if __name__ == "__main__":
    main()
