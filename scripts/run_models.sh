#!/usr/bin/env bash
# B, B* ve C yöntemlerini uçtan uca çalıştırır: eğitim -> test -> Türkçe test -> bozulma -> süre -> tablolar.
# Mac M4 (MPS, 16 GB) ile toplam ~6 saat. A yöntemi için önce scripts/run_baseline.sh çalışmış olmalı.
# Kullanım:  bash scripts/run_models.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
export PYTHONUNBUFFERED=1
LOG=results/logs
mkdir -p "$LOG"
quiet() { grep --line-buffered -vE "Warning|warn|Loading weights|Writing model"; }

# 1) B ve B* (LayoutLMv3): iki bölünme x iki OCR
if [ ! -f results/preds/layoutlmv3star_gt_template.jsonl ]; then
  bash scripts/run_layoutlmv3.sh
fi

# 2) C (Donut): iki bölünme
for split in standard template; do
  if [ ! -f "results/preds/donut_${split}.jsonl" ]; then
    $PY -m src.donut.train --split "$split" --epochs 4 2>&1 | quiet | tee "$LOG/donut_${split}.log"
  fi
done

# 3) Türkçe fişler: SROIE'de eğitilmiş modellerle (yalnızca test)
$PY -m src.layoutlmv3.train --split standard --ocr tesseract --predict-only --eval-split tr_fis 2>&1 | quiet
$PY -m src.donut.train --split standard --predict-only --eval-split tr_fis 2>&1 | quiet

# 4) Bozulma deneyi: B ve C (A daha önce çalıştı, sonuçları korunur)
$PY scripts/run_corrupt.py --methods layoutlmv3 donut 2>&1 | quiet | tee "$LOG/corrupt_models.log"

# 5) Adil süre ölçümü, puanlama, tablolar
$PY scripts/time_methods.py 2>&1 | quiet
$PY scripts/evaluate.py results/preds/*.jsonl > /dev/null
$PY scripts/make_tables.py
