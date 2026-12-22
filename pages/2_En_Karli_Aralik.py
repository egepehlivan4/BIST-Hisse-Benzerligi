import math
import time

import pandas as pd
import streamlit as st

from analysis import MA_WINDOWS, slice_by_dates, same_trade, pad_front, best_trades_all
from data_loader import TICKERS
from k_transactions import best_k_trades
from max_subarray import best_trade
from searching import find_date_range
from sliding_window import moving_average_sliding
from ui_common import load_stock_cached, date_range_input, price_figure, add_trades, format_tr, rows_tr

METHOD_NAMES = {"brute": "Kaba kuvvet", "divide": "Böl ve yönet", "kadane": "Kadane", "dp_table": "DP tablosu"}

# Kaba kuvvet 50.000 günde ölçülen yaklaşık süre (results/benchmark/sure.csv): tahmin için
BRUTE_SECONDS_AT_50000 = 25.0

best_trades_all_cached = st.cache_data(best_trades_all)


# Seçili yöntemlerle best_trade'i çalıştırır ve süreyi ölçer. Dönüş: (tablo satırları, sonuç sözlüğü)
# Zaman: seçilen yöntemlerin toplamı (en kötü brute O(n²))  Bellek: O(n)
def run_methods(methods, prices, dates):
    rows = []
    results = {}
    for method in methods:
        start = time.perf_counter()
        result = best_trade(prices, dates, method)
        elapsed_ms = (time.perf_counter() - start) * 1000
        results[method] = result
        if result["karli"]:
            rows.append({"Yöntem": METHOD_NAMES[method], "Alım tarihi": result["alim_tarihi"],
                         "Alım fiyatı": format_tr(result["alim_fiyati"], 4), "Satım tarihi": result["satim_tarihi"],
                         "Satım fiyatı": format_tr(result["satim_fiyati"], 4),
                         "Getiri %": "%" + format_tr(result["getiri_orani"] * 100, 2),
                         "Süre (ms)": format_tr(elapsed_ms, 3)})
        else:
            rows.append({"Yöntem": METHOD_NAMES[method], "Alım tarihi": "–", "Alım fiyatı": "–",
                         "Satım tarihi": "–", "Satım fiyatı": "–", "Getiri %": "%0,00",
                         "Süre (ms)": format_tr(elapsed_ms, 3)})
    return rows, results


# Hareketli ortalamalar TÜM veriden hesaplanır, sonra aralık kesilir (aralık başında MA200 dolu gelsin).
# Zaman: O(N) (N = tüm gün sayısı)  Bellek: O(N)
def moving_averages(all_dates, all_prices, start, end):
    lines = {}
    for k in MA_WINDOWS:
        if len(all_prices) >= k:
            # sliding[0], ilk k günün ortalaması -> (k-1). güne ait
            full = pad_front(moving_average_sliding(all_prices, k), k - 1)
        else:
            full = pad_front([], len(all_prices))
        sliced_dates, lines["ma" + str(k)] = slice_by_dates(all_dates, full, start, end)
    return lines


st.title("💰 En Kârlı Alım-Satım Aralığı", anchor=False)
st.caption("Günlük log getirilerde max subarray: en büyük toplam = en yüksek getiri oranı (exp(toplam) − 1).")

# ---------- Seçimler ----------
ticker = st.sidebar.selectbox("Hisse", TICKERS, index=TICKERS.index("THYAO"))
currency = st.sidebar.radio("Para birimi", ["TL", "USD"], horizontal=True)
try:
    all_dates, all_prices = load_stock_cached(ticker, currency)
except FileNotFoundError:
    st.warning("Temiz veri bulunamadı (data/clean). Önce veri hattını çalıştırın.")
    st.stop()
start, end = date_range_input(st.sidebar, all_dates[0], all_dates[-1])
methods = st.sidebar.multiselect("Yöntem(ler)", list(METHOD_NAMES.keys()), default=list(METHOD_NAMES.keys()),
                                 format_func=METHOD_NAMES.get)

