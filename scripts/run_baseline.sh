#!/usr/bin/env bash
# A yöntemini sıfırdan uçtan uca çalıştırır: veri -> bölünme -> OCR -> kurallar -> puan.
# Kullanım:  bash scripts/run_baseline.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}

$PY scripts/download_sroie.py
$PY scripts/make_splits.py
$PY scripts/run_ocr.py
for split in standard template; do
  for ocr in tesseract gt; do
    $PY scripts/run_rules.py --split "$split" --ocr "$ocr"
  done
done
$PY scripts/evaluate.py results/preds/rules_*.jsonl
