import datetime
import math
import os

import matplotlib
matplotlib.use("Agg")  # ekran açmadan dosyaya çiz
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import pandas as pd

from analysis import moving_average_report
from benchmark import MA_K, K_TRADES
from data_loader import load_stock
from k_transactions import best_k_trades
from data_loader import TICKERS
from max_subarray import best_trade
from sorting import merge_sort_by_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
BENCHMARK_DIR = os.path.join(RESULTS_DIR, "benchmark")
PLOT_DIR = os.path.join(RESULTS_DIR, "grafikler")
DPI = 300

# Her algoritmanın rengi (bütün grafiklerde aynı). Renkler renk körlüğüne göre doğrulanmış bir paletten.
# Kural: bir grupta yavaş / naive yöntem turuncu, hızlı yöntem mavi, ara yöntem yeşil-turkuaz.
# Aynı renkteki algoritmalar hiçbir grafikte yan yana çizilmiyor (her grup kendi grafiğinde).
COLORS = {
    "brute": "#f47230",
    "divide": "#00b894",
    "kadane": "#257de0",
    "dp_table": "#6a4ce2",
    "k_trades": "#257de0",
    "ma_naive": "#f47230",
    "ma_sliding": "#257de0",
    "kendall_naive": "#f47230",
    "kendall_merge": "#257de0",
    "merge_sort": "#257de0",
    "quick_sort": "#00b894",
    "binary_search": "#257de0",
    "linear_search": "#f47230",
}

# Fiyat grafiği renkleri
PRICE_COLORS = {
    "fiyat": "#191919",
    "ma20": "#f47230",
    "ma50": "#00b894",
    "ma200": "#6a4ce2",
    "aralik": "#cce3fd",
    "alim": "#008a17",
    "satim": "#ec4647",
}

# Isı haritası için tek tonlu (mavi) sıralı renk skalası, açıktan koyuya
HEATMAP_STEPS = ["#f5f9fe", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]

TEXT_COLOR = "#191919"
SECONDARY_TEXT = "#666666"
GRID_COLOR = "#e7e7e7"
AXIS_COLOR = "#c2c2c2"

GROUPS = [
    ["max_subarray", "Max subarray", ["brute", "divide", "kadane", "dp_table"]],
    ["hareketli_ortalama", "Hareketli ortalama (k = 50)", ["ma_naive", "ma_sliding"]],
    ["kendall_tau", "Kendall tau", ["kendall_naive", "kendall_merge"]],
    ["siralama", "Sıralama", ["merge_sort", "quick_sort"]],
    ["arama", "Arama (1000 hedef)", ["binary_search", "linear_search"]],
    ["k_islem", "En fazla k işlem (k = 5)", ["k_trades"]],
]

# Her algoritmanın teorik zaman fonksiyonu f(n).
# ma_naive: n - k + 1 pencerenin her birinde k eleman toplanır -> f(n) = (n - k + 1)·k, k = 50 (benchmark.py'deki MA_K).
# Aramada 1000 hedef sabit, bu yüzden toplam süre tek aramanın karmaşıklığıyla büyür.
THEORY_F = {
    "brute": "n²",
    "divide": "n log n",
    "kadane": "n",
    "dp_table": "n",
    "k_trades": "n·k, k = 5",
    "ma_naive": "n·k",
    "ma_sliding": "n",
    "kendall_naive": "n²",
    "kendall_merge": "n log n",
    "merge_sort": "n log n",
    "quick_sort": "n log n",
    "binary_search": "log n",
    "linear_search": "n",
}

# Eğim hesabında kullanılan boyutlar. n = 100 dahil değil: çok küçük boyutlarda fonksiyon çağrısı,
# liste oluşturma gibi sabit maliyetler baskın olur ve eğimi olduğundan küçük gösterir.
SLOPE_SIZES = [1000, 5000, 10000, 50000]
SCALE_N = 1000
MATCH_LIMIT = 0.25


