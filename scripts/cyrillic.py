"""Cyrillic for Kobza Mono, constructed from Envy Code R's own geometry.

Run once to (re)generate the Cyrillic glyphs into the source UFOs:

    python scripts/cyrillic.py build/base sources

It reads the base UFOs made by import_upstream.py and writes sources/KobzaMono-<Style>.ufo with the
Cyrillic glyphs added. The build (scripts/build.sh) works from sources/ only and does not run this.

How the drawing works
---------------------
Envy Code R is built on a 158-unit grid: stems and bars are 158 thick, the letter box is x 158..948
(advance 1100), x-height 1106, cap height and ascender 1422, descenders -474 (g p y) and -316 (j , ;).
Bowls are rectangles with circular corners: outer radius 395, inner 237 for full-height bowls, 316/158
for the half-height ones (the bowl of a). Every quarter-arc in the font is the same 4-off-curve
quadratic spline (ARC below), so arcs drawn here match the originals point for point.

Each glyph is drawn once, in upright Regular coordinates, as a union of rectangles, rounded
rectangles, diagonals and pieces of the Regular Latin glyphs (skia-pathops booleans). The styles
are then derived the way the original styles relate to Regular:
  * Italic = the upright drawing skewed by 302/1422 (12 degrees) and moved left 158, which is how
    the Latin italic relates to the Latin regular; where Cyrillic italic has its own form
    (и п т д й) the italic Latin glyph is used instead.
  * Bold = vertical strokes grow 158 to the left, horizontals stay 158 (the original Bold does
    exactly this); three-stem letters (ш щ ж ю ы ...) follow the Bold m instead: outer stems 237,
    middle 158, counters 158.
Letters that are the same shape as a Latin or Greek letter are components of it.
"""
import sys
from pathlib import Path

import pathops
import ufoLib2
from fontTools.pens.pointPen import SegmentToPointPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

from fontinfo import apply_names

ADV = 1100
L, R, ST = 158, 948, 158
X, H = 1106, 1422
TAIL = -316          # Cyrillic descender tails (as deep as j , ;)
SKEW = 302 / 1422    # italic slant measured from H
ARC = [(0, 0.2076), (0.157, 0.572), (0.428, 0.843), (0.792, 1.0)]


# ---------------------------------------------------------------- path primitives

def _emit(segs):
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo(segs[-1][1][-1])
    for kind, pts in segs:
        if kind == "line":
            pen.lineTo(pts[0])
        else:
            pen.qCurveTo(*pts)
    pen.closePath()
    return p


def rpoly(pts, radii=None):
    """Closed polygon; radii[i] = 0, r, or (a, b): distances cut along the incoming / outgoing edge,
    replaced by the font's quarter-arc spline."""
    n = len(pts)
    radii = radii or [0] * n
    segs = []
    for i, V in enumerate(pts):
        r = radii[i]
        P, N = pts[i - 1], pts[(i + 1) % n]
        if not r:
            segs.append(("line", [V]))
            continue
        a, b = (r, r) if isinstance(r, (int, float)) else r
        def unit(p, q):
            dx, dy = q[0] - p[0], q[1] - p[1]
            m = (dx * dx + dy * dy) ** 0.5
            return dx / m, dy / m
        di, do = unit(P, V), unit(V, N)
        S = (V[0] - a * di[0], V[1] - a * di[1])
        E = (V[0] + b * do[0], V[1] + b * do[1])
        offs = [(S[0] + v * (V[0] - S[0]) + u * (E[0] - V[0]),
                 S[1] + v * (V[1] - S[1]) + u * (E[1] - V[1])) for u, v in ARC]
        segs.append(("line", [S]))
        segs.append(("q", offs + [E]))
    return _emit(segs)


def rrect(x0, y0, x1, y1, tl=0, tr=0, br=0, bl=0):
    """Rectangle with rounded corners; each corner r or (rh, rv)."""
    def hv(r):
        return (r, r) if isinstance(r, (int, float)) else r
    c = []
    for r, order in ((bl, "hv"), (tl, "vh"), (tr, "hv"), (br, "vh")):
        if not r:
            c.append(0)
        else:
            rh, rv = hv(r)
            c.append((rh, rv) if order == "hv" else (rv, rh))
    return rpoly([(x0, y0), (x0, y1), (x1, y1), (x1, y0)], c)


