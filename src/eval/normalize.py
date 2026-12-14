"""Alan değerlerini karşılaştırmadan önce ortak biçime getirir.

Tarih -> YYYY-AA-GG (2018-12-25), tutar -> iki ondalıklı sayı (72.50),
metin alanları -> büyük harf, tek boşluk, noktalama çevresinde boşluk yok.
Biçim çözülemezse metin normalizasyonu uygulanır; böylece hiçbir değer kaybolmaz.
"""
import re

MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
    # Türkçe ay kısaltmaları (TR-Fiş-50 için)
    "OCA": 1, "ŞUB": 2, "SUB": 2, "NİS": 4, "NIS": 4, "MAY": 5, "HAZ": 6,
    "TEM": 7, "AĞU": 8, "AGU": 8, "EYL": 9, "EKİ": 10, "EKI": 10, "KAS": 11, "ARA": 12,
}
MON = r"[A-ZÇĞİÖŞÜ]{3,9}"

# Her kalıp (regex, grup sırası). Sıra: gün/ay/yıl önce (SROIE ve Türkiye gün önce yazar).
DATE_PATTERNS = [
    (rf"(\d{{4}})[-/.](\d{{1,2}})[-/.](\d{{1,2}})", "ymd"),
    (rf"(\d{{1,2}})[-/.](\d{{1,2}})[-/.](\d{{2,4}})", "dmy"),
    (rf"(\d{{1,2}})[-/. ]?({MON})[-/., ]*(\d{{2,4}})", "dMy"),
    (rf"({MON})[-/. ]?(\d{{1,2}})[-/., ]+(\d{{2,4}})", "Mdy"),
]


def norm_text(s):
    # Türkçe i/İ/ı/I büyük-küçük harf farkı biçim farkıdır: hepsi "I" olur.
    # Ş/S, Ç/C gibi diğer farklar korunur (gerçek okuma hatasıdır).
    s = (s or "").replace("i", "I").replace("ı", "I").upper().replace("İ", "I")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*([,.:;&()/-])\s*", r"\1", s)
    return s


def _year(y):
    y = int(y)
    return y + 2000 if y < 100 else y


def parse_dates(s):
    """Metindeki bütün geçerli tarihleri YYYY-AA-GG olarak sırayla döndürür."""
    return [iso for _, _, iso in date_spans(s)]


def date_spans(s):
    """Metindeki geçerli tarihleri (başlangıç, bitiş, YYYY-AA-GG) olarak sırayla döndürür."""
    s = (s or "").upper()
    found = []
    for pattern, order in DATE_PATTERNS:
        for m in re.finditer(pattern, s):
            a, b, c = m.groups()
            try:
                if order == "ymd":
                    y, mo, d = int(a), int(b), int(c)
                elif order == "dmy":
                    d, mo, y = int(a), int(b), _year(c)
                    if mo > 12 >= d:  # 4/22/2018 gibi ay önce yazılmış
                        d, mo = mo, d
                elif order == "dMy":
                    d, mo, y = int(a), MONTHS.get(b[:3]), _year(c)
                else:
                    mo, d, y = MONTHS.get(a[:3]), int(b), _year(c)
            except (TypeError, ValueError):
                continue
            # "2018-01-02" içindeki "18-01-02" gibi iç içe eşleşmeleri atla
            if any(s0 < m.end() and m.start() < e0 for s0, e0, _ in found):
                continue
            if mo and 1 <= mo <= 12 and 1 <= d <= 31 and 1990 <= y <= 2099:
                found.append((m.start(), m.end(), f"{y:04d}-{mo:02d}-{d:02d}"))
    return sorted(found)


def _compact_date(s):
    """Ayraçsız 8 hane: 20180304 (YYYYAAGG) ya da 25032018 (GGAAYYYY)."""
    m = re.fullmatch(r"\s*(\d{8})\s*", s or "")
    if not m:
        return None
    v = m.group(1)
    for y, mo, d in ((v[:4], v[4:6], v[6:]), (v[4:], v[2:4], v[:2])):
        y, mo, d = int(y), int(mo), int(d)
        if 1990 <= y <= 2099 and 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return None


def norm_date(s):
    dates = parse_dates(s)
    if dates:
        return dates[0]
    return _compact_date(s) or norm_text(s)


AMOUNT_RE = re.compile(r"\d{1,3}(?:[.,]\d{3})*[.,]\d{2}(?!\d)|\d+[.,]\d{2}(?!\d)")


def parse_amount(s):
    """"RM 1,234.50", "1.234,50", "72.5" gibi yazımları float'a çevirir; çözemezse None."""
    s = (s or "").upper().replace(" ", "")
    s = re.sub(r"[^0-9.,]", "", s)
    if not s:
        return None
    if re.fullmatch(r"\d+", s):
        return float(s)
    # Son ayraç ondalık, öncekiler binlik ayracıdır
    m = re.fullmatch(r"(\d+(?:[.,]\d{3})*)[.,](\d{1,2})", s)
    if not m:
        return None
    return float(re.sub(r"[.,]", "", m.group(1)) + "." + m.group(2))


def norm_total(s):
    v = parse_amount(s)
    return f"{v:.2f}" if v is not None else norm_text(s)


NORMALIZERS = {
    "company": norm_text,
    "address": norm_text,
    "date": norm_date,
    "total": norm_total,
}


def normalize(field, value):
    return NORMALIZERS[field](value)


def raw(value):
    """Normalizasyon öncesi karşılaştırma: yalnızca baştaki/sondaki boşluk atılır."""
    return (value or "").strip()
