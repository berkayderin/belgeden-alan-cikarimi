"""Demo sitesinin sabit içeriği: sekmelerin metinleri, tabloları ve grafikleri (HTML/SVG).

Sayılar makaledeki tablolarla aynıdır (results/metrics); model çalıştıran kod app.py içindedir.
"""

REPO = "https://github.com/berkayderin/belgeden-alan-cikarimi"
PAPER = f"{REPO}/blob/main/paper/makale.pdf"

# Yöntemlerin adı ve grafik rengi (CSS sınıfı); bütün sekmelerde aynı renk aynı yöntemdir
NAMES = {"a": "A · Kurallar", "b": "B · LayoutLMv3", "c": "C · Donut"}

CSS = """
.gradio-container {--a: #257de0; --b: #f47230; --c: #00b894; --iyi: #0aac23; --kotu: #dc3c3d;
                   --cizgi: var(--border-color-primary); --kutu: var(--background-fill-secondary);
                   --soluk: #55637a}
.dark .gradio-container, .gradio-container.dark {--a: #338ced; --b: #e76624; --c: #00a888; --soluk: #a9b6c8}
.sayfa {font-size: 16px; line-height: 1.6}
.sayfa h2 {font-size: 1.45em; margin: 0 0 6px; font-weight: 700}
.sayfa h3 {font-size: 1.12em; margin: 28px 0 8px; font-weight: 700}
.sayfa p {margin: 0 0 10px; max-width: 92ch}
.sayfa .not {color: var(--soluk); font-size: .9em}
.izgara {display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 14px; margin: 14px 0}
.kart {border: 1px solid var(--cizgi); border-radius: 10px; padding: 14px 16px; background: var(--kutu)}
.kart b.bas {display: block; margin-bottom: 4px}
.kart .soru {color: var(--soluk); font-size: .88em; display: block}
.donusum {display: grid; grid-template-columns: 1fr auto 1fr; gap: 14px; align-items: center; margin: 14px 0; max-width: 820px}
.donusum pre {margin: 0; font-size: .86em; line-height: 1.55; white-space: pre-wrap; background: none}
.donusum .ok {font-size: 1.6em; color: var(--soluk)}
.akis {display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 8px 0}
.akis span {border: 1px solid var(--cizgi); border-radius: 8px; padding: 6px 12px; background: var(--background-fill-primary)}
.akis i {color: var(--soluk); font-style: normal}
.nokta {display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: 7px; vertical-align: -1px}
.a {background: var(--a)} .b {background: var(--b)} .c {background: var(--c)}
.kaydir {overflow-x: auto; margin: 10px 0}
.sayfa table {border-collapse: collapse; width: 100%; font-size: .95em}
.sayfa table, .sayfa thead, .sayfa tbody, .sayfa tr {border: 0 !important}
.sayfa .dar table {max-width: 760px}
.sayfa ul {padding-left: 20px; margin: 0 0 12px} .sayfa li {margin: 2px 0; padding: 0} .sayfa li a {margin: 0; padding: 0}
button[role=tab] {font-size: 1.05em} button[role=tab][aria-selected=true] {color: var(--body-text-color); font-weight: 700}
.sayfa th, .sayfa td {border: 0; border-bottom: 1px solid var(--cizgi); padding: 8px 10px; text-align: left; vertical-align: top}
.sayfa th {font-weight: 600; color: var(--soluk)}
.sayfa td.s, .sayfa th.s {text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap}
.cubuk {display: grid; grid-template-columns: 116px 1fr 44px; gap: 8px; align-items: center; margin: 8px 0; font-size: .92em; position: relative}
.cubuk .yol {border-left: 1px solid var(--cizgi); height: 20px}
.cubuk .dolu {height: 20px; border-radius: 0 4px 4px 0}
.cubuk .deger {font-weight: 600; font-variant-numeric: tabular-nums}
.gosterge {display: flex; flex-wrap: wrap; gap: 16px; font-size: .9em; margin: 6px 0}
.sayfa svg {width: 100%; height: auto; display: block}
.sayfa svg text {fill: var(--soluk); font-size: 12px}
.sayfa svg .uc {fill: var(--body-text-color); font-weight: 600}
.sayfa svg .izg {stroke: var(--border-color-primary); stroke-width: 1}
.sayfa details {margin: 8px 0} .sayfa summary {cursor: pointer; color: var(--soluk)}
.karar {white-space: nowrap; font-weight: 600}
.bos {border: 2px dashed var(--cizgi); border-radius: 10px; padding: 28px; text-align: center}
.durum {font-size: 1.05em; margin: 0 0 10px}
.sonuc {overflow-x: auto}
.sonuc table {table-layout: fixed; min-width: 760px}
.sonuc th, .sonuc td {border: 1px solid var(--cizgi); overflow-wrap: anywhere}
.sonuc th {color: var(--body-text-color)}
.sonuc th:first-child {width: 90px}
.sonuc th small {display: block; font-weight: 400; color: var(--soluk)}
.sonuc .dogru {background: rgba(10, 172, 35, .13)}
.sonuc .yanlis {background: rgba(220, 60, 61, .13)}
.sonuc .bekle {color: var(--soluk); font-style: italic}
@media (max-width: 640px) {.donusum {grid-template-columns: 1fr} .donusum .ok {transform: rotate(90deg); justify-self: center}}
"""


