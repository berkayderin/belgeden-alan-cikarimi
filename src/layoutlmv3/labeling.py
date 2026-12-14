"""B yöntemi için veri hazırlığı: OCR kelimeleri + doğru cevaplar -> BIO etiketleri.

Doğru cevap metin olarak verilir (ör. "OJC MARKETING SDN BHD"), kelimeler ise OCR'dan gelir.
Her alan için cevaba en çok benzeyen ardışık kelime dizisi bulunur ve B-/I- ile etiketlenir.
Tesseract'ta kelimeler hatalı olabildiği için benzerlik eşiği kullanılır.
"""
from rapidfuzz.distance import Levenshtein

from src.data import FIELDS
from src.eval.normalize import norm_date, norm_text, norm_total, parse_amount
from src.rules.extractor import group_rows

LABELS = ["O"] + [f"{p}-{f.upper()}" for f in FIELDS for p in ("B", "I")]
LABEL2ID = {l: i for i, l in enumerate(LABELS)}
MIN_SIM = {"company": 0.8, "address": 0.75}


def split_line_words(words):
    """Veri setinin OCR'ı satır parçası verir; kutuyu harf sayısına göre kelimelere böler."""
    out = []
    for w in words:
        parts = w["text"].split()
        if len(parts) <= 1:
            out.append({"text": w["text"], "bbox": w["bbox"]})
            continue
        x0, y0, x1, y1 = w["bbox"]
        total = sum(len(p) for p in parts) + len(parts) - 1
        x = x0
        for p in parts:
            wx = (x1 - x0) * len(p) / total
            out.append({"text": p, "bbox": [round(x), y0, round(x + wx), y1]})
            x += wx + (x1 - x0) / total
    return out


def reading_order(words):
    """Kelimeleri satır satır, soldan sağa sıralar (A yöntemiyle aynı satır gruplaması)."""
    return [w for r in group_rows(words) for w in r["words"]]


def prepare_words(words, engine):
    if engine == "gt":
        words = split_line_words(words)
    return reading_order(words)


def _best_text_span(texts, gold, min_sim):
    g = norm_text(gold)
    n_gold = len(gold.split())
    best, best_sim = None, min_sim
    for i in range(len(texts)):
        for j in range(i + max(1, n_gold - 3), min(len(texts), i + n_gold + 3) + 1):
            sim = Levenshtein.normalized_similarity(norm_text(" ".join(texts[i:j])), g)
            if sim > best_sim:
                best, best_sim = (i, j), sim
    return [best] if best else []


def _value_spans(texts, field, gold, max_len=3):
    """Tarih ve tutar: normalize değeri doğru cevaba eşit olan bütün kısa diziler."""
    norm = norm_date if field == "date" else norm_total
    g = norm(gold)
    spans = []
    for i in range(len(texts)):
        for j in range(i + 1, min(len(texts), i + max_len) + 1):
            chunk = " ".join(texts[i:j])
            if field == "total" and parse_amount(chunk) is None:
                continue
            if norm(chunk) == g:
                spans.append((i, j))
                break  # i'den başlayan en kısa eşleşme yeter
    # Örtüşen dizilerden en kısası kalır: "TOTAL RM 193.00" değil "193.00"
    kept = []
    for i, j in sorted(spans, key=lambda s: (s[1] - s[0], s[0])):
        if all(j <= a or i >= b for a, b in kept):
            kept.append((i, j))
    return sorted(kept)


def bio_labels(words, gold):
    """Kelime listesi için etiket listesi; eşleşmeyen alan etiketlenmez (O kalır)."""
    texts = [w["text"] for w in words]
    labels = ["O"] * len(words)
    for f in FIELDS:
        value = (gold.get(f) or "").strip()
        if not value:
            continue
        if f in MIN_SIM:
            spans = _best_text_span(texts, value, MIN_SIM[f])
        else:
            spans = _value_spans(texts, f, value)
        for i, j in spans:
            if any(l != "O" for l in labels[i:j]):
                continue
            labels[i] = f"B-{f.upper()}"
            for k in range(i + 1, j):
                labels[k] = f"I-{f.upper()}"
    return labels


def decode(words, label_probs):
    """Kelime başına olasılıklardan alanları çıkarır.

    label_probs: her kelime için LABELS uzunluğunda olasılık listesi.
    Her alan için B ile başlayıp I ile süren diziler toplanır, ortalama olasılığı en yüksek olan seçilir.
    """
    best = {}
    pred = [max(range(len(LABELS)), key=lambda k: p[k]) for p in label_probs]
    i = 0
    while i < len(words):
        lab = LABELS[pred[i]]
        if lab == "O":
            i += 1
            continue
        field = lab[2:].lower()
        j = i + 1
        while j < len(words) and LABELS[pred[j]] == f"I-{field.upper()}":
            j += 1
        score = sum(max(label_probs[k]) for k in range(i, j)) / (j - i)
        if field not in best or score > best[field][0]:
            best[field] = (score, " ".join(w["text"] for w in words[i:j]))
        i = j
    return {f: best[f][1] if f in best else "" for f in FIELDS}
