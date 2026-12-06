# Veri ve sonuçların tutarlılık kontrolleri. Her kontrol GEÇTİ / KALDI yazar.
# Çalıştırma: .venv/bin/python sanity_checks.py  (önce run_all.py çalışmış olmalı)

import math
import os
import random
import sys

import pandas as pd

from analysis import slice_by_dates
from data_loader import CLEAN_DIR, TICKERS, load_stock, load_pair, log_returns
from inversions import kendall_tau

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
BENCHMARK_DATA_DIR = os.path.join(BASE_DIR, "data", "benchmark")

SIZES = [100, 1000, 5000, 10000, 50000]
ALGORITHMS = ["brute", "divide", "kadane", "ma_naive", "ma_sliding", "kendall_naive", "kendall_merge",
              "merge_sort", "quick_sort", "binary_search", "linear_search"]
EXPECTED_PLOTS = [
    "sure_max_subarray.png", "sure_hareketli_ortalama.png", "sure_kendall_tau.png", "sure_siralama.png",
    "sure_arama.png", "oran_max_subarray.png", "oran_hareketli_ortalama.png", "oran_kendall_tau.png",
    "oran_siralama.png", "oran_arama.png", "bellek.png", "k_deneyi.png", "girdi_deneyi.png",
    "thyao_en_karli_aralik.png", "thyao_en_karli_aralik_tum_donem.png", "benzerlik_isi_haritasi.png",
    "benzerlik_en_cok_en_az.png", "thyao_k_islem.png",
]

# Dinamik programlama ile sonradan eklenen algoritmalar ve grafikleri. Kısmi benchmark (ONLY_GROUPS) henüz
# çalışmadıysa yoklar; çalıştıysa tüm boyutlarda olmalılar ("ya hepsi ya hiçbiri").
NEW_ALGORITHMS = ["dp_table", "k_trades"]
NEW_BENCHMARK_PLOTS = ["sure_k_islem.png", "oran_k_islem.png", "k_islem_deneyi.png"]

# Kontrol sonuçları: [ad, geçti_mi, açıklama]
results = []


# Bir kontrolün sonucunu kaydeder ve ekrana yazar.
def report(name, passed, detail):
    results.append([name, passed, detail])
    if passed:
        print("GEÇTİ  ", name)
    else:
        print("KALDI  ", name, "->", detail)


# Bir klasördeki, verilen önekle başlayan CSV dosyalarının adları.
def csv_files(folder, prefix):
    names = []
    for file_name in os.listdir(folder):
        if file_name.startswith(prefix) and file_name.endswith(".csv"):
            names.append(file_name)
    return names


# Dosya adındaki dönem etiketini (start, end) tarihlerine çevirir; "ilk" / "son" boş tarih demektir.
def label_to_dates(start_text, end_text):
    if start_text == "ilk":
        start_text = ""
    if end_text == "son":
        end_text = ""
    return start_text, end_text


# Kendall tau'nun tanımdan, projenin sıralama/inversion koduna HİÇ dokunmadan hesaplanması (bağımsız referans).
# Her (i, j) çifti için (x[i]-x[j])·(y[i]-y[j]) < 0 ise uyumsuz; geri kalanlar (eşitler dahil) uyumlu sayılır,
# bu da kendall_tau'daki eşitlik kuralıyla aynıdır. Zaman: O(n²)  Bellek: O(1)
def kendall_tau_pairwise(x, y):
    n = len(x)
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            if (x[i] - x[j]) * (y[i] - y[j]) < 0:
                discordant = discordant + 1
    return 1 - 4 * discordant / (n * (n - 1))


# Fiyat serisindeki en yüksek alım-satım getirisi, tek geçişte (o ana kadarki en düşük fiyattan satış).
# max subarray kodundan bağımsız tam kontrol. Zaman: O(n)  Bellek: O(1)
def best_return_one_pass(prices):
    lowest = prices[0]
    best = 0
    for i in range(1, len(prices)):
        if prices[i] / lowest - 1 > best:
            best = prices[i] / lowest - 1
        if prices[i] < lowest:
            lowest = prices[i]
    return best


