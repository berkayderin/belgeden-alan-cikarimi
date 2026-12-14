"""Alan başına ölçütler ve hata tipolojisi. Bütün yöntemler aynı fonksiyonlarla puanlanır."""
import numpy as np
from rapidfuzz.distance import Levenshtein

from src.data import FIELDS, SEED
from src.eval.normalize import AMOUNT_RE, norm_text, normalize, parse_amount, parse_dates, raw

ERROR_TYPES = ("dogru", "bicim", "ocr", "konum", "eksik")


def score_doc(pred, gold):
    """Tek fiş için alan başına {exact_raw, exact, sim} döndürür."""
    out = {}
    for f in FIELDS:
        p, g = pred.get(f, ""), gold.get(f, "")
        pn, gn = normalize(f, p), normalize(f, g)
        out[f] = {
            "exact_raw": float(raw(p) == raw(g)),
            "exact": float(pn == gn),
            "sim": Levenshtein.normalized_similarity(pn, gn),
        }
    return out


def _ocr_candidates(field, ocr_text):
    """OCR metninde bu alan için bulunabilecek normalize değerler."""
    if field == "date":
        return set(parse_dates(ocr_text))
    if field == "total":
        return {f"{parse_amount(m.group(0)):.2f}" for m in AMOUNT_RE.finditer(ocr_text)}
    return None


def error_type(field, pred, gold, ocr_text):
    """Hata tipolojisi; sırayla sorulur, ilk "evet" olan kategori döner.

    dogru : normalizasyon öncesi de doğru
    bicim : yalnızca normalizasyon sonrası doğru
    ocr   : doğru değer OCR metninde hiç yok (ocr_text None ise sorulmaz)
    konum : doğru değer OCR metninde var ama yanlış parça seçilmiş
    eksik : değer üretilmemiş
    """
    if raw(pred) == raw(gold):
        return "dogru"
    gn = normalize(field, gold)
    if normalize(field, pred) == gn:
        return "bicim"
    if ocr_text is not None:
        cands = _ocr_candidates(field, ocr_text)
        if cands is None:  # metin alanları: boşluksuz içerme
            in_ocr = norm_text(gold).replace(" ", "") in norm_text(ocr_text).replace(" ", "")
        else:
            in_ocr = gn in cands
        if not in_ocr:
            return "ocr"
        if (pred or "").strip():
            return "konum"
    if not (pred or "").strip():
        return "eksik"
    return "konum"


def bootstrap_ci(values, reps=1000, seed=SEED):
    """Ortalamanın %95 güven aralığı (yüzdelik bootstrap)."""
    v = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = v[rng.integers(0, len(v), size=(reps, len(v)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
