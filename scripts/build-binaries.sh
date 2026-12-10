#!/bin/sh
# Build standalone one-file binaries `lightweight` and `darkmode` into dist/.
set -eu
cd "$(dirname "$0")/.."

build_one() {
  NAME="$1"
  ENTRY="$2"
  uv run --with pyinstaller pyinstaller --noconfirm --clean --onefile --name "$NAME" \
    --distpath dist --workpath "build/pyinstaller-$NAME" --specpath "build/pyinstaller-$NAME" \
    --collect-all freehand --collect-all anthropic --collect-all prompt_toolkit --collect-all rich \
    --hidden-import freehand.terminal_child \
    --hidden-import freehand.acp_mcp \
    --hidden-import freehand.__main__ \
    "$ENTRY"
}

build_one lightweight scripts/entry_lightweight.py
build_one darkmode scripts/entry_darkmode.py
