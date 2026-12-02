"""Check the built fonts: Cyrillic coverage, monospacing, overflow, naming. Exits 1 on any failure.

    python scripts/check.py [fonts/ttf]
"""
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
UKRAINIAN = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯабвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
REQUIRED = sorted(set(
    [ord(c) for c in UKRAINIAN]
    + list(range(0x0400, 0x0460))
    + [0x0490, 0x0491, 0x02BC, 0x2116, 0x00AB, 0x00BB, 0x2013, 0x2014, 0x2026]
))
ADVANCE = 1100
# Name IDs that make up the font's name; the OFL Reserved Font Name must not appear in them.
NAME_IDS = (1, 2, 3, 4, 6, 16, 17, 18, 21, 22, 25)
RFN = "envy code r"


def check(path: Path) -> list[str]:
    errors = []
    tt = TTFont(path)
    cmap = tt.getBestCmap()
    hmtx = tt["hmtx"]
    gs = tt.getGlyphSet()

    missing = [f"U+{uv:04X} {chr(uv)}" for uv in REQUIRED if uv not in cmap]
    if missing:
        errors.append(f"missing {len(missing)}: {' '.join(missing)}")

    widths = {}
    for gn in tt.getGlyphOrder():
        widths.setdefault(hmtx[gn][0], []).append(gn)
    mapped_bad = sorted({gn for uv, gn in cmap.items() if hmtx[gn][0] != ADVANCE})
    if mapped_bad:
        errors.append(f"advance != {ADVANCE}: {' '.join(mapped_bad)}")
    unmapped_odd = {w: g for w, g in widths.items() if w != ADVANCE}

    def bounds(gn):
        bp = BoundsPen(gs)
        gs[gn].draw(bp)
        return bp.bounds

    def overflow(gn):
        b = bounds(gn)
        return 0 if b is None else max(0, -b[0], b[2] - ADVANCE)

    new = {uv: gn for uv, gn in cmap.items() if 0x0400 <= uv <= 0x04FF or uv in (0x2116,)}
    latin_max = max(overflow(gn) for uv, gn in cmap.items() if uv < 0x0400)
    cyr = sorted(((overflow(gn), chr(uv)) for uv, gn in new.items()), reverse=True)
    worst = [f"{ch}:{o:.0f}" for o, ch in cyr if o > latin_max]
    if worst:
        errors.append(f"Cyrillic overflows the cell more than any Latin glyph ({latin_max:.0f}): {' '.join(worst)}")

    for rec in tt["name"].names:
        if rec.nameID in NAME_IDS and RFN in rec.toUnicode().lower():
            errors.append(f"name ID {rec.nameID} uses the Reserved Font Name: {rec.toUnicode()!r}")
    fam = tt["name"].getDebugName(1)
    if fam != "Kobza Mono":
        errors.append(f"family name is {fam!r}")
    if not tt["post"].isFixedPitch:
        errors.append("post.isFixedPitch is not set")

    print(f"{path.name}: {len(cmap)} code points, {len(REQUIRED)} required present: "
          f"{len(REQUIRED) - len(missing)}; widths {sorted((w, len(g)) for w, g in widths.items())}"
          f"{' (unmapped: ' + str({w: g[:3] for w, g in unmapped_odd.items()}) + ')' if unmapped_odd else ''}; "
          f"max overflow Latin {latin_max:.0f}, Cyrillic {cyr[0][0]:.0f} ({cyr[0][1]}); "
          f"hinted: {'fpgm' in tt}")
    return errors


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "fonts" / "ttf"
    fonts = sorted(d.glob("*.ttf"))
    if not fonts:
        print(f"no fonts in {d}")
        return 1
    failed = False
    for f in fonts:
        for e in check(f):
            failed = True
            print(f"  FAIL {f.name}: {e}")
    print("FAILED" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