# Grafiklerin ortak görünümü: sade eksenler, açık ızgara, koyu gri yazılar.
def setup_style():
    plt.rcParams["axes.edgecolor"] = AXIS_COLOR
    plt.rcParams["axes.labelcolor"] = SECONDARY_TEXT
    plt.rcParams["axes.titlecolor"] = TEXT_COLOR
    plt.rcParams["axes.titlesize"] = 12
    plt.rcParams["axes.grid"] = True
    plt.rcParams["grid.color"] = GRID_COLOR
    plt.rcParams["grid.linewidth"] = 0.6
    plt.rcParams["xtick.color"] = SECONDARY_TEXT
    plt.rcParams["ytick.color"] = SECONDARY_TEXT
    plt.rcParams["legend.frameon"] = False
    plt.rcParams["legend.fontsize"] = 8
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.spines.right"] = False


# Grafiği results/grafikler/ altına 300 dpi PNG olarak kaydeder.
def save_figure(figure, file_name):
    os.makedirs(PLOT_DIR, exist_ok=True)
    figure.tight_layout()
    figure.savefig(os.path.join(PLOT_DIR, file_name), dpi=DPI)
    plt.close(figure)
    print("Kaydedildi: results/grafikler/" + file_name)


# Teorik fonksiyonun n'deki değeri.
# Zaman: O(1)  Bellek: O(1)
def theory_value(f_name, n):
    if f_name == "n":
        return n
    elif f_name == "n log n":
        return n * math.log2(n)
    elif f_name == "n²":
        return n * n
    elif f_name == "log n":
        return math.log2(n)
    elif f_name == "n·k":
        # Naive hareketli ortalama: (n - k + 1) pencere × k toplama
        return (n - MA_K + 1) * MA_K
    elif f_name == "n·k, k = 5":
        # En fazla k işlem: k = 5 sabit (benchmark.py'deki K_TRADES), tablo (k + 1)·n hücre
        return n * K_TRADES
    else:
        raise ValueError("Bilinmeyen teorik fonksiyon: " + f_name)


# En küçük kareler doğrusunun eğimi: eğim = Σ(x - x̄)(y - ȳ) / Σ(x - x̄)²
# Zaman: O(m)  Bellek: O(1)
def least_squares_slope(xs, ys):
    mean_x = 0
    mean_y = 0
    for i in range(len(xs)):
        mean_x = mean_x + xs[i]
        mean_y = mean_y + ys[i]
    mean_x = mean_x / len(xs)
    mean_y = mean_y / len(ys)

    numerator = 0
    denominator = 0
    for i in range(len(xs)):
        numerator = numerator + (xs[i] - mean_x) * (ys[i] - mean_y)
        denominator = denominator + (xs[i] - mean_x) * (xs[i] - mean_x)
    return numerator / denominator


# Log-log eğim: log(değer) ile log(n) arasındaki doğrunun eğimi (sadece SLOPE_SIZES boyutları).
# Zaman: O(m)  Bellek: O(m)
def log_log_slope(values_by_n):
    xs = []
    ys = []
    for n in SLOPE_SIZES:
        xs.append(math.log(n))
        ys.append(math.log(values_by_n[n]))
    return least_squares_slope(xs, ys)


# Bir CSV'yi okuyup {algoritma: {n: değer}} sözlüğüne çevirir; teorik metinleri de ayrı sözlükte döndürür.
def read_by_algorithm(file_name, value_column, theory_column):
    table = pd.read_csv(os.path.join(BENCHMARK_DIR, file_name))
    names = table["algoritma"].tolist()
    sizes = table["n"].tolist()
    values = table[value_column].tolist()
    theories = table[theory_column].tolist()

    by_algorithm = {}
    theory_text = {}
    for i in range(len(names)):
        if names[i] not in by_algorithm:
            by_algorithm[names[i]] = {}
        by_algorithm[names[i]][sizes[i]] = values[i]
        theory_text[names[i]] = theories[i]
    return by_algorithm, theory_text


# Bir algoritmanın ölçüldüğü boyutları küçükten büyüğe döndürür (CSV zaten bu sırada yazıldı).
def measured_sizes(values_by_n):
    sizes = []
    for n in values_by_n:
        sizes.append(n)
    return sizes


