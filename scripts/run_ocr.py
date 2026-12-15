"""Bütün SROIE fişlerini Tesseract'tan geçirip data/ocr/tesseract/ altına önbelleğe alır.

OCR bir kez yapılır; A ve B yöntemleri aynı çıktıyı okur (fark yalnızca çıkarım adımından gelsin).

Kullanım:
    python scripts/run_ocr.py            # bütün fişler
    python scripts/run_ocr.py --limit 5  # hızlı deneme
"""
import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import DATA, SROIE, image_path  # noqa: E402
from src.ocr.tesseract_ocr import ocr_words  # noqa: E402

OUT = DATA / "ocr" / "tesseract"


def work(doc_id):
    out = OUT / f"{doc_id}.json"
    if out.exists():
        return 0.0
    t0 = time.perf_counter()
    lang = "tur" if doc_id.startswith("tr_") else "eng"  # TR-Fiş-50 Türkçe modelle okunur
    words = ocr_words(image_path(doc_id), lang=lang)
    out.write_text(json.dumps(words, ensure_ascii=False))
    return time.perf_counter() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    ids = sorted(p.stem for p in [*SROIE.glob("*/img/*.jpg"), *(DATA / "tr_fis").glob("img/*.jpg")])
    ids = ids[: args.limit]
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(args.workers) as pool:
        times = [t for t, d in zip(pool.imap(work, ids, chunksize=4), ids) if t > 0 and not d.startswith("tr_")]
    if len(times) > 100:  # yalnızca tam SROIE koşusunun süresi kaydedilir (Türkçe fişler hariç)
        avg = sum(times) / len(times)
        print(f"{len(times)} fiş OCR'landı, fiş başına ortalama {avg:.2f} sn")
        (DATA / "ocr" / "tesseract_timing.json").write_text(
            json.dumps({"n": len(times), "seconds_per_doc": avg}))
    print(f"toplam {len(list(OUT.glob('*.json')))} OCR dosyası: {OUT}")


if __name__ == "__main__":
    main()
