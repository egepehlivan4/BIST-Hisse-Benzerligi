import datetime
import gc
import math
import os
import platform
import random
import time
import tracemalloc

import pandas as pd

from analysis import lists_close
from max_subarray import max_subarray_brute, max_subarray_divide, max_subarray_kadane, max_subarray_dp_table
from k_transactions import best_k_trades
from sliding_window import moving_average_naive, moving_average_sliding
from inversions import kendall_tau, kendall_tau_naive
from sorting import merge_sort, quick_sort
from searching import binary_search_first, linear_search

# False yapılırsa 50.000'deki O(n²) ölçümler (brute, kendall_naive) atlanır (deneme çalıştırmaları için).
# True iken bu iki ölçüm tahminen 1-3'er dakika sürer, bu normal.
RUN_SLOW_50K = True

# Boş liste: tüm gruplar ölçülür ve sure.csv / bellek.csv baştan yazılır.
# Dolu liste (ör. ["max_subarray", "k_islem"]): sadece bu gruplar ölçülür; sonuçlar mevcut CSV'lere
# EKLENİR, daha önce ölçülmüş (algoritma, n) satırları silinmez ve yeniden ölçülmez.
ONLY_GROUPS = []

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BENCHMARK_DATA_DIR = os.path.join(BASE_DIR, "data", "benchmark")
OUTPUT_DIR = os.path.join(BASE_DIR, "results", "benchmark")

SIZES = [100, 1000, 5000, 10000, 50000]
MA_K = 50
K_TRADES = 5
K_TRADES_LIST = [1, 2, 5, 10, 20]
SEARCH_COUNT = 1000
SLOW_ALGORITHMS = ["brute", "kendall_naive"]

# Grup adı ve o gruptaki algoritmalar (ilk algoritma doğruluk kontrolünde referans olur)
GROUPS = [
    ["max_subarray", ["brute", "divide", "kadane", "dp_table"]],
    ["hareketli_ortalama", ["ma_naive", "ma_sliding"]],
    ["kendall_tau", ["kendall_naive", "kendall_merge"]],
    ["siralama", ["merge_sort", "quick_sort"]],
    ["arama", ["binary_search", "linear_search"]],
    ["k_islem", ["k_trades"]],
]

THEORY_TIME = {
    "brute": "O(n²)",
    "divide": "O(n log n)",
    "kadane": "O(n)",
    "dp_table": "O(n)",
    "k_trades": "O(n·k)",
    "ma_naive": "O(n·k)",
    "ma_sliding": "O(n)",
    "kendall_naive": "O(n²)",
    "kendall_merge": "O(n log n)",
    "merge_sort": "O(n log n)",
    "quick_sort": "ortalama O(n log n), en kötü O(n²)",
    "binary_search": "O(log n) her arama",
    "linear_search": "O(n) her arama",
}

THEORY_MEMORY = {
    "brute": "O(1)",
    "divide": "O(log n)",
    "kadane": "O(1)",
    "dp_table": "O(n)",
    "k_trades": "O(n·k)",
    "ma_naive": "O(n)",
    "ma_sliding": "O(n)",
    "kendall_naive": "O(n)",
    "kendall_merge": "O(n)",
    "merge_sort": "O(n)",
    "quick_sort": "ortalama O(n) (liste tabanlı versiyon ek liste oluşturuyor)",
    "binary_search": "O(1)",
    "linear_search": "O(1)",
}


# n boyutlu benchmark verisini okur ve algoritmaların ihtiyaç duyduğu düz listeleri hazırlar.
# Zaman: O(n)  Bellek: O(n)
def load_benchmark_data(n):
    table = pd.read_csv(os.path.join(BENCHMARK_DATA_DIR, "n_" + str(n) + ".csv"))

    # Arama için 0..n-1 sıralı tam sayı listesi ve sabit seed ile 1000 rastgele hedef
    sorted_list = list(range(n))
    random.seed(42)
    targets = []
    for i in range(SEARCH_COUNT):
        targets.append(random.randint(0, n - 1))

    return {
        "ret_a": table["ret_a"].tolist(),
        "ret_b": table["ret_b"].tolist(),
        "price_a": table["price_a"].tolist(),
        "k": MA_K,
        "trade_k": K_TRADES,
        # best_k_trades tarih listesi de ister; benchmark verisinde tarih yok, gün numarası yeterli
        "days": list(range(n)),
        "sorted_list": sorted_list,
        "targets": targets,
    }


