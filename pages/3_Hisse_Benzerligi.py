import os
import time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analysis import RESULTS_DIR, slice_by_dates, average_similarity, similarity_all
from data_loader import TICKERS, log_returns
from inversions import kendall_tau, kendall_tau_naive, y_sorted_by_x, count_inversions_merge, tau_from_inversions
from plots import HEATMAP_STEPS
from ui_common import load_pair_cached, date_range_input, format_tr, rows_tr, PLOTLY_SEPARATORS

# Isı haritası dönemleri: ekrandaki ad -> analysis.period_label ile yazılmış dosya etiketi ve tarihler
PERIODS = {
    "Tüm dönem": ["ilk_son", "", ""],
    "2024-2026": ["2024-01-01_2026-12-04", "2024-01-01", "2026-12-04"],
}
EXAMPLE_SIZE = 15

similarity_all_cached = st.cache_data(similarity_all)


# Fonksiyonu çalıştırır, (sonuç, süre_ms) döndürür.
# Zaman: çağrılan fonksiyonun karmaşıklığı  Bellek: O(1) ek
def timed(function, x, y):
    start = time.perf_counter()
    result = function(x, y)
    return result, (time.perf_counter() - start) * 1000


# Kısa bir listedeki ters çiftleri (i < j ve values[i] > values[j]) iç içe döngüyle bulur.
# Zaman: O(n²)  Bellek: O(ters çift sayısı)
def inversion_pairs(values):
    pairs = []
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[i] > values[j]:
                pairs.append((i, j))
    return pairs


# results/benzerlik_ciftleri_{etiket}.csv'den 25x25 matris ve hisse sırası (ortalama benzerliğe göre, büyükten küçüğe).
# Zaman: O(H² + Ç) (H = hisse, Ç = çift)  Bellek: O(H²)
def similarity_matrix(pair_rows):
    matrix = {}
    for ticker in TICKERS:
        matrix[ticker] = {ticker: 1.0}
    for row in pair_rows:
        matrix[row["hisse1"]][row["hisse2"]] = row["benzerlik"]
        matrix[row["hisse2"]][row["hisse1"]] = row["benzerlik"]

    # average_similarity merge_sort_by_score ile küçükten büyüğe sıralar; ısı haritası için ters çeviriyoruz
    ascending = average_similarity(pair_rows)
    order = []
    for k in range(len(ascending) - 1, -1, -1):
        order.append(ascending[k]["hisse"])

    values = []
    for row_ticker in order:
        row = []
        for column_ticker in order:
            row.append(matrix[row_ticker].get(column_ticker))
        values.append(row)
    return order, values, ascending


st.title("🔗 Hisse Benzerliği (Kendall tau)", anchor=False)
st.caption("İki hissenin günlük getirileri aynı yönde mi sıralanıyor? Uyumsuz çift sayısı = x'e göre sıralanmış "
           "y dizisindeki ters çift sayısı (D). tau = 1 − 4D / (n(n−1)), benzerlik = (tau + 1) / 2.")

# ---------- İki hisse ----------
col1, col2 = st.sidebar.columns(2)
ticker1 = col1.selectbox("1. hisse", TICKERS, index=TICKERS.index("AKBNK"))
ticker2 = col2.selectbox("2. hisse", TICKERS, index=TICKERS.index("GARAN"))
if ticker1 == ticker2:
    st.warning("İki farklı hisse seçin.")
    st.stop()
try:
    dates, prices1, prices2 = load_pair_cached(ticker1, ticker2)
except FileNotFoundError:
    st.warning("Temiz veri bulunamadı (data/clean). Önce veri hattını çalıştırın.")
    st.stop()
