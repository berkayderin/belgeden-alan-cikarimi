"""A yöntemini (kurallar) bir bölünmenin test kısmında çalıştırır.

--ocr tesseract : asıl A yolu (Tesseract OCR + kurallar)
--ocr gt        : kontrol; veri setinin hatasız OCR'ı + aynı kurallar (OCR hatasının maliyeti)

Süre: OCR önbellekten okunduğu için, fiş başına OCR süresi ayrıca ölçülüp eklenir.

Kullanım:
    python scripts/run_rules.py --split standard --ocr tesseract
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import ROOT, load_ocr_words, load_split  # noqa: E402
from src.rules.extractor import extract  # noqa: E402


def ocr_seconds():
    """run_ocr.py'nin yazdığı ortalama OCR süresi; yoksa 0."""
    p = ROOT / "data" / "ocr" / "tesseract_timing.json"
    return json.loads(p.read_text())["seconds_per_doc"] if p.exists() else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="standard", choices=["standard", "template", "tr_fis"])
    ap.add_argument("--ocr", default="tesseract", choices=["tesseract", "gt"])
    ap.add_argument("--part", default="test", choices=["train", "test"],
                    help="kurallar train üzerinde ayarlanır, rapor test üzerindendir")
    args = ap.parse_args()

    extra = ocr_seconds() if args.ocr == "tesseract" else 0.0
    suffix = "" if args.part == "test" else "_train"
    out = ROOT / "results" / "preds" / f"rules_{args.ocr}_{args.split}{suffix}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        for doc_id in load_split(args.split, args.part):
            words = load_ocr_words(doc_id, args.ocr)
            t0 = time.perf_counter()
            pred = extract(words)
            secs = time.perf_counter() - t0 + extra
            ocr_text = " ".join(w["text"] for w in words)
            fh.write(json.dumps({"id": doc_id, "pred": pred, "seconds": secs,
                                 "ocr_text": ocr_text}, ensure_ascii=False) + "\n")
    print(f"tahminler: {out}")


if __name__ == "__main__":
    main()
