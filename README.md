# BIST Hisse Fiyat Serilerinde Kârlı İşlem Aralığı ve Hisse Benzerliği Analizi

**Ders:** BMT317 Algoritmalar — Gazi Üniversitesi Teknoloji Fakültesi, Bilgisayar Mühendisliği, 2026-2027 Güz\
**Öğretim üyesi:** Doç. Dr. Adem Tekerek\
**Yazar:** Ege Pehlivan

Borsa İstanbul'daki (BIST) 25 büyük hissenin 2010–2026 günlük fiyatları üzerinde, ders kapsamındaki algoritmaları **hazır fonksiyon kullanmadan** kodlayıp hem gerçek veriye uyguladım hem de 100 ile 50.000 arasındaki boyutlarda süre ve bellek açısından karşılaştırdım.

## Problem

Bir yatırımcının iki sorusu var: *Bu hissede geçmişte en kârlı alım-satım aralığı hangisiydi?* ve *Hangi hisseler birlikte hareket ediyor, hangileri çeşitlendirme için iyi aday?* Bunlar üç alt probleme ayrılıyor (dördüncüsü birinci problemin genişletmesi):

1. **En kârlı alım-satım aralığı:** Günlük log getiriler `r[i] = ln(P[i+1] / P[i])` olarak hesaplanınca, `r[a] + … + r[b] = ln(P[b+1] / P[a])` olur. Yani en kârlı aralık, log getiri dizisinin **en büyük toplamlı alt dizisidir** (maximum subarray).
2. **Hareketli ortalama ve dönemsel getiri:** 20/50/200 günlük hareketli ortalama ve 5/20/60 günlük getiri, **kayan pencere** problemidir.
3. **Hisse benzerliği:** İki hissenin günlük getirileri arasındaki **Kendall tau** korelasyonu, getiri çiftleri bir hisseye göre sıralandıktan sonra diğerindeki **ters çift (inversion) sayısına** indirgenir. Sonuçları sıralamak için **sıralama**, tarih aralığı seçmek için **ikili arama** kullanılır.
4. **En fazla k işlemle en kârlı strateji:** Çakışmayan en fazla k alım-satım ile en yüksek toplam getiri. Getiriler çarpılarak birleştiği için log fiyatlar `lp[i] = ln(P[i])` kullanılır; problem `profit[j][i]` tablosuyla **dinamik programlama** ile çözülür, işlemler geri izleme ile bulunur.

## Algoritmalar

| Algoritma | Tasarım yaklaşımı | Zaman | Ek bellek | Kullanıldığı yer |
|---|---|---|---|---|
| `max_subarray_brute` | Kaba kuvvet | O(n²) | O(1) | En kârlı aralık (`max_subarray.py`) |
| `max_subarray_divide` + `max_crossing` | Böl ve yönet | O(n log n) | O(log n) | En kârlı aralık |
| `max_subarray_kadane` | Dinamik programlama (yer optimizasyonlu DP) | O(n) | O(1) | En kârlı aralık |
| `max_subarray_dp_table` | Dinamik programlama (açık DP tablosu: `dp[i] = max(arr[i], dp[i-1] + arr[i])`) | O(n) | O(n) | En kârlı aralık (Kadane ile aynı bağıntı) |
| `best_k_trades` | Dinamik programlama (tablo + geri izleme) | O(n·k) | O(n·k) | En fazla k işlemle en kârlı strateji (`k_transactions.py`) |
| `moving_average_naive`, `period_return_naive` | Kaba kuvvet | O(n·k) | O(n) | Hareketli ortalama, dönemsel getiri (`sliding_window.py`) |
| `moving_average_sliding`, `period_return_sliding` | Kayan pencere | O(n) | O(n) | Hareketli ortalama, dönemsel getiri |
| `count_inversions_naive` (`kendall_tau_naive`) | Kaba kuvvet | O(n²) | O(n) | Kendall tau (`inversions.py`) |
| `count_inversions_merge` (`kendall_tau`) | Böl ve yönet | O(n log n) | O(n) | Kendall tau, hisse benzerliği |
| `merge_sort`, `merge_sort_by_score` | Böl ve yönet | O(n log n) | O(n) | Kendall tau'da sıralama, sonuç sıralama (`sorting.py`) |
| `quick_sort`, `quick_sort_by_score` | Böl ve yönet (rastgele pivot, 3 yollu bölme) | ortalama O(n log n), en kötü O(n²) | ortalama O(n) | Sonuç sıralama, kontrol |
| `binary_search_first`, `binary_search_last` | Azalt ve yönet | O(log n) | O(1) | Tarih aralığı seçimi (`searching.py`) |
| `linear_search` | Kaba kuvvet | O(n) | O(1) | Benchmark'ta karşılaştırma |

