"""results/metrics/*.json dosyalarından özet tabloları üretir (Markdown + LaTeX).

Çıktı:
    results/tables.md         README için
    paper/tables/*.tex        makale için

Kullanım:
    python scripts/make_tables.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import FIELDS, ROOT  # noqa: E402

METRICS = ROOT / "results" / "metrics"
METHODS = [
    ("rules_tesseract", "A · Tesseract + kurallar"),
    ("rules_gt", "A* · hatasız OCR + kurallar"),
    ("layoutlmv3_tesseract", "B · Tesseract + LayoutLMv3"),
    ("layoutlmv3star_gt", "B* · hatasız OCR + LayoutLMv3"),
    ("donut", "C · Donut"),
]
# Türkçe fişlerle ince ayarlı modeller (yalnızca TR-Fiş-50 tablosunda)
TR_FT = [
    ("layoutlmv3_tesseract", "B · LayoutLMv3, Türkçe ince ayarlı"),
    ("donut", "C · Donut, Türkçe ince ayarlı"),
]
# Kendi topladığımız tek mağaza fişleri: SROIE'de eğitilmiş modeller, Türkçe OCR (run_own_fis.py)
OWN = [
    ("rules_own_fis", "A · Tesseract + kurallar"),
    ("layoutlmv3_own_fis", "B · Tesseract + LayoutLMv3"),
    ("donut_own_fis", "C · Donut"),
]
SPLITS = [("standard", "Standart bölünme"), ("template", "Şablon ayrık bölünme"),
          ("tr_fis", "TR-Fiş-50 (Türkçe, yalnızca test)"), ("own_fis", "TM-43 (tek mağaza, kendi fişlerimiz)")]
ERRORS = [("bicim", "Biçim"), ("ocr", "OCR"), ("konum", "Konum"), ("eksik", "Eksik")]


def timing(stem):
    """Adil süre ölçümü (time_methods.py) varsa onu kullan; hatasız OCR'lı kontrollerde süre yok."""
    p = METRICS / "timing.json"
    t = json.loads(p.read_text())["seconds_per_doc"] if p.exists() else {}
    return t.get(stem)


def load(stem):
    p = METRICS / f"{stem}.json"
    return json.loads(p.read_text()) if p.exists() else None


def secs_fmt(x):
    return "–" if x is None else f"{x:.2f}".replace(".", ",")


def fmt(x):
    return f"{x:.3f}".replace(".", ",")


def accuracy_rows(split):
    rows = []
    if split == "own_fis":
        methods = [(stem, label, "") for stem, label in OWN]
    else:
        methods = [(f"{stem}_{split}", label, stem) for stem, label in METHODS]
    if split == "tr_fis":
        methods += [(f"{stem}_{split}_ft", label, stem) for stem, label in TR_FT]
    for name, label, timing_stem in methods:
        m = load(name)
        if m is None:
            continue
        fields = FIELDS if split != "tr_fis" else ("company", "date", "total")
        vals = [m["fields"][f]["exact"] for f in fields]
        if split == "tr_fis":
            mean, (lo, hi) = sum(vals) / len(vals), (None, None)
        else:
            # fiş başına ortalama; basılı olmayan alan (ör. TM-43'te bir tarih) sayılmaz
            mean, (lo, hi) = m["mean_exact"], m["mean_exact_ci95"]
        secs = m["seconds_per_doc"] if split == "own_fis" else timing(timing_stem)
        rows.append((label, fields, vals, mean, (lo, hi), secs, m["n"]))
    return rows


def markdown():
    out = []
    for split, title in SPLITS:
        rows = accuracy_rows(split)
        if not rows:
            continue
        fields = rows[0][1]
        out.append(f"**{title} (n={rows[0][6]})**\n")
        out.append("| Yöntem | " + " | ".join(fields) + " | ortalama | sn/fiş |")
        out.append("|---|" + "---|" * (len(fields) + 2))
        for label, _, vals, mean, (lo, hi), secs, _ in rows:
            ci = f" ({fmt(lo)}–{fmt(hi)})" if lo is not None else ""
            out.append(f"| {label} | " + " | ".join(fmt(v) for v in vals)
                       + f" | **{fmt(mean)}**{ci} | {secs_fmt(secs)} |")
        out.append("")
    # Hata türleri (standart bölünme, alanlar toplamı)
    out.append("**Hata türleri (standart bölünme, dört alanın toplamı)**\n")
    out.append("| Yöntem | " + " | ".join(e[1] for e in ERRORS) + " |")
    out.append("|---|" + "---|" * len(ERRORS))
    for stem, label in METHODS:
        m = load(f"{stem}_standard")
        if m is None:
            continue
        counts = [sum(m["fields"][f]["errors"][e] for f in FIELDS) for e, _ in ERRORS]
        out.append(f"| {label} | " + " | ".join(str(c) for c in counts) + " |")
    return "\n".join(out) + "\n"


def latex():
    tables = {}
    for split, title in SPLITS:
        rows = accuracy_rows(split)
        if not rows:
            continue
        fields = rows[0][1]
        lines = [
            "\\begin{tabular}{l" + "c" * (len(fields) + 2) + "}",
            "\\toprule",
            "Yöntem & " + " & ".join(f"\\texttt{{{f}}}" for f in fields) + " & Ortalama & sn/fiş \\\\",
            "\\midrule",
        ]
        best = [max(r[2][i] for r in rows) for i in range(len(fields))]
        for label, _, vals, mean, (lo, hi), secs, _ in rows:
            cells = [f"\\textbf{{{fmt(v)}}}" if v == b and b > 0 else fmt(v) for v, b in zip(vals, best)]
            ci = f" \\scriptsize({fmt(lo)}--{fmt(hi)})" if lo is not None else ""
            lines.append(label.replace("*", "$^*$").replace("·", "--") + " & " + " & ".join(cells)
                         + f" & {fmt(mean)}{ci} & {secs_fmt(secs)} \\\\")
        lines += ["\\bottomrule", "\\end{tabular}"]
        tables[f"acc_{split}"] = "\n".join(lines)

    lines = ["\\begin{tabular}{l" + "c" * len(ERRORS) + "}", "\\toprule",
             "Yöntem & " + " & ".join(e[1] for e in ERRORS) + " \\\\", "\\midrule"]
    for stem, label in METHODS:
        m = load(f"{stem}_standard")
        if m is None:
            continue
        counts = [sum(m["fields"][f]["errors"][e] for f in FIELDS) for e, _ in ERRORS]
        lines.append(label.replace("*", "$^*$").replace("·", "--") + " & "
                     + " & ".join(str(c) for c in counts) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    tables["errors_standard"] = "\n".join(lines)
    return tables


def main():
    (ROOT / "results" / "tables.md").write_text(markdown())
    tex_dir = ROOT / "paper" / "tables"
    tex_dir.mkdir(parents=True, exist_ok=True)
    for name, body in latex().items():
        (tex_dir / f"{name}.tex").write_text(body + "\n")
    print(markdown())


if __name__ == "__main__":
    main()