def page(html):
    return f"<div class='sayfa'>{html}</div>"


def dot(m):
    return f"<span class='nokta {m}'></span>"


HEADER = """
# Fişten Alan Çıkarımı
Fiş fotoğrafından **unvan, tarih, adres ve toplam tutarı** bulan üç yöntemin karşılaştırması ·
Berkay Derin, Yapay Zekâ 1 final projesi
"""

PROJECT = page("""
<h2>Bilgisayar bir fişi kendi başına okuyup kaydedebilir mi?</h2>
<p>Muhasebe ve masraf takibinde fişlerdeki bilgiler hâlâ büyük ölçüde elle giriliyor. Bu projede, bu işi yapan
üç yöntem aynı fişlerle ve aynı puanlamayla karşılaştırıldı.</p>
<div class='donusum'>
<div class='kart'><span class='soru'>Girdi: fiş fotoğrafı</span>
<pre>ÖRNEK GIDA LTD. ŞTİ.
Atatürk Cad. No: 5 Burdur
25.10.2026        14:32
EKMEK x2          30,00
SÜT x1            42,50
TOPLAM            72,50</pre></div>
<div class='ok'>→</div>
<div class='kart'><span class='soru'>Çıktı: düzenli kayıt</span>
<pre>{
  "unvan":  "ÖRNEK GIDA LTD. ŞTİ.",
  "tarih":  "2026-10-25",
  "adres":  "Atatürk Cad. No: 5 Burdur",
  "toplam": 72.50
}</pre></div>
</div>
<h3>Üç soru, üç kısa cevap</h3>
<div class='izgara'>
<div class='kart'><span class='soru'>1. Hangi yöntem hangi bilgide daha iyi?</span>
<b class='bas'>Donut dört bilgide de önde.</b>Bu, test fişlerinin çoğu tanıdık marketlerden geldiğinde geçerli.
Hiç görmediği marketlerde sonuncu oluyor.</div>
<div class='kart'><span class='soru'>2. Hata yapınca neden yapıyor?</span>
<b class='bas'>Çoğunlukla yazı baştan yanlış okunduğu için.</b>OCR kullanan iki yöntemde yanlışların %76'sı ve %90'ı
okuma hatası.</div>
<div class='kart'><span class='soru'>3. Fotoğraf kötüleşince hangisi önce bozuluyor?</span>
<b class='bas'>OCR kullanan yöntemler.</b>Donut küçültülmüş ve sıkıştırılmış fotoğraftan çok az etkileniyor.
Bulanıklık üçünü de düşürüyor.</div>
</div>
<p class='not'>OCR: fotoğraftaki yazıyı bilgisayarın işleyebileceği metne çeviren program. Burada Tesseract kullanıldı.</p>
""")