def rect(x0, y0, x1, y1):
    return rrect(x0, y0, x1, y1)


def poly(*pts):
    return rpoly(list(pts))


def U(*ps):
    out = pathops.Path()
    for p in ps:
        out = pathops.op(out, p, pathops.PathOp.UNION)
    return out


def D(a, *bs):
    for b in bs:
        a = pathops.op(a, b, pathops.PathOp.DIFFERENCE)
    return a


def I(a, b):
    return pathops.op(a, b, pathops.PathOp.INTERSECTION)


def clip(p, x0=-4000, y0=-4000, x1=4000, y1=4000):
    return I(p, rect(x0, y0, x1, y1))


def T(p, dx=0, dy=0):
    return p.transform(1, 0, 0, 1, dx, dy)


def MX(p, c=553):
    return p.transform(-1, 0, 0, 1, 2 * c, 0)


def MY(p, c):
    return p.transform(1, 0, 0, -1, 0, 2 * c)


def ring(x0, y0, x1, y1, ro, ri, corners="tl tr br bl", t=ST, th=None):
    """Rounded ring: outer box minus inner box inset by t (vertical strokes) / th (horizontal)."""
    th = t if th is None else th
    k = {c: (ro if c in corners.split() else 0) for c in ("tl", "tr", "br", "bl")}
    ki = {c: (ri if c in corners.split() else 0) for c in ("tl", "tr", "br", "bl")}
    return D(rrect(x0, y0, x1, y1, **k), rrect(x0 + t, y0 + th, x1 - t, y1 - th, **ki))


# ---------------------------------------------------------------- style context

class Ctx:
    def __init__(self, style, reg, own):
        self.style = style
        self.bold = style == "Bold"
        self.italic = style == "Italic"
        self.reg = reg      # Regular UFO: Latin parts for the upright drawing
        self.own = own      # this style's UFO: components and accent offsets
        self.nosmear = False
        self.raw = False    # drawing already in this style's coordinates: no skew, no smear

    def g(self, name):
        """Regular Latin glyph outline (decomposed) as a path."""
        rec = DecomposingRecordingPen(self.reg)
        self.reg[name].draw(rec)
        p = pathops.Path()
        rec.replay(p.getPen())
        return p

    def own_g(self, name):
        """This style's own glyph outline; marks the drawing as already styled."""
        self.raw = True
        rec = DecomposingRecordingPen(self.own)
        self.own[name].draw(rec)
        p = pathops.Path()
        rec.replay(p.getPen())
        return p

    def off(self, composite, comp):
        """Offset of component `comp` inside an existing composite of this style (accent placement)."""
        for c in self.own[composite].components:
            if c.baseGlyph == comp:
                return c.transformation[4], c.transformation[5]
        raise KeyError((composite, comp))

    def stems3(self):
        """Three-stem rhythm of m: Regular 158/158/158, Bold 237/158/237 (no smear)."""
        if self.bold:
            self.nosmear = True
            return [(0, 237), (395, 553), (711, 948)]
        return [(158, 316), (474, 632), (790, 948)]

    def finish(self, p):
        if self.raw:
            return p
        if self.italic:
            p = p.transform(1, 0, SKEW, 1, -158, 0)
        elif self.bold and not self.nosmear:
            p = U(p, T(p, -158))
        return p


# ---------------------------------------------------------------- shared constructions

def bowl(x0, y0, x1, y1, small=False):
    """Right-hand bowl closed by a stem on the left (Ь, Б, В): rounded on the right only."""
    ro, ri = ((316, 158) if small else (395, 237))
    return ring(x0, y0, x1, y1, ro, ri, "tr br")


def legs_and_base(top, lx):
    """Base bar of Д/д with the two short tails below it."""
    return U(rect(L, 0, R, ST), rect(L, TAIL, L + ST, 0), rect(R - ST, TAIL, R, 0))


def el(ctx, top, lx):
    """Л/л: top bar, right stem, left leg ending in a foot that turns left."""
    if ctx.bold:  # drawn directly: a smeared foot would stick out of the cell
        ctx.nosmear = True
        l0, l1, cx, r0 = 79, 395, 0, 632
        foot = D(rrect(cx, 0, l1, 474, br=(l1 - cx, 316)), rrect(cx - 1, ST, l0, 475, br=(l0 - cx + 1, 158)))
        return U(rect(l0, top - ST, R, top), rect(r0, 0, R, top), rect(l0, 316, l1, top), foot)
    leg_r = lx + ST
    cx = lx - ST            # foot terminal x
    foot = D(rrect(cx, 0, leg_r, 316, br=leg_r - cx), rrect(cx, ST, lx, 316 + 1, br=(lx - cx, 158)))
    return U(rect(lx, top - ST, R, top), rect(R - ST, 0, R, top), rect(lx, 316, leg_r, top), foot)