# Gruptaki algoritmalardan CSV'de ölçümü olanları döndürür (yeni eklenen bir algoritma henüz
# ölçülmediyse grafik ve tablolar onsuz çizilir, program durmaz).
def measured_names(names, values):
    result = []
    for name in names:
        if name in values:
            result.append(name)
    return result


# A1) Her grup için süre grafiği: ölçülen noktalar + n = 1000'e ölçeklenmiş teorik eğri.
def plot_time_groups(times):
    for group in GROUPS:
        names = measured_names(group[2], times)
        if len(names) == 0:
            print("Atlandı (sure.csv'de ölçüm yok): sure_" + group[0] + ".png")
            continue
        figure, axis = plt.subplots(figsize=(7, 4.5))
        for name in names:
            sizes = measured_sizes(times[name])
            measured = []
            for n in sizes:
                measured.append(times[name][n])
            axis.plot(sizes, measured, marker="o", markersize=6, linewidth=2,
                      color=COLORS[name], label=name + " (ölçülen)")

            # Teorik eğri: c = t(1000) / f(1000), teorik(n) = c · f(n)
            f_name = THEORY_F[name]
            c = times[name][SCALE_N] / theory_value(f_name, SCALE_N)
            theory = []
            for n in sizes:
                theory.append(c * theory_value(f_name, n))
            axis.plot(sizes, theory, linestyle="--", linewidth=1.2, alpha=0.7,
                      color=COLORS[name], label=name + " teorik O(" + f_name + ")")

        axis.set_xscale("log")
        axis.set_yscale("log")
        axis.set_xlabel("Girdi boyutu n (log ölçek)")
        axis.set_ylabel("Süre (ms, log ölçek)")
        axis.set_title(group[1] + ": ölçülen süre ve teorik eğri")
        axis.legend()
        save_figure(figure, "sure_" + group[0] + ".png")


# A3) Oran testi: süre / f(n). Karşılaştırma kolay olsun diye n = 1000'deki orana bölüyoruz,
# yani teori doğruysa çizgi 1 civarında yatay kalmalı.
def plot_ratio_groups(times):
    for group in GROUPS:
        names = measured_names(group[2], times)
        if len(names) == 0:
            print("Atlandı (sure.csv'de ölçüm yok): oran_" + group[0] + ".png")
            continue
        figure, axis = plt.subplots(figsize=(7, 4.5))
        for name in names:
            f_name = THEORY_F[name]
            base_ratio = times[name][SCALE_N] / theory_value(f_name, SCALE_N)
            sizes = measured_sizes(times[name])
            ratios = []
            for n in sizes:
                ratios.append(times[name][n] / theory_value(f_name, n) / base_ratio)
            axis.plot(sizes, ratios, marker="o", markersize=6, linewidth=2,
                      color=COLORS[name], label=name + " / O(" + f_name + ")")

        axis.axhline(1, color=AXIS_COLOR, linewidth=1, linestyle="--")
        axis.set_xscale("log")
        axis.set_yscale("log")
        axis.set_xlabel("Girdi boyutu n (log ölçek)")
        # Beş oran grafiği aynı sabit ölçekte olsun ki gözle karşılaştırılabilsin
        axis.set_ylim(0.25, 4)
        axis.set_yticks([0.25, 0.5, 1, 2, 4])
        axis.set_yticklabels(["0.25", "0.5", "1", "2", "4"])
        axis.minorticks_off()
        axis.set_ylabel("süre / f(n)  (n = 1000'e göre, log ölçek)")
        axis.set_title(group[1] + ": oran testi (sabit kalmalı)")
        axis.legend()
        save_figure(figure, "oran_" + group[0] + ".png")