METHODS_PAGE = page(f"""
<h2>Aynı fiş, üç yol</h2>
<p>A ve B yazıyı aynı OCR programından alır; aralarındaki fark yalnızca bilgiyi bulma adımından gelir.
C'de ayrı bir okuma adımı yoktur.</p>
<div class='kart' style='margin:12px 0'><b class='bas'>{dot('a')}A · Tesseract + kurallar</b>
<div class='akis'><span>Fiş</span><i>→</i><span>OCR yazıyı okur</span><i>→</i><span>Kurallar bilgiyi seçer</span><i>→</i><span>Sonuç</span></div>
Örnek kural: "TOPLAM yazan satırdaki tutarı al". Eğitim verisi istemez ve ne yaptığı açıktır; okunmamış yazıyı bulamaz.</div>
<div class='kart' style='margin:12px 0'><b class='bas'>{dot('b')}B · Tesseract + LayoutLMv3</b>
<div class='akis'><span>Fiş</span><i>→</i><span>OCR yazıyı okur</span><i>→</i><span>Model bilgiyi seçer</span><i>→</i><span>Sonuç</span></div>
Model kelimenin kendisine, fişteki yerine ve görüntüsüne birlikte bakar. OCR yanlış okursa o da yanılır.</div>
<div class='kart' style='margin:12px 0'><b class='bas'>{dot('c')}C · Donut</b>
<div class='akis'><span>Fiş</span><i>→</i><span>Model hem okur hem bulur</span><i>→</i><span>Sonuç</span></div>
OCR kullanmaz, bu yüzden OCR hatası taşımaz. Gördüğü marketlere fazla uyum sağlayabilir.</div>
<h3>Nasıl puanlandı?</h3>
<p>Her bilgi için tek soru soruldu: cevap doğru cevapla <b>tamamen aynı mı</b>? Önce biçim farkları giderildi
(25.10.2026 ile 25/10/26 aynı sayılır). Tek bir harf hatası ise yanlış sayılır; bu yüzden uzun olan adres en zor alandır.</p>
<h3>Hangi fişler kullanıldı?</h3>
<div class='kaydir'><table>
<tr><th>Veri</th><th class='s'>Fiş sayısı</th><th>Ne için?</th></tr>
<tr><td><b>SROIE</b> (Malezya, herkese açık)</td><td class='s'>626 eğitim, 347 test</td><td>Ana deney</td></tr>
<tr><td><b>SROIE</b>, marketlere göre ayrılmış</td><td class='s'>606 eğitim, 367 test</td><td>Modelin hiç görmediği marketlerde sınama</td></tr>
<tr><td><b>TR-Fiş-50</b> (Türkçe, herkese açık)</td><td class='s'>50 test</td><td>Türkçe fişlerde sınama; ek deney için 660 Türkçe eğitim fişi</td></tr>
<tr><td><b>TM-43</b> (kendi fişlerimiz)</td><td class='s'>43 test</td><td>Tek mağazada ek sınama; bu fişler paylaşılmaz</td></tr>
</table></div>
""")


def bars(title, note, values):
    """Yatay çubuklar: {yöntem: yüzde}. Değer çubuğun yanında yazar."""
    rows = "".join(
        f"<div class='cubuk' title='{NAMES[m]}: %{v}'><span>{NAMES[m]}</span>"
        f"<div class='yol'><div class='dolu {m}' style='width:{v}%'></div></div><span class='deger'>%{v}</span></div>"
        for m, v in values.items())
    return f"<div class='kart'><b class='bas'>{title}</b><span class='soru'>{note}</span>{rows}</div>"


