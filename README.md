# Belgeden Alan Çıkarımı: OCR + Kural ile Uçtan Uca Modellerin Karşılaştırması

Yapay Zekâ 1 final projesi · Berkay Derin (2510140024)

Taranmış fişlerden dört alan çıkarılır: **company** (unvan), **date**, **address**, **total**.
Aynı fiş üç farklı yoldan geçirilir ve alan başına karşılaştırılır:

| Yol | Akış |
|---|---|
| **A · Kurallar** | Tesseract OCR → elle yazılmış kurallar (regex + anahtar kelime) |
| **A\* (kontrol)** | Veri setinin hatasız OCR'ı → aynı kurallar |
| **B · LayoutLMv3** | Tesseract OCR → LayoutLMv3-base token sınıflandırma (BIO) |
| **B\* (kontrol)** | Veri setinin hatasız OCR'ı → LayoutLMv3 |
| **C · Donut** | Görüntü → Donut → alan dizisi (OCR yok) |

- **Makale (final, 15 sayfa, MAKÜ Fen Bilimleri Enstitüsü Dergisi şablonu):** [`paper/makale.pdf`](paper/makale.pdf) (kaynak: `paper/makale.tex`)
- **Canlı demo:** https://fis.berkayderin.com.tr (CPU sunucu,
  fiş başına ~30 sn)
- Araştırma soruları, hipotezler ve plan: `ODEV_OZETI.md`

## Kurulum

