"""Dev proof: glyph cells with guide lines. usage: grid.py out.png 'chars' [style] [px] [fontdir]"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, chars = sys.argv[1], sys.argv[2]
style = sys.argv[3] if len(sys.argv) > 3 else "Regular"
px = int(sys.argv[4]) if len(sys.argv) > 4 else 200
d = sys.argv[5] if len(sys.argv) > 5 else "build/preview"
f = ImageFont.truetype(f"{d}/KobzaMono-{style}.ttf", px)
upm = 2048; s = px / upm
cw = int(1100 * s); ch = int(2600 * s)
cols = min(len(chars), 10); rows = (len(chars) + cols - 1) // cols
im = Image.new("RGB", (cols * cw + 20, rows * ch + 20), "white"); dr = ImageDraw.Draw(im)
asc = 2054
for i, c in enumerate(chars):
    x0 = 10 + (i % cols) * cw; y0 = 10 + (i // cols) * ch
    base = y0 + int(2054 * s)
    for y, col in ((0, "#f88"), (1106, "#8c8"), (1422, "#88f"), (-316, "#fc8"), (-474, "#ccc"), (1738, "#ddd")):
        dr.line([(x0, base - y * s), (x0 + cw, base - y * s)], fill=col)
    dr.line([(x0, y0), (x0, y0 + ch)], fill="#ddd")
    for x in (158, 948):
        dr.line([(x0 + x * s, y0), (x0 + x * s, y0 + ch)], fill="#eee")
    dr.text((x0, base), c, font=f, fill="black", anchor="ls")
im.save(out)
