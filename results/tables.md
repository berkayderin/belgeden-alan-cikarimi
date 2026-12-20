**Standart bölünme (n=347)**

| Yöntem | company | date | address | total | ortalama | sn/fiş |
|---|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,424 | 0,709 | 0,239 | 0,651 | **0,506** (0,473–0,539) | 0,38 |
| A* · hatasız OCR + kurallar | 0,793 | 0,974 | 0,545 | 0,922 | **0,808** (0,789–0,828) | – |
| B · Tesseract + LayoutLMv3 | 0,510 | 0,718 | 0,383 | 0,720 | **0,583** (0,550–0,615) | 0,49 |
| B* · hatasız OCR + LayoutLMv3 | 0,925 | 0,994 | 0,818 | 0,986 | **0,931** (0,916–0,945) | – |
| C · Donut | 0,804 | 0,885 | 0,631 | 0,830 | **0,787** (0,764–0,813) | 0,82 |

**Şablon ayrık bölünme (n=367)**

| Yöntem | company | date | address | total | ortalama | sn/fiş |
|---|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,507 | 0,774 | 0,251 | 0,670 | **0,550** (0,519–0,583) | 0,38 |
| A* · hatasız OCR + kurallar | 0,839 | 0,975 | 0,537 | 0,948 | **0,825** (0,806–0,843) | – |
| B · Tesseract + LayoutLMv3 | 0,556 | 0,755 | 0,392 | 0,744 | **0,612** (0,581–0,644) | 0,49 |
| B* · hatasız OCR + LayoutLMv3 | 0,875 | 0,989 | 0,804 | 0,992 | **0,915** (0,901–0,928) | – |
| C · Donut | 0,428 | 0,700 | 0,311 | 0,695 | **0,533** (0,499–0,568) | 0,82 |

**TR-Fiş-50 (Türkçe, yalnızca test) (n=50)**

| Yöntem | company | date | total | ortalama | sn/fiş |
|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,140 | 0,400 | 0,340 | **0,293** | 0,38 |
| B · Tesseract + LayoutLMv3 | 0,140 | 0,100 | 0,160 | **0,133** | 0,49 |
| C · Donut | 0,140 | 0,060 | 0,340 | **0,180** | 0,82 |
| B · LayoutLMv3, Türkçe ince ayarlı | 0,260 | 0,400 | 0,340 | **0,333** | 0,49 |
| C · Donut, Türkçe ince ayarlı | 0,420 | 0,740 | 0,880 | **0,680** | 0,82 |

**TM-43 (tek mağaza, kendi fişlerimiz) (n=43)**

| Yöntem | company | date | address | total | ortalama | sn/fiş |
|---|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,233 | 0,857 | 0,000 | 0,884 | **0,490** (0,442–0,541) | 0,43 |
| B · Tesseract + LayoutLMv3 | 0,000 | 0,095 | 0,000 | 0,442 | **0,136** (0,099–0,172) | 0,54 |
| C · Donut | 0,000 | 0,000 | 0,000 | 0,628 | **0,157** (0,122–0,192) | 0,91 |

**Hata türleri (standart bölünme, dört alanın toplamı)**

| Yöntem | Biçim | OCR | Konum | Eksik |
|---|---|---|---|---|
| A · Tesseract + kurallar | 173 | 519 | 152 | 15 |
| A* · hatasız OCR + kurallar | 89 | 55 | 177 | 34 |
| B · Tesseract + LayoutLMv3 | 190 | 519 | 37 | 23 |
| B* · hatasız OCR + LayoutLMv3 | 70 | 55 | 35 | 6 |
| C · Donut | 47 | 0 | 279 | 16 |