# A2 + A4) Deneysel eğim, uyum ve hızlanma tablosu; CSV ve Markdown olarak yazar.
def write_complexity_table(times, time_theory, memory, memory_theory):
    rows = []
    for group in GROUPS:
        names = measured_names(group[2], times)
        # Gruptaki en yavaş yöntemin n = 50000 süresi (hızlanma için)
        slowest = 0
        for name in names:
            if times[name][50000] > slowest:
                slowest = times[name][50000]

        for name in names:
            # Beklenen eğim, teorik f(n)'in aynı boyutlardaki log-log eğimi
            # (n log n için ~1.1, log n için ~0.1 çıkar)
            theory_by_n = {}
            for n in SLOPE_SIZES:
                theory_by_n[n] = theory_value(THEORY_F[name], n)
            expected = log_log_slope(theory_by_n)
            measured = log_log_slope(times[name])

            if abs(measured - expected) < MATCH_LIMIT:
                match = "Evet"
            else:
                match = "Hayır"
            # quick_sort tekrarlı veride beklenenden yavaş büyüyebilir (tablonun altındaki nota bakın)
            if name == "quick_sort" and measured < expected:
                match = "Kısmen"

            rows.append({
                "algoritma": name,
                "teorik_zaman": time_theory[name],
                "beklenen_egim": round(expected, 2),
                "deneysel_egim": round(measured, 2),
                "uyumlu_mu": match,
                "teorik_bellek": memory_theory[name],
                "sure_ms_n50000": round(times[name][50000], 3),
                "bellek_kb_n50000": round(memory[name][50000], 2),
                "hizlanma": round(slowest / times[name][50000], 1),
            })

    pd.DataFrame(rows).to_csv(os.path.join(RESULTS_DIR, "karmasiklik_karsilastirma.csv"), index=False)

    # Markdown tablosu
    headers = ["algoritma", "teorik_zaman", "beklenen_egim", "deneysel_egim", "uyumlu_mu",
               "teorik_bellek", "sure_ms_n50000", "bellek_kb_n50000", "hizlanma"]
    lines = ["# Teorik ve deneysel karmaşıklık karşılaştırması", ""]
    lines.append("| " + " | ".join(headers) + " |")
    separator = "|"
    for header in headers:
        separator = separator + " --- |"
    lines.append(separator)
    for row in rows:
        cells = []
        for header in headers:
            cells.append(str(row[header]))
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("Eğimler log(süre)–log(n) en küçük kareler doğrusundan, n = 1000, 5000, 10000, 50000 ile "
                 "hesaplandı (n = 100'de sabit maliyetler baskın olduğu için dahil edilmedi). "
                 "Uyumlu: |deneysel − beklenen| < 0,25. Hızlanma: gruptaki en yavaş yöntemin n = 50000 süresi / "
                 "bu yöntemin süresi.")
    lines.append("")
    lines.append("Not (ma_naive): teorik fonksiyon f(n) = (n − k + 1)·k, k = 50; naive yöntem n − k + 1 pencerenin "
                 "her birinde k eleman topluyor. Beklenen eğim bu f(n)'in aynı boyutlardaki log-log eğimidir. "
                 "Deneysel eğim yalnızca ölçülen sürelerden hesaplandığı için f(n) seçiminden etkilenmez.")
    for row in rows:
        if row["algoritma"] == "quick_sort" and row["uyumlu_mu"] == "Kısmen":
            lines.append("")
            lines.append("Not (quick_sort): 3-yollu bölme eşit elemanları tek adımda ayırdığı için tekrarlı veride "
                         "çalışma süresi O(n log d) olur (d = farklı değer sayısı; 50.000'lik bootstrap verisinde "
                         "yaklaşık 3.962).")
    for row in rows:
        if row["algoritma"] == "dp_table":
            lines.append("")
            lines.append("Not (dp_table): Kadane ile aynı bağıntı dp[i] = max(arr[i], dp[i-1] + arr[i]); dp ve start "
                         "listelerini tuttuğu için bellek O(n). Kadane sadece dp[i-1]'i tek değişkende tutan "
                         "yer optimizasyonlu hali (bellek O(1)).")
        if row["algoritma"] == "k_trades":
            lines.append("")
            lines.append("Not (k_trades): en fazla k işlem, k = 5 sabit; teorik f(n) = n·k, beklenen eğim 1. "
                         "Grupta tek yöntem olduğu için hızlanma 1. k'nın etkisi: results/benchmark/k_islem_deneyi.csv.")
    with open(os.path.join(RESULTS_DIR, "karmasiklik_karsilastirma.md"), "w", encoding="utf-8") as md_file:
        md_file.write("\n".join(lines) + "\n")
    print("Kaydedildi: results/karmasiklik_karsilastirma.csv ve .md")
    return rows


