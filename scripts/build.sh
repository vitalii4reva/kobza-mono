#!/usr/bin/env bash
# Build Kobza Mono from sources/*.ufo: fonts/ttf, fonts/webfonts, checks, specimens,
# and fonts/nerd when fontforge is installed. Idempotent; runs at low priority.
#
#   scripts/build.sh            build everything
#   NERD=0 scripts/build.sh     skip the Nerd Font step
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
NICE="nice -n 15"
PY="$ROOT/.venv/bin/python"

if [ ! -x "$PY" ]; then
  python3 -m venv "$ROOT/.venv"
fi
"$PY" -m pip install -q --disable-pip-version-check -r scripts/requirements.txt

$NICE "$PY" scripts/build.py
$NICE "$PY" scripts/check.py
$NICE "$PY" scripts/specimen.py ${ENVY_DIR:+--envy "$ENVY_DIR"}

if [ "${NERD:-1}" = "1" ]; then
  if ! command -v fontforge >/dev/null 2>&1; then
    echo "Nerd Font step skipped: fontforge is not installed (brew install fontforge)."
    exit 0
  fi
  PATCHER_DIR="$ROOT/build/font-patcher"
  if [ ! -f "$PATCHER_DIR/font-patcher" ]; then
    mkdir -p "$PATCHER_DIR"
    curl -fsSL -o "$ROOT/build/FontPatcher.zip" \
      https://github.com/ryanoasis/nerd-fonts/releases/latest/download/FontPatcher.zip
    unzip -q -o "$ROOT/build/FontPatcher.zip" -d "$PATCHER_DIR"
  fi
  mkdir -p fonts/nerd
  for f in fonts/ttf/KobzaMono-*.ttf; do
    # --complete: all icon sets; --mono: single-width icons (Nerd Font Mono) for the terminal
    $NICE fontforge -script "$PATCHER_DIR/font-patcher" --complete --mono --quiet \
      --outputdir fonts/nerd "$f"
  done
  echo "Nerd Font variants in fonts/nerd/"
fi
