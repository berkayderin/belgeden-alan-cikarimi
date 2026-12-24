"""Gradio demo: fiş görüntüsü yükle, yöntemlerin bulduğu alanları yan yana gör.

A (Tesseract + kurallar) her zaman; B ve C, eğitilmiş modelleri models/ altında varsa eklenir.
SROIE örneklerinden biri seçilirse doğru cevap da gösterilir ve her alan ✓/✗ ile işaretlenir.

Çalıştırma:
    python app/app.py          # http://127.0.0.1:7860
"""
import sys
import time
from pathlib import Path

import gradio as gr
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import FIELDS, SROIE, load_gold  # noqa: E402
from src.eval.normalize import normalize  # noqa: E402
from src.ocr.tesseract_ocr import ocr_words  # noqa: E402
from src.rules.extractor import extract  # noqa: E402

FIELD_COLORS = {"company": "#d62728", "date": "#1f77b4", "address": "#2ca02c", "total": "#ff7f0e"}
EXAMPLE_IDS = ["test_000", "test_007", "test_021", "test_050", "test_101", "test_200"]


def run_rules(image):
    """A yöntemi. Döndürür: (alanlar, OCR kelimeleri)."""
    words = ocr_words(image)
    return extract(words), words


def load_methods():
    """Yöntem adı -> fonksiyon(image) -> (alanlar, kelimeler ya da None).

    B ve C yalnızca eğitilmiş modelleri models/ altında varsa eklenir.
    """
    methods = {"A · Tesseract + kurallar": run_rules}
    models = Path(__file__).resolve().parent.parent / "models"
    if (models / "layoutlmv3_tesseract_standard").exists():
        from src.layoutlmv3.labeling import prepare_words
        from src.layoutlmv3.train import Predictor
        layout = Predictor(models / "layoutlmv3_tesseract_standard")

        def run_layoutlmv3(image):
            words = ocr_words(image)
            return layout(image, prepare_words(words, "tesseract")), words
        methods["B · Tesseract + LayoutLMv3"] = run_layoutlmv3
    if (models / "donut_standard").exists():
        from src.donut.model import DonutExtractor
        donut = DonutExtractor(models / "donut_standard")
        methods["C · Donut (OCR'sız)"] = lambda image: (donut(image), None)
    return methods


METHODS = load_methods()


def draw_boxes(image, words, pred):
    """OCR kutularını çizer; bir alanın değerinde geçen kelimeler o alanın rengiyle boyanır."""
    img = image.convert("RGB").copy()
    d = ImageDraw.Draw(img)
    tokens = {f: set((pred.get(f) or "").upper().split()) for f in FIELDS}
    for w in words:
        color, width = "#bbbbbb", 1
        for f in FIELDS:
            if w["text"].upper() in tokens[f]:
                color, width = FIELD_COLORS[f], 3
                break
        d.rectangle(w["bbox"], outline=color, width=width)
    return img


def gold_for(path):
    """Görüntü bir SROIE örneğiyse doğru cevabı döndürür."""
    doc_id = Path(path).stem
    try:
        return load_gold(doc_id)
    except (FileNotFoundError, IndexError):
        return None


def analyze(path):
    if path is None:
        return None, [], "Önce bir fiş görüntüsü yükleyin.", ""
    image = Image.open(path)
    gold = gold_for(path)

    results, timings, words_a = {}, {}, []
    for name, fn in METHODS.items():
        t0 = time.perf_counter()
        pred, words = fn(image)
        timings[name] = time.perf_counter() - t0
        results[name] = pred
        if words and not words_a:
            words_a = words

    rows = []
    for f in FIELDS:
        row = [f]
        for name in METHODS:
            v = results[name].get(f, "")
            if gold is not None:
                v = ("✓ " if normalize(f, v) == normalize(f, gold[f]) else "✗ ") + v
            row.append(v)
        if gold is not None:
            row.append(gold[f])
        rows.append(row)

    first = next(iter(METHODS))
    boxed = draw_boxes(image, words_a, results[first]) if words_a else image
    info = " · ".join(f"**{n}**: {t:.2f} sn" for n, t in timings.items())
    if gold is None:
        info += "  \n_Yüklenen görüntü bir SROIE örneği değil; doğru cevap yok._"
    ocr_text = " ".join(w["text"] for w in words_a)
    return boxed, rows, info, ocr_text


def headers(with_gold):
    return ["alan", *METHODS] + (["doğru cevap"] if with_gold else [])


def analyze_ui(path):
    boxed, rows, info, ocr_text = analyze(path)
    with_gold = bool(rows) and len(rows[0]) > len(METHODS) + 1
    return boxed, gr.update(value=rows, headers=headers(with_gold)), info, ocr_text


with gr.Blocks(title="Fişten Alan Çıkarımı") as demo:
    gr.Markdown(
        "# Fişten Alan Çıkarımı\n"
        "Fiş görüntüsü yükleyin; **company, date, address, total** alanları çıkarılır. "
        "Görüntü yalnızca bu uygulamanın çalıştığı makinede işlenir; bulut OCR veya yapay zekâ API'si kullanılmaz. "
        "İnternetteki sürümde yüklenen görüntü sunucuya gider: kişisel fiş yüklemeyin.  \n"
        "Renkler: <span style='color:#d62728'>unvan</span> · <span style='color:#1f77b4'>tarih</span> · "
        "<span style='color:#2ca02c'>adres</span> · <span style='color:#ff7f0e'>toplam</span>. "
        "_OCR kutuları A ve B için; C (Donut) OCR kullanmaz._"
    )
    with gr.Row():
        with gr.Column(scale=1):
            inp = gr.Image(type="filepath", label="Fiş görüntüsü")
            btn = gr.Button("Alanları çıkar", variant="primary")
            gr.Examples(
                examples=[[str(SROIE / "test" / "img" / f"{i}.jpg")] for i in EXAMPLE_IDS],
                inputs=inp, label="SROIE test örnekleri",
            )
        with gr.Column(scale=1):
            out_img = gr.Image(label="OCR kutuları", type="pil")
        with gr.Column(scale=1):
            table = gr.Dataframe(headers=headers(False), label="Bulunan alanlar", wrap=True)
            info = gr.Markdown()
            with gr.Accordion("Ham OCR metni", open=False):
                ocr_box = gr.Textbox(lines=10, show_label=False)

    btn.click(analyze_ui, inputs=inp, outputs=[out_img, table, info, ocr_box])
    inp.change(analyze_ui, inputs=inp, outputs=[out_img, table, info, ocr_box])


if __name__ == "__main__":
    demo.launch()
