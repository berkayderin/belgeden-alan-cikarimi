"""TR-Fiş-50: gerçek Türkçe fişlerden 50'lik test kümesi.

Kaynak: SCU-CENG/Receipt-Dataset (1.068 Türk fişi; README'de lisans MIT), sabit commit.
Firma, tarih ve toplamı dolu olan fişlerden seed=42 ile 50 tanesi seçilir ve indirilir.
Etiketlerde adres yoktur; Türkçe deneyde company, date, total ölçülür.

Görseller kişisel veri içerebilir: depoya konmaz (.gitignore), sunucuya yüklenmez.

--train ile geri kalan fişler de eğitim kümesi olarak indirilir (Türkçe ince ayar deneyi).
Test kümesi aynı kalır; test fişlerinin satıcıları eğitime alınmaz (şablon ayrık).

Çıktı:
    data/tr_fis/img/<id>.jpg      orijinal fotoğraf (uzun kenar 2000 piksele küçültülmüş)
    data/tr_fis/key/<id>.json     {"company", "date", "address": "", "total"}
    data/splits/tr_fis.json       {"train": [...], "test": [...]}

Kullanım:
    python scripts/download_tr_fis.py            # yalnızca TR-Fiş-50
    python scripts/download_tr_fis.py --train    # + eğitim kümesi
"""
import argparse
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
from scripts.make_splits import vendor_key  # noqa: E402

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


def gold_of(key_path):
    k = json.loads(fetch(key_path))
    return {"company": k.get("company", "").strip(), "date": k.get("date", "").strip(),
            "address": "", "total": k.get("total_amount", "").strip()}


def save(doc_id, image_file, gold):
    if not (OUT / "img" / f"{doc_id}.jpg").exists():
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(fetch(image_file)))).convert("RGB")
        img.thumbnail((2000, 2000))
        img.save(OUT / "img" / f"{doc_id}.jpg", quality=92)
    (OUT / "key" / f"{doc_id}.json").write_text(json.dumps(gold, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", action="store_true", help="kalan fişleri eğitim kümesi olarak da indir")
    args = ap.parse_args()

    files = list_files()
    images = {Path(p).stem: p for p in files if p.startswith("Original Image/")}
    keys = sorted(p for p in files if p.startswith("Infromation Extraction Json/"))
    candidates = [(Path(p).stem, p) for p in keys if Path(p).stem in images]
    random.Random(SEED).shuffle(candidates)

    (OUT / "img").mkdir(parents=True, exist_ok=True)
    (OUT / "key").mkdir(parents=True, exist_ok=True)
    test, rest = [], []
    for doc, key_path in candidates:
        if len(test) == N:
            rest.append((doc, key_path))
            continue
        gold = gold_of(key_path)
        if not (gold["company"] and gold["date"] and gold["total"]):
            continue
        save(f"tr_{doc}", images[doc], gold)
        test.append(f"tr_{doc}")
        print(f"{len(test):2d}/{N} tr_{doc}", flush=True)

    train = []
    if args.train:
        test_vendors = {vendor_key(json.loads((OUT / "key" / f"{d}.json").read_text())["company"]) for d in test}
        for doc, key_path in rest:
            gold = gold_of(key_path)
            if not (gold["company"] and gold["date"] and gold["total"]):
                continue
            if vendor_key(gold["company"]) in test_vendors:
                continue
            save(f"tr_{doc}", images[doc], gold)
            train.append(f"tr_{doc}")
            if len(train) % 50 == 0:
                print(f"eğitim: {len(train)}", flush=True)

    SPLITS.mkdir(parents=True, exist_ok=True)
    (SPLITS / "tr_fis.json").write_text(json.dumps({"train": sorted(train), "test": sorted(test)}, indent=1))
    print(f"TR-Fiş: {len(test)} test, {len(train)} eğitim fişi -> {OUT}")


if __name__ == "__main__":
    main()
