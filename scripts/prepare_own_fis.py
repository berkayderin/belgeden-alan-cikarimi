"""Kendi topladığımız fiş fotoğraflarını etiketlemeye hazırlar (her şey bu bilgisayarda kalır).

data/own_fis/raw/*.JPG  ->  data/own_fis/orig/own_001.jpg ...
    telefonun döndürme bilgisi uygulanır, uzun kenar 2000 piksele küçültülür,
    EXIF (konum, cihaz) silinir. Maskelenmemiş hâl yalnızca yerelde, etiketleme içindir.
data/own_fis/draft/own_001.json
    A yönteminin (Tesseract tur + kurallar) tahmini: etiketleme sayfasında ön doldurma
    ve "Ham OCR metni" için. Doğru cevap değildir; etiketleyici her alanı kontrol eder.
data/own_fis/double.json
    İkinci etiketlemede kullanılacak fişler: %20, tohum 42.

Kullanım:
    python scripts/prepare_own_fis.py
"""
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import DATA, SEED  # noqa: E402
from src.ocr.tesseract_ocr import ocr_words  # noqa: E402
from src.rules.extractor import extract  # noqa: E402

OUT = DATA / "own_fis"


def main():
    raws = sorted(p for p in (OUT / "raw").iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".heic"))
    for sub in ("orig", "draft"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    ids = []
    for i, raw in enumerate(raws, 1):
        doc_id = f"own_{i:03d}"
        ids.append(doc_id)
        if not (OUT / "orig" / f"{doc_id}.jpg").exists():
            img = ImageOps.exif_transpose(Image.open(raw)).convert("RGB")
            img.thumbnail((2000, 2000))
            img.save(OUT / "orig" / f"{doc_id}.jpg", quality=92)  # exif verilmez: EXIF silinir
        draft = OUT / "draft" / f"{doc_id}.json"
        if not draft.exists():
            words = ocr_words(Image.open(OUT / "orig" / f"{doc_id}.jpg"), lang="tur")
            draft.write_text(json.dumps({"pred": extract(words), "ocr": " ".join(w["text"] for w in words)},
                                        ensure_ascii=False, indent=1))
        print(f"{doc_id} <- {raw.name}", flush=True)
    # İlk rastgele seçim kullanılmadı (kullanıcı başka fişler istedi); yeni seçim onun dışındakilerden
    rng = random.Random(SEED)
    k = round(len(ids) * 0.2)
    first = set(rng.sample(ids, k))
    double = sorted(rng.sample([i for i in ids if i not in first], k))
    (OUT / "double.json").write_text(json.dumps(double, indent=1))
    print(f"{len(ids)} fiş hazır; ikinci etiketleyici: {len(double)} fiş")


if __name__ == "__main__":
    main()
