import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from benchmark import BENCHMARK_DATA_DIR, OUTPUT_DIR, SIZES, load_benchmark_data, measure_time, same_result
from plots import GROUPS, COLORS, THEORY_F, SCALE_N, RESULTS_DIR, theory_value
from ui_common import format_tr, rows_tr, PLOTLY_SEPARATORS

LIVE_SIZES = [100, 500, 1000, 2000, 5000]
# data/benchmark'ta dosyası olmayan boyutlar (500, 2000) bu dosyanın ilk n satırından alınır
LIVE_SOURCE_N = 5000


# results/benchmark altındaki CSV'yi okur; yoksa None.
# Zaman: O(satır sayısı)  Bellek: O(satır sayısı)
def read_result(file_name):
    path = os.path.join(OUTPUT_DIR, file_name)
    if not os.path.exists(path):
        return None
    return pd.read_csv(path)


# Bir algoritmanın {n: değer} sözlüğü (CSV'deki satırlardan).
# Zaman: O(satır sayısı)  Bellek: O(boyut sayısı)
def values_by_n(table, name, column):
    result = {}
    for row in table.to_dict("records"):
        if row["algoritma"] == name:
            result[row["n"]] = row[column]
    return result


# Log-log grafik: ölçülen noktalar; theory True ise n = 1000'e ölçeklenmiş teorik eğri kesikli.
# Zaman: O(algoritma × boyut)  Bellek: O(algoritma × boyut)
def log_log_figure(table, names, column, y_title, theory):
    figure = go.Figure()
    for name in names:
        measured = values_by_n(table, name, column)
        sizes = []
        values = []
        for n in SIZES:
            if n in measured:
                sizes.append(n)
                values.append(measured[n])
        figure.add_trace(go.Scatter(x=sizes, y=values, mode="lines+markers", name=name,
                                    line={"color": COLORS[name], "width": 2}))
        if theory and SCALE_N in measured:
            # plots.py ile aynı: c = t(1000) / f(1000), teorik(n) = c · f(n)
            c = measured[SCALE_N] / theory_value(THEORY_F[name], SCALE_N)
            curve = []
            for n in sizes:
                curve.append(c * theory_value(THEORY_F[name], n))
            figure.add_trace(go.Scatter(x=sizes, y=curve, mode="lines", name=name + " teorik O(" + THEORY_F[name] + ")",
                                        line={"color": COLORS[name], "dash": "dash", "width": 1.2}, opacity=0.7))
    figure.update_layout(height=420, margin={"l": 10, "r": 10, "t": 30, "b": 10}, xaxis_title="n",
                         separators=PLOTLY_SEPARATORS,
                         yaxis_title=y_title, legend={"orientation": "h", "y": -0.2})
    figure.update_xaxes(type="log")
    figure.update_yaxes(type="log")
    return figure


# Canlı ölçüm verisi: dosya varsa benchmark.load_benchmark_data, yoksa 5000'lik verinin ilk n günü.
# Zaman: O(n)  Bellek: O(n)
def live_data(n):
    if os.path.exists(os.path.join(BENCHMARK_DATA_DIR, "n_" + str(n) + ".csv")):
        return load_benchmark_data(n)
    data = load_benchmark_data(LIVE_SOURCE_N)
    for key in ["ret_a", "ret_b", "price_a", "days"]:
        data[key] = data[key][:n]
    # Arama: 0..n-1 sıralı liste; hedefler aynı 1000 rastgele sayının n'e göre kalanı
    data["sorted_list"] = list(range(n))
    targets = []
    for target in data["targets"]:
        targets.append(target % n)
    data["targets"] = targets
    return data


# Basit çizgi grafik: her algoritma için x sütununa karşı süre.
# Zaman: O(satır sayısı × algoritma)  Bellek: O(satır sayısı)
def experiment_figure(table, x_column, x_title):
    figure = go.Figure()
    names = []
    for name in table["algoritma"].tolist():
        if name not in names:
            names.append(name)
    for name in names:
        part = table[table["algoritma"] == name]
        figure.add_trace(go.Scatter(x=part[x_column], y=part["sure_ms"], mode="lines+markers", name=name,
                                    line={"color": COLORS[name]}))
    figure.update_layout(height=340, margin={"l": 10, "r": 10, "t": 30, "b": 10}, xaxis_title=x_title,
                         separators=PLOTLY_SEPARATORS,
                         yaxis_title="süre (ms)")
    return figure


st.title("⏱️ Performans", anchor=False)
st.caption("Ölçümler results/benchmark/ altındaki CSV'lerden (benchmark.py): süre = perf_counter, gc kapalı, "
           "tekrarların medyanı; bellek = tracemalloc peak.")

time_table = read_result("sure.csv")
memory_table = read_result("bellek.csv")
if time_table is None or memory_table is None:
    st.warning("results/benchmark/sure.csv veya bellek.csv yok. Önce benchmark.py'yi çalıştırın.")
    st.stop()

group_labels = []
for group in GROUPS:
    group_labels.append(group[1])
label = st.selectbox("Algoritma grubu", group_labels)
group = GROUPS[group_labels.index(label)]
group_key = group[0]
names = group[2]

