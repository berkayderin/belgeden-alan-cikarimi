# Yapay Zekâ 1 Dersi: Ödev Özeti ve Final Planı

> Bu dosya, ödevin vize aşamasında yapılanları ve final için yapılacakları tek yerde toplar.
> Claude Code ile devam ederken önce bu dosyayı okut.

## 1. Öğrenci ve konu

| | |
|---|---|
| **Öğrenci** | Berkay Derin, 2510140024 |
| **Ders** | Yapay Zekâ 1 |
| **Konu** | 5. Belgeden Alan Çıkarımı (fatura, form ya da makbuz görüntüsünden yapılandırılmış alan çıkarımı) |
| **Çalışmanın başlığı** | Belgeden Alan Çıkarımı: OCR + Kural Yaklaşımı ile Uçtan Uca Belge Modellerinin Karşılaştırmalı İncelemesi |
| **Ana makale** | LayoutLMv3 (Huang ve ark., ACM MM 2022, arXiv:2204.08387) |
| **Alternatif makale** | Donut (Kim ve ark., ECCV 2022, arXiv:2111.15664, **v5 sürümü** kullanıldı) |

## 2. Hocanın istedikleri (konular.pdf)

### Vize (notun %40'ı: rapor %60, sunum %40), TAMAMLANDI
1. **Araştırma raporu, 8–10 sayfa:** problem ve motivasyon, literatür boşluğu, literatürde kullanılan metot, deney ve veri, sonuç, sınırlılıklar, etik ve uyum, kaynakça.
2. **Sunum, 15–20 slayt:** akış Problem → Yöntem → Deney → Sonuç → Gelecek çalışmalar. 20 dakika sunum, 10 dakika tartışma.
- Değerlendirme ölçütleri: literatür boşluğunun somut olması, yöntemlerin karşılaştırmalı analizi, deney ve veri tasarımının tutarlılığı, akademik yazım ve kaynak kullanımı.

### Final (notun %60'ı: uygulama ve kod %40, makale %40, savunma %20), YAPILACAK
1. **Kod:** GitHub deposu (public, ya da private ve öğretim üyesine davet). **README zorunlu.**
2. **Çalışan demo:** sınav haftasında canlı savunma.
3. **Makale, 10–15 sayfa:** vize raporunun uygulanmış ve geliştirilmiş hâli.
- Değerlendirme ölçütleri: çalışan demo ve kullanım senaryosu, kod kalitesi, **tekrarlanabilirlik (tohum, veri sürümü, çalıştırma betikleri)**, sonuçların ölçülmesi ve tartışılması, sınırlılıklar ve etik/uyum değerlendirmesi.

### Genel kurallar
- Rapor ve makalede **"Yapay Zekâ Aracı Kullanım Beyanı"** bölümü zorunlu.
- Tüm sonuçlar tekrarlanabilir olmalı: sabit tohum, veri sürümü ve çalıştırma betiği.
- Hocanın notu: büyük model şart değil. Sıfırdan model eğitilmez, var olan modeller kurulup tek bir değişkenin etkisi ölçülür. Ücretsiz Colab yeterli.

## 3. Vizede yapılanlar

- **Araştırma raporu (PDF, 10 sayfa):** `Berkay_Derin_Arastirma_Raporu.pdf`. LaTeX ile hazırlandı. Kapak tek sayfa, kaynakça ayrı sayfada ve "1." biçiminde numaralı.
- **Seminer sunumu (19 slayt, claude.ai Slides):** https://claude.ai/code/artifact/f7466d04-ce3d-446d-8064-fca0ded4ac53
- **Konuşma metni ve soru-cevap hazırlığı (Claude Docs):** https://claude.ai/artifact/AbuR6nyUWUHYwnfXTKkxHm

## 4. Araştırma tasarımı (finalde uygulanacak)

### Araştırma soruları
- **AS1:** Klasik yöntem (OCR + kural) ile uçtan uca modeller arasındaki doğruluk farkı **alan başına** ne kadar? Tarihte, tutarda ve unvanda aynı mı?
- **AS2:** Hatalar nereden geliyor? Yanlış okumadan mı, yanlış yerin seçilmesinden mi, yazım biçiminden mi?
- **AS3:** Görüntü kalitesi düştükçe (bulanıklık, düşük çözünürlük) hangi yöntem önce bozuluyor?