# Bozulma deneyi: dört alanın ortalaması, 100 fiş (results/metrics/corrupt.csv)
CORRUPT = {
    "Bulanıklık": (["yok", "hafif", "orta", "ağır"], {"a": [49, 48, 40, 19], "b": [55, 53, 44, 20], "c": [79, 78, 70, 47]}),
    "Küçültme": (["%100", "%75", "%50", "%35"], {"a": [49, 47, 41, 27], "b": [55, 52, 45, 30], "c": [79, 78, 76, 72]}),
    "JPEG sıkıştırma": (["kalite 95", "50", "20"], {"a": [48, 46, 45], "b": [55, 53, 51], "c": [78, 77, 78]}),
}


def lines(title, levels, series):
    """Küçük çizgi grafik (SVG). Noktanın üzerine gelince değer görünür; sayılar tabloda da var."""
    x0, x1, y0, y1 = 34, 262, 12, 150
    xs = [x0 + 14 + i * (x1 - x0 - 28) / (len(levels) - 1) for i in range(len(levels))]

    def y(v):
        return y1 - (y1 - y0) * v / 100

    svg = "".join(f"<line class='izg' x1='{x0}' x2='{x1}' y1='{y(v)}' y2='{y(v)}'/>"
                  f"<text x='{x0 - 6}' y='{y(v) + 4}' text-anchor='end'>{v}</text>" for v in (0, 50, 100))
    svg += "".join(f"<text x='{x}' y='{y1 + 18}' text-anchor='middle'>{t}</text>" for x, t in zip(xs, levels))
    for m, vals in series.items():
        pts = " ".join(f"{x:.0f},{y(v):.1f}" for x, v in zip(xs, vals))
        svg += f"<polyline points='{pts}' fill='none' style='stroke:var(--{m})' stroke-width='2' stroke-linejoin='round'/>"
        svg += "".join(
            f"<circle cx='{x:.0f}' cy='{y(v):.1f}' r='4.5' style='fill:var(--{m});stroke:var(--background-fill-secondary)' "
            f"stroke-width='2'><title>{NAMES[m]}, {t}: %{v}</title></circle>" for x, v, t in zip(xs, vals, levels))
    svg += f"<text class='uc' x='{xs[-1] + 10:.0f}' y='{y(series['c'][-1]) + 4:.0f}'>%{series['c'][-1]}</text>"
    return f"<div class='kart'><b class='bas'>{title}</b><svg viewBox='0 0 292 175' role='img' aria-label='{title}'>{svg}</svg></div>"


def corrupt_table():
    body = ""
    for kind, (levels, series) in CORRUPT.items():
        for i, level in enumerate(levels):
            body += f"<tr><td>{kind}, {level}</td>" + "".join(f"<td class='s'>%{series[m][i]}</td>" for m in NAMES) + "</tr>"
    head = "".join(f"<th class='s'>{n}</th>" for n in NAMES.values())
    return ("<details><summary>Sayıları tablo olarak göster</summary><div class='kaydir dar'><table>"
            f"<tr><th>Bozulma</th>{head}</tr>{body}</table></div></details>")


LEGEND = "<div class='gosterge'>" + "".join(f"<span>{dot(m)}{n}</span>" for m, n in NAMES.items()) + "</div>"

