"""Tesseract ile kelime düzeyinde OCR: her kelime için metin ve kutu."""
import pytesseract
from PIL import Image


def ocr_words(image, lang="eng"):
    """PIL görüntüsü ya da dosya yolu alır, [{"text", "bbox": [x0,y0,x1,y1], "conf"}] döndürür."""
    if not isinstance(image, Image.Image):
        image = Image.open(image)
    d = pytesseract.image_to_data(
        image.convert("RGB"), lang=lang, config="--psm 4",
        output_type=pytesseract.Output.DICT,
    )
    words = []
    for i, text in enumerate(d["text"]):
        text = text.strip()
        if not text:
            continue
        x, y, w, h = d["left"][i], d["top"][i], d["width"][i], d["height"][i]
        words.append({"text": text, "bbox": [x, y, x + w, y + h], "conf": float(d["conf"][i])})
    return words