# 1) data/clean: NaN yok, fiyat > 0, tarihler artan ve tekrarsız, başlangıç tarihleri doğru.
def check_clean_data():
    problems = []
    for name in TICKERS + ["USDTRY"]:
        if not os.path.exists(os.path.join(CLEAN_DIR, name + ".csv")):
            problems.append(name + ": dosya yok")
    for file_name in csv_files(CLEAN_DIR, ""):
        name = file_name[:-4]
        data = pd.read_csv(os.path.join(CLEAN_DIR, file_name), dtype={"Date": str})
        if data.isna().sum().sum() > 0:
            problems.append(name + ": NaN var")
        dates = data["Date"].tolist()
        prices = data["Close"].tolist()
        for i in range(len(prices)):
            if prices[i] <= 0:
                problems.append(name + ": fiyat <= 0, " + dates[i])
        for i in range(1, len(dates)):
            # Kesin artan: hem sıralı hem tekrarsız demek
            if dates[i] <= dates[i - 1]:
                problems.append(name + ": tarih sırası/tekrar, " + dates[i])
        if dates[0] < "2010-01-04":
            problems.append(name + ": ilk tarih " + dates[0])
        if name == "PGSUS" and dates[0] < "2013-07-24":
            problems.append("PGSUS ilk tarih " + dates[0])
    report("data/clean: NaN yok, fiyat > 0, tarihler artan/tekrarsız, başlangıç tarihleri", len(problems) == 0,
           str(problems[:5]))


# 2) en_karli_araliklar: tarih sırası, getiri, fiyatlar ve rastgele örneklemle optimumluk.
def check_best_trades():
    file_names = csv_files(RESULTS_DIR, "en_karli_araliklar_")
    order_problems = []
    return_problems = []
    price_problems = []
    optimum_problems = []
    same_problems = []

    for file_name in file_names:
        parts = file_name[len("en_karli_araliklar_"):-4].split("_")
        currency = parts[0]
        start, end = label_to_dates(parts[1], parts[2])
        table = pd.read_csv(os.path.join(RESULTS_DIR, file_name), dtype={"alim_tarihi": str, "satim_tarihi": str})

        for r in range(len(table)):
            row = table.iloc[r]
            ticker = row["hisse"]
            if not row["ayni_sonuc"]:
                same_problems.append(file_name + " " + ticker)

            dates, prices = load_stock(ticker, currency)
            dates, prices = slice_by_dates(dates, prices, start, end)
            # Tam kontrol: tek geçişli yöntemin bulduğu en yüksek getiri CSV'dekiyle aynı olmalı
            # ("kârlı işlem yok" satırlarında da 0 olmalı)
            if not math.isclose(best_return_one_pass(prices) * 100, row["getiri_yuzde"], abs_tol=0.01):
                optimum_problems.append(file_name + " " + ticker)
            if row["getiri_yuzde"] == 0:
                continue  # kârlı işlem yok satırı: tarih ve fiyat yok
            if not row["alim_tarihi"] < row["satim_tarihi"]:
                order_problems.append(file_name + " " + ticker)

            # Getiri, alım/satım fiyatlarından yeniden hesaplanınca aynı (CSV'de fiyat 4, getiri 2 basamak)
            recomputed = (row["satim_fiyati"] / row["alim_fiyati"] - 1) * 100
            if not math.isclose(recomputed, row["getiri_yuzde"], rel_tol=1e-3, abs_tol=0.01):
                return_problems.append(file_name + " " + ticker)

            if row["alim_tarihi"] not in dates or row["satim_tarihi"] not in dates:
                price_problems.append(file_name + " " + ticker + " tarih veride yok")
                continue
            buy_index = dates.index(row["alim_tarihi"])
            sell_index = dates.index(row["satim_tarihi"])
            # Fiyatlar gerçekten temiz verideki o günlerin fiyatları mı
            if not (math.isclose(round(prices[buy_index], 4), row["alim_fiyati"], abs_tol=1e-4)
                    and math.isclose(round(prices[sell_index], 4), row["satim_fiyati"], abs_tol=1e-4)):
                price_problems.append(file_name + " " + ticker)


    # Beklenen: 3 dosya (tüm dönem USD, 2024-2026 TL ve USD), her birinde 25 hisse
    row_counts_ok = len(file_names) == 3
    for file_name in file_names:
        if len(pd.read_csv(os.path.join(RESULTS_DIR, file_name))) != len(TICKERS):
            row_counts_ok = False
    report("en_karli_araliklar: 3 dosya, her birinde " + str(len(TICKERS)) + " hisse", row_counts_ok,
           str(len(file_names)) + " dosya")
    report("en_karli_araliklar: alım tarihi < satım tarihi (" + str(len(file_names)) + " dosya)",
           len(order_problems) == 0, str(order_problems[:5]))
    report("en_karli_araliklar: getiri_yuzde fiyatlardan yeniden hesaplanınca aynı",
           len(return_problems) == 0, str(return_problems[:5]))
    report("en_karli_araliklar: fiyatlar temiz verideki o tarihlerin fiyatları",
           len(price_problems) == 0, str(price_problems[:5]))
    report("en_karli_araliklar: getiri, tek geçişli tam kontrolle bulunan optimuma eşit (kârsız satırlar dahil)",
           len(optimum_problems) == 0, str(optimum_problems[:5]))
    report("en_karli_araliklar: ayni_sonuc sütunu hepsi True", len(same_problems) == 0, str(same_problems[:5]))


