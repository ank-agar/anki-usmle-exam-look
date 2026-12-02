#!/usr/bin/env bash
# Packages the add-on as dist/usmle_exam_look.ankiaddon (a zip Anki installs
# with Tools > Add-ons > Install from file).
set -euo pipefail
cd "$(dirname "$0")"
rm -rf dist && mkdir -p dist
zip -q -r -X dist/usmle_exam_look.ankiaddon \
  __init__.py settings_dialog.py manifest.json config.json config.md web \
  -x '*/__pycache__/*' '*.DS_Store'
echo "Built dist/usmle_exam_look.ankiaddon"
unzip -l dist/usmle_exam_look.ankiaddon | tail -n +4 | sed '$d' | sed '$d'