def de(ctx, top, lx):
    """Д/д: like Л with a straight leg, standing on a base bar with tails."""
    if ctx.bold:
        lx = 237  # after the 158 smear the counter stays 237 wide, not 158
    return U(rect(lx, top - ST, R, top), rect(R - ST, 0, R, top), rect(lx, 0, lx + ST, top),
             legs_and_base(top, lx))


def ze(ctx, top):
    """З/з: mirrored C/c terminals on the left, B-like bowls on the right."""
    c = ctx.g("C" if top == H else "c")
    left = clip(MX(c), x1=553)
    mid = top // 2 if top == H else 474
    if top == H:
        right = clip(ctx.g("B"), x0=553)
        midbar = rect(395, 632, 553, 790)
    else:
        right = clip(U(bowl(L, 474, R, X, small=True), bowl(L, 0, R, 632, small=True)), x0=553)
        midbar = rect(395, 474, 553, 632)
    return U(left, right, midbar)


def zhe(ctx, top):
    """Ж/ж: middle stem; each arm leaves the stem at mid-height at 45 degrees and turns vertical at
    the outer edge (straight K-style arms are too steep in one cell and read as an asterisk)."""
    s = ctx.stems3()
    (a0, a1), (c0, c1), (b0, b1) = s
    ym = 711 if top == H else 553
    wv = b1 - b0                         # vertical end, same width as an outer stem
    # 45-degree stroke: vertical cut of the arm. Bold capital 283 (a 200 stroke); Bold lowercase only 158:
    # at x-height the fat arms swallow the middle stem and ж reads as х, thin arms leave stem above and below.
    t = 223 if not ctx.bold else (283 if top == H else 158)
    rise = b1 - c1
    up = poly((c1, ym), (b1, ym + rise), (b1, top), (b0, top), (b0, ym + t + (b0 - c1)), (c1, ym + t))
    right = U(up, MY(up, ym))
    cen = (c0 + c1) / 2
    return U(rect(c0, 0, c1, top), right, MX(right, cen))


def sha(ctx, top, tail=False):
    s = ctx.stems3()
    p = U(*[rect(a, 0, b, top) for a, b in s], rect(s[0][0], 0, s[2][1], ST))
    if tail:
        p = U(p, tail_right(ctx, s[2]))
    return p


def tail_right(ctx, stem):
    a, b = stem
    return rect(a, TAIL, b, 0)


def tse(ctx, top):
    return U(rect(L, 0, L + ST, top), rect(R - ST, 0, R, top), rect(L, 0, R, ST),
             rect(R - ST, TAIL, R, 0))


def che(ctx, top):
    if top == H:
        u = D(rrect(L, 632, R, top + 200, bl=395), rrect(L + ST, 790, R - ST, top + 400, bl=237))
    else:
        u = D(rrect(L, 395, R, top + 200, bl=395), rrect(L + ST, 553, R - ST, top + 400, bl=237))
    return U(clip(u, y1=top), rect(R - ST, 0, R, top))


def soft(ctx, top):
    """Ь/ь."""
    h = 790 if top == H else 632
    return U(rect(L, 0, L + ST, top), bowl(L, 0, R, h, small=top != H))


def hard(ctx, top):
    """Ъ/ъ: flag, stem one cell in, bowl."""
    h = 790 if top == H else 632
    return U(rect(L, top - ST, 474, top), rect(316, 0, 474, top), bowl(316, 0, R, h, small=top != H))


def yeru(ctx, top):
    """Ы/ы in the m rhythm: stem, narrow bowl whose right side sits on the middle stem, stem."""
    s = ctx.stems3()
    h = 790 if top == H else 632
    (a0, a1), (c0, c1), (b0, b1) = s
    rv = 395 if top == H else 316
    bw = ring(a0, 0, c1, h, (c1 - a1, rv), (c0 - a1, rv - ST), "tr br", t=c1 - c0)
    return U(rect(a0, 0, a1, top), bw, rect(b0, 0, b1, top))


