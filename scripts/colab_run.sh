#!/usr/bin/env bash
# Ücretsiz bir T4 GPU (Kaggle ya da Colab) üzerinde B, B* ve C yöntemlerini çalıştırır.
#
# Yerelde hazırlanan paket (kod + bölünmeler + Tesseract OCR önbelleği) Colab'a yüklenir:
#   !tar xzf colab_bundle.tgz && bash scripts/colab_run.sh <aşama>
# Aşamalar (öncelik sırasıyla): layoutlmv3, donut_standard, corrupt, donut_template, all
# tr_fis: SROIE'de eğitilmiş B ve C'yi Türkçe fişlerle ince ayar (models/ içinde önceki modeller olmalı)
# Ücretsiz oturum kota dolunca ya da boşta kalınca silinir; her aşamadan sonra
# sonuçlar ayrı paketlenip indirilir, böylece yarıda kalsa da kazanılan kaybolmaz.
# OCR önbelleği yerelden gelir: B, A ile birebir aynı OCR'ı (Tesseract 5.5.5) kullanır.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1
LOG=results/logs
mkdir -p "$LOG"
STAGE=${1:-all}
quiet() { grep --line-buffered -vE "Warning|warn|Loading weights|Writing model"; }

setup() {
  python -c "import rapidfuzz" 2>/dev/null && return
  # Colab'da torch hazır gelir; yalnızca eksik paketler kurulur (sürümler yereldekiyle aynı)
  pip -q install transformers==5.27.1 sentencepiece==0.2.3 rapidfuzz==3.14.7 pytesseract==0.3.13 \
    seqeval==1.2.2 matplotlib 2>&1 | tail -2
  python -c "import torch; print('GPU:', torch.cuda.get_device_name(0))"
  [ "$STAGE" = tr_fis ] || [ -d data/sroie/test ] || python scripts/download_sroie.py 2>&1 | quiet
}

# B ve B*: iki bölünme x iki OCR
layoutlmv3() {
  for split in standard template; do
    for ocr in tesseract gt; do
      name=$([ "$ocr" = gt ] && echo layoutlmv3star || echo layoutlmv3)
      [ -f "results/preds/${name}_${ocr}_${split}.jsonl" ] && continue
      python -m src.layoutlmv3.train --split "$split" --ocr "$ocr" 2>&1 | quiet | tee "$LOG/layoutlmv3_${ocr}_${split}.log"
    done
  done
  tar czf colab_layoutlmv3.tgz models/layoutlmv3_tesseract_standard
}

# C: Donut
donut() {
  [ -f "results/preds/donut_$1.jsonl" ] && return
  python -m src.donut.train --split "$1" --epochs 4 2>&1 | quiet | tee "$LOG/donut_$1.log"
  [ "$1" = standard ] && tar czf colab_donut.tgz models/donut_standard
  return 0
}

# Bozulma deneyi: B ve C (bozulmuş görüntülerin OCR'ı da önbellekte)
corrupt() {
  python scripts/run_corrupt.py --methods layoutlmv3 donut 2>&1 | quiet | tee "$LOG/corrupt_models.log"
}

# Türkçe ince ayar: fişler herkese açık SCU-CENG deposundan iner (aynı commit, aynı küçültme),
# OCR önbelleği yerelden gelir. Test kümesi TR-Fiş-50, satıcıları eğitimde yok.
tr_fis() {
  python scripts/download_tr_fis.py --train 2>&1 | tail -1
  python -m src.layoutlmv3.train --split tr_fis --ocr tesseract --init models/layoutlmv3_tesseract_standard \
    2>&1 | quiet | tee "$LOG/layoutlmv3_tesseract_tr_fis_ft.log"
  python -m src.donut.train --split tr_fis --init models/donut_standard --epochs 4 \
    2>&1 | quiet | tee "$LOG/donut_tr_fis_ft.log"
}

setup
case "$STAGE" in
  layoutlmv3) layoutlmv3 ;;
  donut_standard) donut standard ;;
  corrupt) corrupt ;;
  donut_template) donut template ;;
  tr_fis) tr_fis ;;
  all) layoutlmv3; donut standard; corrupt; donut template ;;
esac

ls results/preds/layoutlmv3*.jsonl results/preds/donut_*.jsonl >/dev/null 2>&1 &&
  python scripts/evaluate.py $(ls results/preds/layoutlmv3*.jsonl results/preds/donut_*.jsonl 2>/dev/null) > /dev/null
tar czf colab_results.tgz results
# Drive bağlıysa paketler oraya da kopyalanır (oturum kopsa da kalır)
if [ -n "${OUT:-}" ]; then mkdir -p "$OUT" && cp colab_*.tgz "$OUT"/ && ls -la "$OUT"; fi
ls -la colab_*.tgz
echo "BİTTİ ($STAGE)"