# Tüm hedefleri verilen arama fonksiyonuyla arar. Sonuç listesi yerine bulunan indekslerin
# toplamını döndürür: ek bellek O(1) kalsın, ama iki yöntemin sonucu yine karşılaştırılabilsin.
# Zaman: hedef sayısı × bir aramanın süresi  Bellek: O(1)
def search_all(search_function, sorted_list, targets):
    total = 0
    for target in targets:
        total = total + search_function(sorted_list, target)
    return total


# Algoritma adına göre doğru fonksiyonu doğru girdiyle çağırır ve sonucunu döndürür.
def run_algorithm(name, data):
    if name == "brute":
        return max_subarray_brute(data["ret_a"])
    elif name == "divide":
        return max_subarray_divide(data["ret_a"], 0, len(data["ret_a"]) - 1)
    elif name == "kadane":
        return max_subarray_kadane(data["ret_a"])
    elif name == "dp_table":
        return max_subarray_dp_table(data["ret_a"])
    elif name == "k_trades":
        return best_k_trades(data["price_a"], data["days"], data["trade_k"])
    elif name == "ma_naive":
        return moving_average_naive(data["price_a"], data["k"])
    elif name == "ma_sliding":
        return moving_average_sliding(data["price_a"], data["k"])
    elif name == "kendall_naive":
        return kendall_tau_naive(data["ret_a"], data["ret_b"])
    elif name == "kendall_merge":
        return kendall_tau(data["ret_a"], data["ret_b"])
    elif name == "merge_sort":
        return merge_sort(data["ret_a"])
    elif name == "quick_sort":
        return quick_sort(data["ret_a"])
    elif name == "binary_search":
        return search_all(binary_search_first, data["sorted_list"], data["targets"])
    elif name == "linear_search":
        return search_all(linear_search, data["sorted_list"], data["targets"])
    else:
        raise ValueError("Bilinmeyen algoritma: " + name)


# Aynı gruptaki iki algoritmanın sonucu aynı mı?
def same_result(group_name, first, second):
    if group_name == "max_subarray":
        # Toplamlar aynı olmalı (eşit toplamlı farklı aralıklar olabileceği için indekslere bakmıyoruz)
        return math.isclose(first[0], second[0], rel_tol=1e-9, abs_tol=1e-12)
    elif group_name == "hareketli_ortalama":
        return lists_close(first, second)
    else:
        # kendall: aynı ters çift sayısı -> birebir aynı tau; sıralama: aynı liste; arama: aynı toplam
        return first == second


# Bu çalıştırmada ölçülecek gruplar (ONLY_GROUPS boşsa hepsi).
def selected_groups():
    if len(ONLY_GROUPS) == 0:
        return GROUPS
    groups = []
    for group in GROUPS:
        if group[0] in ONLY_GROUPS:
            groups.append(group)
    return groups


# ONLY_GROUPS doluysa mevcut CSV'nin satırlarını okur (yoksa boş liste); boşsa baştan yazılacağı için boş liste.
def existing_rows(file_name):
    path = os.path.join(OUTPUT_DIR, file_name)
    if len(ONLY_GROUPS) == 0 or not os.path.exists(path):
        return []
    return pd.read_csv(path).to_dict("records")


# (algoritma, n) satırı listede zaten var mı?
def already_measured(rows, name, n):
    for row in rows:
        if row["algoritma"] == name and row["n"] == n:
            return True
    return False


# 50.000'de yavaş O(n²) ölçümler atlanacak mı?
def should_skip(name, n):
    return (not RUN_SLOW_50K) and n == 50000 and name in SLOW_ALGORITHMS