def yu(ctx, top):
    s = ctx.stems3()
    (a0, a1), (c0, c1), (b0, b1) = s
    rv = 395 if top == H else 316
    o = ring(c0, 0, b1, top, ((b1 - c0) / 2, rv), ((b0 - c1) / 2, rv - ST), t=c1 - c0)
    mid = 632 if top == H else 474
    if ctx.bold:  # Bold ring: outer stroke on the right is the wide one
        o = D(rrect(c0, 0, b1, top, *(4 * [((b1 - c0) / 2, rv)])),
              rrect(c1, ST, b0, top - ST, *(4 * [((b0 - c1) / 2, rv - ST)])))
    return U(rect(a0, 0, a1, top), rect(a1 - 1, mid, c0 + 1, mid + ST), o)


def e_rev(ctx, top):
    """Э/э: mirrored C/c with a bar."""
    c = MX(ctx.g("C" if top == H else "c"))
    y = 632 if top == H else 474
    return U(c, rect(395, y, R - ST + 1, y + ST))


def ie_uk(ctx, top):
    """Є/є: C/c with a bar (not a mirrored Э)."""
    c = ctx.g("C" if top == H else "c")
    y = 632 if top == H else 474
    return U(c, rect(L + ST - 1, y, 790, y + ST))


def ya(ctx, top):
    if top == H:
        return MX(ctx.g("R"))
    b = ring(L, 474, R, X, (316, 316), (158, 158), "tl bl", th=ST)
    leg = clip(poly((L, 0), (L + 181, 0), (660, 560), (479, 560)), y1=480)
    return U(rect(R - ST, 0, R, X), b, leg)


def ve(ctx):
    return U(rect(L, 0, L + ST, X), bowl(L, 474, R, X, small=True), bowl(L, 0, R, 632, small=True))


def ghe_up(top):
    bar_r = R if top == H else 869
    p = U(rect(L, 0, L + ST, top), rect(L, top - ST, bar_r, top))
    return p, bar_r


def be(ctx, top):
    if top == H:
        return U(rect(L, 0, L + ST, H), rect(L, H - ST, R, H), bowl(L, 0, R, 790))
    # square top-left corner and a shorter flag keep б apart from the round-shouldered 6
    return U(ctx.g("o"), rect(L, 553, L + ST, H), rect(L, H - ST, 869, H))


def en_i(top):
    """И/и: mirrored N (diagonal bottom-left to top-right)."""
    v = 370 if top == H else 303
    return U(rect(L, 0, L + ST, top), rect(R - ST, 0, R, top),
             poly((L + ST, 0), (L + ST, v), (R - ST, top), (R - ST, top - v)))


def pe(top):
    return U(rect(L, 0, L + ST, top), rect(R - ST, 0, R, top), rect(L, top - ST, R, top))


def te(top):
    return U(rect(L, top - ST, R, top), rect(474, 0, 632, top))


def en(top):
    y = 632 if top == H else 474
    return U(rect(L, 0, L + ST, top), rect(R - ST, 0, R, top), rect(L, y, R, y + ST))


def ef_lc(ctx):
    """ф: the bowls of Φ stretched to the x-height, stem from descender to ascender. Bold follows the
    Bold Φ (bowl sides 316, stem 158) instead of smearing, which would push it out of the cell."""
    ro, ri, t = 395, 237, ST
    if ctx.bold:
        ctx.nosmear = True
        ri, t = (158, 237), 316
    left = D(rrect(0, 0, 632, X, tl=ro, bl=ro), rrect(t, ST, 474, X - ST, tl=ri, bl=ri))
    right = D(rrect(474, 0, 1106, X, tr=ro, br=ro), rrect(632, ST, 1106 - t, X - ST, tr=ri, br=ri))
    return U(clip(left, x1=553), clip(right, x0=553), rect(474, -474, 632, H))


def em_lc(ctx):
    m = ctx.g("M")
    return m.transform(1, 0, 0, X / H, 0, 0)


def dzhe(top):
    return U(rect(L, 0, L + ST, top), rect(R - ST, 0, R, top), rect(L, 0, R, ST), rect(474, TAIL, 632, 0))


