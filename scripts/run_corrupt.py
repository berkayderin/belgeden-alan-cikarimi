"""Bozulma deneyi: her bozulma seviyesinde yöntemleri çalıştırır, puanlar ve eğrileri çizer.

Standart bölünmenin testinden seed=42 ile seçilen sabit 100 fiş kullanılır.
Bir yöntem için eğitilmiş model yoksa o yöntem atlanır.

Çıktı:
    data/ocr/corrupt/<tür>_<seviye>/<id>.json         bozulmuş görüntünün Tesseract OCR'ı
    results/preds/corrupt/<yöntem>_<tür>_<seviye>.jsonl
    results/metrics/corrupt.csv, results/figures/corrupt_<tür>.png

Kullanım:
    python scripts/run_corrupt.py                       # bütün yöntemler
    python scripts/run_corrupt.py --methods rules       # yalnızca A
"""
import argparse
import csv
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.corrupt.corrupt import LEVELS, corrupt  # noqa: E402
from src.data import DATA, FIELDS, ROOT, SEED, image_path, load_split  # noqa: E402
from src.ocr.tesseract_ocr import ocr_words  # noqa: E402

N_DOCS = 100
OCR_DIR = DATA / "ocr" / "corrupt"
PRED_DIR = ROOT / "results" / "preds" / "corrupt"


def subset():
    ids = list(load_split("standard", "test"))
    random.Random(SEED).shuffle(ids)
    return sorted(ids[:N_DOCS])


def _ocr_job(args):
    doc_id, kind, level = args
    out = OCR_DIR / f"{kind}_{level}" / f"{doc_id}.json"
    if out.exists():
        return 0.0
    img = corrupt(Image.open(image_path(doc_id)), kind, level)
    t0 = time.perf_counter()
    words = ocr_words(img)
    out.write_text(json.dumps(words, ensure_ascii=False))
    return time.perf_counter() - t0


def run_ocr(ids, workers):
    jobs = []
    for kind, levels in LEVELS.items():
        for level in levels:
            (OCR_DIR / f"{kind}_{level}").mkdir(parents=True, exist_ok=True)
            jobs += [(d, kind, level) for d in ids]
    with Pool(workers) as pool:
        list(pool.imap_unordered(_ocr_job, jobs, chunksize=8))


def load_words(kind, level, doc_id):
    return json.loads((OCR_DIR / f"{kind}_{level}" / f"{doc_id}.json").read_text())


def method_runners(names):
    """Yöntem adı -> fonksiyon(image, words) -> alanlar. Modeli olmayan yöntem atlanır."""
    runners = {}
    if "rules" in names:
        from src.rules.extractor import extract
        runners["rules"] = lambda image, words: extract(words)
    if "layoutlmv3" in names:
        model_dir = ROOT / "models" / "layoutlmv3_tesseract_standard"
        if model_dir.exists():
            from src.layoutlmv3.labeling import prepare_words
            from src.layoutlmv3.train import Predictor
            pred = Predictor(model_dir)
            runners["layoutlmv3"] = lambda image, words: pred(image, prepare_words(words, "tesseract"))
        else:
            print("LayoutLMv3 modeli yok, atlandı")
    if "donut" in names:
        model_dir = ROOT / "models" / "donut_standard"
        if model_dir.exists():
            from src.donut.model import DonutExtractor
            donut = DonutExtractor(model_dir)
            runners["donut"] = lambda image, words: donut(image)
        else:
            print("Donut modeli yok, atlandı")
    return runners


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods", nargs="+", default=["rules", "layoutlmv3", "donut"])
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    ids = subset()
    print(f"{len(ids)} fiş, OCR başlıyor", flush=True)
    run_ocr(ids, args.workers)

    from scripts.evaluate import evaluate
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    runners = method_runners(args.methods)
    rows = []
    for name, fn in runners.items():
        for kind, levels in LEVELS.items():
            for level in levels:
                out = PRED_DIR / f"{name}_{kind}_{level}.jsonl"
                with out.open("w") as fh:
                    for doc_id in ids:
                        img = corrupt(Image.open(image_path(doc_id)), kind, level)
                        words = load_words(kind, level, doc_id)
                        t0 = time.perf_counter()
                        pred = fn(img, words)
                        fh.write(json.dumps({"id": doc_id, "pred": pred,
                                             "seconds": time.perf_counter() - t0}) + "\n")
                rep = evaluate(out)
                row = {"method": name, "kind": kind, "level": level, "mean": rep["mean_exact"]}
                row.update({f: rep["fields"][f]["exact"] for f in FIELDS})
                rows.append(row)
                print(row, flush=True)

    # Daha önce çalışmış yöntemlerin sonuçlarını koru: CSV'yi birleştir
    csv_path = ROOT / "results" / "metrics" / "corrupt.csv"
    old = []
    if csv_path.exists():
        with csv_path.open() as fh:
            old = [r for r in csv.DictReader(fh) if r["method"] not in runners]
    with csv_path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["method", "kind", "level", "mean", *FIELDS])
        w.writeheader()
        w.writerows(old + rows)
    plot(csv_path)


