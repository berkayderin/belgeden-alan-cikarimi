"""A yöntemi: OCR kelimelerinden elle yazılmış kurallarla alan çıkarımı.

Girdi kelime listesidir ([{"text", "bbox"}]); Tesseract'tan da veri setinin kendi
OCR'ından da gelebilir. Kelimeler önce satırlara toplanır, sonra her alan için ayrı kural:

  company : en üstteki satırlarda şirket eki (SDN BHD, ENTERPRISE, LTD. ŞTİ. ...) geçen ilk satır;
            yoksa başlık olmayan ilk harf ağırlıklı satır. İki satıra bölünmüş unvanlar birleştirilir,
            sondaki sicil numarası atılır
  address : unvanın altından TEL/GST/FAX ya da telefon numarası gibi bir durdurucuya kadar gelen
            satırlar; baştaki sicil numarası atılır
  date    : metinde geçen ilk geçerli tarih (normalize.date_spans)
  total   : önce TOTAL ROUNDED / GRAND TOTAL gibi kesin anahtarlar, sonra yuvarlama satırının
            altındaki tutar, sonra ara toplam olmayan TOTAL / TOPLAM satırı, en son en büyük tutar
"""
import re

from src.eval.normalize import AMOUNT_RE, date_spans, parse_amount

COMPANY_HINTS = re.compile(
    r"\b(SDN\.?\s*BHD|BHD|S/B|ENTERPRISE|TRADING|RESTAURANT|RESTORAN|SUPERMARKET|"
    r"HARDWARE|STATIONERY|MARKETING|BOOKSTORE|PHARMACY|CAFE|KEDAI|SHOP|STORE|MART|"
    r"A\.?Ş\.?|LTD\.?|ŞTİ\.?|TİC\.?|SAN\.?|MARKET|GIDA)\b", re.I)
HEADER_NOISE = re.compile(
    r"(COPY|TAX INVOICE|INVOICE|RECEIPT|WELCOME|FATURA|FİŞ|BILL|ORDER)", re.I)
ADDRESS_HINTS = re.compile(
    r"\b(JALAN|JLN|NO\.?|LOT|TAMAN|BANDAR|LORONG|KAMPUNG|BATU|\d{5}|"
    r"SS\d+|SELANGOR|JOHOR|KUALA|LUMPUR|PERAK|PAHANG|KEDAH|MELAKA|PENANG|PINANG|SABAH|SARAWAK|"
    r"MAH\.?|CAD\.?|SOK\.?|SK\.?|BULVARI|NO:)", re.I)
ADDRESS_STOP = re.compile(
    r"(\b(TEL|PHONE|FAX|GST|EMAIL|E-MAIL|TAX|INVOICE|RECEIPT|DATE|CASHIER|ROC|VKN|TARİH)\b|"
    r"WWW\.|HTTP|VERGİ|V\.D\.|CO\.?\s*REG|REG\.?\s*NO)", re.I)
REG_NO = re.compile(r"^\(?\s*[\dA-Z-]*\d{4,}[\dA-Z-]*\s*\)?$")

# 1. aşama: kesin son tutar anahtarları (öncelik sırasıyla)
FINAL_TOTAL_KEYS = [
    r"TOTAL\s*ROUNDED|ROUNDED\s*TOTAL", r"GRAND\s*TOTAL", r"NET\s*TOTAL",
    r"TOTAL.*INCLUSIVE", r"TOTAL\s*(PAYABLE|DUE)", r"GENEL\s*TOPLAM",
]
ROUNDING_LINE = re.compile(r"ROUNDING|ROUND\s*ADJ", re.I)
# 3. aşama: genel TOTAL / TOPLAM satırı; ara toplam, vergi, adet satırları atlanır
TOTAL_WORD = re.compile(r"TOTAL|TOPLAM", re.I)
TOTAL_SKIP = re.compile(r"(SUB\s*-?\s*TOTAL|TOTAL\s*(QTY|QUANTITY|ITEM|GST|TAX|DISCOUNT|SAVING)|"
                        r"EXCL|INCLUDES|ARA\s*TOPLAM|KDV|CHANGE|CASH|ROUNDING)", re.I)
PAYMENT_LINE = re.compile(r"(CASH|CHANGE|TENDER|PAID|NAKİT|PARA ÜSTÜ|VISA|MASTER|CARD)", re.I)


def group_rows(words, tol=0.5):
    """Dikeyde örtüşen kelimeleri aynı satıra toplar; satırlar yukarıdan aşağıya sıralı."""
    rows = []
    for w in sorted(words, key=lambda w: (w["bbox"][1] + w["bbox"][3]) / 2):
        x0, y0, x1, y1 = w["bbox"]
        cy, h = (y0 + y1) / 2, max(y1 - y0, 1)
        for r in rows:
            if abs(cy - r["cy"]) <= tol * max(h, r["h"]):
                r["words"].append(w)
                break
        else:
            rows.append({"cy": cy, "h": h, "words": [w]})
    for r in rows:
        r["words"].sort(key=lambda w: w["bbox"][0])
        r["text"] = " ".join(w["text"] for w in r["words"])
    return rows


