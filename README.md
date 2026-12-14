# Belgeden Alan Çıkarımı: OCR + Kural ile Uçtan Uca Modellerin Karşılaştırması

Yapay Zekâ 1 final projesi · Berkay Derin (2510140024)

Taranmış fişlerden dört alan çıkarılır: **company** (unvan), **date**, **address**, **total**.
Aynı fiş üç farklı yoldan geçirilir ve alan başına karşılaştırılır:

| Yol | Akış | Durum |
|---|---|---|
| **A · Kurallar** | Tesseract OCR → elle yazılmış kurallar (regex + anahtar kelime) | ✅ hazır |
| **A\* (kontrol)** | Veri setinin hatasız OCR'ı → aynı kurallar | ✅ hazır |
| **B · LayoutLMv3** | Tesseract OCR → LayoutLMv3-base token sınıflandırma | ⏳ |
| **B\* (kontrol)** | Veri setinin hatasız OCR'ı → LayoutLMv3 | ⏳ |
| **C · Donut** | Görüntü → Donut → JSON (OCR yok) | ⏳ |

Araştırma soruları, hipotezler ve literatür için: `ODEV_OZETI.md` ve vize raporu.

## Kurulum

```bash
# 1) Tesseract 5.x (sistem paketi)
brew install tesseract            # macOS
sudo apt install tesseract-ocr    # Ubuntu / Debian

# 2) Python ortamı (Python 3.12)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Tek komutla çalıştırma (A yöntemi)

```bash
bash scripts/run_baseline.sh
```

Bu betik sırasıyla şunları yapar (her adım tek başına da çalıştırılabilir):

| Adım | Komut | Çıktı |
|---|---|---|
| 1. Veri | `python scripts/download_sroie.py` | `data/sroie/{train,test}/{img,box,key}/` |
| 2. Bölünmeler | `python scripts/make_splits.py` | `data/splits/{standard,template}.json` |
| 3. OCR | `python scripts/run_ocr.py` | `data/ocr/tesseract/*.json` (önbellek) |
| 4. Kurallar | `python scripts/run_rules.py --split standard --ocr tesseract` | `results/preds/*.jsonl` |
| 5. Puan | `python scripts/evaluate.py results/preds/rules_tesseract_standard.jsonl` | `results/metrics/*.{json,md}` |

Birim testleri: `python -m pytest -q tests`

## Demo (yerelde)

```bash
python app/app.py      # tarayıcıda http://127.0.0.1:7860
```

Fiş görüntüsü yükleyin ya da SROIE örneklerinden birini seçin. Bulunan alanlar tabloda, OCR kutuları
alan renkleriyle görüntüde gösterilir. SROIE örneklerinde doğru cevap ve ✓/✗ da görünür.
Her şey yerelde çalışır; görüntü dışarı gönderilmez.

## Veri

- **SROIE 2019** (ICDAR), Hugging Face [`rth/sroie-2019-v2`](https://huggingface.co/datasets/rth/sroie-2019-v2),
  sürüm `ede4bd3cd7e687bd5580d0e3f52cda1b4e9bac1c` (betikte sabit). Tekrarlar ayıklanmış hâli:
  **626 eğitim / 347 test** fişi. Lisans: CC BY 2.0.
- **Bölünmeler**
  - `standard`: SROIE'nin kendi ayrımı. Test fişlerinin **%72,9**'unun satıcısı eğitimde de var
    (Laatiri ve ark. 2023: ~%75).
  - `template`: şablon ayrık bölünme. Fişler satıcıya göre gruplanır, bir satıcı ya hep eğitimde ya hep
    testte olur (606 eğitim / 367 test, 307 satıcı). Gruplar `seed=42` ile karıştırılır.

## Değerlendirme

Bütün yöntemler `scripts/evaluate.py` ile aynı biçimde puanlanır:

- **Tam eşleşme**, alan başına; normalizasyon **öncesi (ham)** ve **sonrası** ayrı ayrı.
  Normalizasyon: tarih → `YYYY-AA-GG`, tutar → `72.50`, metin → büyük harf, tek boşluk.
- **Benzerlik**: normalize Levenshtein benzerliği (uzun alanlar için).
- **%95 güven aralığı**: bootstrap, 1.000 tekrar, `seed=42`.
- **Süre**: fiş başına saniye (OCR dahil).
- **Hata tipolojisi** (sırayla, ilk "evet"): *biçim* (yalnızca normalizasyonla doğru) →
  *OCR* (doğru değer OCR metninde yok) → *konum* (metinde var, yanlış parça seçilmiş) → *eksik*.

## Sonuçlar

Alan başına tam eşleşme (normalizasyon sonrası), test kümesi. Parantez içinde %95 bootstrap güven aralığı.
Ayrıntılı tablolar (ham skor, benzerlik, hata türleri): `results/metrics/`.

**Standart bölünme (n=347)**

| Yöntem | company | date | address | total | ortalama |
|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,424 | 0,709 | 0,239 | 0,651 | **0,506** (0,473–0,539) |
| A\* · hatasız OCR + kurallar | 0,793 | 0,974 | 0,545 | 0,922 | **0,808** (0,789–0,828) |

**Şablon ayrık bölünme (n=367)**

| Yöntem | company | date | address | total | ortalama |
|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,507 | 0,774 | 0,251 | 0,670 | **0,550** (0,519–0,583) |
| A\* · hatasız OCR + kurallar | 0,839 | 0,975 | 0,537 | 0,948 | **0,825** (0,806–0,843) |

İlk gözlemler:
- **OCR hatasının maliyeti ~30 puan** (A → A\*). Tesseract'lı koşuda hataların çoğu "OCR" türünde (H2 ile uyumlu).
- Normalizasyon özellikle tarih ve tutarda büyük fark yapıyor (ör. total ham 0,493 → normalize 0,651).
- Hatasız OCR ile bile adres 0,55'te kalıyor: çok satırlı ve kalıpsız alan kurallar için zor (H1 ile uyumlu).

Notlar:
- Kurallar yalnızca standart bölünmenin **eğitim** fişlerine bakılarak ayarlandı.
- Şablon ayrık test kümesi bu eğitim fişlerinin bir kısmını içerdiği için A'nın oradaki skoru biraz iyimserdir.
  Kurallar öğrenmediği için şablon ayrık bölünme asıl olarak B ve C için anlamlıdır.
- Süre: OCR 6 paralel süreçle ölçüldü (fiş başına 0,54 sn). Yöntemler arası adil süre karşılaştırması
  için tek süreçli ölçüm yapılacak.
- Veri setinin kendi etiketlerinde de hata var (ör. test_000: fişte "81750", etikette "B1750").
  Bu tür fişlerde doğru okuma "yanlış" sayılır.

## Depo yapısı

```
data/            veri (betiklerle iner; depoda yalnızca splits/)
scripts/         çalıştırma betikleri (indir, böl, OCR, çıkar, puanla)
src/data.py      yollar, bölünmeler, sabit tohum
src/ocr/         Tesseract sarmalayıcı
src/rules/       A yöntemi: kural tabanlı çıkarıcı
src/eval/        normalizasyon, ölçütler, hata tipolojisi
src/layoutlmv3/  B yöntemi (yapılacak)
src/donut/       C yöntemi (yapılacak)
src/corrupt/     bozulma deneyi (yapılacak)
app/app.py       Gradio demo
tests/           birim testleri
results/         tahminler ve metrikler
```

## Tekrarlanabilirlik

- Sabit tohum: `seed=42` (`src/data.py`).
- Sabit veri sürümü: Hugging Face commit hash'i `scripts/download_sroie.py` içinde.
- Sabit paket sürümleri: `requirements.txt`. Tesseract 5.5.5 ile denendi.

## Lisanslar ve etik

- Kod: MIT.
- SROIE: CC BY 2.0. LayoutLMv3 ağırlıkları: CC BY-NC-SA 4.0 (yalnızca ticari olmayan kullanım).
  Donut: MIT.
- Bulut OCR ya da LLM API'si kullanılmaz; her şey yerelde çalışır (KVKK 9. madde).
- Sistem karar vermez; formu ön doldurur, onayı insan verir.
