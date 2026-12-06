# Teorik ve deneysel karmaşıklık karşılaştırması

| algoritma | teorik_zaman | beklenen_egim | deneysel_egim | uyumlu_mu | teorik_bellek | sure_ms_n50000 | bellek_kb_n50000 | hizlanma |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| brute | O(n²) | 2.0 | 2.0 | Evet | O(1) | 24928.398 | 0.35 | 1.0 |
| divide | O(n log n) | 1.11 | 1.06 | Evet | O(log n) | 41.117 | 3.48 | 606.3 |
| kadane | O(n) | 1.0 | 1.01 | Evet | O(1) | 1.459 | 0.2 | 17083.6 |
| dp_table | O(n) | 1.0 | 1.0 | Evet | O(n) | 3.947 | 2039.88 | 6315.0 |
| ma_naive | O(n·k) | 1.01 | 1.04 | Evet | O(n) | 43.619 | 1604.91 | 1.0 |
| ma_sliding | O(n) | 1.0 | 1.0 | Evet | O(n) | 2.037 | 1604.81 | 21.4 |
| kendall_naive | O(n²) | 2.0 | 2.01 | Evet | O(n) | 31648.617 | 4038.06 | 1.0 |
| kendall_merge | O(n log n) | 1.11 | 1.11 | Evet | O(n) | 137.267 | 4038.06 | 230.6 |
| merge_sort | O(n log n) | 1.11 | 1.12 | Evet | O(n) | 62.817 | 863.59 | 1.0 |
| quick_sort | ortalama O(n log n), en kötü O(n²) | 1.11 | 0.95 | Kısmen | ortalama O(n) (liste tabanlı versiyon ek liste oluşturuyor) | 22.615 | 2045.94 | 2.8 |
| binary_search | O(log n) her arama | 0.11 | 0.14 | Evet | O(1) | 0.988 | 0.27 | 347.5 |
| linear_search | O(n) her arama | 1.0 | 1.02 | Evet | O(1) | 343.372 | 0.22 | 1.0 |
| k_trades | O(n·k) | 1.0 | 0.99 | Evet | O(n·k) | 22.273 | 6654.04 | 1.0 |

Eğimler log(süre)–log(n) en küçük kareler doğrusundan, n = 1000, 5000, 10000, 50000 ile hesaplandı (n = 100'de sabit maliyetler baskın olduğu için dahil edilmedi). Uyumlu: |deneysel − beklenen| < 0,25. Hızlanma: gruptaki en yavaş yöntemin n = 50000 süresi / bu yöntemin süresi.

Not (ma_naive): teorik fonksiyon f(n) = (n − k + 1)·k, k = 50; naive yöntem n − k + 1 pencerenin her birinde k eleman topluyor. Beklenen eğim bu f(n)'in aynı boyutlardaki log-log eğimidir. Deneysel eğim yalnızca ölçülen sürelerden hesaplandığı için f(n) seçiminden etkilenmez.

Not (quick_sort): 3-yollu bölme eşit elemanları tek adımda ayırdığı için tekrarlı veride çalışma süresi O(n log d) olur (d = farklı değer sayısı; 50.000'lik bootstrap verisinde yaklaşık 3.962).

Not (dp_table): Kadane ile aynı bağıntı dp[i] = max(arr[i], dp[i-1] + arr[i]); dp ve start listelerini tuttuğu için bellek O(n). Kadane sadece dp[i-1]'i tek değişkende tutan yer optimizasyonlu hali (bellek O(1)).

Not (k_trades): en fazla k işlem, k = 5 sabit; teorik f(n) = n·k, beklenen eğim 1. Grupta tek yöntem olduğu için hızlanma 1. k'nın etkisi: results/benchmark/k_islem_deneyi.csv.