if start > end:
    st.warning("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
    st.stop()
if len(methods) == 0:
    st.warning("En az bir yöntem seçin.")
    st.stop()

# Binary search ile aralığı kes (analysis.slice_by_dates); indeksleri bilgi için ayrıca alıyoruz
start_index, end_index = find_date_range(all_dates, start, end)
dates, prices = slice_by_dates(all_dates, all_prices, start, end)
if len(prices) < 2:
    st.warning("Bu aralıkta en az 2 işlem günü yok. Tarih aralığını genişletin.")
    st.stop()
st.caption("Seçilen işlem günü: " + str(len(prices)) + " · binary search: başlangıç indeksi " + str(start_index)
           + " (" + dates[0] + "), bitiş indeksi " + str(end_index) + " (" + dates[-1] + ")")

if "brute" in methods and len(prices) > 1000:
    estimate = BRUTE_SECONDS_AT_50000 * (len(prices) / 50000) ** 2
    st.info("Kaba kuvvet O(n²): " + str(len(prices)) + " gün için yaklaşık " + format_tr(estimate, 2)
            + " sn sürer (50.000 günde ~25 sn).")

# ---------- Yöntem karşılaştırması ----------
rows, results = run_methods(methods, prices, dates)
st.subheader("Yöntemlerin sonucu", anchor=False)
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

first_result = results[methods[0]]
all_same = True
for method in methods:
    if not same_trade(first_result, results[method]):
        all_same = False
if all_same:
    st.success("Tüm yöntemler aynı getiriyi buldu ✓")
else:
    st.error("Yöntemler farklı getiri buldu ✗")

# ---------- Grafik ----------
ma_lines = moving_averages(all_dates, all_prices, start, end)
figure = price_figure(dates, prices, ma_lines, currency)
if first_result["karli"]:
    add_trades(figure, [(first_result["alim_tarihi"], first_result["alim_fiyati"], first_result["satim_tarihi"],
                         first_result["satim_fiyati"], first_result["getiri_orani"])])
else:
    st.info("Bu aralıkta kârlı işlem yok (fiyat sürekli düşmüş).")
st.plotly_chart(figure, width="stretch", key="grafik_tek_islem")

# ---------- En fazla k işlem ----------
st.subheader("En fazla k işlem", anchor=False)
k = st.slider("İşlem sayısı k", 1, 10, 3)
k_result = best_k_trades(prices, dates, k)
st.metric("Toplam getiri", "%" + format_tr(k_result["toplam_getiri_orani"] * 100, 2),
          help=str(k_result["islem_sayisi"]) + " işlem")

trade_rows = []
for t in range(k_result["islem_sayisi"]):
    trade = k_result["islemler"][t]
    trade_rows.append({"İşlem": t + 1, "Alım tarihi": trade[0], "Alım fiyatı": format_tr(trade[1], 4),
                       "Satım tarihi": trade[2], "Satım fiyatı": format_tr(trade[3], 4),
                       "Getiri %": "%" + format_tr(trade[4] * 100, 2)})
if len(trade_rows) > 0:
    st.dataframe(pd.DataFrame(trade_rows), hide_index=True, width="stretch")
else:
    st.info("Kârlı işlem yok.")

k_figure = price_figure(dates, prices, ma_lines, currency)
add_trades(k_figure, k_result["islemler"])
st.plotly_chart(k_figure, width="stretch", key="grafik_k_islem")

# k = 1 sonucu tek işlemli Kadane ile aynı olmalı
k1_rate = best_k_trades(prices, dates, 1)["toplam_getiri_orani"]
kadane = best_trade(prices, dates, "kadane")
kadane_rate = 0.0
if kadane["karli"]:
    kadane_rate = kadane["getiri_orani"]
if math.isclose(k1_rate, kadane_rate, rel_tol=1e-9, abs_tol=1e-12):
    st.success("k = 1 sonucu (%" + format_tr(k1_rate * 100, 2) + ") Kadane ile aynı ✓")
else:
    st.error("k = 1 sonucu Kadane'den farklı ✗: %" + format_tr(k1_rate * 100, 2) + " ve %"
             + format_tr(kadane_rate * 100, 2))

# ---------- Tüm hisseler ----------
st.subheader("Tüm hisseler", anchor=False)
st.caption("best_trades_all: her hisse için Kadane (brute ve divide ile kontrol), getiriye göre merge_sort_by_score "
           "ile sıralı. Arayüz sonucu sadece gösterir, results/ altına dosya yazmaz (save=False).")

# Tüm dönem seçiliyse analysis.py'deki gibi boş tarih (tüm veri)
all_start = start
all_end = end
if start == all_dates[0] and end == all_dates[-1]:
    all_start = ""
    all_end = ""
request = (all_start, all_end, currency)
if st.button("Hesapla"):
    with st.spinner("25 hisse hesaplanıyor..."):
        begin = time.perf_counter()
        st.session_state["tum_hisseler"] = (request, best_trades_all_cached(all_start, all_end, currency, save=False),
                                            time.perf_counter() - begin)

saved = st.session_state.get("tum_hisseler")
if saved is not None and saved[0] == request:
    st.caption("Süre: " + format_tr(saved[2], 2) + " sn (önbellekten geldiyse kısa)")
    st.dataframe(pd.DataFrame(rows_tr(saved[1], {"alim_fiyati": 4, "satim_fiyati": 4})), hide_index=True,
                 width="stretch")
else:
    st.info("Seçili tarih aralığı ve para birimi için tabloyu görmek üzere 'Hesapla'ya basın.")