### Literatür boşlukları
- **B1:** Türkçe belge verisi yok. XFUND 7 dil içeriyor, Türkçe yok. Dil değişince F1 0,79'dan 0,56'ya düşüyor.
- **B2:** Sonuçlar tek bir skora indirgeniyor, alan başına sonuç verilmiyor.
- **B3:** Hatanın kaynağı ayrıştırılmıyor.
- **B4:** SROIE test kümesinin %75'i eğitimdeki şablonların tekrarı. Şablon ayrık bölünmede LayoutLMv3-base F1 95,11'den 87,86'ya düşüyor (Laatiri ve ark., 2023).

### Karşılaştırılacak üç yöntem (aynı fiş, üç yol)
| Yol | Akış | Not |
|---|---|---|
| **A · Kurallar** | Tesseract OCR → elle yazılmış kurallar (regex + sözlük) | Taban çizgisi. SROIE 2019'u kural tabanlı bir sistem 90,49 ile kazanmıştı. |
| **B · LayoutLMv3** | Tesseract OCR → LayoutLMv3 (base) token sınıflandırma | A ile **aynı OCR**: fark yalnızca çıkarım adımından gelir. |
| **C · Donut** | Görüntü → Donut → JSON | OCR yok. |
| **B\* (kontrol)** | Veri setinin hatasız OCR metni → LayoutLMv3 | B ile B\* farkı = OCR hatasının maliyeti. |