col1, col2 = st.columns(2)
col1.markdown("**Süre (log-log)** · kesikli: teorik eğri, n = 1000'e ölçekli")
col1.plotly_chart(log_log_figure(time_table, names, "sure_ms", "süre (ms)", True), width="stretch",
                     key="grafik_sure")
col2.markdown("**Bellek (log-log)** · tracemalloc peak")
col2.plotly_chart(log_log_figure(memory_table, names, "peak_kb", "ek bellek (KB)", False), width="stretch",
                     key="grafik_bellek")

complexity_path = os.path.join(RESULTS_DIR, "karmasiklik_karsilastirma.csv")
if os.path.exists(complexity_path):
    complexity = pd.read_csv(complexity_path)
    st.markdown("**Karmaşıklık karşılaştırması** (eğim: n = 1.000–50.000 arası log-log en küçük kareler)")
    complexity_rows = complexity[complexity["algoritma"].isin(names)].to_dict("records")
    st.dataframe(pd.DataFrame(rows_tr(complexity_rows, {"sure_ms_n50000": 3, "hizlanma": 1})), hide_index=True,
                 width="stretch")
else:
    st.warning("results/karmasiklik_karsilastirma.csv yok. plots.py'yi çalıştırın.")

# ---------- Canlı ölçüm ----------
st.subheader("Canlı ölçüm", anchor=False)
st.caption("Seçili gruptaki yöntemler benchmark.measure_time ile bu bilgisayarda şimdi ölçülür "
           "(aynı gc / perf_counter / medyan mantığı). 500 ve 2.000 için 5.000'lik verinin ilk n günü kullanılır.")
n = st.select_slider("n (eleman sayısı)", LIVE_SIZES, value=1000)
if st.button("Çalıştır"):
    data = live_data(n)
    times = []
    repeats = []
    reference = None
    all_same = True
    with st.spinner(label + ", n = " + str(n) + " ölçülüyor..."):
        for name in names:
            sure_ms, repeat, result = measure_time(name, data)
            if reference is None:
                reference = result
            elif not same_result(group_key, reference, result):
                all_same = False
            times.append(sure_ms)
            repeats.append(repeat)

    # Hızlanma: gruptaki en yavaş yöntemin süresi / bu yöntemin süresi
    slowest = max(times)
    rows = []
    bars = go.Figure()
    for index in range(len(names)):
        speedup = slowest / max(times[index], 1e-9)
        decimals = 0
        if speedup < 100:
            decimals = 1
        speedup_text = "× " + format_tr(speedup, decimals)
        rows.append({"algoritma": names[index], "n": n, "süre (ms)": format_tr(times[index], 4),
                     "tekrar": repeats[index], "en yavaşa göre hızlanma": speedup_text})
        # Log eksen 0'ı gösteremez: çok kısa süre için çubuk en az 1 ns (tablo gerçek değeri gösterir)
        bars.add_trace(go.Bar(x=[names[index]], y=[max(times[index], 1e-6)], name=names[index],
                              marker_color=COLORS[names[index]], textposition="outside", cliponaxis=False,
                              text=[format_tr(times[index], 3) + " ms<br>" + speedup_text]))
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    # Logaritmik y ekseni: süreler arasında kat kat fark olabilir
    bars.update_layout(height=360, showlegend=False, yaxis_title="süre (ms, log)", separators=PLOTLY_SEPARATORS,
                       margin={"l": 10, "r": 10, "t": 50, "b": 10})
    bars.update_yaxes(type="log")
    st.plotly_chart(bars, width="stretch", key="grafik_cubuk")
    if len(rows) == 1:
        st.info("Bu grupta tek yöntem var, karşılaştırılacak sonuç yok.")
    elif all_same:
        st.success("Tüm yöntemlerin sonucu aynı ✓")
    else:
        st.error("Yöntemlerin sonuçları farklı ✗")

# ---------- Ek deneyler ----------
st.subheader("Ek deneyler (n = 10.000)", anchor=False)
col1, col2, col3 = st.columns(3)
k_table = read_result("k_deneyi.csv")
if k_table is not None:
    col1.markdown("**Pencere boyutu k** (naive O(n·k), sliding O(n))")
    col1.plotly_chart(experiment_figure(k_table, "k", "k"), width="stretch", key="grafik_pencere_k")
k_trades_table = read_result("k_islem_deneyi.csv")
if k_trades_table is not None:
    col2.markdown("**İşlem sayısı k** (best_k_trades O(n·k))")
    col2.plotly_chart(experiment_figure(k_trades_table, "k", "k"), width="stretch", key="grafik_islem_k")
input_table = read_result("girdi_deneyi.csv")
if input_table is not None:
    col3.markdown("**Girdi tipi** (merge / quick sort)")
    input_figure = go.Figure()
    for name in ["merge_sort", "quick_sort"]:
        part = input_table[input_table["algoritma"] == name]
        input_figure.add_trace(go.Bar(x=part["girdi_tipi"], y=part["sure_ms"], name=name, marker_color=COLORS[name]))
    input_figure.update_layout(height=340, barmode="group", yaxis_title="süre (ms)", separators=PLOTLY_SEPARATORS,
                               margin={"l": 10, "r": 10, "t": 30, "b": 10})
    col3.plotly_chart(input_figure, width="stretch", key="grafik_girdi")