RESULTS = page(f"""
<h2>En iyi yöntem, fişin nereden geldiğine bağlı</h2>
<p>Yüzdeler, dört bilginin tam doğru bulunma oranının ortalamasıdır.</p>
<div class='izgara'>
{bars("Marketlerin çoğu tanıdık", "Standart test, 347 fiş", {"a": 51, "b": 58, "c": 79})}
{bars("Marketlerin hiçbiri tanıdık değil", "Marketlere göre ayrılmış test, 367 fiş", {"a": 55, "b": 61, "c": 53})}
{bars("Yazı hatasız okunsaydı", "Standart test, OCR hatası yok; Donut OCR kullanmadığı için yok", {"a": 81, "b": 93})}
</div>
<p>Donut tanıdık marketlerde birinci, yeni marketlerde sonuncu. LayoutLMv3 ise yazı hatasız okunduğunda %93'e çıkıyor;
önündeki asıl engel okuma hatası.</p>

<h3>Bilgi bilgi doğruluk <span class='not'>(standart test)</span></h3>
<div class='kaydir dar'><table>
<tr><th>Bilgi</th><th class='s'>A · Kurallar</th><th class='s'>B · LayoutLMv3</th><th class='s'>C · Donut</th></tr>
<tr><td>Unvan</td><td class='s'>%42</td><td class='s'>%51</td><td class='s'><b>%80</b></td></tr>
<tr><td>Tarih</td><td class='s'>%71</td><td class='s'>%72</td><td class='s'><b>%88</b></td></tr>
<tr><td>Adres</td><td class='s'>%24</td><td class='s'>%38</td><td class='s'><b>%63</b></td></tr>
<tr><td>Toplam</td><td class='s'>%65</td><td class='s'>%72</td><td class='s'><b>%83</b></td></tr>
</table></div>

<h3>Yanlışlar nereden geliyor?</h3>
<div class='kaydir dar'><table>
<tr><th>Neden</th><th class='s'>A · Kurallar</th><th class='s'>B · LayoutLMv3</th></tr>
<tr><td>Doğru değer OCR'ın okuduğu yazıda hiç yok</td><td class='s'><b>%76</b></td><td class='s'><b>%90</b></td></tr>
<tr><td>Doğru okunmuş ama yanlış parça seçilmiş</td><td class='s'>%22</td><td class='s'>%6</td></tr>
<tr><td>Cevap verilmemiş</td><td class='s'>%2</td><td class='s'>%4</td></tr>
</table></div>
<p class='not'>Donut ayrı bir metin üretmediği için onun yanlışları bu şekilde ayrılamıyor.</p>

<h3>Fotoğraf bozulunca ne oluyor? <span class='not'>(100 fiş, dikey eksen: doğruluk %)</span></h3>
{LEGEND}
<div class='izgara'>{"".join(lines(k, *v) for k, v in CORRUPT.items())}</div>
{corrupt_table()}

<h3>Türkçe fişlerde <span class='not'>(50 fiş; unvan, tarih ve toplam)</span></h3>
<div class='kaydir dar'><table>
<tr><th>Yöntem</th><th class='s'>Türkçe eğitim almadan</th><th class='s'>660 Türkçe fişle eğitilince</th></tr>
<tr><td>{dot('a')}A · Kurallar</td><td class='s'>%29</td><td class='s'>eğitilmiyor</td></tr>
<tr><td>{dot('b')}B · LayoutLMv3</td><td class='s'>%13</td><td class='s'>%33</td></tr>
<tr><td>{dot('c')}C · Donut</td><td class='s'>%18</td><td class='s'><b>%68</b></td></tr>
</table></div>
<p>LayoutLMv3 %33'te takılıyor, çünkü Tesseract bu fişlerdeki değerlerin çoğunu okuyamıyor. Donut'un böyle bir sınırı yok.</p>

<h3>Deneyden önceki dört tahmin</h3>
<div class='kaydir'><table>
<tr><th>Tahmin</th><th>Sonuç</th><th>Neden?</th></tr>
<tr><td>Tarih ve toplamda kurallar yeterli, unvan ve adreste modeller daha iyi</td><td class='karar'>◐ Kısmen doğru</td>
<td>Yazı hatasız okununca kurallar tarih ve toplamda modele yakın. Gerçek OCR ile Donut bu alanlarda da yaklaşık 18 puan önde.</td></tr>
<tr><td>Hataların çoğu yanlış okumadan gelir</td><td class='karar'>✓ Doğru</td><td>OCR kullanan yöntemlerde %76 ve %90.</td></tr>
<tr><td>Bulanık fotoğrafta OCR kullananlar, küçük fotoğrafta Donut zorlanır</td><td class='karar'>◐ Kısmen doğru</td>
<td>Bulanıklık kısmı doğru. Küçültmeye ise en dayanıklı yöntem Donut çıktı.</td></tr>
<tr><td>Türkçe fişlerde puanlar düşer</td><td class='karar'>✓ Doğru</td><td>Türkçe eğitim almadan üç yöntem de %13–29 aralığında kaldı.</td></tr>
</table></div>
""")