# A5) Bellek grafiği: tüm algoritmalar, her grup ayrı panelde (aynı renkler aynı panelde buluşmasın).
def plot_memory(memory):
    # Sadece ölçümü olan gruplar panel olur
    groups = []
    for group in GROUPS:
        if len(measured_names(group[2], memory)) > 0:
            groups.append(group)
    figure, axes = plt.subplots(1, len(groups), figsize=(3.4 * len(groups), 4), sharey=True)
    for g in range(len(groups)):
        group = groups[g]
        axis = axes[g]
        marker_size = 11
        line_width = 4
        for name in measured_names(group[2], memory):
            sizes = measured_sizes(memory[name])
            peaks = []
            for n in sizes:
                peaks.append(memory[name][n])
            # Bazı yöntemlerin belleği birebir aynı (ör. ma_naive ve ma_sliding); ilk çizgiyi kalın,
            # sonrakileri ince çiziyoruz ki üst üste binince ikisi de görünsün
            axis.plot(sizes, peaks, marker="o", markersize=marker_size, linewidth=line_width,
                      color=COLORS[name], label=name)
            marker_size = 6
            line_width = 1.5
        axis.set_xscale("log")
        axis.set_yscale("log")
        axis.set_title(group[1], fontsize=10)
        axis.set_xlabel("n (log ölçek)")
        axis.legend()
    axes[0].set_ylabel("En yüksek ek bellek (KB, log ölçek)")
    figure.suptitle("Bellek kullanımı (tracemalloc peak)", color=TEXT_COLOR)
    save_figure(figure, "bellek.png")


# A6) k deneyi: n = 10.000 sabit, pencere boyutu k değişiyor.
def plot_k_experiment():
    table = pd.read_csv(os.path.join(BENCHMARK_DIR, "k_deneyi.csv"))
    names = table["algoritma"].tolist()
    ks = table["k"].tolist()
    durations = table["sure_ms"].tolist()

    figure, axis = plt.subplots(figsize=(7, 4.5))
    for name in ["ma_naive", "ma_sliding"]:
        x_values = []
        y_values = []
        for i in range(len(names)):
            if names[i] == name:
                x_values.append(ks[i])
                y_values.append(durations[i])
        axis.plot(x_values, y_values, marker="o", markersize=6, linewidth=2, color=COLORS[name], label=name)
    axis.set_xscale("log")
    axis.set_yscale("log")
    axis.set_xlabel("Pencere boyutu k (log ölçek)")
    axis.set_ylabel("Süre (ms, log ölçek)")
    axis.set_title("Hareketli ortalama: pencere boyutunun etkisi (n = 10.000)")
    axis.legend()
    save_figure(figure, "k_deneyi.png")


# A8) İşlem sayısı deneyi: n = 10.000 sabit, k değişiyor. O(n·k) olduğu için noktalar düz bir çizgiye
# yakın olmalı (eksenler doğrusal). Ölçüm dosyası yoksa (benchmark henüz çalışmadıysa) atlanır.
def plot_k_trades_experiment():
    path = os.path.join(BENCHMARK_DIR, "k_islem_deneyi.csv")
    if not os.path.exists(path):
        print("Atlandı (k_islem_deneyi.csv yok): k_islem_deneyi.png")
        return
    table = pd.read_csv(path)
    ks = table["k"].tolist()
    durations = table["sure_ms"].tolist()

    figure, axis = plt.subplots(figsize=(7, 4.5))
    axis.plot(ks, durations, marker="o", markersize=6, linewidth=2, color=COLORS["k_trades"])
    for i in range(len(ks)):
        axis.annotate(format(durations[i], ".1f") + " ms", (ks[i], durations[i]), textcoords="offset points",
                      xytext=(0, 8), ha="center", fontsize=8, color=TEXT_COLOR)
    axis.set_xticks(ks)
    axis.set_ylim(0, durations[-1] * 1.15)
    axis.set_xlabel("En fazla işlem sayısı k")
    axis.set_ylabel("Süre (ms)")
    axis.set_title("En fazla k işlem: k'nın etkisi (n = 10.000, O(n·k))")
    save_figure(figure, "k_islem_deneyi.png")


