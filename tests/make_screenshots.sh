#!/usr/bin/env bash
# README screenshots of the add-on in a THROWAWAY Anki data folder (anki -b).
# Never touches the real collection. Real Anki must be closed first (Anki
# allows one instance per macOS user). Output: temp/test-out/{probe.json,
# log.txt, NN-*.png}.
set -euo pipefail
ADDON="$(cd "$(dirname "$0")/.." && pwd)"
T="$ADDON/temp"
PY="$HOME/Library/Application Support/AnkiProgramFiles/.venv/bin/python3"
if pgrep -f "aqt.run" >/dev/null; then echo "Close Anki first."; exit 1; fi
mkdir -p "$T/test-base/addons21" "$T/test-out"
rm -rf "$T/test-base/Test" "$T/test-out/"*
if [ ! -f "$T/test-base/prefs21.db" ]; then
  "$PY" - "$T/test-base" <<'PY'
import sys
from aqt.profiles import ProfileManager
pm = ProfileManager(ProfileManager.get_created_base_folder(sys.argv[1]))
pm.setupMeta()
pm.meta["defaultLang"] = "en_US"; pm.meta["firstRun"] = False
pm.create("Test")
pm.db.execute("update profiles set data = ? where name = '_global'", pm._pickle(pm.meta)); pm.db.commit()
PY
fi
rsync -a --delete --exclude temp --exclude tests --exclude __pycache__ --exclude meta.json "$ADDON/" "$T/test-base/addons21/usmle_exam_look/"
rm -f "$T/test-base/addons21/usmle_exam_look/meta.json"  # start from default settings
mkdir -p "$T/test-base/addons21/zz_test_driver"
cp "$ADDON/tests/screenshot_driver.py" "$T/test-base/addons21/zz_test_driver/__init__.py"
USMLE_TEST_OUT="$T/test-out" "$PY" -c "import sys,aqt; sys.argv=['Anki','-b','$T/test-base']; aqt.run()" > "$T/test-out/stdout.txt" 2>&1 || true
cat "$T/test-out/log.txt"
mkdir -p "$ADDON/docs"
for n in question answer lab-values; do
  sips --resampleWidth 1440 "$T/test-out/$n.png" --out "$ADDON/docs/$n.png" >/dev/null
done
echo "Screenshots in $ADDON/docs"