def tshe(ctx, top, hook=False):
    """Ћ (and Ђ with a hook): bar, stem one cell in, n-like shoulder."""
    sh_top = 948 if top == H else 790
    stem = rect(316, 0, 474, top)
    bar = rect(L, top - ST, 790, top)
    sh = D(rrect(316, 0, R, sh_top, tr=(395, 316)), rrect(474, -10, R - ST, sh_top - ST, tr=(237, 158)))
    p = U(stem, bar, sh)
    if hook:
        p = D(p, rect(R - ST - 5, -20, R + 5, 158))
        hk = clip(ring(316, -158, R, 600, 316, 158, "br"), x0=632, y1=159)
        p = U(p, hk)
    return p


def lje_nje(ctx, top, lje):
    """Љ/Њ: left part in the m rhythm, Ь bowl from the middle stem to the right."""
    s = ctx.stems3()
    (a0, a1), (c0, c1), (b0, b1) = s
    h = 790 if top == H else 632
    rv = 395 if top == H else 316
    bw = D(rrect(c0, 0, b1, h, tr=(b1 - c1, rv), br=(b1 - c1, rv)),
           rrect(c1, ST, b0, h - ST, tr=(b0 - c1, rv - ST), br=(b0 - c1, rv - ST)))
    mid = 632 if top == H else 474
    if lje:
        left = U(rect(a0, top - ST, c1, top), rect(a0, 0, a1, top))
    else:
        left = U(rect(a0, 0, a1, top), rect(a1 - 1, mid, c0 + 1, mid + ST))
    return U(left, rect(c0, 0, c1, top), bw)


def numero(ctx):
    """№: a narrow N, a raised o with a bar under it (tight in one cell, so strokes are a little lighter)."""
    ctx.nosmear = ctx.bold
    if ctx.bold:
        s0, s1, v, t, o0, o1 = (0, 221), (379, 600), 440, 150, 679, 1069
    else:
        s0, s1, v, t, o0, o1 = (63, 205), (442, 584), 400, 118, 663, 1037
    n = U(rect(s0[0], 0, s0[1], H), rect(s1[0], 0, s1[1], H),
          poly((s0[1], H), (s0[1], H - v), (s1[0], 0), (s1[0], v)))
    r = (o1 - o0) / 2
    o = ring(o0, 711, o1, 1264, (r, r), (r - t, r - t), t=t, th=t)
    bar = rect(o0, 395, o1, 395 + t)
    return U(n, o, bar)


# ---------------------------------------------------------------- recipes

def comp(*parts):
    return ("comp", list(parts))


