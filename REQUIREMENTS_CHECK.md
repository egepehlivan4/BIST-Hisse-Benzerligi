# Gereklilik kontrolü

Durum: **Evet** = karşılanıyor, **Kısmen** = büyük ölçüde var ama eksik bir parça kaldı, **Hayır** = yok.
Kanıtlar proje klasörüne göre göreli yollardır.

## Yönergeden (zorunlu şartlar)

| # | Şart | Durum | Kanıt |
|---|---|---|---|
| a | Gerçek yaşam / endüstriyel problem | Evet | 25 BIST hissesinin 2010–2026 günlük kapanış verisi (`data/raw`, `data/clean`: `download_data.py` + `clean_data.py` ile oluşturulur, repoda yok; özet: `results/veri_ozet.csv`); problem: en kârlı alım-satım aralığı ve portföy çeşitlendirmesi için hisse benzerliği (`README.md`, `analysis.py`). |
| b | En az 3 farklı algoritma, en az 2 tasarım yaklaşımı | Evet | 11 algoritma (`results/benchmark/sure.csv`). Yaklaşımlar: kaba kuvvet (`max_subarray_brute`, `moving_average_naive`, `count_inversions_naive`, `linear_search`), böl ve yönet (`max_subarray_divide` + `max_crossing`, `merge_sort`, `quick_sort`, `count_inversions_merge`), dinamik programlama / açgözlü (`max_subarray_kadane`), kayan pencere (`moving_average_sliding`, `period_return_sliding`), azalt ve yönet (`binary_search_first/last`). |
| c | Aynı alt problem en az 2 yöntemle | Evet | Max subarray 3 yöntem; hareketli ortalama ve dönemsel getiri 2'şer yöntem; inversion sayımı / Kendall tau 2 yöntem; sıralama 2 yöntem; arama 2 yöntem. Sonuçların aynı olduğu: `test_algorithms.py`, `sure.csv` `dogru` sütunu, `en_karli_araliklar_*.csv` `ayni_sonuc` sütunu. |
| d | Big-O zaman ve uygun yerde bellek | Evet | Her fonksiyonun başındaki yorum (zaman + bellek); `results/karmasiklik_karsilastirma.md` (`teorik_zaman`, `teorik_bellek`); `benchmark.py` `THEORY_TIME` / `THEORY_MEMORY`. |
| e | Doğruluk, süre, çözüm kalitesi, ölçeklenebilirlik analizi | Kısmen | Doğruluk: 18 pytest testi, `sanity_checks.py` (24/24), `dogru`/`ayni_sonuc` sütunları. Süre: `sure.csv`, `sure_*.png`. Ölçeklenebilirlik: n = 100…50.000, deneysel eğimler ve oran testi (`karmasiklik_karsilastirma.md`, `oran_*.png`), k deneyi, girdi tipi deneyi. Çözüm kalitesi: tüm yöntemler aynı optimumu buluyor (brute ile doğrulanmış), Kendall tau'da eşit değerler (ties) ele alınmıyor: scipy tau-b 0.3517'ye karşı bizim 0.3569 (THYAO–GARAN, `check_data.py` çıktısı). **Eksik:** bu sonuçların yazılı yorumu raporda yapılacak. |
| f | Algoritma mantığı öğrenci kodu; hazır fonksiyonlar gerekçeli | Evet | Algoritma dosyalarında hazır fonksiyon yok (madde n). Kullanılan kütüphaneler ve nedenleri aşağıdaki tabloda. |
| g | Test verileri ve deney koşulları belgeli | Kısmen | `README.md` "Veri" bölümü (kaynak, temizlik, PGSUS veri boşluğu ve 2010-01-01 düzeltmeleri, bootstrap, seed 42); `results/benchmark/deney_kosullari.txt` (tarih, OS, Python, ölçüm ve tekrar kuralı, gc, tracemalloc, veri); `results/veri_ozet.csv`, `results/veri_kontrol.txt`; `test_algorithms.py`. **Eksik:** `deney_kosullari.txt` işlemciyi sadece `arm (arm64)` olarak yazıyor (platform modülü çip adını vermiyor); raporda "Apple M4" elle yazılmalı. |
| h | Veri büyüklükleri 100, 1.000, 5.000, 10.000, 50.000 | Evet | `data/benchmark/n_{100,1000,5000,10000,50000}.csv`; `sure.csv` ve `bellek.csv` 11 algoritma × 5 boyut = 55 satır (sanity_checks ile doğrulandı). |

