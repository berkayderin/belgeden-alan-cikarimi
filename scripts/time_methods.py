"""Yöntemlerin fiş başına süresini adil ölçer: aynı makine, tek süreç, OCR dahil, ısınma sonrası.

Standart testten seed=42 ile seçilen 30 fiş kullanılır. Eğitim sürerken çalıştırmayın (GPU paylaşılır).

Çıktı: results/metrics/timing.json
Kullanım:
    python scripts/time_methods.py
"""
import json
import platform
import random
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import ROOT, SEED, image_path, load_split  # noqa: E402
from src.ocr.tesseract_ocr import ocr_words  # noqa: E402
from src.rules.extractor import extract  # noqa: E402

N = 30


def main():
    ids = list(load_split("standard", "test"))
    random.Random(SEED).shuffle(ids)
    ids = ids[:N]

    methods = {"rules_tesseract": lambda img: extract(ocr_words(img))}
    models = ROOT / "models"
    if (models / "layoutlmv3_tesseract_standard").exists():
        from src.layoutlmv3.labeling import prepare_words
        from src.layoutlmv3.train import Predictor
        layout = Predictor(models / "layoutlmv3_tesseract_standard")
        methods["layoutlmv3_tesseract"] = lambda img: layout(img, prepare_words(ocr_words(img), "tesseract"))
    if (models / "donut_standard").exists():
        from src.donut.model import DonutExtractor
        donut = DonutExtractor(models / "donut_standard")
        methods["donut"] = donut

    images = [Image.open(image_path(d)).convert("RGB") for d in ids]
    result = {"machine": f"{platform.machine()} {platform.platform()}", "n": N, "seconds_per_doc": {}}
    for name, fn in methods.items():
        fn(images[0])  # ısınma (model yükleme, MPS derleme)
        t0 = time.perf_counter()
        for img in images:
            fn(img)
        result["seconds_per_doc"][name] = (time.perf_counter() - t0) / N
        print(f"{name}: {result['seconds_per_doc'][name]:.3f} sn/fiş", flush=True)
    (ROOT / "results" / "metrics" / "timing.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
