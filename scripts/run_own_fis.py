"""Tek mağaza deneyi: SROIE'de eğitilmiş A, B ve C'yi kendi 43 fişimizde çalıştırır (yalnızca yerelde).

Fişler data/own_fis/img/ altındadır (git'e girmez). OCR Türkçe modelle (tur) yapılır,
TR-Fiş-50'deki gibi. Tahminler results/preds/{rules,layoutlmv3,donut}_own_fis.jsonl.

Kullanım:
    python scripts/prepare_own_fis.py && python app/label.py   # önce etiketleme
    python scripts/run_own_fis.py
    python scripts/evaluate.py results/preds/*_own_fis.jsonl
"""
import json
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import DATA, ROOT, image_path  # noqa: E402
from src.ocr.tesseract_ocr import ocr_words  # noqa: E402
from src.rules.extractor import extract  # noqa: E402

MODELS = ROOT / "models"
PREDS = ROOT / "results" / "preds"


def main():
    from src.donut.model import DonutExtractor
    from src.layoutlmv3.labeling import prepare_words
    from src.layoutlmv3.train import Predictor

    ids = sorted(p.stem for p in (DATA / "own_fis" / "key").glob("own_*.json"))
    layout = Predictor(MODELS / "layoutlmv3_tesseract_standard")
    donut = DonutExtractor(MODELS / "donut_standard")
    PREDS.mkdir(parents=True, exist_ok=True)
    out = {m: (PREDS / f"{m}_own_fis.jsonl").open("w") for m in ("rules", "layoutlmv3", "donut")}
    for doc_id in ids:
        image = Image.open(image_path(doc_id))
        t0 = time.perf_counter()
        words = ocr_words(image, lang="tur")
        t_ocr = time.perf_counter() - t0
        text = " ".join(w["text"] for w in words)

        t0 = time.perf_counter()
        a = extract(words)
        t_a = time.perf_counter() - t0
        t0 = time.perf_counter()
        b = layout(image, prepare_words(words, "tesseract"))
        t_b = time.perf_counter() - t0
        t0 = time.perf_counter()
        c = donut(image)
        t_c = time.perf_counter() - t0

        for m, pred, secs, ocr_text in (("rules", a, t_ocr + t_a, text), ("layoutlmv3", b, t_ocr + t_b, text),
                                        ("donut", c, t_c, None)):
            row = {"id": doc_id, "pred": pred, "seconds": secs}
            if ocr_text is not None:
                row["ocr_text"] = ocr_text
            out[m].write(json.dumps(row, ensure_ascii=False) + "\n")
        print(doc_id, flush=True)
    for fh in out.values():
        fh.close()


if __name__ == "__main__":
    main()