### Kullanılan hazır kütüphaneler (madde f)

| Kütüphane | Nerede | Neden |
|---|---|---|
| yfinance | `download_data.py` | Yahoo Finance'ten günlük fiyat ve USD/TRY indirme (veri toplama). |
| pandas | `download_data.py` (dolaylı), `clean_data.py`, `data_loader.py`, `make_benchmark_data.py`, `analysis.py`, `benchmark.py`, `plots.py`, `sanity_checks.py` | CSV okuma/yazma; veri temizliğinde `dropna`, `sort_values`, `drop_duplicates`; iki serinin ortak günlerini almak için `merge`. Algoritmaların girdisi düz Python listesine çevriliyor. |
| matplotlib | `plots.py` | Sadece çizim; çizilen bütün değerler kendi döngülerimizle hesaplanıyor. |
| scipy | `check_data.py` | Sadece kontrol: kendi `kendall_tau` sonucumuzu `scipy.stats.kendalltau` ile yan yana yazdırmak. |
| pytest | `test_algorithms.py` | Testleri çalıştırmak; testlerde kontrol amacıyla `sorted()` kullanılıyor (izinli). |
| Standart kütüphane | `math` (log, exp, isclose), `random` (pivot, bootstrap, rastgele hedefler), `time.perf_counter`, `gc`, `tracemalloc`, `platform`, `os`, `datetime`, `sys` (sanity_checks çıkış kodu) | Ölçüm ve yardımcı işler; hiçbiri projenin algoritmalarının yerine geçmiyor. |

## Proje önerisinden (beklenen çıktılar)

| # | Çıktı | Durum | Kanıt |
|---|---|---|---|
| i | Seçilen hisse için en kârlı alım-satım tarihleri ve getiri; tüm yöntemler aynı | Evet | `main.py` menü 1 ("hepsi" seçeneği üç yöntemi ve sürelerini yan yana gösterir); `results/en_karli_araliklar_{TL,USD}_*.csv` (25 hisse, `ayni_sonuc` hepsi True); `thyao_en_karli_aralik*.png`. |
| j | Hisse çiftleri benzerlik skorları, en çok/en az benzeyen sıralı liste | Evet | `results/benzerlik_ciftleri_*.csv` (300 çift, sıralı), `results/hisse_ortalama_benzerlik_*.csv`, `benzerlik_isi_haritasi.png`, `benzerlik_en_cok_en_az.png`. |
| k | Her algoritma için süre ve bellek tabloları ve grafikleri | Evet | `results/benchmark/sure.csv`, `bellek.csv`; `sure_*.png` (5 grup), `bellek.png`. |
| l | Teorik ve deneysel karmaşıklık karşılaştırması | Evet | `results/karmasiklik_karsilastirma.md` / `.csv` (beklenen ve deneysel eğim, uyum, hızlanma), `oran_*.png`, `sure_*.png` içindeki teorik eğriler. |
| m | Öneride sayılan tüm algoritmalar | Evet | Max subarray brute/divide/kadane (`max_subarray.py`); kayan pencere ve naive O(n·k) (`sliding_window.py`); merge tabanlı ve naive inversion sayımı (`inversions.py`); merge sort ve quick sort (`sorting.py`); binary search (`searching.py`). |
| n | Algoritma dosyalarında yasak hazır fonksiyon yok | Evet | `grep -nE "sorted\(\|\.sort\(\|bisect\|numpy\|rolling\|scipy\|pandas" max_subarray.py sliding_window.py inversions.py sorting.py searching.py` → **eşleşme yok**. Algoritma dosyaları dışında: `scipy` yalnızca `check_data.py`'de (kontrol amaçlı), `sorted` yalnızca testlerde; `pandas` ise veri okuma/yazma ve temizlik dosyalarında kullanılıyor (yukarıdaki kütüphane tablosu). |