def build_recipes():
    r = {}
    ref = {
        0x0410: "A", 0x0412: "B", 0x0415: "E", 0x041A: "K", 0x041C: "M", 0x041D: "H", 0x041E: "O",
        0x0420: "P", 0x0421: "C", 0x0422: "T", 0x0425: "X", 0x0405: "S", 0x0406: "I", 0x0408: "J",
        0x0413: "Gamma", 0x041F: "Pi", 0x0424: "Phi", 0x0400: "Egrave", 0x0401: "Edieresis",
        0x0407: "Idieresis",
        0x0430: "a", 0x0435: "e", 0x043E: "o", 0x0440: "p", 0x0441: "c", 0x0443: "y", 0x0445: "x",
        0x0455: "s", 0x0456: "i", 0x0457: "idieresis", 0x0458: "j", 0x043A: "kgreenlandic",
        0x0450: "egrave", 0x0451: "edieresis", 0x045B: "hbar", 0x02BC: "quoteright",
    }
    for uv, gn in ref.items():
        r[uv] = (lambda gn: lambda c: comp((gn, 0, 0)))(gn)

    # accented letters: base + the accent placed exactly as in this style's Latin composites
    def acc(base, accent, like, like_base):
        return lambda c: comp((base, 0, 0), (accent, *c.off(like, accent)))
    r[0x0403] = acc("uni0413", "acute", "Aacute", "A")
    r[0x040C] = acc("uni041A", "acute", "Aacute", "A")
    r[0x0453] = acc("uni0433", "acute", "aacute", "a")
    r[0x045C] = acc("uni043A", "acute", "aacute", "a")
    r[0x040D] = acc("uni0418", "grave", "Egrave", "E")
    r[0x045D] = acc("uni0438", "grave", "egrave", "e")
    r[0x0419] = acc("uni0418", "breve", "Ubreve", "U")
    r[0x0439] = acc("uni0438", "breve", "ubreve", "u")
    r[0x040E] = acc("uni0423", "breve", "Ubreve", "U")
    r[0x045E] = acc("y", "breve", "ubreve", "u")

    P = lambda f: (lambda c: ("path", f(c)))
    # ---- uppercase
    r[0x0411] = P(lambda c: be(c, H))
    r[0x0490] = P(lambda c: U(ghe_up(H)[0], rect(R - ST, H - ST, R, 1738)))
    r[0x0414] = P(lambda c: de(c, H, 316))
    r[0x0404] = P(lambda c: ie_uk(c, H))
    r[0x0416] = P(lambda c: zhe(c, H))
    r[0x0417] = P(lambda c: ze(c, H))
    r[0x0418] = P(lambda c: MX(c.g("N")))
    r[0x041B] = P(lambda c: el(c, H, 316))
    r[0x0423] = P(lambda c: clip(T(c.g("y"), 0, 474), y1=H))
    r[0x0426] = P(lambda c: tse(c, H))
    r[0x0427] = P(lambda c: che(c, H))
    r[0x0428] = P(lambda c: sha(c, H))
    r[0x0429] = P(lambda c: sha(c, H, tail=True))
    r[0x042A] = P(lambda c: hard(c, H))
    r[0x042B] = P(lambda c: yeru(c, H))
    r[0x042C] = P(lambda c: soft(c, H))
    r[0x042D] = P(lambda c: e_rev(c, H))
    r[0x042E] = P(lambda c: yu(c, H))
    r[0x042F] = P(lambda c: ya(c, H))
    r[0x0402] = P(lambda c: tshe(c, H, hook=True))
    r[0x040B] = P(lambda c: tshe(c, H))
    r[0x0409] = P(lambda c: lje_nje(c, H, True))
    r[0x040A] = P(lambda c: lje_nje(c, H, False))
    r[0x040F] = P(lambda c: dzhe(H))
    # ---- lowercase
    r[0x0431] = P(lambda c: be(c, X))
    r[0x0432] = P(lambda c: ve(c))
    r[0x0433] = P(lambda c: ghe_up(X)[0])
    r[0x0491] = P(lambda c: U(ghe_up(X)[0], rect(869 - ST, X - ST, 869, 1343)))
    r[0x0434] = lambda c: comp(("g", 0, 0)) if c.italic else ("path", de(c, X, 316))
    r[0x0454] = P(lambda c: ie_uk(c, X))
    r[0x0436] = P(lambda c: zhe(c, X))
    r[0x0437] = P(lambda c: ze(c, X))
    r[0x0438] = lambda c: comp(("u", 0, 0)) if c.italic else ("path", en_i(X))
    r[0x043B] = P(lambda c: el(c, X, 316))
    r[0x043C] = P(lambda c: em_lc(c))
    r[0x043D] = P(lambda c: en(X))
    r[0x043F] = lambda c: comp(("n", 0, 0)) if c.italic else ("path", pe(X))
    r[0x0442] = lambda c: comp(("m", 0, 0)) if c.italic else ("path", te(X))
    r[0x0444] = P(lambda c: ef_lc(c))
    r[0x0446] = P(lambda c: tse(c, X))
    r[0x0447] = P(lambda c: che(c, X))
    r[0x0448] = P(lambda c: sha(c, X))
    r[0x0449] = P(lambda c: sha(c, X, tail=True))
    r[0x044A] = P(lambda c: hard(c, X))
    r[0x044B] = P(lambda c: yeru(c, X))
    r[0x044C] = P(lambda c: soft(c, X))
    r[0x044D] = P(lambda c: e_rev(c, X))
    r[0x044E] = P(lambda c: yu(c, X))
    r[0x044F] = P(lambda c: ya(c, X))
    # ђ: this style's ħ on top of this style's y descender (both share the right stem)
    r[0x0452] = P(lambda c: U(clip(c.own_g("hbar"), y0=1), clip(c.own_g("y"), y1=1)))
    r[0x0459] = P(lambda c: lje_nje(c, X, True))
    r[0x045A] = P(lambda c: lje_nje(c, X, False))
    r[0x045F] = P(lambda c: dzhe(X))
    r[0x2116] = P(lambda c: numero(c))
    return r


# ---------------------------------------------------------------- output