# 3) benzerlik_ciftleri: 300 tekil çift, tau aralığı, benzerlik formülü, sıralama, naive = merge.
def check_similarity():
    random.seed(2)
    file_names = csv_files(RESULTS_DIR, "benzerlik_ciftleri_")
    # Beklenen: 2 dönem (tüm dönem ve 2024-2026)
    report("benzerlik_ciftleri: 2 dosya var", len(file_names) == 2, str(len(file_names)) + " dosya")
    for file_name in file_names:
        parts = file_name[len("benzerlik_ciftleri_"):-4].split("_")
        start, end = label_to_dates(parts[0], parts[1])
        table = pd.read_csv(os.path.join(RESULTS_DIR, file_name))
        first = table["hisse1"].tolist()
        second = table["hisse2"].tolist()
        taus = table["tau"].tolist()
        scores = table["benzerlik"].tolist()

        seen = {}
        duplicate = False
        for i in range(len(first)):
            # Çifti alfabetik sırayla anahtar yap, (A, B) ile (B, A) aynı sayılsın
            if first[i] < second[i]:
                key = first[i] + "-" + second[i]
            else:
                key = second[i] + "-" + first[i]
            if key in seen:
                duplicate = True
            seen[key] = True
        report(file_name + ": 300 çift, her çift bir kez", len(first) == 300 and not duplicate,
               str(len(first)) + " satır, tekrar=" + str(duplicate))

        range_ok = True
        formula_ok = True
        order_ok = True
        for i in range(len(taus)):
            if taus[i] < -1 or taus[i] > 1:
                range_ok = False
            if not math.isclose(scores[i], (taus[i] + 1) / 2, abs_tol=1e-6):
                formula_ok = False
            if i > 0 and scores[i] > scores[i - 1]:
                order_ok = False
        report(file_name + ": tau -1 ile 1 arasında", range_ok, "")
        report(file_name + ": benzerlik = (tau + 1) / 2", formula_ok, "")
        report(file_name + ": benzerliğe göre büyükten küçüğe sıralı", order_ok, "")

        # Rastgele 2 çift: tanımdan hesaplanan tau = merge Kendall = CSV'deki tau
        # (tanımdan hesap O(n²), çift başına birkaç saniye sürdüğü için 2 çift)
        same = True
        details = []
        for k in range(2):
            i = random.randint(0, len(first) - 1)
            dates, prices1, prices2 = load_pair(first[i], second[i])
            unused, prices1 = slice_by_dates(dates, prices1, start, end)
            unused, prices2 = slice_by_dates(dates, prices2, start, end)
            returns1 = log_returns(prices1)
            returns2 = log_returns(prices2)
            reference = kendall_tau_pairwise(returns1, returns2)
            merge = kendall_tau(returns1, returns2)
            if not math.isclose(reference, merge, abs_tol=1e-12) or not math.isclose(round(merge, 6), taus[i], abs_tol=1e-6):
                same = False
            details.append(first[i] + "-" + second[i])
        report(file_name + ": rastgele 2 çiftte tanımdan tau = merge = CSV (" + ", ".join(details) + ")", same, "")


