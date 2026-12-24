"""Gradio demo sitesi: proje anlatımı, yöntemler, canlı demo ve sonuçlar sekmelerde.

A (Tesseract + kurallar) her zaman; B ve C, eğitilmiş modelleri models/ altında varsa eklenir.
SROIE örneklerinden biri seçilirse doğru cevap da gösterilir ve her alan ✓/✗ ile işaretlenir.

Çalıştırma:
    python app/app.py          # http://127.0.0.1:7860
"""
import json
import sys
import time
from functools import partial
from html import escape
from pathlib import Path

import gradio as gr
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pages  # noqa: E402
from src.data import FIELDS, SROIE, load_gold  # noqa: E402
from src.eval.normalize import norm_date, normalize, parse_amount  # noqa: E402
from src.ocr.tesseract_ocr import ocr_words  # noqa: E402
from src.rules.extractor import extract  # noqa: E402

FIELD_COLORS = {"company": "#d62728", "date": "#1f77b4", "address": "#2ca02c", "total": "#ff7f0e"}
FIELD_NAMES = {"company": "Unvan", "date": "Tarih", "address": "Adres", "total": "Toplam"}
EXAMPLE_IDS = ["test_007", "test_050", "test_101", "test_200", "test_021", "test_000"]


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
        methods["C · Donut"] = lambda image: (donut(image), None)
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


METHOD_HINTS = {"A": "OCR + elle yazılmış kurallar", "B": "OCR + eğitilmiş model", "C": "OCR'sız, uçtan uca model"}


def is_correct(field, value, gold):
    return normalize(field, value) == normalize(field, gold[field])


def status_line(results, gold):
    """Tablonun üstündeki cümle: çalışırken ilerleme, bitince kaç alanın doğru olduğu."""
    done, total = len(results), len(METHODS)
    if done < total:
        return f"<p class='durum'>⏳ Çalışıyor: {done}/{total} yöntem bitti. Lütfen bekleyin…</p>"
    if gold is None:
        return ("<p class='durum'>Bitti. Bu fişin doğru cevabı bilinmediği için ✓/✗ gösterilmez; "
                "sonuçları fişle kendiniz karşılaştırın.</p>")
    scores = " · ".join(
        f"{n[0]}: <b>{sum(is_correct(f, r.get(f) or '', gold) for f in FIELDS)}/{len(FIELDS)}</b>"
        for n, r in results.items())
    return f"<p class='durum'>Bitti. Bu fişte doğru bulunan bilgi sayısı: {scores}</p>"


def result_table(results, gold):
    """Alan x yöntem tablosu (HTML). Henüz bitmeyen yöntemin sütununda "çalışıyor…" yazar."""
    head = "<th>Bilgi</th>" + "".join(
        f"<th>{escape(n)}<small>{METHOD_HINTS[n[0]]}</small></th>" for n in METHODS)
    if gold is not None:
        head += "<th>Doğru cevap<small>veri setindeki etiket</small></th>"
    body = ""
    for f in FIELDS:
        row = f"<td><b>{FIELD_NAMES[f]}</b></td>"
        for name in METHODS:
            if name not in results:
                row += "<td class='bekle'>çalışıyor…</td>"
                continue
            v = results[name].get(f) or ""
            text = escape(v) or "<i>bulunamadı</i>"
            if gold is None:
                row += f"<td>{text}</td>"
            else:
                ok = is_correct(f, v, gold)
                row += f"<td class='{'dogru' if ok else 'yanlis'}'>{'✓' if ok else '✗'} {text}</td>"
        if gold is not None:
            row += f"<td>{escape(gold[f])}</td>"
        body += f"<tr>{row}</tr>"
    return pages.page(status_line(results, gold) + "<div class='sonuc'><table><thead><tr>" + head +
                      f"</tr></thead><tbody>{body}</tbody></table></div>")


def to_json(results):
    """Sonuçların kayıt biçimi: tarih YYYY-AA-GG, toplam sayı; bulunamayan bilgi null."""
    def record(pred):
        return {
            "unvan": pred.get("company") or None,
            "tarih": norm_date(pred["date"]) if pred.get("date") else None,
            "adres": pred.get("address") or None,
            "toplam": parse_amount(pred.get("total")),
        }
    return json.dumps({name: record(pred) for name, pred in results.items()}, ensure_ascii=False, indent=2)