Kural örnekleri (A):
- Toplam: "TOPLAM" ya da "TOTAL" yazısının yanındaki sayı
- Tarih: gg.aa.yyyy, gg/aa/yy gibi kalıplar
- Unvan (şirket adı): fişin en üst satırı
- Adres: "Mah.", "Cad.", "No:" (SROIE'de "JALAN", "NO." gibi) geçen satır

### Veri kümeleri
| Küme | İçerik | Kullanım | Bağlantı |
|---|---|---|---|
| **SROIE** (ana) | 1.000 taranmış fiş. Alanlar: company, date, address, total. 600 eğitim / 400 test. | Ana deney. Laatiri ve ark.'nın **şablon ayrık bölünmesi** de kullanılacak: aynı satıcının fişleri ya hep eğitimde ya hep testte. | https://github.com/zzzDavid/ICDAR-2019-SROIE (resmî sayfa üyelik istiyor: https://rrc.cvc.uab.es/?ch=13) |
| **CORD** (destek) | 1.000 fiş, 30 alan | Donut'ın hazır modeli var (`naver-clova-ix/donut-base-finetuned-cord-v2`). Makalelerle karşılaştırma için. | https://github.com/clovaai/cord |
| **TR-Fiş-50** (Türkçe deneme) | Kendi toplanacak 50 Türkçe fiş/fatura | **Yalnızca test.** Kişisel bilgiler maskelenecek, %20'si ikinci bir kişi tarafından bağımsız etiketlenecek. | Henüz yok |

### Ölçütler
- **Ana ölçüt:** alan başına tam eşleşme oranı (normalizasyon sonrası; tarih → 2026-10-25, tutar → 72.50). Normalizasyon öncesi ve sonrası skorlar ayrı ayrı raporlanacak.
- **Benzerlik:** normalize düzenleme benzerliği (unvan, adres gibi uzun alanlar için).
- **%95 güven aralığı:** bootstrap, 1.000 tekrar.
- **Süre:** fiş başına saniye (OCR dahil).

### Hata tipolojisi (sırayla sorulur, ilk "evet" olan kategori yazılır)
1. **Biçim farkı:** normalizasyon sonrası doğru oluyor
2. **OCR hatası:** doğru değer, OCR'ın okuduğu metinde hiç yok
3. **Konum yanlışı:** doğru okunmuş ama yanlış parça seçilmiş (ör. ara toplam)
4. **Eksik:** alan için değer üretilmemiş

Donut'ta OCR olmadığı için 2. ve 3. kategori, veri setinin kendi metniyle karşılaştırılarak ayrılır.

### Bozulma deneyi (AS3)
| Bozulma | Temiz | Hafif | Orta | Ağır |
|---|---|---|---|---|
| Gauss bulanıklığı (σ) | 0 | 1 | 2 | 3 |
| Çözünürlük | %100 | %75 | %50 | %35 |
| JPEG kalitesi | 95 | 50 | 20 | – |

Her seferinde tek bir bozulma değiştirilir. Çıktı, bozulma seviyesine karşı alan başına doğruluk eğrisi olacak (üç yöntem için ayrı). Sabit tohum: `seed=42`.

### Final için hipotezler (sunumdaki "Gelecek çalışmalar")
- **H1:** Tarih ve toplam gibi kalıplı alanlarda kurallar yeterli olur; unvan ve adreste LayoutLMv3 ve Donut belirgin biçimde üstün çıkar.
- **H2:** A ve B'de hataların çoğu OCR kaynaklıdır; B\*'da doğruluk belirgin artar.
- **H3:** Bulanıklıkta OCR'a bağlı yöntemler daha hızlı düşer; Donut çözünürlük düşüşüne daha duyarlıdır.
- **H4:** Şablon ayrık bölünmede ve Türkçe fişlerde başarım düşer; en sık hata biçim farkı olur.

### Etik ve uyum
- Fişlerde kişisel veri var (KVKK). Kişisel alanlar maskelenecek.
- **Bulut OCR ya da LLM API'si kullanılmayacak.** KVKK 9. madde (2024 değişikliği) yurt dışına aktarımı sıkı şartlara bağlıyor. Her şey yerelde ya da Colab'da çalışacak.
- Lisans: Donut MIT (ticari kullanıma açık). LayoutLMv3 ağırlıkları CC BY-NC-SA 4.0 (yalnızca ticari olmayan kullanım).
- Sistem karar vermez, formu ön doldurur; onayı insan verir.

## 5. Literatürden ezber sayılar (doğrulanmış)

| Sayı | Anlamı | Kaynak |
|---|---|---|
| 96,56 / 97,46 | LayoutLMv3 Base / Large, CORD F1 | LayoutLMv3 makalesi, Tablo 1 |
| 90,29 / 92,08 | LayoutLMv3 Base / Large, FUNSD F1 | LayoutLMv3 makalesi, Tablo 1 |
| 84,1 | Donut, CORD alan F1 (gerçek OCR ile) | Donut arXiv v5, Tablo 2 |
| 94,95 → 78,9 | Aynı LayoutLMv2, iki makalede: protokol farkı yaklaşık 16 puan | İki makale |
| 91,6 / 88,9 | Donut / LayoutLMv2, CORD (ECCV sürümü, v5'ten farklı) | Donut ECCV |
| %75 | SROIE test fişlerinin eğitimdeki şablonların tekrarı olma oranı | Laatiri ve ark. |
| 95,11 → 87,86 | LayoutLMv3-base SROIE, şablon ayrık bölünmede | Laatiri ve ark. |
| 0,79 → 0,56 | Dil değişince LayoutXLM F1 düşüşü | XFUND |
| 90,49 | SROIE 2019'u kazanan kural tabanlı sistem | SROIE raporu |

## 6. Final yapılacaklar listesi

_Son güncelleme: 15.12.2026_

### Şu ana kadarki sonuçlar (A yöntemi, standart bölünme, test n=347)
| | company | date | address | total | ortalama |
|---|---|---|---|---|---|
| A · Tesseract + kurallar | 0,424 | 0,709 | 0,239 | 0,651 | **0,506** |
| A\* · hatasız OCR + kurallar | 0,793 | 0,974 | 0,545 | 0,922 | **0,808** |

- OCR'ın maliyeti yaklaşık 30 puan (H2'yi destekliyor).
- Standart bölünmede test fişlerinin %72,9'unun satıcısı eğitimde de var (Laatiri: ~%75; B4 doğrulandı).
- Etikette hata örneği: test_000, fişte "81750", etikette "B1750".

### Kod (GitHub)
- [x] Depo yapısı (`src/`, `scripts/`, `app/`, `tests/`, `results/`, `README.md`, `requirements.txt`)
- [x] SROIE indirme betiği (HF `rth/sroie-2019-v2`, sabit sürüm), standart ve şablon ayrık bölünme
- [x] **A:** Tesseract OCR (kelime + kutu, önbellekli) ve kural tabanlı çıkarıcı
- [x] **A\*:** aynı kurallar veri setinin hatasız OCR'ıyla (ek kontrol, plan dışı)
- [x] Ortak değerlendirme betiği: normalizasyon öncesi/sonrası tam eşleşme, benzerlik, bootstrap GA, süre
- [x] Hata tipolojisi sınıflandırıcısı (biçim / OCR / konum / eksik)
- [x] Birim testleri (`pytest`, 11 test)
- [x] README: kurulum, veri, çalıştırma, bütün sonuç tabloları, lisanslar
- [x] **B:** LayoutLMv3-base'i SROIE'ye ince ayar (Tesseract OCR girdisiyle, BIO etiketleme): Kaggle T4'te eğitildi (`scripts/colab_run.sh`)
  - [x] Etiketleme: anahtar değerleri OCR kelimelerine eşleyip BIO etiketi üretme
  - [x] Eğitim: `seed=42`, standart ve şablon ayrık bölünme için ayrı ayrı
  - [x] Tahminleri aynı JSONL biçiminde `results/preds/` altına yazma
- [x] **B\*:** aynı modeli veri setinin hatasız OCR metniyle çalıştırma
- [x] **C:** Donut'ı SROIE'ye ince ayar (1280x960, CORD-v2'den başlatılır): Kaggle T4'te eğitildi
- [x] Süre ölçümü: bütün yöntemler aynı makinede, tek süreçle (`scripts/time_methods.py`)
- [x] Bozulma deneyi betiği (`src/corrupt/`) ve eğri grafikleri (A, B, C)
- [x] TR-Fiş-50: SCU-CENG/Receipt-Dataset'ten 50 gerçek fiş (seed=42), Türkçe Tesseract; A, B, C test edildi (yerelde)
- [x] Tekrarlanabilirlik: `run_models.sh` (yerel) ve `colab_run.sh` (GPU) tek komutluk betikler
- [x] GitHub: private depo https://github.com/berkayderin/belgeden-alan-cikarimi (hocayı davet etmek kaldı)
- [x] Depo herkese açık (davet gerekmiyor): https://github.com/berkayderin/belgeden-alan-cikarimi
- [x] **Ek deney (plan dışı, B1):** B ve C'yi SCU-CENG'in kalan ~1.000 fişiyle Türkçe ince ayar; TR-Fiş-50'de test (`colab_run.sh tr_fis`): Donut 0,18 → 0,68, LayoutLMv3 0,13 → 0,33
- [x] Kendi fişlerimiz (TM-43, makale §5.6): 43 fiş, hepsi tek mağazadan; SROIE modelleriyle sınandı (A 0,490, B 0,136, C 0,157). Maskelenmedi, yalnızca yerelde; 9 fiş ikinci kişiyle etiketli (36/36). Vizedeki 50 farklı fişten sapma makalede yazıldı

### Demo
- [x] Gradio arayüzü (`app/app.py`): fiş yükle, alanlar tabloda, OCR kutuları renkli, süre, SROIE örneklerinde doğru cevap ve ✓/✗
- [x] Yerelde çalışıyor: `python app/app.py` → http://127.0.0.1:7860
- [x] B ve C arayüzde sütun olarak (`load_methods`); sonuçlar yöntem bittikçe ekrana gelir
- [x] Sekmeli site (`app/pages.py`): Proje, Yöntemler, Canlı demo, Sonuçlar, Sınırlar ve kaynaklar
- [ ] Türkçe mod: dil seçimi (Tesseract tur) ve Türkçe ince ayarlı modeller (yalnızca yerelde)
- [x] Dockerfile (Tesseract dahil, port 7860)
- [x] Hetzner/Dokploy'a kurulum (https://fis.berkayderin.com.tr)
- [x] KVKK: sunucu yurt dışında; demoda yalnızca SROIE ya da maskelenmiş fiş kullan

### Makale (10–15 sayfa): `paper/makale.tex` → `paper/makale.pdf` (15 sayfa, MAKÜ FBE Dergisi şablonu: Arial 10 pt, 1,5 aralık, APA 7; `tectonic makale.tex`)
- [x] Vize raporu üzerine kur (aynı LaTeX şablonu)
- [x] Gerçek sonuç tabloları: alan başına doğruluk, hata türü dağılımı, süre
- [x] Normalizasyon öncesi/sonrası farkı (ör. total 0,493 → 0,651)
- [x] Şablon tekrarı bulgusu (%72,9) ve etiket hataları
- [x] Bozulma eğrileri, Türkçe sonuçları
- [x] H1–H4'ün doğrulanıp doğrulanmadığının tartışması
- [x] Sınırlılıklar: kuralların eğitim fişlerine bakılarak ayarlanması, şablon ayrık bölünmede A'nın iyimser skoru, etiket gürültüsü
- [x] Etik ve uyum
- [x] Yapay Zekâ Aracı Kullanım Beyanı (zorunlu)

### Savunma
- [ ] Demo provası
- [ ] Kısa sunum (vize slaytları güncellenebilir)

### Zaman kısıtlıysa öncelik sırası
1. A + B + puanlama betiği + demo (olmazsa olmaz)
2. C (Donut)
3. B\* kontrolü ve hata tipolojisi
4. Bozulma deneyi (gerekirse tek tür)
5. Türkçe fişler (gerekirse daha az belge)

## 7. Kaynakça (vize raporundaki)
1. Z. Huang vd., "ICDAR2019 competition on scanned receipt OCR and information extraction," ICDAR 2019, ss. 1516–1520. arXiv:2103.10213
2. Y. Huang, T. Lv, L. Cui, Y. Lu, F. Wei, "LayoutLMv3: Pre-training for document AI with unified text and image masking," ACM MM 2022. arXiv:2204.08387
3. G. Kim vd., "OCR-free document understanding transformer," ECCV 2022. arXiv:2111.15664v5
4. S. Park vd., "CORD: A consolidated receipt dataset for post-OCR parsing," NeurIPS Document Intelligence Workshop, 2019
5. G. Jaume, H. K. Ekenel, J.-P. Thiran, "FUNSD," ICDAR Workshops, 2019
6. Y. Xu vd., "LayoutLM," KDD 2020
7. Y. Xu vd., "LayoutLMv2," ACL-IJCNLP 2021
8. Y. Xu vd., "XFUND," Findings of ACL 2022. https://aclanthology.org/2022.findings-acl.253
9. S. Laatiri vd., "Information redundancy and biases in public document information extraction benchmarks," ICDAR 2023. arXiv:2304.14936
10. W. Hwang vd., "Post-OCR parsing: Building simple and robust parser via BIO tagging," NeurIPS Document Intelligence Workshop, 2019
11. T. Hong vd., "BROS," AAAI 2022
12. J. Wang, L. Jin, K. Ding, "LiLT," ACL 2022
13. V. Perot vd., "LMDX," Findings of ACL 2024. arXiv:2309.10952
14. R. Smith, "An overview of the Tesseract OCR engine," ICDAR 2007
15. 6698 sayılı KVKK (9. madde 7499 sayılı Kanun ile değişik, yürürlük 01.06.2024)
16. J. Devlin vd., "BERT," NAACL-HLT 2019
17. Kişisel Verilerin Yurt Dışına Aktarılmasına İlişkin Usul ve Esaslar Hakkında Yönetmelik, RG 32598, 10.07.2024
18. L. Cui vd., "Document AI: Benchmarks, models and applications," arXiv:2111.08609
19. P. Schmid, "Fine-tuning Donut for document-parsing using Hugging Face Transformers." https://www.philschmid.de/fine-tuning-donut
20. N. Zhang vd., "ICDAR-2019-SROIE," GitHub deposu. https://github.com/zzzDavid/ICDAR-2019-SROIE

## 8. Claude Code'a başlangıç talimatı (öneri)

> Bu klasördeki ODEV_OZETI.md dosyasını oku. Yapay Zekâ 1 dersinin final projesini yapıyoruz. Bölüm 6'daki listeden "Kod" kısmıyla başla: önce depo yapısını ve README iskeletini kur, sonra SROIE'yi indirip A yöntemini (Tesseract + kurallar) ve ortak değerlendirme betiğini yaz. Python bilgim az; her adımı basit açıkla ve komutları tek tek ver.