# 4) hareketli ortalama: rastgele 20 satırda MA ve dönemsel getiri elle hesaplananla aynı.
def check_moving_averages():
    random.seed(3)
    folder = os.path.join(RESULTS_DIR, "hareketli_ortalama")
    file_names = csv_files(folder, "hareketli_ortalama_")
    problems = []
    for k in range(20):
        file_name = file_names[random.randint(0, len(file_names) - 1)]
        parts = file_name[len("hareketli_ortalama_"):-4].split("_")
        ticker = parts[0]
        currency = parts[1]
        table = pd.read_csv(os.path.join(folder, file_name), dtype={"tarih": str})
        row = table.iloc[random.randint(0, len(table) - 1)]

        # Hesap tüm veri üzerinde yapıldığı için tüm veride o günün indeksini bul
        dates, prices = load_stock(ticker, currency)
        if row["tarih"] not in dates:
            problems.append(file_name + " " + row["tarih"] + " veride yok")
            continue
        index = dates.index(row["tarih"])

        for window in [20, 50, 200]:
            value = row["ma" + str(window)]
            if index >= window - 1:
                total = 0
                for i in range(index - window + 1, index + 1):
                    total = total + prices[i]
                if not math.isclose(value, total / window, rel_tol=1e-9):
                    problems.append(file_name + " " + row["tarih"] + " ma" + str(window))
            elif not math.isnan(value):
                problems.append(file_name + " " + row["tarih"] + " ma" + str(window) + " boş olmalı")

        for window in [5, 20, 60]:
            value = row["getiri" + str(window)]
            if index >= window:
                expected = prices[index] / prices[index - window] - 1
                if not math.isclose(value, expected, rel_tol=1e-6, abs_tol=1e-12):
                    problems.append(file_name + " " + row["tarih"] + " getiri" + str(window))
            elif not math.isnan(value):
                problems.append(file_name + " " + row["tarih"] + " getiri" + str(window) + " boş olmalı")
    report("hareketli_ortalama: rastgele 20 satırda MA ve dönemsel getiri elle hesaplananla aynı",
           len(problems) == 0, str(problems[:5]))


# 5) benchmark: küçük dosyalar büyüğün ilk satırları; tüm kombinasyonlar var; dogru = False yok.
def check_benchmark():
    tables = {}
    for n in SIZES:
        tables[n] = pd.read_csv(os.path.join(BENCHMARK_DATA_DIR, "n_" + str(n) + ".csv"))
    prefix_ok = True
    for s in range(len(SIZES) - 1):
        small = tables[SIZES[s]]
        big = tables[SIZES[s + 1]].head(SIZES[s])
        if not small.equals(big):
            prefix_ok = False
    report("benchmark verisi: her küçük n dosyası büyüğünün ilk satırları", prefix_ok, "")

    for file_name in ["sure.csv", "bellek.csv"]:
        table = pd.read_csv(os.path.join(RESULTS_DIR, "benchmark", file_name))
        names = table["algoritma"].tolist()
        sizes = table["n"].tolist()
        found = {}
        for i in range(len(names)):
            found[names[i] + "_" + str(sizes[i])] = True
        missing = []
        expected = []
        for name in ALGORITHMS:
            expected.append(name)
        for name in NEW_ALGORITHMS:
            present = 0
            for n in SIZES:
                if name + "_" + str(n) in found:
                    present = present + 1
            # Yeni algoritma hiç ölçülmediyse beklenmez; bir boyutta bile varsa hepsinde olmalı
            if present > 0:
                expected.append(name)
        for name in expected:
            for n in SIZES:
                if name + "_" + str(n) not in found:
                    missing.append(name + "_" + str(n))
        report(file_name + ": tüm algoritma × n kombinasyonları var (" + str(len(expected)) + " algoritma × "
               + str(len(SIZES)) + ")",
               len(missing) == 0 and len(names) == len(expected) * len(SIZES), "eksik: " + str(missing))
        if file_name == "sure.csv":
            false_count = 0
            for value in table["dogru"].tolist():
                if not value:
                    false_count = false_count + 1
            report("sure.csv: dogru sütununda False yok", false_count == 0, str(false_count) + " False")


