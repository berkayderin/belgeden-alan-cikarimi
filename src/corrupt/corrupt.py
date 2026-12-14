"""Bozulma deneyi (AS3): görüntüye tek seferde tek bir bozulma uygular.

| Bozulma            | Temiz | Hafif | Orta | Ağır |
| Gauss bulanıklığı σ |   0   |   1   |  2   |  3   |
| Çözünürlük          | %100  | %75   | %50  | %35  |
| JPEG kalitesi       |  95   |  50   |  20  |  –   |

Bozulmalar deterministiktir (rastgelelik yok), aynı girdi her zaman aynı çıktıyı verir.
"""
import io

from PIL import Image, ImageFilter

LEVELS = {
    "blur": [0, 1, 2, 3],
    "scale": [1.0, 0.75, 0.5, 0.35],
    "jpeg": [95, 50, 20],
}


def corrupt(image, kind, level):
    image = image.convert("RGB")
    if kind == "blur":
        return image if level == 0 else image.filter(ImageFilter.GaussianBlur(radius=level))
    if kind == "scale":
        if level == 1.0:
            return image
        w, h = image.size
        return image.resize((max(1, int(w * level)), max(1, int(h * level))), Image.BILINEAR)
    if kind == "jpeg":
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=level)
        buf.seek(0)
        return Image.open(buf).convert("RGB")
    raise ValueError(kind)
