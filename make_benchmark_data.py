import math
import os
import random

import pandas as pd

from data_loader import load_pair, log_returns

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BENCHMARK_DIR = os.path.join(BASE_DIR, "data", "benchmark")

SIZES = [100, 1000, 5000, 10000, 50000]
START_PRICE = 100


# Gerçek getirilerden iadeli rastgele gün seçerek (bootstrap) n uzunluğunda getiri çiftleri üretir.
# Aynı gün indeksi iki hisse için de kullanılır: o günün THYAO ve GARAN getirisi birlikte
# alındığı için iki hisse arasındaki gerçek ilişki (korelasyon) korunur.
# Zaman: O(n)  Bellek: O(n)
def bootstrap_pairs(returns_a, returns_b, n):
    # Her boyutta seed'i yeniden kuruyoruz: tekrar çalıştırınca aynı veri çıkar ve
    # küçük boyut, büyük boyutun ilk n elemanı olur (boyutlar birbiriyle tutarlı)
    random.seed(42)
    sample_a = []
    sample_b = []
    for i in range(n):
        day = random.randint(0, len(returns_a) - 1)
        sample_a.append(returns_a[day])
        sample_b.append(returns_b[day])
    return sample_a, sample_b


# Getirilerden fiyat serisini geri hesaplar: p[0] = 100, p[i+1] = p[i] * exp(r[i]).
# Dönüş n elemanlı: price[i], i. günün getirisi uygulanmadan ÖNCEKİ fiyattır.
# Zaman: O(n)  Bellek: O(n)
def prices_from_returns(returns):
    prices = [START_PRICE]
    for i in range(len(returns) - 1):
        prices.append(prices[i] * math.exp(returns[i]))
    return prices


def main():
    os.makedirs(BENCHMARK_DIR, exist_ok=True)

    dates, prices_a, prices_b = load_pair("THYAO", "GARAN")
    returns_a = log_returns(prices_a)
    returns_b = log_returns(prices_b)
    print("THYAO-GARAN ortak gün:", len(dates), "-> getiri sayısı:", len(returns_a))

    for n in SIZES:
        sample_a, sample_b = bootstrap_pairs(returns_a, returns_b, n)
        price_a = prices_from_returns(sample_a)

        table = pd.DataFrame({
            "index": range(n),
            "ret_a": sample_a,
            "ret_b": sample_b,
            "price_a": price_a,
        })
        table.to_csv(os.path.join(BENCHMARK_DIR, "n_" + str(n) + ".csv"), index=False)
        print("n_" + str(n) + ".csv kaydedildi")


if __name__ == "__main__":
    main()