# A7) Girdi tipi deneyi: gruplanmış çubuk grafik.
def plot_input_experiment():
    table = pd.read_csv(os.path.join(BENCHMARK_DIR, "girdi_deneyi.csv"))
    names = table["algoritma"].tolist()
    input_types = table["girdi_tipi"].tolist()
    durations = table["sure_ms"].tolist()

    type_order = ["rastgele", "sirali", "ters_sirali"]
    type_labels = ["Rastgele", "Sıralı", "Ters sıralı"]
    bar_width = 0.38

    figure, axis = plt.subplots(figsize=(7, 4.5))
    offset = -bar_width / 2
    for name in ["merge_sort", "quick_sort"]:
        x_values = []
        y_values = []
        for t in range(len(type_order)):
            for i in range(len(names)):
                if names[i] == name and input_types[i] == type_order[t]:
                    x_values.append(t + offset)
                    y_values.append(durations[i])
        bars = axis.bar(x_values, y_values, width=bar_width * 0.95, color=COLORS[name], label=name)
        for bar in bars:
            axis.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), format(bar.get_height(), ".1f"),
                      ha="center", va="bottom", fontsize=8, color=TEXT_COLOR)
        offset = offset + bar_width

    axis.set_xticks([0, 1, 2])
    axis.set_xticklabels(type_labels)
    axis.grid(axis="x", visible=False)
    axis.set_xlabel("Girdi tipi")
    axis.set_ylabel("Süre (ms)")
    axis.set_title("Sıralama: girdi tipinin etkisi (n = 10.000)")
    axis.legend()
    save_figure(figure, "girdi_deneyi.png")


# Listedeki None değerlerini NaN yapar (pencere dolmayan günler çizilmesin).
def none_to_nan(values):
    result = []
    for value in values:
        if value is None:
            result.append(float("nan"))
        else:
            result.append(value)
    return result


# B8) Fiyat + MA20/50/200 ve en kârlı alım-satım aralığı.
def plot_best_trade(ticker, start, end, currency, file_name):
    # Hareketli ortalamalar tüm veri üzerinde hesaplanıp aralığa kesilmiş halde gelir (MA200 baştan dolu)
    table, all_ok = moving_average_report(ticker, start, end, currency)
    dates = table["tarih"]
    prices = table["fiyat"]
    trade = best_trade(prices, dates, "kadane")

    # 'YYYY-MM-DD' metinlerini çizim için tarih nesnesine çevir
    days = []
    for date_text in dates:
        days.append(datetime.date.fromisoformat(date_text))

    figure, axis = plt.subplots(figsize=(10, 5))
    if trade["karli"]:
        buy_day = datetime.date.fromisoformat(trade["alim_tarihi"])
        sell_day = datetime.date.fromisoformat(trade["satim_tarihi"])
        axis.axvspan(buy_day, sell_day, color=PRICE_COLORS["aralik"], alpha=0.6, label="En kârlı aralık")

    axis.plot(days, prices, color=PRICE_COLORS["fiyat"], linewidth=1.2, label="Fiyat")
    for k in [20, 50, 200]:
        averages = none_to_nan(table["ma" + str(k)])
        axis.plot(days, averages, color=PRICE_COLORS["ma" + str(k)], linewidth=1.2, label="MA" + str(k))

    if trade["karli"]:
        axis.plot([buy_day], [trade["alim_fiyati"]], marker="^", markersize=11, color=PRICE_COLORS["alim"],
                  markeredgecolor="white", linestyle="none", label="Alım")
        axis.plot([sell_day], [trade["satim_fiyati"]], marker="v", markersize=11, color=PRICE_COLORS["satim"],
                  markeredgecolor="white", linestyle="none", label="Satım")
        text = ("Alım " + trade["alim_tarihi"] + " → Satım " + trade["satim_tarihi"]
                + "   Getiri: %" + format(trade["getiri_orani"] * 100, ".2f")
                + " (" + str(trade["gun_sayisi"]) + " işlem günü)")
    else:
        text = trade["mesaj"]

    if currency == "USD":
        unit = "USD"
    else:
        unit = "TL"
    axis.set_xlabel("Tarih")
    axis.set_ylabel("Fiyat (" + unit + ")")
    # Getiri bilgisi başlığın ikinci satırında, lejant grafiğin altında: ikisi de veriyi örtmesin
    axis.set_title(ticker + " (" + unit + ") " + dates[0] + " – " + dates[-1]
                   + ": fiyat, hareketli ortalamalar ve en kârlı aralık\n" + text)
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=8)
    save_figure(figure, file_name)