def plot(csv_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with csv_path.open() as fh:
        rows = list(csv.DictReader(fh))
    fig_dir = ROOT / "results" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    titles = {"blur": "Gauss bulanıklığı (σ)", "scale": "Çözünürlük oranı", "jpeg": "JPEG kalitesi"}
    labels = {"rules": "A · Kurallar", "layoutlmv3": "B · LayoutLMv3", "donut": "C · Donut"}
    for kind, levels in LEVELS.items():
        fig, axes = plt.subplots(1, len(FIELDS), figsize=(14, 3.2), sharey=True)
        for ax, f in zip(axes, FIELDS):
            for m in labels:
                pts = [(float(r["level"]), float(r[f])) for r in rows if r["method"] == m and r["kind"] == kind]
                if pts:
                    pts.sort(key=lambda p: levels.index(type(levels[0])(p[0])))
                    ax.plot(range(len(pts)), [p[1] for p in pts], marker="o", label=labels[m])
            ax.set_xticks(range(len(levels)), [str(l) for l in levels])
            ax.set_title(f)
            ax.set_ylim(0, 1)
            ax.grid(alpha=0.3)
        axes[0].set_ylabel("tam eşleşme")
        axes[-1].legend(fontsize=8)
        fig.suptitle(titles[kind])
        fig.tight_layout()
        fig.savefig(fig_dir / f"corrupt_{kind}.png", dpi=150)
        plt.close(fig)

    # Makaledeki Şekil 2: üç bozulma x dört alan tek görselde, basılı boyutta okunur yazıyla
    colors = {"rules": "#257de0", "layoutlmv3": "#f47230", "donut": "#00b894"}
    markers = {"rules": "o", "layoutlmv3": "s", "donut": "^"}
    names = {"company": "Unvan", "date": "Tarih", "address": "Adres", "total": "Toplam"}
    plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 7.5})
    fig, axes = plt.subplots(len(LEVELS), len(FIELDS), figsize=(6.1, 3.0), sharey=True)
    for row, (kind, levels) in zip(axes, LEVELS.items()):
        for ax, f in zip(row, FIELDS):
            for m in labels:
                val = {float(r["level"]): float(r[f]) for r in rows if r["method"] == m and r["kind"] == kind}
                ax.plot(range(len(levels)), [val[float(x)] for x in levels], color=colors[m],
                        marker=markers[m], markersize=3.5, linewidth=1.3, label=labels[m])
            ax.set_xticks(range(len(levels)), [str(x).replace(".", ",") for x in levels])
            ax.set_ylim(0, 1)
            ax.set_yticks([0, 0.5, 1], ["0", "0,5", "1"])
            ax.grid(color="#e3e3e3", linewidth=0.5)
            ax.spines[["top", "right"]].set_visible(False)
            ax.tick_params(length=2, pad=2)
        row[0].set_ylabel(titles[kind].replace(" (σ)", " σ").replace("Gauss b", "B"))
    for ax, f in zip(axes[0], FIELDS):
        ax.set_title(names[f], fontsize=8, fontweight="bold")
    fig.legend(*axes[0][0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.06, 1, 1), h_pad=0.3, w_pad=0.6)
    fig.savefig(fig_dir / "corrupt_all.png", dpi=300)
    plt.close(fig)
    print(f"grafikler: {fig_dir}")


if __name__ == "__main__":
    main()