def path_to_glyph(p, glyph):
    p = pathops.simplify(p, clockwise=True)
    glyph.clearContours()
    glyph.clearComponents()
    pts_pen = glyph.getPointPen()
    for contour in p.contours:
        segs = list(contour.segments)
        # collect points as (x, y, type)
        pts = []
        start = None
        for verb, args in segs:
            if verb == "moveTo":
                start = args[0]
                continue
            if verb == "lineTo":
                pts.append((args[0], "line"))
            elif verb == "qCurveTo":
                for a in args[:-1]:
                    pts.append((a, None))
                pts.append((args[-1], "qcurve"))
            elif verb == "curveTo":
                raise ValueError("cubic in output")
            elif verb in ("closePath", "endPath"):
                break
        if not pts or pts[-1][0] != start:
            pts.append((start, "line"))
        pts = [((round(x), round(y)), t) for (x, y), t in pts]
        pts = _cleanup(pts)
        if len(pts) < 3:
            continue
        pts_pen.beginPath()
        for (x, y), t in pts:
            pts_pen.addPoint((x, y), segmentType=t)
        pts_pen.endPath()


def _cleanup(pts):
    """Drop duplicate points, on-curves implied by their off-curve neighbours, collinear line points."""
    changed = True
    while changed and len(pts) > 3:
        changed = False
        n = len(pts)
        for i in range(n):
            (p, t) = pts[i]
            (pp, pt), (np_, nt) = pts[i - 1], pts[(i + 1) % n]
            if p == np_ and t is not None and nt is not None:
                del pts[(i + 1) % n]; changed = True; break
            if t == "qcurve" and pt is None and nt is None:
                mx, my = (pp[0] + np_[0]) / 2, (pp[1] + np_[1]) / 2
                if abs(mx - p[0]) <= 0.5 and abs(my - p[1]) <= 0.5:
                    del pts[i]; changed = True; break
            if t == "line" and pt is not None and (nt == "line" or nt == "qcurve" and False):
                cross = (p[0] - pp[0]) * (np_[1] - pp[1]) - (p[1] - pp[1]) * (np_[0] - pp[0])
                if cross == 0 and min(pp[0], np_[0]) <= p[0] <= max(pp[0], np_[0]) and \
                        min(pp[1], np_[1]) <= p[1] <= max(pp[1], np_[1]):
                    del pts[i]; changed = True; break
    # a qcurve on-curve whose predecessor is on-curve is a line
    out = []
    n = len(pts)
    for i, (p, t) in enumerate(pts):
        if t == "qcurve" and pts[i - 1][1] is not None:
            t = "line"
        out.append((p, t))
    return out


def add_cyrillic(reg, own, style, recipes, only=None):
    ctx_base = (reg, own)
    names = {}
    for uv in sorted(recipes):
        names[uv] = "uni%04X" % uv
    order = list(own.lib.get("public.glyphOrder", own.keys()))
    for uv in sorted(recipes):
        if only and uv not in only:
            continue
        ctx = Ctx(style, reg, own)
        kind, data = recipes[uv](ctx)
        gn = names[uv]
        if gn in own:
            del own[gn]
        g = own.newGlyph(gn)
        g.width = ADV
        g.unicodes = [uv]
        if kind == "comp":
            pen = g.getPointPen()
            for base, dx, dy in data:
                base = names.get(_uv_of(base), base)
                pen.addComponent(base, (1, 0, 0, 1, dx, dy))
        else:
            path_to_glyph(ctx.finish(data), g)
        if gn not in order:
            order.append(gn)
    own.lib["public.glyphOrder"] = order


def _uv_of(name):
    if name.startswith("uni") and len(name) == 7:
        return int(name[3:], 16)
    return None


def main():
    src, out = sys.argv[1], sys.argv[2]
    only = None
    if len(sys.argv) > 3:
        only = {ord(ch) for ch in sys.argv[3]}
    recipes = build_recipes()
    reg = ufoLib2.Font.open(Path(src) / "KobzaMono-Regular.ufo")
    for style in ("Regular", "Bold", "Italic"):
        own = ufoLib2.Font.open(Path(src) / f"KobzaMono-{style}.ufo")
        apply_names(own.info, style)
        add_cyrillic(reg, own, style, recipes, only)
        # composites must reference glyphs in the same order-independent way: run twice so
        # components pointing at new glyphs (й -> и) exist
        dest = Path(out) / f"KobzaMono-{style}.ufo"
        own.save(dest, overwrite=True)
        print("wrote", dest, len(own))


if __name__ == "__main__":
    main()