ABOUT = page(f"""
<h2>Sonuçları okurken bilinmesi gerekenler</h2>
<div class='izgara'>
<div class='kart'><b class='bas'>Türkçe deney küçük</b>50 test fişi var, bu yüzden Türkçe sonuçların belirsizliği yüksek.
Kendi fişlerimizin hepsi tek mağazadan geliyor.</div>
<div class='kart'><b class='bas'>Her model bir kez eğitildi</b>Farklı bir rastgele başlangıçla puanlar biraz değişebilir.</div>
<div class='kart'><b class='bas'>Sonuçlar Tesseract'a bağlı</b>Daha iyi bir OCR ile A ve B'nin puanları büyük olasılıkla yükselir.</div>
<div class='kart'><b class='bas'>Doğru cevaplarda da hata var</b>Veri setinde az sayıda yazım hatası bulunuyor; böyle fişlerde doğru okuma yanlış sayılıyor.</div>
</div>
<h3>Gizlilik</h3>
<p>Bulut OCR veya yapay zekâ API'si kullanılmaz; modeller bu uygulamanın çalıştığı makinede çalışır. İnternetteki sürümde
yüklenen görüntü bu sunucuya gider, bu yüzden <b>kişisel fiş yüklemeyin</b>. Türkçe fişler bu siteye konmadı.</p>
<p>Sistem son kararı vermez: formu doldurur, kontrol eden ve onaylayan insandır.</p>
<h3>Kaynaklar</h3>
<ul>
<li><a href='{PAPER}' target='_blank'>Makale (PDF)</a></li>
<li><a href='{REPO}' target='_blank'>Kod ve çalıştırma adımları (GitHub)</a></li>
<li>LayoutLMv3: Huang vd., 2022 · Donut: Kim vd., 2022 · SROIE: Huang vd., 2019 · Türkçe fişler: SCU-CENG</li>
</ul>
<p class='not'>Kodun ve metinlerin hazırlanmasında yapay zekâ aracı (Claude) kullanıldı; ayrıntı makaledeki
"Yapay Zekâ Aracı Kullanım Beyanı" bölümündedir.</p>
""")

DEMO_INTRO = page("""
<h2>Bir fiş seçin, üç yöntemi aynı anda deneyin</h2>
<div class='izgara'>
<div class='kart'><b class='bas'>1. Fiş seçin</b>Düğmeye basın ya da örnek fişlerden birine tıklayın.</div>
<div class='kart'><b class='bas'>2. Yaklaşık 30 saniye bekleyin</b>Yöntemler sırayla çalışır; sonuçlar geldikçe tabloya eklenir.</div>
<div class='kart'><b class='bas'>3. Karşılaştırın</b>✓ yeşil doğru, ✗ kırmızı yanlış. Son sütun doğru cevaptır.</div>
</div>
""")

EMPTY = page("<div class='bos'>Sonuç tablosu burada görünecek. Başlamak için <b>Örnek fişle başlat</b> düğmesine basın.</div>")

DEMO_NOTE = page("<p class='not'>Büyük/küçük harf ve tarih yazımı gibi biçim farkları yanlış sayılmaz; tek bir harf hatası "
                 "yanlış sayılır. Veri setinin doğru cevaplarında da az sayıda yazım hatası vardır.</p>")