def analyze(path):
    """Yöntemleri sırayla çalıştırır; her biri bitince sonucu ekrana gönderir."""
    if path is None:
        yield pages.EMPTY, "", "", None, ""
        return
    image = Image.open(path)
    gold = gold_for(path)
    results, timings, words_a, boxed = {}, {}, [], None
    yield result_table(results, gold), "", "", boxed, ""

    for name, fn in METHODS.items():
        t0 = time.perf_counter()
        results[name], words = fn(image)
        timings[name] = time.perf_counter() - t0
        if words and not words_a:
            words_a = words
            boxed = draw_boxes(image, words_a, results[name])
        info = "Süre: " + " · ".join(f"{n[0]}: {t:.1f} sn" for n, t in timings.items())
        yield result_table(results, gold), info, to_json(results), boxed, " ".join(w["text"] for w in words_a)


def example_path(doc_id):
    return str(SROIE / "test" / "img" / f"{doc_id}.jpg")


BOX_LEGEND = "Gri kutular OCR'ın okuduğu kelimelerdir. Renkli kutular, A yönteminin seçtiği değerlerde geçen kelimelerdir: " + \
    " · ".join(f"<span class='nokta' style='background:{FIELD_COLORS[f]}'></span>{FIELD_NAMES[f]}" for f in FIELDS)

SCROLL_TOP = "() => window.scrollTo({top: 0, behavior: 'smooth'})"

with gr.Blocks(title="Fişten Alan Çıkarımı") as demo:
    gr.Markdown(pages.HEADER)
    with gr.Tabs(selected="proje") as tabs:
        with gr.Tab("1. Proje", id="proje"):
            gr.HTML(pages.PROJECT)
            with gr.Row():
                to_demo = gr.Button("▶ Canlı demoyu dene", variant="primary", size="lg")
                to_methods = gr.Button("Sonraki: Yöntemler →", size="lg")

        with gr.Tab("2. Yöntemler", id="yontemler"):
            gr.HTML(pages.METHODS_PAGE)
            to_demo2 = gr.Button("Sonraki: Canlı demo →", variant="primary", size="lg")

        with gr.Tab("3. Canlı demo", id="demo"):
            gr.HTML(pages.DEMO_INTRO)
            start = gr.Button("▶ Örnek fişle başlat", variant="primary", size="lg")
            with gr.Row():
                inp = gr.Image(type="filepath", label="Seçilen fiş", height=300, render=False)
                with gr.Column(scale=3):
                    gr.Examples(examples=[[example_path(i)] for i in EXAMPLE_IDS], inputs=inp,
                                label="Örnek fişler (tıklayınca işlem başlar)")
                with gr.Column(scale=2):
                    inp.render()
                    gr.Markdown("Kendi görüntünüzü de yükleyebilirsiniz. Görüntü sunucuya gider: "
                                "**kişisel fiş yüklemeyin.**")
            table = gr.HTML(pages.EMPTY)
            info = gr.Markdown()
            gr.HTML(pages.DEMO_NOTE)
            with gr.Accordion("JSON çıktısı (kaydedilecek biçim)", open=False):
                json_box = gr.Code(language="json", show_label=False)
            with gr.Accordion("OCR fişte ne okudu? (A ve B yöntemleri)", open=False):
                gr.HTML(pages.page(f"<p>{BOX_LEGEND}</p>"))
                out_img = gr.Image(label="OCR kutuları", type="pil", height=600)
                ocr_box = gr.Textbox(lines=6, label="Ham OCR metni")
            to_results = gr.Button("Sonraki: Sonuçlar →", size="lg")

        with gr.Tab("4. Sonuçlar", id="sonuclar"):
            gr.HTML(pages.RESULTS)
            to_about = gr.Button("Sonraki: Sınırlar ve kaynaklar →", size="lg")

        with gr.Tab("5. Sınırlar ve kaynaklar", id="hakkinda"):
            gr.HTML(pages.ABOUT)

    for button, tab in [(to_demo, "demo"), (to_methods, "yontemler"), (to_demo2, "demo"),
                        (to_results, "sonuclar"), (to_about, "hakkinda")]:
        button.click(partial(gr.Tabs, selected=tab), outputs=tabs, show_progress="hidden").then(None, js=SCROLL_TOP)

    start.click(lambda: example_path(EXAMPLE_IDS[0]), outputs=inp, show_progress="hidden")
    inp.change(analyze, inputs=inp, outputs=[table, info, json_box, out_img, ocr_box], show_progress="hidden")


if __name__ == "__main__":
    theme = gr.themes.Default(primary_hue="slate", neutral_hue="slate").set(
        button_primary_background_fill="*primary_800", button_primary_background_fill_hover="*primary_950",
        button_primary_background_fill_dark="*primary_600", button_primary_background_fill_hover_dark="*primary_500")
    demo.launch(css=pages.CSS, theme=theme)