```bash
# 1) Tesseract 5.x (sistem paketi, İngilizce + Türkçe)
brew install tesseract tesseract-lang              # macOS
sudo apt install tesseract-ocr tesseract-ocr-tur   # Ubuntu / Debian

# 2) Python ortamı (Python 3.12)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Çalıştırma

```bash
bash scripts/run_baseline.sh   # A ve A*: veri, bölünmeler, OCR, kurallar, puan (CPU, ~10 dk)
bash scripts/run_models.sh     # B, B*, C, Türkçe test, bozulma, süre, tablolar (GPU önerilir)
```

`run_baseline.sh` adımları (her biri tek başına da çalışır):

| Adım | Komut | Çıktı |
|---|---|---|
| 1. Veri | `python scripts/download_sroie.py` | `data/sroie/{train,test}/{img,box,key}/` |
| 2. Bölünmeler | `python scripts/make_splits.py` | `data/splits/{standard,template}.json` |
| 3. OCR | `python scripts/run_ocr.py` | `data/ocr/tesseract/*.json` (önbellek) |
| 4. Kurallar | `python scripts/run_rules.py --split standard --ocr tesseract` | `results/preds/*.jsonl` |
| 5. Puan | `python scripts/evaluate.py results/preds/rules_tesseract_standard.jsonl` | `results/metrics/*.{json,md}` |

B ve C eğitimleri ücretsiz bir GPU'da yapıldı (Kaggle Notebooks, Tesla T4).
Yerelde hazırlanan paket (kod + bölünmeler + Tesseract OCR önbelleği) yüklenir ve
`bash scripts/colab_run.sh <aşama>` çalıştırılır. Aşamalar: `layoutlmv3`, `donut_standard`, `corrupt`,
`donut_template`, `tr_fis`. B, A ile birebir aynı OCR çıktısını kullanır. TR-Fiş-50'nin sıfır atışlı
tahmini yerelde yapılır (`run_models.sh` 3. adım); kendi fişlerimiz (TM-43) hiçbir aşamada buluta çıkmaz.

Eğitilmiş model ağırlıkları (~1,3 GB) depoda yoktur; yukarıdaki aşamalarla yeniden üretilir ve
`models/layoutlmv3_tesseract_standard/`, `models/donut_standard/` altına konur.

Süreler (T4): LayoutLMv3 eğitimi ~8 dk (10 epoch), Donut eğitimi ~21 dk (4 epoch).

Birim testleri: `python -m pytest -q tests`

## Demo

```bash
python app/app.py      # tarayıcıda http://127.0.0.1:7860
```

Fiş görüntüsü yükleyin ya da SROIE örneklerinden birini seçin. Model klasörleri (`models/`) varsa
A, B ve C yan yana çalışır. Bulunan alanlar tabloda, OCR kutuları alan renkleriyle görüntüde gösterilir.
SROIE örneklerinde doğru cevap ve ✓/✗ da görünür. Site beş sekmedir: Proje, Yöntemler, Canlı demo, Sonuçlar, Sınırlar ve kaynaklar. Yerelde çalıştırıldığında görüntü bilgisayardan çıkmaz. Canlı demoda ise yüklenen görüntü sunucuda işlenir; kişisel fiş yüklemeyin.

Docker (yalnızca SROIE örnekleri içerir; modeller imaja girmez, klasör olarak bağlanır):

```bash
docker build -t fis-demo .
docker run -p 7860:7860 -v "$PWD/models:/app/models" fis-demo
```

Canlı demo bu imajla Dokploy'da çalışır: `main`'e her push'ta yeniden kurulur, modeller sunucuda
`/srv/fis-demo/models` klasöründen `/app/models`'a bağlanır, bellek sınırı 2,5 GB.

## Veri

- **SROIE 2019** (ICDAR), Hugging Face [`rth/sroie-2019-v2`](https://huggingface.co/datasets/rth/sroie-2019-v2),
  sürüm `ede4bd3cd7e687bd5580d0e3f52cda1b4e9bac1c` (betikte sabit). Tekrarlar ayıklanmış hâli:
  **626 eğitim / 347 test** fişi. Lisans: CC BY 2.0.
- **Bölünmeler**
  - `standard`: SROIE'nin kendi ayrımı. Test fişlerinin **%72,9**'unun satıcısı eğitimde de var
    (Laatiri ve ark. 2023: ~%75).
  - `template`: şablon ayrık bölünme. Fişler satıcıya göre gruplanır, bir satıcı ya hep eğitimde ya hep
    testte olur (606 eğitim / 367 test, 307 satıcı). Gruplar `seed=42` ile karıştırılır.
- **TR-Fiş-50**: [SCU-CENG/Receipt-Dataset](https://github.com/SCU-CENG/Receipt-Dataset) içinden
  `seed=42` ile seçilen 50 gerçek Türkçe fiş (commit `f88a3cbf`). Yalnızca test için; alanlar company, date,
  total (adres etiketi yok). `python scripts/download_tr_fis.py` ile iner, depoya konmaz.
- **TM-43**: kendi topladığımız 43 Türkçe fiş, hepsi tek mağazadan (tek şablon). Görüntüler maskelenmedi ve
  bilgisayar dışına çıkmaz (depoda, sunucuda, bulutta yok); depoda yalnızca toplu skorlar var. Hazırlık
  `scripts/prepare_own_fis.py` (döndürme, küçültme, EXIF silme), etiketleme yerel `app/label.py`
  (9 fiş ikinci kişiyle, uyum 36/36), çalıştırma `scripts/run_own_fis.py`.

## Değerlendirme

Bütün yöntemler `scripts/evaluate.py` ile aynı biçimde puanlanır:

- **Tam eşleşme**, alan başına; normalizasyon **öncesi (ham)** ve **sonrası** ayrı ayrı.
  Normalizasyon: tarih → `YYYY-AA-GG`, tutar → `72.50`, metin → büyük harf, tek boşluk (Türkçe i/İ/ı katlanır).
- **Benzerlik**: normalize Levenshtein benzerliği (uzun alanlar için).
- **%95 güven aralığı**: bootstrap, 1.000 tekrar, `seed=42`.
- **Süre**: fiş başına saniye (OCR dahil), aynı makinede tek süreçle, 30 fiş (`scripts/time_methods.py`).
- **Hata tipolojisi** (sırayla, ilk "evet"): *biçim* (yalnızca normalizasyonla doğru) →
  *OCR* (doğru değer OCR metninde yok) → *konum* (metinde var, yanlış parça seçilmiş) → *eksik*.

## Sonuçlar

Alan başına tam eşleşme (normalizasyon sonrası), test kümesi. Parantez içinde %95 bootstrap güven aralığı.
Süre: Apple M4 CPU/MPS, tek süreç. Ayrıntılı tablolar (ham skor, benzerlik): `results/metrics/`,
LaTeX tabloları: `paper/tables/`.

**Standart bölünme (n=347)**

| Yöntem | company | date | address | total | ortalama | sn/fiş |
|---|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,424 | 0,709 | 0,239 | 0,651 | **0,506** (0,473–0,539) | 0,38 |
| A\* · hatasız OCR + kurallar | 0,793 | 0,974 | 0,545 | 0,922 | **0,808** (0,789–0,828) | – |
| B · Tesseract + LayoutLMv3 | 0,510 | 0,718 | 0,383 | 0,720 | **0,583** (0,550–0,615) | 0,49 |
| B\* · hatasız OCR + LayoutLMv3 | 0,925 | 0,994 | 0,818 | 0,986 | **0,931** (0,916–0,945) | – |
| C · Donut | 0,804 | 0,885 | 0,631 | 0,830 | **0,787** (0,764–0,813) | 0,82 |

**Şablon ayrık bölünme (n=367)**

| Yöntem | company | date | address | total | ortalama | sn/fiş |
|---|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,507 | 0,774 | 0,251 | 0,670 | **0,550** (0,519–0,583) | 0,38 |
| A\* · hatasız OCR + kurallar | 0,839 | 0,975 | 0,537 | 0,948 | **0,825** (0,806–0,843) | – |
| B · Tesseract + LayoutLMv3 | 0,556 | 0,755 | 0,392 | 0,744 | **0,612** (0,581–0,644) | 0,49 |
| B\* · hatasız OCR + LayoutLMv3 | 0,875 | 0,989 | 0,804 | 0,992 | **0,915** (0,901–0,928) | – |
| C · Donut | 0,428 | 0,700 | 0,311 | 0,695 | **0,533** (0,499–0,568) | 0,82 |

**TR-Fiş-50 (Türkçe, yalnızca test, n=50)**: ilk üç satırda modeller yalnızca SROIE'de (Malezya) eğitildi.

| Yöntem | company | date | total | ortalama |
|---|---|---|---|---|
| A · Tesseract + kurallar | 0,140 | 0,400 | 0,340 | **0,293** |
| B · Tesseract + LayoutLMv3 | 0,140 | 0,100 | 0,160 | **0,133** |
| C · Donut | 0,140 | 0,060 | 0,340 | **0,180** |
| B · LayoutLMv3, Türkçe ince ayarlı | 0,260 | 0,400 | 0,340 | **0,333** |
| C · Donut, Türkçe ince ayarlı | 0,420 | 0,740 | 0,880 | **0,680** |

Türkçe ince ayar (plan dışı ek deney): SROIE modelleri, SCU-CENG'in kalan fişlerinden 660'ıyla
(TR-Fiş-50'nin satıcıları hariç) ince ayarlandı: `python scripts/download_tr_fis.py --train`, sonra
`bash scripts/colab_run.sh tr_fis` (Kaggle T4; fişler GitHub'dan iner, OCR önbelleği yerelden gelir).

**TM-43 (kendi fişlerimiz, tek mağaza, n=43)**: SROIE modelleri, Türkçe OCR. Genel Türkçe başarım değil,
tek şablondaki başarım.

| Yöntem | company | date | address | total | ortalama |
|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,233 | 0,857 | 0,000 | 0,884 | **0,490** |
| B · Tesseract + LayoutLMv3 | 0,000 | 0,095 | 0,000 | 0,442 | **0,136** |
| C · Donut | 0,000 | 0,000 | 0,000 | 0,628 | **0,157** |

**Hata türleri (standart bölünme, dört alanın toplamı)**

| Yöntem | Biçim | OCR | Konum | Eksik |
|---|---|---|---|---|
| A · Tesseract + kurallar | 173 | 519 | 152 | 15 |
| A\* · hatasız OCR + kurallar | 89 | 55 | 177 | 34 |
| B · Tesseract + LayoutLMv3 | 190 | 519 | 37 | 23 |
| B\* · hatasız OCR + LayoutLMv3 | 70 | 55 | 35 | 6 |
| C · Donut | 47 | 0 | 279 | 16 |

C'nin OCR'ı olmadığı için yanlışları "konum" sayılır.

**Bozulma deneyi** (standart test kümesinden sabit 100 fiş, dört alanın ortalaması;
grafikler `results/figures/corrupt_{blur,scale,jpeg}.png`, makaledeki toplu şekil `corrupt_all.png`)

| Bozulma | A | B | C |
|---|---|---|---|
| Temiz | 0,49 | 0,55 | 0,79 |
| Bulanıklık σ=1 / 2 / 3 | 0,48 / 0,40 / 0,19 | 0,53 / 0,44 / 0,20 | 0,78 / 0,70 / 0,47 |
| Ölçek ×0,75 / ×0,5 / ×0,35 | 0,47 / 0,41 / 0,27 | 0,52 / 0,45 / 0,30 | 0,78 / 0,76 / 0,72 |
| JPEG kalite 95 / 50 / 20 | 0,48 / 0,46 / 0,45 | 0,55 / 0,53 / 0,51 | 0,78 / 0,77 / 0,78 |

Gözlemler:
- **OCR hatası en büyük darboğaz.** Aynı model hatasız OCR ile 0,93, Tesseract ile 0,58 alıyor (B\* → B);
  kurallarda fark ~30 puan (A\* → A). Tesseract'lı koşularda hataların çoğu "OCR" türünde.
- **Öğrenme, kuralların konum hatasını büyük ölçüde gideriyor**: aynı OCR ile konum hatası 152 → 37 (A → B).
- **Donut standart bölünmede gerçek OCR'lı yöntemlerin en iyisi (0,79), ama şablon ayrık bölünmede 0,53'e
  düşüyor.** Eğitimde gördüğü mağaza düzenlerini ezberliyor. LayoutLMv3 yeni mağazalarda aynı seviyede kalıyor
  (0,58 → 0,61). Standart SROIE skorları bu yüzden uçtan uca modeller için iyimser.
- **Donut düşük çözünürlüğe ve JPEG'e dayanıklı**, bulanıklığa üç yöntem de duyarlı.
- **Türkçe fişlerde hepsi çöküyor**; Malezya fişleriyle eğitilen modeller kurallardan da kötü. Alan uyumu
  olmadan başka ülkenin fişine aktarım çalışmıyor.
- **Türkçe ince ayar Donut'u 0,18 → 0,68'e çıkarıyor**, LayoutLMv3'ü yalnızca 0,13 → 0,33'e. LayoutLMv3
  Tesseract'ın okuyabildiğiyle sınırlı: 150 değerin 92'si Türkçe OCR metninde hiç yok (tavan 0,39).
- **Kendi fişlerimizde (TM-43) aynı tablo tekrarlanıyor**: kurallar 0,49, SROIE modelleri 0,14–0,16. Kuralların
  tarih (0,86) ve toplamı (0,88) tek şablonda iyi; unvan ve adresi üç yöntem de neredeyse hiç bulamıyor.

Notlar:
- Kurallar yalnızca standart bölünmenin **eğitim** fişlerine bakılarak ayarlandı. Şablon ayrık test kümesi bu
  fişlerin bir kısmını içerdiği için A'nın oradaki skoru biraz iyimserdir. Kurallar öğrenmediği için şablon
  ayrık bölünme asıl olarak B ve C için anlamlıdır.
- Veri setinin kendi etiketlerinde de hata var (ör. test_000: fişte "81750", etikette "B1750"; Türkçe
  etiketlerde "Yenı", "Premıum"). Bu tür fişlerde doğru okuma "yanlış" sayılır.

## Depo yapısı

```
data/            veri (betiklerle iner; depoda yalnızca splits/ ve demo örnekleri)
scripts/         çalıştırma betikleri (indir, böl, OCR, çıkar, eğit, puanla, tablo)
src/data.py      yollar, bölünmeler, sabit tohum
src/ocr/         Tesseract sarmalayıcı
src/rules/       A yöntemi: kural tabanlı çıkarıcı
src/layoutlmv3/  B yöntemi: BIO etiketleme, eğitim, tahmin
src/donut/       C yöntemi: hedef dizi, eğitim, tahmin
src/corrupt/     bozulma deneyi (bulanıklık, ölçek, JPEG)
src/eval/        normalizasyon, ölçütler, hata tipolojisi
app/app.py       Gradio demo sitesi (sekmeler ve canlı demo)
app/pages.py     sitenin metinleri, tabloları ve grafikleri
app/label.py     kendi fişlerimiz için yerel etiketleme sayfası (127.0.0.1)
paper/           final makalesi (LaTeX, PDF) ve tablolar
tests/           birim testleri
results/         metrikler, tablolar, grafikler, eğitim günlükleri
```

## Tekrarlanabilirlik

- Sabit tohum: `seed=42` (`src/data.py`).
- Sabit veri sürümleri: SROIE ve TR-Fiş commit hash'leri indirme betiklerinde.
- Makale tabloları sonuç dosyalarından üretilir: `python scripts/make_tables.py`.
- Sabit paket sürümleri: `requirements.txt`. Tesseract 5.5.5 ile denendi.
- Hiperparametreler: LayoutLMv3 lr 3e-5, batch 4, 10 epoch, pencere 150 kelime / adım 50;
  Donut (`donut-base-finetuned-cord-v2`'den) lr 3e-5, batch 1 × birikim 4, 4 epoch, 1280×960.
- Eğitim günlükleri: `results/logs/`.

## Lisanslar ve etik

- Kod: MIT.
- SROIE: CC BY 2.0. LayoutLMv3 ağırlıkları: CC BY-NC-SA 4.0 (yalnızca ticari olmayan kullanım).
  Donut: MIT.
- Bulut OCR ya da LLM API'si kullanılmaz. Türkçe fişler kişisel veri içerebileceği için depoya ve demo
  sunucusuna konmaz; sıfır atışlı testleri yerelde yapılır. Türkçe ince ayar Kaggle'da yapıldı, ancak fişler
  orada doğrudan herkese açık kaynağından indirildi (yeni bir ifşa yok). Gerçek kişisel fişler yalnızca yerelde
  işlenmeli (KVKK).
- Kendi fişlerimiz (TM-43) maskelenmediği için yalnızca yerelde işlendi: depoda, demo sunucusunda ve
  bulutta yok, makalede görüntüleri ve mağaza adı yok. Telefon fotoğraflarının EXIF'i (konum) silindi.
- Demo sunucusunda yalnızca SROIE örnekleri bulunur.
- Sistem karar vermez; formu ön doldurur, onayı insan verir.
