#!/usr/bin/env bash
# B ve B* yöntemlerini eğitir, test eder ve puanlar (iki bölünme). Mac M4 (MPS) ile her biri ~30 dk.
# Kullanım:  bash scripts/run_layoutlmv3.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
mkdir -p results/logs
for split in standard template; do
  for ocr in tesseract gt; do
    PYTHONUNBUFFERED=1 $PY -m src.layoutlmv3.train --split "$split" --ocr "$ocr" 2>&1 | grep --line-buffered -vE "Warning|warn" \
      | tee "results/logs/layoutlmv3_${ocr}_${split}.log"
  done
done
$PY scripts/evaluate.py results/preds/layoutlmv3*.jsonl
