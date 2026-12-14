"""TR-Fiş-50: gerçek Türkçe fişlerden 50'lik test kümesi.

Kaynak: SCU-CENG/Receipt-Dataset (1.068 Türk fişi; README'de lisans MIT), sabit commit.
Firma, tarih ve toplamı dolu olan fişlerden seed=42 ile 50 tanesi seçilir ve indirilir.
Etiketlerde adres yoktur; Türkçe deneyde company, date, total ölçülür.

Görseller kişisel veri içerebilir: depoya konmaz (.gitignore), sunucuya yüklenmez.

Çıktı:
    data/tr_fis/img/<id>.jpg      orijinal fotoğraf (uzun kenar 2000 piksele küçültülmüş)
    data/tr_fis/key/<id>.json     {"company", "date", "address": "", "total"}
    data/splits/tr_fis.json       {"test": [...]}

Kullanım:
    python scripts/download_tr_fis.py
"""
import io
import json
import random
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import DATA, SEED, SPLITS  # noqa: E402

REPO = "SCU-CENG/Receipt-Dataset"
COMMIT = "f88a3cbf8c04be5e86460b7f19c5e11fa14df305"
RAW = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"
N = 50
OUT = DATA / "tr_fis"


def fetch(path):
    url = RAW + urllib.parse.quote(path)
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def list_files():
    url = f"https://api.github.com/repos/{REPO}/git/trees/{COMMIT}?recursive=1"
    with urllib.request.urlopen(url, timeout=60) as r:
        tree = json.load(r)["tree"]
    return [t["path"] for t in tree if t["type"] == "blob"]


def main():
    files = list_files()
    images = {Path(p).stem: p for p in files if p.startswith("Original Image/")}
    keys = sorted(p for p in files if p.startswith("Infromation Extraction Json/"))

    candidates = []
    for p in keys:
        doc = Path(p).stem
        if doc not in images:
            continue
        candidates.append((doc, p))
    random.Random(SEED).shuffle(candidates)

    (OUT / "img").mkdir(parents=True, exist_ok=True)
    (OUT / "key").mkdir(parents=True, exist_ok=True)
    chosen = []
    for doc, key_path in candidates:
        if len(chosen) == N:
            break
        k = json.loads(fetch(key_path))
        gold = {"company": k.get("company", "").strip(), "date": k.get("date", "").strip(),
                "address": "", "total": k.get("total_amount", "").strip()}
        if not (gold["company"] and gold["date"] and gold["total"]):
            continue
        doc_id = f"tr_{doc}"
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(fetch(images[doc])))).convert("RGB")
        img.thumbnail((2000, 2000))
        img.save(OUT / "img" / f"{doc_id}.jpg", quality=92)
        (OUT / "key" / f"{doc_id}.json").write_text(json.dumps(gold, ensure_ascii=False, indent=1))
        chosen.append(doc_id)
        print(f"{len(chosen):2d}/{N} {doc_id}", flush=True)

    SPLITS.mkdir(parents=True, exist_ok=True)
    (SPLITS / "tr_fis.json").write_text(json.dumps({"train": [], "test": sorted(chosen)}, indent=1))
    print(f"TR-Fiş-50 hazır: {OUT}")


if __name__ == "__main__":
    main()