# 7) k_islem_ozet: 2 dosya × 25 hisse; k = 1 sonucu Kadane ile aynı; toplam getiri k arttıkça azalmıyor.
def check_k_trades():
    file_names = csv_files(RESULTS_DIR, "k_islem_ozet_")
    counts_ok = len(file_names) == 2
    same_problems = []
    order_problems = []
    for file_name in file_names:
        table = pd.read_csv(os.path.join(RESULTS_DIR, file_name))
        if len(table) != len(TICKERS):
            counts_ok = False
        for r in range(len(table)):
            row = table.iloc[r]
            if not row["k1_kadane_ile_ayni"]:
                same_problems.append(file_name + " " + row["hisse"])
            previous = -1.0
            for k in [1, 2, 3, 5]:
                if row["getiri_yuzde_k" + str(k)] < previous or row["islem_sayisi_k" + str(k)] > k:
                    order_problems.append(file_name + " " + row["hisse"])
                previous = row["getiri_yuzde_k" + str(k)]
    report("k_islem_ozet: 2 dosya, her birinde " + str(len(TICKERS)) + " hisse", counts_ok,
           str(len(file_names)) + " dosya")
    report("k_islem_ozet: k = 1 sonucu tek işlemli Kadane getirisiyle aynı", len(same_problems) == 0,
           str(same_problems[:5]))
    report("k_islem_ozet: getiri k ile azalmıyor, işlem sayısı ≤ k", len(order_problems) == 0, str(order_problems[:5]))


# 6) grafikler: beklenen PNG'ler var ve boş değil.
def check_plots():
    folder = os.path.join(RESULTS_DIR, "grafikler")
    expected = []
    for file_name in EXPECTED_PLOTS:
        expected.append(file_name)
    # k işlem benchmark grafikleri sadece k_trades ölçüldüyse beklenir
    times = pd.read_csv(os.path.join(RESULTS_DIR, "benchmark", "sure.csv"))
    if "k_trades" in times["algoritma"].tolist():
        for file_name in NEW_BENCHMARK_PLOTS:
            expected.append(file_name)
    missing = []
    for file_name in expected:
        path = os.path.join(folder, file_name)
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            missing.append(file_name)
    report("grafikler: beklenen " + str(len(expected)) + " PNG var ve boş değil", len(missing) == 0,
           "eksik/boş: " + str(missing))


def main():
    check_clean_data()
    check_best_trades()
    check_similarity()
    check_moving_averages()
    check_benchmark()
    check_k_trades()
    check_plots()

    passed = 0
    for result in results:
        if result[1]:
            passed = passed + 1
    print()
    print("Toplam:", len(results), "kontrol,", passed, "GEÇTİ,", len(results) - passed, "KALDI")
    # Bir kontrol bile kalırsa çıkış kodu 1 olsun (başka bir betik veya CI hatayı görebilsin)
    return passed == len(results)


if __name__ == "__main__":
    if not main():
        sys.exit(1)
