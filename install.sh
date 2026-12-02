#!/usr/bin/env bash
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/Library/Application Support/Anki2/addons21/usmle_exam_look"
if [ -e "$DEST" ] && [ ! -L "$DEST" ]; then
  echo "Refusing to overwrite existing non-symlink at: $DEST"
  exit 1
fi
ln -snf "$SRC" "$DEST"
echo "Linked: $DEST -> $SRC"
echo "Restart Anki to load the add-on."