start, end = date_range_input(st.sidebar, dates[0], dates[-1])
if start > end:
    st.warning("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
    st.stop()

common_dates, prices1 = slice_by_dates(dates, prices1, start, end)
common_dates, prices2 = slice_by_dates(dates, prices2, start, end)
if len(common_dates) < 3:
    st.warning("Bu aralıkta en az 3 ortak işlem günü yok. Tarih aralığını genişletin.")
    st.stop()

returns1 = log_returns(prices1)
returns2 = log_returns(prices2)
n = len(returns1)
y_values = y_sorted_by_x(returns1, returns2)
inversions = count_inversions_merge(y_values)[1]

tau_merge, merge_ms = timed(kendall_tau, returns1, returns2)
tau_naive, naive_ms = timed(kendall_tau_naive, returns1, returns2)
# Naive satırındaki D, naive yöntemin tau'sundan geri hesaplanır: tau = 1 - 4D / (n(n-1))
naive_inversions = round((1 - tau_naive) * n * (n - 1) / 4)

st.subheader(ticker1 + " – " + ticker2, anchor=False)
st.caption(str(len(common_dates)) + " ortak işlem günü, " + str(n) + " günlük log getiri")
table = pd.DataFrame([
    {"Yöntem": "kendall_tau (merge, O(n log n))", "Ters çift D": format_tr(inversions, 0),
     "tau": format_tr(tau_merge, 6), "Benzerlik": format_tr((tau_merge + 1) / 2, 6),
     "Süre (ms)": format_tr(merge_ms, 2)},
    {"Yöntem": "kendall_tau_naive (O(n²))", "Ters çift D": format_tr(naive_inversions, 0),
     "tau": format_tr(tau_naive, 6), "Benzerlik": format_tr((tau_naive + 1) / 2, 6),
     "Süre (ms)": format_tr(naive_ms, 2)},
])
st.dataframe(table, hide_index=True, width="stretch")
st.caption("Naive satırındaki D, naive yöntemin tau'sundan geri hesaplanır: D = (1 − tau)·n(n−1)/4.")
if tau_merge == tau_naive and naive_inversions == inversions and tau_merge == tau_from_inversions(inversions, n):
    st.success("İki yöntem aynı ✓ (merge " + format_tr(naive_ms / max(merge_ms, 1e-9), 1) + " kat hızlı)")
else:
    st.error("İki yöntem farklı sonuç verdi ✗")

# ---------- Küçük örnek ----------
with st.expander("Ters çift nedir? İlk " + str(EXAMPLE_SIZE) + " eleman üzerinde örnek", expanded=False):
    example = y_values[:EXAMPLE_SIZE]
    st.write(ticker1 + " getirisine göre sıralanmış günlerde " + ticker2 + " getirileri (%):")
    example_row = {}
    for i in range(len(example)):
        example_row[str(i)] = format_tr(example[i] * 100, 2)
    st.dataframe(pd.DataFrame([example_row]), hide_index=True)
    pairs = inversion_pairs(example)
    st.write("Bu " + str(len(example)) + " eleman içinde " + str(len(pairs)) + " ters çift var.")
    if len(pairs) > 0:
        i = pairs[0][0]
        j = pairs[0][1]
        st.write("Örnek: indeks " + str(i) + " < " + str(j) + " ama " + format_tr(example[i] * 100, 2) + " > "
                 + format_tr(example[j] * 100, 2) + ". " + ticker1 + " daha yüksek getiri yaptığı günde "
                 + ticker2 + " daha düşük getiri yapmış: uyumsuz çift.")
    st.page_link("pages/1_Algoritma_Laboratuvari.py", label="Adım adım görmek için Algoritma Laboratuvarı", icon="🔬")

# ---------- Isı haritası ----------
st.subheader("25 hissenin benzerlik matrisi", anchor=False)
period = st.radio("Dönem", list(PERIODS.keys()), horizontal=True)
label = PERIODS[period][0]

if st.button("Tümünü yeniden hesapla (" + period + ")"):
    with st.spinner("300 çift hesaplanıyor..."):
        begin = time.perf_counter()
        recomputed = similarity_all_cached(PERIODS[period][1], PERIODS[period][2], save=False)
        elapsed = time.perf_counter() - begin
    st.session_state["benzerlik_" + label] = recomputed
    st.success("similarity_all (merge) " + format_tr(elapsed, 2) + " sn sürdü (önbellekten geldiyse kısa). "
               "naive kontrolü: " + ("GEÇTİ" if recomputed["naive_ok"] else "KALDI") + ", merge/quick sıra: "
               + ("GEÇTİ" if recomputed["sort_ok"] else "KALDI") + ". Aşağıdaki tablolar yeni hesaptan "
               "(results/ altına dosya yazılmadı).")

# Yeniden hesaplandıysa onun sonucu, yoksa results/ altındaki CSV kullanılır
recomputed = st.session_state.get("benzerlik_" + label)
pairs_path = os.path.join(RESULTS_DIR, "benzerlik_ciftleri_" + label + ".csv")
if recomputed is not None:
    pair_rows = recomputed["pairs"]
elif os.path.exists(pairs_path):
    pair_rows = pd.read_csv(pairs_path).to_dict("records")
else:
    st.warning("results/benzerlik_ciftleri_" + label + ".csv yok. 'Tümünü yeniden hesapla' ile hesaplayın.")
    st.stop()
order, values, ascending = similarity_matrix(pair_rows)
# Renk skalası en düşük çift benzerliğinden 1'e (plots.py'deki ısı haritasıyla aynı)
lowest = 1.0
for row in pair_rows:
    lowest = min(lowest, row["benzerlik"])

heatmap = go.Figure(go.Heatmap(z=values, x=order, y=order, zmin=lowest, zmax=1.0,
                               colorscale=HEATMAP_STEPS, colorbar={"title": {"text": "benzerlik", "side": "right"}},
                               hovertemplate="%{y} – %{x}: %{z:.3f}<extra></extra>"))
# x eksenindeki adlar -45° döndürülür (alt marj büyük); kareler kare kalsın diye y ekseni x'e bağlı
heatmap.update_layout(height=760, margin={"l": 10, "r": 10, "t": 10, "b": 90}, separators=PLOTLY_SEPARATORS,
                      xaxis={"tickangle": -45},
                      yaxis={"autorange": "reversed", "scaleanchor": "x", "scaleratio": 1})
# Araç çubuğu gizli: renk çubuğu başlığıyla çakışmasın
st.plotly_chart(heatmap, width="stretch", config={"displayModeBar": False})
st.caption("Hisseler ortalama benzerliğe göre (merge_sort_by_score) büyükten küçüğe sıralı. Köşegen = 1.")

# ---------- Tablolar ----------
# Çiftler similarity_all'da merge_sort_by_score ile büyükten küçüğe sıralandı (CSV de bu sırada)
top_rows = pair_rows[:10]
bottom_rows = []
for k in range(len(pair_rows) - 1, max(-1, len(pair_rows) - 11), -1):
    bottom_rows.append(pair_rows[k])

col1, col2 = st.columns(2)
col1.markdown("**En çok benzeyen 10 çift**")
col1.dataframe(pd.DataFrame(rows_tr(top_rows, {"tau": 4, "benzerlik": 4})), hide_index=True, width="stretch")
col2.markdown("**En az benzeyen 10 çift**")
col2.dataframe(pd.DataFrame(rows_tr(bottom_rows, {"tau": 4, "benzerlik": 4})), hide_index=True,
               width="stretch")
st.markdown("**En bağımsız 5 hisse** (en düşük ortalama benzerlik, çeşitlendirme için aday)")
st.dataframe(pd.DataFrame(rows_tr(ascending[:5], {"ortalama_benzerlik": 4})), hide_index=True)