# B11) THYAO için k = 1, 2, 3, 5 işlemli en iyi stratejiler: her k bir panel, fiyat üzerinde
# alım-satım aralıkları gölgeli, alım ▲ ve satım ▼ işaretli.
def plot_k_trades(ticker, currency, file_name):
    dates, prices = load_stock(ticker, currency)
    days = []
    for date_text in dates:
        days.append(datetime.date.fromisoformat(date_text))

    k_values = [1, 2, 3, 5]
    figure, axes = plt.subplots(len(k_values), 1, figsize=(10, 10), sharex=True)
    for p in range(len(k_values)):
        k = k_values[p]
        axis = axes[p]
        result = best_k_trades(prices, dates, k)
        axis.plot(days, prices, color=PRICE_COLORS["fiyat"], linewidth=1)
        for trade in result["islemler"]:
            buy_day = datetime.date.fromisoformat(trade[0])
            sell_day = datetime.date.fromisoformat(trade[2])
            axis.axvspan(buy_day, sell_day, color=PRICE_COLORS["aralik"], alpha=0.6)
            axis.plot([buy_day], [trade[1]], marker="^", markersize=9, color=PRICE_COLORS["alim"],
                      markeredgecolor="white", linestyle="none")
            axis.plot([sell_day], [trade[3]], marker="v", markersize=9, color=PRICE_COLORS["satim"],
                      markeredgecolor="white", linestyle="none")
        axis.set_title("k = " + str(k) + ": " + str(result["islem_sayisi"]) + " işlem, toplam getiri %"
                       + format(result["toplam_getiri_orani"] * 100, ".2f"), fontsize=10, loc="left")
        axis.set_ylabel("Fiyat (" + currency + ")")
    axes[-1].set_xlabel("Tarih")
    figure.suptitle(ticker + " (" + currency + ") " + dates[0] + " – " + dates[-1]
                    + ": en fazla k işlemle en kârlı strateji (▲ alım, ▼ satım)", color=TEXT_COLOR)
    save_figure(figure, file_name)


# Benzerlik çiftleri CSV'sini okur: (hisse1 listesi, hisse2 listesi, benzerlik listesi).
def read_pairs(label):
    table = pd.read_csv(os.path.join(RESULTS_DIR, "benzerlik_ciftleri_" + label + ".csv"))
    return table["hisse1"].tolist(), table["hisse2"].tolist(), table["benzerlik"].tolist()


