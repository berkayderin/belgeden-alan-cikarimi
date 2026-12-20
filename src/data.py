"""Veri yolları ve bölünmeler için ortak yardımcılar."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SROIE = DATA / "sroie"
SPLITS = DATA / "splits"
FIELDS = ("company", "date", "address", "total")
SEED = 42


def _folder(doc_id):
    # doc_id "train_012" ya da "test_045": klasör adı ön ekten gelir; "tr_1150": TR-Fiş-50,
    # "own_001": kendi topladığımız fişler
    prefix = doc_id.split("_")[0]
    return {"tr": DATA / "tr_fis", "own": DATA / "own_fis"}.get(prefix, SROIE / prefix)


def image_path(doc_id):
    return _folder(doc_id) / "img" / f"{doc_id}.jpg"


def load_gold(doc_id):
    return json.loads((_folder(doc_id) / "key" / f"{doc_id}.json").read_text())


def load_gt_words(doc_id):
    """Veri setinin kendi (hatasız) OCR'ı: [{"text", "bbox"}]."""
    return json.loads((_folder(doc_id) / "box" / f"{doc_id}.json").read_text())


def load_ocr_words(doc_id, engine):
    """engine="gt" veri setinin OCR'ı, "tesseract" bizim önbelleğe aldığımız OCR."""
    if engine == "gt":
        return load_gt_words(doc_id)
    return json.loads((DATA / "ocr" / engine / f"{doc_id}.json").read_text())


def load_split(name, part):
    """name: "standard" ya da "template"; part: "train" ya da "test"."""
    return json.loads((SPLITS / f"{name}.json").read_text())[part]
