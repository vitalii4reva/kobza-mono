"""Dev proof: render lines of text in each style at one size. usage: proof.py out.png size 'line1|line2' [fontdir]"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, size, text = sys.argv[1], int(sys.argv[2]), sys.argv[3]
d = sys.argv[4] if len(sys.argv) > 4 else "build/preview"
styles = sys.argv[5].split(",") if len(sys.argv) > 5 else ["Regular", "Bold", "Italic"]
lines = text.split("|")
lh = int(size * 1.45)
W = 30 + int(size * 0.5372 * max(len(l) for l in lines)) + 30
Hh = 20 + len(styles) * len(lines) * lh + 10 * len(styles)
im = Image.new("RGB", (W, Hh), "white"); dr = ImageDraw.Draw(im)
y = 10
for s in styles:
    f = ImageFont.truetype(f"{d}/KobzaMono-{s}.ttf", size)
    for l in lines:
        dr.text((20, y), l, font=f, fill="black"); y += lh
    y += 10
im.save(out)
