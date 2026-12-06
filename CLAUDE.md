# BIST Hisse Fiyat Serilerinde Kârlı İşlem Aralığı ve Hisse Benzerliği Analizi

BMT317 Algoritmalar dönem projesi. Dil: Python.

- `max_subarray.py`: brute O(n²), böl-yönet O(n log n), Kadane O(n); `best_trade` log getirilerle en kârlı alım-satım aralığı.
- `max_subarray_dp_table`: açık DP tablosu (O(n) bellek); Kadane onun yer optimizasyonlu hali.
- `k_transactions.py`: `best_k_trades` en fazla k işlem, DP tablosu + geri izleme, O(n·k).
- `sliding_window.py`: hareketli ortalama ve k günlük getiri (naive O(n·k) vs sliding O(n)).
- `inversions.py`: ters çift sayımı (naive vs merge), Kendall tau, benzerlik skoru.
- `sorting.py`: merge sort, quick sort, hisseleri skora göre sıralama.
- `searching.py`: binary search, tarih aralığı bulma.
- `test_algorithms.py`: pytest testleri. Çalıştırma: `cd bist_algo && .venv/bin/pytest -q`
- Veri hattı (sırayla): `download_data.py` → `clean_data.py` → `make_benchmark_data.py` → `check_data.py`.
- `analysis.py`: slice_by_dates, best_trades_all, moving_average_report, similarity_all (sonuçlar results/ altına CSV).
- `main.py`: input() ile metin menüsü; `run_all(start, end, currency)` tüm analizleri çalıştırır.
- `benchmark.py`: süre (perf_counter, medyan) ve bellek (tracemalloc) ölçümü → results/benchmark/. RUN_SLOW_50K bayrağı; ONLY_GROUPS doluysa sadece o gruplar ölçülüp CSV'lere eklenir.
- `plots.py`: grafikler (results/grafikler/, 300 dpi) + karmasiklik_karsilastirma.csv/.md.
- `run_all.py`: indirme ve benchmark hariç tüm adımları sırayla çalıştırır.
- `sanity_checks.py`: veri/sonuç tutarlılık kontrolleri (GEÇTİ/KALDI). `REQUIREMENTS_CHECK.md`: ders gereklilikleri.
- `data_loader.py`: algoritmalara düz Python listesi verir (`load_stock`, `load_pair`, `log_returns`).
- `data/raw`, `data/clean`, `data/benchmark`; `results/` (veri_kontrol.txt, veri_ozet.csv).
- pandas / yfinance sadece veri okuma-hazırlamada kullanılır; scipy sadece check_data.py'de kontrol için.

## KOD STİLİ (çok önemli)
- Kod, 3. sınıf bir öğrencinin yazacağı kadar basit ve okunur olsun; sunumda satır satır anlatılacak.
- Düz fonksiyonlar. Class, type hint, decorator, generator, lambda, list comprehension zinciri, gereksiz parametre YOK.
- Basit for/while döngüleri, açık değişken isimleri (left, right, mid, total, best_sum gibi).
- Her fonksiyonun başında kısa Türkçe yorum: ne yapar + zaman karmaşıklığı + bellek karmaşıklığı.
- Önemli satırlarda kısa Türkçe yorumlar; her satıra yorum yazma.

## KESİN KURAL
Algoritmalar hazır fonksiyonla yazılmaz. Algoritma kodunda `sorted()`, `.sort()`, `bisect`, `numpy`, `pandas.rolling`, `scipy` vb. YASAK.
Testlerde kontrol amacıyla `sorted()` kullanılabilir.