Algoritma dosyalarında `sorted()`, `.sort()`, `bisect`, `numpy`, `pandas.rolling` ve `scipy` kullanılmıyor.

## Önemli sonuçlar

**Ölçeklenebilirlik.** 50.000 elemanlı girdide max subarray için kaba kuvvet **24,9 saniye**, Kadane **1,46 milisaniye** sürdü: yaklaşık **17.000 kat** fark. Kendall tau'da naive yöntem 31,6 s, merge tabanlı yöntem 0,14 s (230 kat).

**Dinamik programlama.** Açık DP tablosu (`dp_table`) n = 50.000'de 3,95 ms sürdü ve 2.040 KB ek bellek kullandı; aynı bağıntının yer optimizasyonlu hali Kadane 1,46 ms ve 0,2 KB. Fark, `dp` ve `start` listelerinin O(n) belleğinden geliyor. En fazla k işlem (`k_trades`, k = 5) n = 50.000'de 22,3 ms ve 6.654 KB; n = 10.000 sabitken k = 1, 2, 5, 10, 20 için süre 1,2 / 2,0 / 4,5 / 8,7 / 17,0 ms, yani k ile doğrusal büyüyor (O(n·k)).

![En fazla k işlem: k'nın etkisi](results/grafikler/k_islem_deneyi.png)

**Teorik ve deneysel karmaşıklık** (log(süre)–log(n) en küçük kareler eğimi, n = 1.000…50.000; tam tablo: [`results/karmasiklik_karsilastirma.md`](results/karmasiklik_karsilastirma.md)):

| Algoritma | Teorik | Beklenen eğim | Deneysel eğim | Uyumlu | n = 50.000 süre (ms) |
|---|---|---|---|---|---|
| brute | O(n²) | 2.00 | 2.00 | Evet | 24928.4 |
| divide | O(n log n) | 1.11 | 1.06 | Evet | 41.1 |
| kadane | O(n) | 1.00 | 1.01 | Evet | 1.5 |
| ma_naive (k = 50) | O(n·k) | 1.01 | 1.04 | Evet | 43.6 |
| ma_sliding | O(n) | 1.00 | 1.00 | Evet | 2.0 |
| kendall_naive | O(n²) | 2.00 | 2.01 | Evet | 31648.6 |
| kendall_merge | O(n log n) | 1.11 | 1.11 | Evet | 137.3 |
| merge_sort | O(n log n) | 1.11 | 1.12 | Evet | 62.8 |
| quick_sort | ort. O(n log n) | 1.11 | 0.95 | Kısmen* | 22.6 |
| binary_search (1000 arama) | O(log n) | 0.11 | 0.14 | Evet | 1.0 |
| linear_search (1000 arama) | O(n) | 1.00 | 1.02 | Evet | 343.4 |
| dp_table | O(n) | 1.00 | 1.00 | Evet | 3.9 |
| k_trades (k = 5) | O(n·k) | 1.00 | 0.99 | Evet | 22.3 |

\* 3 yollu bölme eşit elemanları tek adımda ayırdığı için tekrarlı veride süre O(n log d) olur (d = farklı değer sayısı; 50.000'lik bootstrap verisinde 3.962).

![Max subarray süreleri](results/grafikler/sure_max_subarray.png)
![Kendall tau süreleri](results/grafikler/sure_kendall_tau.png)

**Hisse benzerliği (tüm dönem).** En çok benzeyen çiftlerin hepsi banka: AKBNK–GARAN (0,824), ISCTR–YKBNK (0,812), AKBNK–YKBNK (0,809), AKBNK–ISCTR (0,807), GARAN–ISCTR (0,806). Diğer hisselerle ortalama benzerliği en düşük, yani çeşitlendirme için en iyi adaylar: BIMAS (0,608), ENKAI (0,620), TAVHL (0,625), TUPRS (0,626), ASELS (0,630). Benzerlik skoru = (tau + 1) / 2.

![Benzerlik ısı haritası](results/grafikler/benzerlik_isi_haritasi.png)

**En kârlı aralık örneği.** THYAO, USD bazında tüm dönem: alım 2012-01-09, satım 2024-05-07, getiri %1023,16. Dört yöntem 25 hissenin hepsinde aynı getiriyi buldu (`results/en_karli_araliklar_*.csv`, `ayni_sonuc` sütunu).

![THYAO en kârlı aralık](results/grafikler/thyao_en_karli_aralik_tum_donem.png)

**En fazla k işlem (dinamik programlama).** THYAO, USD bazında tüm dönem: k = 1 için %1023,16 (tek işlemli en kârlı aralıkla aynı), k = 2 için %5206,31, k = 3 için %18845,50, k = 5 için %60363,62 (`results/k_islem_THYAO_USD_ilk_son.csv`; 25 hisse için özet: `results/k_islem_ozet_USD_*.csv`). Bu sayılar geçmişe bakarak seçilmiş en iyi işlemlerdir, uygulanabilir bir strateji değildir.

![THYAO en fazla k işlem](results/grafikler/thyao_k_islem.png)

## Veri

- **Kaynak:** Yahoo Finance, `yfinance` kütüphanesi (`download_data.py`). 25 BIST hissesi (AKBNK, ARCLK, ASELS, BIMAS, EKGYO, ENKAI, EREGL, FROTO, GARAN, HALKB, ISCTR, KCHOL, KRDMD, PETKM, PGSUS, SAHOL, SISE, TAVHL, TCELL, THYAO, TOASO, TTKOM, TUPRS, VAKBN, YKBNK) ve USD/TRY kuru.
- **Tarih aralığı:** 2010-01-04 – 2026-12-04 (hisse başına yaklaşık 4.340 işlem günü; EKGYO 2010-12, PGSUS 2013-07'den başlıyor).
- **Düzeltilmiş fiyat:** `auto_adjust=True`; BIST'te sık görülen bedelsiz sermaye artırımı ve bölünmeler düzeltilmezse sahte %50 düşüşler en kârlı aralık sonucunu bozar.
- **USD dönüşümü:** Hisse fiyatı, aynı günün USD/TRY kapanışına bölünür (iki serinin ortak günleri). Dolar bazlı fiyat TL enflasyonunun etkisini azaltır.
- **Temizlik (`clean_data.py`):** Boş ve sıfır/negatif fiyatlar silindi, tarihler sıralı ve tekrarsız hale getirildi. Yahoo'nun borsanın kapalı olduğu 2010-01-01 için verdiği satır silindi. Yahoo verisinde PGSUS için 2013-04-26'dan (halka arz günü) sonra 2013-07-23'e kadar satır yok; bu 3 aylık boşluk tek adımda +%53'lük sahte bir "günlük" getiri gibi görüneceği için PGSUS verisi 2013-07-24'ten başlatıldı. ±%25'i aşan günler `results/veri_kontrol.txt`'te listelenir (temizlikten sonra 0).
- **Benchmark verisi (`make_benchmark_data.py`):** Gerçek veri hisse başına yaklaşık 4.300 gün olduğu için 100, 1.000, 5.000, 10.000 ve 50.000 boyutları **eşleştirilmiş bootstrap** ile üretildi: THYAO ve GARAN'ın ortak günlerindeki gerçek log getirilerinden `random.seed(42)` ile iadeli rastgele gün seçildi ve aynı gün iki hisse için birlikte alındı. Böylece getirilerin gerçek dağılımı ve iki hisse arasındaki ilişki korundu. Fiyat serisi başlangıç fiyatı 100 alınarak `p[i+1] = p[i] · exp(r[i])` ile geri hesaplandı.
- Yahoo verisi Yahoo Finance kullanım koşulları nedeniyle repoya konmadı: `data/raw`, `data/clean` ve günlük fiyat sütunu içeren `results/hareketli_ortalama/` yok. Bunlar `download_data.py` ve ardından `run_all.py` ile yeniden üretilir. `data/benchmark` (bootstrap ile üretilmiş) repoda.

## Klasör yapısı

```
max_subarray.py, sliding_window.py, inversions.py, sorting.py, searching.py   # algoritmalar
k_transactions.py       # en fazla k işlem (dinamik programlama + geri izleme)
data_loader.py          # temiz veriyi düz Python listesine çevirir, log getiri
download_data.py        # Yahoo'dan indirme → data/raw
clean_data.py           # temizlik → data/clean, results/veri_ozet.csv, veri_kontrol.txt
make_benchmark_data.py  # bootstrap → data/benchmark
check_data.py           # hızlı veri kontrolü (scipy ile Kendall karşılaştırması)
analysis.py             # en kârlı aralıklar, hareketli ortalama raporu, benzerlik analizi, k işlem raporu
main.py                 # metin menüsü
benchmark.py            # süre ve bellek ölçümü → results/benchmark
plots.py                # grafikler → results/grafikler, karmaşıklık tablosu
run_all.py              # indirme ve benchmark hariç tüm adımlar
sanity_checks.py        # veri ve sonuç tutarlılık kontrolleri
test_algorithms.py      # pytest testleri: algoritmalar (23 test)
test_viz_steps.py       # pytest testleri: viz_steps sonuçları gerçek fonksiyonlarla aynı mı (10 test)
app.py                  # web arayüzü ana sayfası (Streamlit), sayfa menüsü
pages/                  # web arayüzü sayfaları: Algoritma Laboratuvarı, En Kârlı Aralık, Hisse Benzerliği, Performans
viz_steps.py            # algoritmaların adım kaydeden sürümleri (Laboratuvar için)
ui_common.py            # sayfaların ortak yardımcıları (önbellekli veri okuma, Türkçe sayı biçimi, fiyat grafiği)
.streamlit/config.toml  # Streamlit ayarı (sunum görünümü: Deploy düğmesi gizli)
REQUIREMENTS_CHECK.md   # ders gerekliliklerinin kontrolü
data/benchmark/         # benchmark girdileri (n_100 … n_50000)
results/                # CSV sonuçlar, benchmark ölçümleri, grafikler
```

## Kurulum ve çalıştırma (macOS / Linux)

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python download_data.py    # Yahoo'dan veriyi indirir (internet gerekir) → data/raw
.venv/bin/python run_all.py          # temizlik → benchmark verisi → kontrol → analizler → grafikler
.venv/bin/python sanity_checks.py    # tutarlılık kontrolleri (GEÇTİ/KALDI)
.venv/bin/pytest -q                  # tüm testler (33: 23 algoritma + 10 görselleştirme)
.venv/bin/streamlit run app.py       # web arayüzü → http://localhost:8501
.venv/bin/python main.py             # etkileşimli menü
.venv/bin/python benchmark.py        # süre ve bellek ölçümü, yaklaşık 13 dakika sürer
```

`benchmark.py` içindeki `ONLY_GROUPS` listesi doluysa sadece o gruplar ölçülür ve sonuçlar mevcut `sure.csv` / `bellek.csv`'ye eklenir (önceden ölçülmüş satırlar korunur). Örnek: `.venv/bin/python -c "import benchmark; benchmark.ONLY_GROUPS = ['max_subarray', 'k_islem']; benchmark.main()"`.

`main.py` menüsü: (1) tek hisse için en kârlı alım-satım aralığı (TL/USD, brute/divide/kadane/dp_table veya hepsi birden süreleriyle), (2) tüm hisseler için en kârlı aralıklar, (3) hareketli ortalama ve dönemsel getiri, (4) hisse benzerlik analizi, (5) tüm analizleri çalıştırıp kaydetme, (6) en fazla k işlemle en kârlı strateji. Tarih boş bırakılırsa tüm veri kullanılır.

Not: `download_data.py` her çalıştırıldığında Yahoo'dan güncel veri indirir; yeni günler eklendiği için sonuçlar buradaki sayılardan biraz farklı çıkabilir. Yeni veriyle `run_all.py` çalıştırılırsa `data/benchmark` da yeniden üretilir; ölçümlerin bu girdilerle tutarlı olması için `benchmark.py` tekrar çalıştırılmalıdır.

## Web Arayüzü

Hocamızın ek isteği üzerine algoritmaların çalışması bir web arayüzünde (Streamlit) gösteriliyor. Açmak için `.venv/bin/streamlit run app.py` çalıştırıp tarayıcıda http://localhost:8501 adresine gidin; durdurmak için terminalde Ctrl+C.

- **Ana Sayfa:** proje özeti, 13 algoritmanın yaklaşım ve karmaşıklık tablosu, kullanım notu.
- **Algoritma Laboratuvarı:** 9 algoritmayı (Kadane, kaba kuvvet, böl ve yönet, DP tablosu, kayan pencere, merge ile ters çift sayımı, quick sort, binary search, en fazla k işlem) elle girilen, rastgele üretilen veya gerçek hisse verisinden alınan küçük bir girdi üzerinde ileri/geri veya otomatik oynatarak adım adım izletir; dizi kutular halinde, değişkenler ve DP tabloları her adımda güncellenir.
- **En Kârlı Aralık:** seçilen hisse, tarih aralığı ve para birimi için dört max subarray yöntemini süreleriyle karşılaştırır, en kârlı aralığı hareketli ortalamalı fiyat grafiğinde gösterir; en fazla k işlem ve 25 hissenin tablosu da bu sayfada.
- **Hisse Benzerliği:** iki hisse için Kendall tau'yu merge ve naive yöntemle hesaplayıp karşılaştırır; 25×25 benzerlik ısı haritası ve en çok / en az benzeyen çiftleri gösterir.
- **Performans:** benchmark sonuçlarının log-log süre ve bellek grafikleri (teorik eğrilerle), karmaşıklık tablosu ve seçilen grup için bu bilgisayarda canlı süre ölçümü.

Laboratuvarda gösterilen kod, algoritma dosyalarındaki **gerçek kaynak koddur** (`inspect.getsourcelines`); çalışan satır, satır metni aranarak bulunur ve gerçek satır numarasıyla vurgulanır. Adımları kaydeden `viz_steps.py` fonksiyonlarının sonuçları `test_viz_steps.py`'de 200'er rastgele girdide gerçek fonksiyonların sonuçlarıyla karşılaştırılır. Arayüz `results/` klasörüne dosya yazmaz (`best_trades_all` ve `similarity_all` `save=False` ile çağrılır).

## Deney koşulları

- **Donanım / yazılım:** Apple M4 (MacBook Pro), macOS 27.0.1, Python 3.13.4 (CPython).
- **Süre:** `time.perf_counter`; ölçüm sırasında çöp toplayıcı kapalı (`gc.disable`). İlk çalıştırma 1 s'den kısaysa 5, 1–30 s ise 3, 30 s'den uzunsa 1 tekrar; raporlanan değer tekrarların medyanı.
- **Bellek:** `tracemalloc` ile, süre ölçümünden ayrı bir çalıştırmada; girdi listeleri ölçüm başlamadan oluşturuldu, yani yalnızca algoritmanın ek belleği (peak) ölçüldü.
- Hareketli ortalamada k = 50; aramada 0…n−1 sıralı listede seed 42 ile seçilen 1.000 hedef.
- `dp_table` ve `k_trades` sonradan ayrı bir kısmi çalıştırmayla (`ONLY_GROUPS = ['max_subarray', 'k_islem']`) aynı makinede ve aynı kurallarla ölçüldü; önceki satırlar korundu. En fazla k işlemde k = 5; k deneyinde n = 10.000.
- Ayrıntılar: [`results/benchmark/deney_kosullari.txt`](results/benchmark/deney_kosullari.txt), [`deney_kosullari_max_subarray_k_islem.txt`](results/benchmark/deney_kosullari_max_subarray_k_islem.txt).

## Sınırlılıklar

- **Kendall tau eşitlikleri düzeltilmedi.** x'te veya y'de eşit olan çiftler (ör. 0 getirili günler) ters çift sayılmadığı için "uyumlu" tarafa düşer ve tau biraz yukarı çıkar. THYAO–GARAN için bizim değer 0,3569, eşitlikleri düzelten scipy tau-b 0,3517 (`check_data.py`).
- **TL sonuçları nominaldir.** TL bazlı getirilerin büyük kısmı enflasyondan gelir (THYAO tüm dönem TL'de yaklaşık %20.740, USD'de %1.023); karşılaştırma için USD sonuçları da verildi.
- **Bootstrap verisi tekrarlı değerler içerir.** 50.000 değer yaklaşık 3.962 farklı günlük getiriden oluşuyor; bu, quick sort'un eşit elemanları tek adımda ayırmasını kolaylaştırıyor; bu yüzden quick sort'un süresi n log n'den daha yavaş büyüyor (deneysel eğim 0,95, beklenen 1,11).
- **En kârlı aralık geriye dönüktür.** Geçmişteki en iyi aralık ancak sonradan bilinebilir; geçmiş getiriler gelecekteki getirileri garanti etmez. Bu proje bir ders çalışmasıdır, **yatırım tavsiyesi değildir**.
