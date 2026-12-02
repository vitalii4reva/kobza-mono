"""Fast unhinted TTF compile of sources/*.ufo into build/preview/ (for proofing while drawing)."""
import sys
from pathlib import Path
import ufoLib2
from ufo2ft import compileTTF
src = Path(sys.argv[1] if len(sys.argv) > 1 else "sources")
out = Path("build/preview"); out.mkdir(parents=True, exist_ok=True)
for style in ("Regular", "Bold", "Italic"):
    ufo = ufoLib2.Font.open(src / f"KobzaMono-{style}.ufo")
    tt = compileTTF(ufo, reverseDirection=False, convertCubics=False, useProductionNames=False)
    tt.save(out / f"KobzaMono-{style}.ttf")
print("ok")
