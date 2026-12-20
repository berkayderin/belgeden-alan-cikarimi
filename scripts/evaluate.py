"""Bir tahmin dosyasını puanlar ve sonuçları results/metrics/ altına yazar.

Tahmin dosyası (JSONL), her satır bir fiş:
    {"id": "test_000", "pred": {"company": ..., "date": ..., "address": ..., "total": ...},
     "seconds": 0.21, "ocr_text": "..."}        # ocr_text isteğe bağlı, hata tipolojisi için

Kullanım:
    python scripts/evaluate.py results/preds/rules_tesseract_standard.jsonl
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import FIELDS, ROOT, load_gold  # noqa: E402
from src.eval.metrics import ERROR_TYPES, bootstrap_ci, error_type, score_doc  # noqa: E402


def evaluate(pred_path):
    rows = [json.loads(line) for line in Path(pred_path).read_text().splitlines() if line.strip()]
    per_field = {f: {"exact_raw": [], "exact": [], "sim": []} for f in FIELDS}
    errors = {f: Counter() for f in FIELDS}
    for r in rows:
        gold = load_gold(r["id"])
        s = score_doc(r["pred"], {f: gold.get(f) or "" for f in FIELDS})
        for f in FIELDS:
            if gold.get(f) is None:  # fişte basılı değil (ör. own_031'in tarihi): puanlanmaz
                for k in per_field[f]:
                    per_field[f][k].append(np.nan)
                continue
            for k, v in s[f].items():
                per_field[f][k].append(v)
            errors[f][error_type(f, r["pred"].get(f, ""), gold.get(f, ""), r.get("ocr_text"))] += 1

    report = {"file": str(pred_path), "n": len(rows), "fields": {}}
    for f in FIELDS:
        ex = [v for v in per_field[f]["exact"] if not np.isnan(v)]
        lo, hi = bootstrap_ci(ex)
        report["fields"][f] = {
            "exact_raw": float(np.nanmean(per_field[f]["exact_raw"])),
            "exact": float(np.mean(ex)),
            "exact_ci95": [lo, hi],
            "sim": float(np.nanmean(per_field[f]["sim"])),
            "errors": {k: errors[f][k] for k in ERROR_TYPES},
        }
    doc_mean = np.nanmean([[per_field[f]["exact"][i] for f in FIELDS] for i in range(len(rows))], axis=1)
    report["mean_exact"] = float(doc_mean.mean())
    report["mean_exact_ci95"] = list(bootstrap_ci(doc_mean))
    secs = [r["seconds"] for r in rows if "seconds" in r]
    report["seconds_per_doc"] = float(np.mean(secs)) if secs else None
    return report


def to_markdown(rep):
    lines = [
        f"**{Path(rep['file']).stem}** (n={rep['n']}, fiş başına {rep['seconds_per_doc']:.3f} sn)",
        "",
        "| Alan | Tam eşleşme (ham) | Tam eşleşme (normalize) | %95 GA | Benzerlik |"
        " Biçim | OCR | Konum | Eksik |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for f, m in rep["fields"].items():
        e = m["errors"]
        lines.append(
            f"| {f} | {m['exact_raw']:.3f} | **{m['exact']:.3f}** | "
            f"{m['exact_ci95'][0]:.3f}–{m['exact_ci95'][1]:.3f} | {m['sim']:.3f} | "
            f"{e['bicim']} | {e['ocr']} | {e['konum']} | {e['eksik']} |")
    lo, hi = rep["mean_exact_ci95"]
    lines.append(f"| **ortalama** | | **{rep['mean_exact']:.3f}** | {lo:.3f}–{hi:.3f} | | | | | |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("preds", nargs="+")
    args = ap.parse_args()
    out = ROOT / "results" / "metrics"
    out.mkdir(parents=True, exist_ok=True)
    for p in args.preds:
        rep = evaluate(p)
        stem = Path(p).stem
        (out / f"{stem}.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
        md = to_markdown(rep)
        (out / f"{stem}.md").write_text(md + "\n")
        print(md, "\n")


if __name__ == "__main__":
    main()