# Algoritmayı bir kez çalıştırır, süresini saniye olarak ve sonucunu döndürür.
def time_once(name, data):
    gc.collect()
    # Çöp toplayıcı ölçümün ortasında rastgele devreye girip süreyi şişirmesin diye kapatıyoruz
    gc.disable()
    start = time.perf_counter()
    result = run_algorithm(name, data)
    elapsed = time.perf_counter() - start
    gc.enable()
    return elapsed, result


# Süre ölçümü: ilk çalıştırmanın süresine göre tekrar sayısını seçer
# (<1 sn: 5 tekrar, 1-30 sn: 3 tekrar, >30 sn: 1 tekrar) ve medyanı alır.
# Dönüş: (medyan_ms, tekrar_sayisi, ilk_çalıştırmanın_sonucu)
def measure_time(name, data):
    first_time, result = time_once(name, data)
    if first_time < 1:
        repeat = 5
    elif first_time < 30:
        repeat = 3
    else:
        repeat = 1

    times = [first_time]
    for i in range(repeat - 1):
        elapsed, unused_result = time_once(name, data)
        times.append(elapsed)

    # Medyanı kendi merge_sort'umuzla buluyoruz (tekrar sayısı tek, ortadaki eleman)
    sorted_times = merge_sort(times)
    median = sorted_times[len(sorted_times) // 2]
    return median * 1000, repeat, result


# Bellek ölçümü: algoritmanın çalışırken ulaştığı en yüksek ek bellek (KB).
# Girdi listeleri tracemalloc.start()'tan ÖNCE hazır olduğu için sadece algoritmanın ek belleği ölçülür.
def measure_memory(name, data):
    gc.collect()
    tracemalloc.start()
    run_algorithm(name, data)
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1024


# 1) ve 2) Tüm boyutlarda tüm algoritmaların süre ölçümü ve doğruluk kontrolü.
# Doğruluk kontrolü için ölçümün ilk çalıştırmasının sonucunu kullanıyoruz; ayrıca bir kez daha
# çalıştırmak 50.000'deki dakikalarca süren O(n²) ölçümleri ikiye katlardı.
def run_time_benchmark():
    rows = existing_rows("sure.csv")
    for n in SIZES:
        data = load_benchmark_data(n)
        print()
        print("--- Süre ölçümü, n =", n, "---")
        for group in selected_groups():
            group_name = group[0]
            reference = None
            for name in group[1]:
                if should_skip(name, n):
                    print("  ", name, ": atlandı (RUN_SLOW_50K = False)")
                    continue
                if already_measured(rows, name, n):
                    # Eski ölçüm korunur; doğruluk kontrolü için referans sonuç yine hesaplanır
                    if reference is None:
                        reference = run_algorithm(name, data)
                    print("  ", name, ": zaten ölçülmüş, eski satır korundu")
                    continue

                sure_ms, repeat, result = measure_time(name, data)

                correct = True
                if reference is None:
                    reference = result
                elif not same_result(group_name, reference, result):
                    correct = False
                    print("  UYARI:", name, "sonucu grubun ilk algoritmasıyla aynı değil!")

                rows.append({
                    "grup": group_name,
                    "algoritma": name,
                    "teorik_karmasiklik": THEORY_TIME[name],
                    "n": n,
                    "sure_ms": round(sure_ms, 4),
                    "tekrar": repeat,
                    "dogru": correct,
                })
                print("  ", name, ":", format(sure_ms, ".3f"), "ms (", repeat, "tekrar )")
    return rows


# 3) Bellek ölçümü: süre ölçümünden AYRI çalıştırılır, çünkü tracemalloc her bellek ayırmayı
# izlediği için kodu belirgin şekilde yavaşlatır ve aynı anda süre ölçülürse süreler bozulur.
def run_memory_benchmark():
    rows = existing_rows("bellek.csv")
    for n in SIZES:
        data = load_benchmark_data(n)
        print()
        print("--- Bellek ölçümü, n =", n, "---")
        for group in selected_groups():
            for name in group[1]:
                if should_skip(name, n):
                    print("  ", name, ": atlandı (RUN_SLOW_50K = False)")
                    continue
                if already_measured(rows, name, n):
                    print("  ", name, ": zaten ölçülmüş, eski satır korundu")
                    continue
                peak_kb = measure_memory(name, data)
                rows.append({
                    "grup": group[0],
                    "algoritma": name,
                    "teorik_bellek": THEORY_MEMORY[name],
                    "n": n,
                    "peak_kb": round(peak_kb, 2),
                })
                print("  ", name, ":", format(peak_kb, ".2f"), "KB")
    return rows


# 4) Pencere boyutu deneyi: n = 10.000 sabit, k değişiyor.
# O(n·k) olan naive k ile büyümeli, O(n) olan sliding değişmemeli.
def run_k_experiment():
    rows = []
    n = 10000
    data = load_benchmark_data(n)
    print()
    print("--- k deneyi, n =", n, "---")
    for k in [10, 50, 200, 1000]:
        data["k"] = k
        for name in ["ma_naive", "ma_sliding"]:
            sure_ms, repeat, result = measure_time(name, data)
            rows.append({"algoritma": name, "n": n, "k": k, "sure_ms": round(sure_ms, 4)})
            print("  ", name, "k =", k, ":", format(sure_ms, ".3f"), "ms")
    return rows


# 6) İşlem sayısı deneyi: n = 10.000 sabit, k değişiyor. best_k_trades O(n·k) olduğu için süre k ile
# doğrusal büyümeli.
def run_k_trades_experiment():
    rows = []
    n = 10000
    data = load_benchmark_data(n)
    print()
    print("--- k işlem deneyi, n =", n, "---")
    for k in K_TRADES_LIST:
        data["trade_k"] = k
        sure_ms, repeat, result = measure_time("k_trades", data)
        rows.append({"algoritma": "k_trades", "n": n, "k": k, "sure_ms": round(sure_ms, 4),
                     "toplam_getiri_orani": result["toplam_getiri_orani"], "islem_sayisi": result["islem_sayisi"]})
        print("   k_trades k =", k, ":", format(sure_ms, ".3f"), "ms")
    return rows


# Listenin ters çevrilmiş kopyasını döndürür.
# Zaman: O(n)  Bellek: O(n)
def reversed_copy(values):
    result = []
    for i in range(len(values) - 1, -1, -1):
        result.append(values[i])
    return result


# 5) Girdi tipi deneyi: n = 10.000 için rastgele, sıralı ve ters sıralı girdide merge ve quick sort.
# Rastgele pivot sayesinde quick sort sıralı girdide O(n²)'ye düşmemeli.
def run_input_experiment():
    rows = []
    n = 10000
    data = load_benchmark_data(n)
    random_input = data["ret_a"]
    sorted_input = merge_sort(random_input)
    input_types = [
        ["rastgele", random_input],
        ["sirali", sorted_input],
        ["ters_sirali", reversed_copy(sorted_input)],
    ]
    print()
    print("--- Girdi deneyi, n =", n, "---")
    for input_type in input_types:
        data["ret_a"] = input_type[1]
        for name in ["merge_sort", "quick_sort"]:
            sure_ms, repeat, result = measure_time(name, data)
            if result != sorted_input:
                print("  UYARI:", name, input_type[0], "girdide yanlış sıraladı!")
            rows.append({"algoritma": name, "girdi_tipi": input_type[0], "n": n, "sure_ms": round(sure_ms, 4)})
            print("  ", name, input_type[0], ":", format(sure_ms, ".3f"), "ms")
    return rows


# Deney koşullarını rapora doğrudan konabilecek metin olarak yazar.
def write_conditions(start_time, total_seconds):
    lines = [
        "Deney koşulları",
        "",
        "Tarih-saat: " + start_time.strftime("%Y-%m-%d %H:%M:%S"),
        "İşletim sistemi: " + platform.platform(),
        "İşlemci: " + platform.processor() + " (" + platform.machine() + ")",
        "Python sürümü: " + platform.python_version() + " (" + platform.python_implementation() + ")",
        "",
        "Süre ölçümü: time.perf_counter. Her ölçümde çöp toplayıcı kapalı (gc.disable), ölçüm sonrası açık.",
        "Tekrar kuralı: ilk çalıştırma 1 sn'den kısaysa 5 tekrar, 1-30 sn arasıysa 3 tekrar, 30 sn'den uzunsa 1 tekrar;",
        "raporlanan süre tekrarların medyanıdır (medyan, projenin merge_sort'u ile bulundu).",
        "Bellek ölçümü: tracemalloc, süre ölçümünden ayrı bir çalıştırmada; her algoritma ve boyut için tek çalıştırma,",
        "get_traced_memory() peak değeri (KB). Girdi listeleri tracemalloc.start()'tan önce oluşturuldu,",
        "yani sadece algoritmanın ek belleği ölçüldü.",
        "",
        "Veri: THYAO ve GARAN'ın ortak işlem günlerindeki gerçek günlük log getirilerinden bootstrap",
        "(iadeli rastgele gün seçimi, random.seed(42)); aynı gün iki hisse için birlikte alındı.",
        "Boyutlar: " + str(SIZES) + ". Hareketli ortalamada k = " + str(MA_K) + ".",
        "En fazla k işlem (k_trades): price_a serisi, k = " + str(K_TRADES) + "; işlem sayısı deneyinde n = 10.000, k = "
        + str(K_TRADES_LIST) + ".",
        "Ölçülen gruplar: " + ("hepsi" if len(ONLY_GROUPS) == 0 else ", ".join(ONLY_GROUPS)
                               + " (daha önce ölçülmüş algoritma/boyut satırları korundu)"),
        "Arama: 0..n-1 sıralı tam sayı listesinde seed 42 ile seçilen " + str(SEARCH_COUNT) + " hedef, toplam süre.",
        "50.000'de O(n²) ölçümler: " + ("yapıldı" if RUN_SLOW_50K else "atlandı (RUN_SLOW_50K = False)"),
        "",
        "Toplam çalışma süresi: " + format(total_seconds / 60, ".1f") + " dakika",
    ]
    # Kısmi çalıştırma, tam çalıştırmanın koşul dosyasının üzerine yazmasın
    file_name = "deney_kosullari.txt"
    if len(ONLY_GROUPS) > 0:
        file_name = "deney_kosullari_" + "_".join(ONLY_GROUPS) + ".txt"
    with open(os.path.join(OUTPUT_DIR, file_name), "w", encoding="utf-8") as output_file:
        output_file.write("\n".join(lines) + "\n")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    start_time = datetime.datetime.now()
    begin = time.perf_counter()

    # quick_sort'un rastgele pivotları da tekrarlanabilir olsun
    random.seed(42)

    time_rows = run_time_benchmark()
    pd.DataFrame(time_rows).to_csv(os.path.join(OUTPUT_DIR, "sure.csv"), index=False)

    memory_rows = run_memory_benchmark()
    pd.DataFrame(memory_rows).to_csv(os.path.join(OUTPUT_DIR, "bellek.csv"), index=False)

    # Ek deneyler sadece ilgili grup ölçülüyorsa çalışır
    names = []
    for group in selected_groups():
        names.append(group[0])

    if "hareketli_ortalama" in names:
        k_rows = run_k_experiment()
        pd.DataFrame(k_rows).to_csv(os.path.join(OUTPUT_DIR, "k_deneyi.csv"), index=False)

    if "siralama" in names:
        input_rows = run_input_experiment()
        pd.DataFrame(input_rows).to_csv(os.path.join(OUTPUT_DIR, "girdi_deneyi.csv"), index=False)

    if "k_islem" in names:
        k_trade_rows = run_k_trades_experiment()
        pd.DataFrame(k_trade_rows).to_csv(os.path.join(OUTPUT_DIR, "k_islem_deneyi.csv"), index=False)

    total_seconds = time.perf_counter() - begin
    write_conditions(start_time, total_seconds)
    print()
    print("Bitti. Toplam süre:", format(total_seconds / 60, ".1f"), "dakika. Sonuçlar: results/benchmark/")


if __name__ == "__main__":
    main()
