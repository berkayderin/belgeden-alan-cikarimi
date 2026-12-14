"""SROIE veri kümesini indirir ve data/sroie/ altına dosya dosya açar.

Kaynak: Hugging Face rth/sroie-2019-v2 (ICDAR 2019 SROIE, tekrarlar ayıklanmış).
Sürüm REVISION ile sabitlenir; aynı komut her zaman aynı veriyi verir.

Çıktı:
    data/sroie/{train,test}/img/<id>.jpg   fiş görüntüsü
    data/sroie/{train,test}/box/<id>.json  veri setinin hatasız OCR'ı: [{"text", "bbox": [x0,y0,x1,y1]}]
    data/sroie/{train,test}/key/<id>.json  doğru cevaplar: company, date, address, total

Kullanım:
    python scripts/download_sroie.py
"""
import io
import json
from pathlib import Path

import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from PIL import Image

REPO_ID = "rth/sroie-2019-v2"
REVISION = "ede4bd3cd7e687bd5580d0e3f52cda1b4e9bac1c"
OUT = Path(__file__).resolve().parent.parent / "data" / "sroie"


def quad_to_box(quad):
    """Dört köşeyi ([x1..x4], [y1..y4]) [x0, y0, x1, y1] dikdörtgenine çevirir."""
    xs, ys = quad
    return [min(xs), min(ys), max(xs), max(ys)]


def export_split(split):
    path = hf_hub_download(
        REPO_ID, f"data/{split}-00000-of-00001.parquet",
        repo_type="dataset", revision=REVISION,
    )
    table = pq.read_table(path).to_pylist()
    for sub in ("img", "box", "key"):
        (OUT / split / sub).mkdir(parents=True, exist_ok=True)

    for i, row in enumerate(table):
        doc_id = f"{split}_{i:03d}"
        img = Image.open(io.BytesIO(row["image"]["bytes"])).convert("RGB")
        img.save(OUT / split / "img" / f"{doc_id}.jpg", quality=95)

        objs = row["objects"]
        words = [
            {"text": t, "bbox": quad_to_box(b)}
            for t, b in zip(objs["text"], objs["bbox"])
        ]
        (OUT / split / "box" / f"{doc_id}.json").write_text(
            json.dumps(words, ensure_ascii=False))
        (OUT / split / "key" / f"{doc_id}.json").write_text(
            json.dumps(objs["entities"], ensure_ascii=False, indent=1))
    print(f"{split}: {len(table)} fiş -> {OUT / split}")


if __name__ == "__main__":
    for split in ("train", "test"):
        export_split(split)