def _letters_ratio(s):
    s = s.replace(" ", "")
    return sum(c.isalpha() for c in s) / len(s) if s else 0


TRAILING_REG = re.compile(r"\s*\(?\s*(CO\.?\s*)?(REG\.?\s*)?(NO\.?\s*)?[:.]?\s*\d{4,}-?[A-Z]?\s*\)?\s*$", re.I)


def _is_name_line(t):
    return len(t) >= 3 and _letters_ratio(t) > 0.7 and not HEADER_NOISE.search(t) \
        and not ADDRESS_HINTS.search(t)


def find_company(rows, top=8):
    """Döndürür: (unvanın son satırının indeksi, unvan)."""
    head = rows[:top]
    idx = next((i for i, r in enumerate(head)
                if COMPANY_HINTS.search(r["text"]) and not HEADER_NOISE.search(r["text"])), None)
    if idx is None:
        idx = next((i for i, r in enumerate(head) if len(r["text"]) >= 4 and _is_name_line(r["text"])), None)
        if idx is None:
            return None, ""
    parts = [head[idx]["text"]]
    # Ek satırın başındaysa ("SDN BHD", "RESTAURANT SDN BHD") isim bir üst satırdadır
    m = COMPANY_HINTS.search(parts[0])
    if idx > 0 and m and m.start() == 0 and _is_name_line(head[idx - 1]["text"]):
        parts.insert(0, head[idx - 1]["text"])
    # "&" ile biten ya da kapanmamış parantezli isim alt satırda devam eder
    last = idx
    while last + 1 < len(rows) and (parts[-1].rstrip().endswith("&") or parts[-1].count("(") > parts[-1].count(")")):
        last += 1
        parts.append(rows[last]["text"])
    name = TRAILING_REG.sub("", " ".join(parts)).strip()
    return last, name


REG_PREFIX = re.compile(
    r"^\(?\s*(CO\.?\s*R[EF]G\.?|COMPANY\s*(REG\.?\s*)?NO|BR\s*NO|REG\.?\s*NO|ROC\s*NO)"
    r"[^\d(]*\(?\s*[\dA-Z]*\d{4,}-?[A-Z]?\s*\)?\s*", re.I)
PHONE_TAIL = re.compile(r"\s*(\b(T|TEL|H/P|PHONE)\s*[:.]|\b0\d{1,2}-\d{3,4}\s?\d{3,4}).*$", re.I)


def find_address(rows, company_idx, max_lines=5):
    """Unvanın altından durdurucuya kadar gelen satırlar; blokta en az bir adres ipucu olmalı."""
    start = 0 if company_idx is None else company_idx + 1
    parts = []
    for r in rows[start:start + max_lines + 2]:
        t = REG_PREFIX.sub("", r["text"]).strip()
        if not t or REG_NO.match(t) or HEADER_NOISE.search(t) or date_spans(t):
            if parts:
                break
            continue  # unvan altındaki sicil no / başlık / tarih satırını atla
        cut = PHONE_TAIL.sub("", t)
        if ADDRESS_STOP.search(cut):
            break
        if cut:
            parts.append(cut)
        if cut != t or len(parts) >= max_lines:
            break  # satırın sonunda telefon başladı: adres bitti
    text = " ".join(parts)
    return text if ADDRESS_HINTS.search(text) else ""


def find_date(rows):
    """Fişte yazdığı gibi döndürür; normalizasyon değerlendirmede yapılır."""
    for r in rows:
        spans = date_spans(r["text"])
        if spans:
            start, end, _ = spans[0]
            return r["text"][start:end]
    return ""


def _amounts(text):
    return [m.group(0) for m in AMOUNT_RE.finditer(text)]


def find_total(rows):
    # 1. Kesin son tutar anahtarı
    for key in FINAL_TOTAL_KEYS:
        for r in rows:
            amounts = _amounts(r["text"])
            if amounts and re.search(key, r["text"], re.I):
                return amounts[-1]
    # 2. Yuvarlama satırından sonraki ilk tutarlı satır (anahtar kelimesiz "RM 60.30" gibi)
    for i, r in enumerate(rows):
        if ROUNDING_LINE.search(r["text"]):
            for nxt in rows[i + 1:i + 3]:
                amounts = _amounts(nxt["text"])
                if amounts and not PAYMENT_LINE.search(nxt["text"]):
                    return amounts[-1]
            break
    # 3. Genel TOTAL satırı
    for r in rows:
        amounts = _amounts(r["text"])
        if amounts and TOTAL_WORD.search(r["text"]) and not TOTAL_SKIP.search(r["text"]):
            return amounts[-1]
    # 4. Anahtar kelime bulunamazsa: ödeme satırları dışındaki en büyük tutar
    candidates = [a for r in rows if not PAYMENT_LINE.search(r["text"]) for a in _amounts(r["text"])]
    return max(candidates, key=parse_amount, default="")


def extract(words):
    rows = group_rows(words)
    company_idx, company = find_company(rows)
    return {
        "company": company,
        "date": find_date(rows),
        "address": find_address(rows, company_idx),
        "total": find_total(rows),
    }