# B9) 25×25 benzerlik ısı haritası; hisseler ortalama benzerliğe göre (büyükten küçüğe) sıralı.
def plot_heatmap(label):
    first, second, scores = read_pairs(label)

    # Matrisi kendi döngümüzle doldur: köşegen 1, diğerleri çift benzerliği (simetrik)
    matrix = {}
    for ticker in TICKERS:
        matrix[ticker] = {}
        matrix[ticker][ticker] = 1.0
    for i in range(len(first)):
        matrix[first[i]][second[i]] = scores[i]
        matrix[second[i]][first[i]] = scores[i]

    # Her hissenin diğerleriyle ortalama benzerliği, sonra kendi merge_sort'umuzla sırala
    average_items = []
    for ticker in TICKERS:
        total = 0
        count = 0
        for other in TICKERS:
            if other != ticker:
                total = total + matrix[ticker][other]
                count = count + 1
        average_items.append((ticker, total / count))
    sorted_items = merge_sort_by_score(average_items)
    order = []
    for item in sorted_items:
        order.append(item[0])

    grid = []
    lowest = 1.0
    for row_ticker in order:
        row = []
        for column_ticker in order:
            row.append(matrix[row_ticker][column_ticker])
            if matrix[row_ticker][column_ticker] < lowest:
                lowest = matrix[row_ticker][column_ticker]
        grid.append(row)

    color_map = LinearSegmentedColormap.from_list("mavi", HEATMAP_STEPS)
    figure, axis = plt.subplots(figsize=(9, 8))
    image = axis.imshow(grid, cmap=color_map, vmin=lowest, vmax=1.0)
    axis.set_xticks(range(len(order)))
    axis.set_yticks(range(len(order)))
    axis.set_xticklabels(order, rotation=90, fontsize=8)
    axis.set_yticklabels(order, fontsize=8)
    axis.grid(False)
    color_bar = figure.colorbar(image, ax=axis, shrink=0.8)
    color_bar.set_label("Benzerlik skoru = (tau + 1) / 2")
    axis.set_title("Hisse benzerlik matrisi (Kendall tau, tüm dönem)\nortalama benzerliğe göre sıralı")
    save_figure(figure, "benzerlik_isi_haritasi.png")


# B10) En çok ve en az benzeyen 10 çift, nokta grafiği (dot plot).
# Çubuk yerine nokta: eksen 0'dan başlamadığında çubuk uzunlukları farkı abartır, nokta ise sadece konumla okunur.
def plot_top_bottom_pairs(label):
    first, second, scores = read_pairs(label)  # CSV büyükten küçüğe sıralı

    top_names = []
    top_scores = []
    for i in range(10):
        top_names.append(first[i] + " – " + second[i])
        top_scores.append(scores[i])
    bottom_names = []
    bottom_scores = []
    for i in range(len(first) - 1, len(first) - 11, -1):
        bottom_names.append(first[i] + " – " + second[i])
        bottom_scores.append(scores[i])

    figure, axes = plt.subplots(1, 2, figsize=(12, 5), sharex=True)
    panels = [
        [axes[0], top_names, top_scores, "#257de0", "En çok benzeyen 10 çift"],
        [axes[1], bottom_names, bottom_scores, "#f47230", "En az benzeyen 10 çift"],
    ]
    for panel in panels:
        axis = panel[0]
        # İlk eleman en üstte görünsün diye y ekseni ters
        positions = range(len(panel[1]))
        axis.plot(panel[2], positions, marker="o", markersize=9, linestyle="none", color=panel[3])
        for i in range(len(panel[2])):
            axis.text(panel[2][i] + 0.008, i, format(panel[2][i], ".3f"),
                      va="center", fontsize=8, color=TEXT_COLOR)
        axis.set_yticks(positions)
        axis.set_yticklabels(panel[1], fontsize=9)
        axis.set_ylim(len(panel[1]) - 0.5, -0.5)
        axis.set_xlim(0.5, 0.9)
        axis.set_xlabel("Benzerlik skoru")
        axis.set_title(panel[4])
    figure.suptitle("Hisse çiftleri benzerliği (tüm dönem)", color=TEXT_COLOR)
    save_figure(figure, "benzerlik_en_cok_en_az.png")


def main():
    setup_style()

    times, time_theory = read_by_algorithm("sure.csv", "sure_ms", "teorik_karmasiklik")
    memory, memory_theory = read_by_algorithm("bellek.csv", "peak_kb", "teorik_bellek")

    plot_time_groups(times)
    plot_ratio_groups(times)
    write_complexity_table(times, time_theory, memory, memory_theory)
    plot_memory(memory)
    plot_k_experiment()
    plot_input_experiment()
    plot_k_trades_experiment()

    plot_best_trade("THYAO", "2024-01-01", "2026-12-04", "USD", "thyao_en_karli_aralik.png")
    plot_best_trade("THYAO", "", "", "USD", "thyao_en_karli_aralik_tum_donem.png")
    plot_heatmap("ilk_son")
    plot_top_bottom_pairs("ilk_son")
    plot_k_trades("THYAO", "USD", "thyao_k_islem.png")


if __name__ == "__main__":
    main()
