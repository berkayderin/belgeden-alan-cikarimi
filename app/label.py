"""Kendi fişlerimiz için etiketleme sayfası (yalnızca bu bilgisayarda açılır: 127.0.0.1).

1. etiketleyici: kişisel bilgileri siyah fırçayla kapatır, dört alanı düzeltir, kaydeder.
   Alanlar A yönteminin tahminiyle ön doldurulur; her biri kontrol edilmelidir.
   Çıktı: data/own_fis/img/<id>.jpg (maskeli) ve data/own_fis/key/<id>.json
2. etiketleyici: yalnızca double.json'daki fişleri görür, alanlar boş gelir,
   1. etiketleyicinin cevaplarını görmez. Çıktı: data/own_fis/key2/<id>.json

Önce: python scripts/prepare_own_fis.py
Çalıştırma: python app/label.py   (belirli bir fiş: http://127.0.0.1:7861/?doc=own_004)
"""
import json
import sys
from pathlib import Path

import gradio as gr
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import DATA, FIELDS  # noqa: E402

OWN = DATA / "own_fis"
IDS = sorted(p.stem for p in (OWN / "orig").glob("own_*.jpg"))
DOUBLE = json.loads((OWN / "double.json").read_text())
MODES = {"1. etiketleyici": "key", "2. etiketleyici": "key2"}


def ids_for(mode):
    return IDS if mode == "1. etiketleyici" else DOUBLE


def choices(mode):
    key = MODES[mode]
    return [(("✓ " if (OWN / key / f"{i}.json").exists() else "· ") + i, i) for i in ids_for(mode)]


def load(mode, doc_id):
    """Görüntü (maskeli varsa o) ve alanlar: kayıtlı cevap, yoksa 1. etiketleyiciye taslak."""
    if doc_id is None:
        return None, *[""] * len(FIELDS), "", ""
    masked = OWN / "img" / f"{doc_id}.jpg"
    image = Image.open(masked if masked.exists() else OWN / "orig" / f"{doc_id}.jpg")
    draft = json.loads((OWN / "draft" / f"{doc_id}.json").read_text())
    saved = OWN / MODES[mode] / f"{doc_id}.json"
    if saved.exists():
        values = json.loads(saved.read_text())
    elif mode == "1. etiketleyici":
        values = draft["pred"]
    else:
        values = {}
    done = sum((OWN / MODES[mode] / f"{i}.json").exists() for i in ids_for(mode))
    status = f"{doc_id} · {done}/{len(ids_for(mode))} kaydedildi" + (" · bu fiş kayıtlı" if saved.exists() else "")
    editor = {"background": image, "layers": [], "composite": None}
    return editor, *[values.get(f, "") for f in FIELDS], draft["ocr"], status


def open_doc(mode, doc_id, request: gr.Request):
    """Adreste ?doc=own_004 varsa sayfa o fişle açılır."""
    wanted = request.query_params.get("doc")
    doc_id = wanted if wanted in ids_for(mode) else doc_id
    return doc_id, *load(mode, doc_id)


def copy_previous(mode, company, address):
    """Unvan ve adresi bu etiketleyicinin en son kaydettiği fişten alır (öbür etiketleyiciye bakmaz)."""
    saved = sorted((OWN / MODES[mode]).glob("own_*.json"), key=lambda p: p.stat().st_mtime)
    if not saved:
        return company, address
    last = json.loads(saved[-1].read_text())
    return last.get("company", company), last.get("address", address)


def save(mode, doc_id, editor, *values):
    if doc_id is None:
        return gr.update(), "Önce bir fiş seçin."
    key = MODES[mode]
    if mode == "1. etiketleyici":
        # Fırça izleri görüntüye işlenir; maskeli görüntü orijinal boyutta kaydedilir
        # Hiç boyanmadıysa composite boş gelebilir; bu yüzden katmanlar burada birleştirilir
        orig = Image.open(OWN / "orig" / f"{doc_id}.jpg")
        img = (editor.get("background") or orig).convert("RGBA").resize(orig.size)
        for layer in editor.get("layers") or []:
            img.alpha_composite(layer.convert("RGBA").resize(orig.size))
        img = img.convert("RGB")
        (OWN / "img").mkdir(exist_ok=True)
        img.save(OWN / "img" / f"{doc_id}.jpg", quality=92)
    (OWN / key).mkdir(exist_ok=True)
    gold = {f: v.strip() for f, v in zip(FIELDS, values)}
    (OWN / key / f"{doc_id}.json").write_text(json.dumps(gold, ensure_ascii=False, indent=1))
    rest = [i for i in ids_for(mode) if not (OWN / key / f"{i}.json").exists()]
    nxt = rest[0] if rest else doc_id
    return gr.update(choices=choices(mode), value=nxt), f"{doc_id} kaydedildi. Kalan: {len(rest)}"


with gr.Blocks(title="Fiş Etiketleme") as demo:
    gr.Markdown(
        "# Fiş Etiketleme\n"
        "1. **Maskele:** kart numarası, kişi adı (kasiyer, müşteri), TC kimlik no, telefon ve "
        "e-posta gibi kişisel bilgileri siyah fırçayla kapat. Unvan, adres, tarih ve toplamı kapatma.\n"
        "2. **Alanları düzelt:** fişte yazdığı gibi yaz. Tarih fişteki biçimiyle, toplam yalnızca sayı (ör. 154,90).\n"
        "3. **Kaydet:** sıradaki fişe geçer."
    )
    with gr.Row():
        mode = gr.Radio(list(MODES), value="1. etiketleyici", label="Etiketleyici")
        doc = gr.Dropdown(choices("1. etiketleyici"), value=IDS[0], label="Fiş")
        status = gr.Markdown()
    with gr.Row():
        with gr.Column(scale=3):
            editor = gr.ImageEditor(type="pil", label="Fiş (siyah fırçayla maskele)", height=760,
                                    brush=gr.Brush(colors=["#000000"], color_mode="fixed", default_size=40),
                                    transforms=(), layers=False, sources=())
        with gr.Column(scale=2):
            fields = [gr.Textbox(label=f, lines=3 if f == "address" else 1) for f in FIELDS]
            copy = gr.Button("Unvan ve adresi önceki fişten al")
            btn = gr.Button("Kaydet ve sonrakine geç", variant="primary")
            with gr.Accordion("Ham OCR metni (adresi buradan kopyalayabilirsin)", open=True):
                ocr = gr.Textbox(lines=12, show_label=False)

    outputs = [editor, *fields, ocr, status]
    mode.change(lambda m: gr.update(choices=choices(m), value=ids_for(m)[0]), mode, doc)
    doc.change(load, [mode, doc], outputs)
    demo.load(open_doc, [mode, doc], [doc, *outputs])
    copy.click(copy_previous, [mode, fields[0], fields[2]], [fields[0], fields[2]])
    btn.click(save, [mode, doc, editor, *fields], [doc, status])


if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", inbrowser=True)
