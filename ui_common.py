import datetime
import math

import plotly.graph_objects as go
import streamlit as st

from data_loader import load_stock, load_pair
from plots import PRICE_COLORS

# Web arayüzü sayfalarının ortak yardımcıları (veri okuma önbelleği, tarih seçimi, fiyat grafiği).

# Plotly sayı biçimi: ondalık ayırıcı virgül, binlik ayırıcı nokta (Türkçe)
PLOTLY_SEPARATORS = ",."

# CSV okuma her etkileşimde tekrar etmesin diye önbellekli sürümler
load_stock_cached = st.cache_data(load_stock)
load_pair_cached = st.cache_data(load_pair)


# Sayıyı Türkçe biçimde yazar: 1023.16 -> "1.023,16" (decimals: ondalık basamak sayısı).
# Zaman: O(basamak sayısı)  Bellek: O(basamak sayısı)
def format_tr(value, decimals=2):
    text = format(value, ",." + str(decimals) + "f")
    # İngilizce biçimde binlik "," ondalık "."; ikisinin yerini değiştir
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


# Tablo satırlarındaki ondalık sayıları Türkçe metne çevirir (tamsayı, metin ve boş değerler aynen kalır).
# decimals: {sütun adı: basamak}; listede olmayan sütunlar 2 basamak.
# Zaman: O(satır × sütun)  Bellek: O(satır × sütun)
def rows_tr(rows, decimals):
    result = []
    for row in rows:
        new_row = {}
        for key in row:
            value = row[key]
            if isinstance(value, float) and math.isnan(value):
                # NaN: CSV'de boş hücre
                new_row[key] = ""
            elif isinstance(value, float):
                new_row[key] = format_tr(value, decimals.get(key, 2))
            else:
                new_row[key] = value
        result.append(new_row)
    return result


# Başlangıç / bitiş tarihi seçimi; varsayılan verinin tüm dönemi. Dönüş: ('YYYY-MM-DD', 'YYYY-MM-DD').
# Zaman: O(1)  Bellek: O(1)
def date_range_input(container, first_date, last_date):
    first = datetime.date.fromisoformat(first_date)
    last = datetime.date.fromisoformat(last_date)
    start = container.date_input("Başlangıç tarihi", first, min_value=first, max_value=last)
    end = container.date_input("Bitiş tarihi", last, min_value=first, max_value=last)
    return str(start), str(end)


# Fiyat ve hareketli ortalama çizgileri. ma_lines: {"ma20": [değer veya None, ...], ...}
# Zaman: O(n)  Bellek: O(n)
def price_figure(dates, prices, ma_lines, currency):
    figure = go.Figure()
    figure.add_trace(go.Scatter(x=dates, y=prices, name="Fiyat", line={"color": PRICE_COLORS["fiyat"], "width": 1.4}))
    for name in ma_lines:
        figure.add_trace(go.Scatter(x=dates, y=ma_lines[name], name=name.upper(),
                                    line={"color": PRICE_COLORS[name], "width": 1.1}))
    figure.update_layout(height=460, margin={"l": 10, "r": 10, "t": 30, "b": 10}, hovermode="x unified",
                         separators=PLOTLY_SEPARATORS,
                         yaxis_title="Fiyat (" + currency + ")", legend={"orientation": "h", "y": 1.08})
    return figure


# İşlemleri grafiğe ekler: alım-satım aralığı gölgeli, alım yeşil üçgen, satım kırmızı üçgen.
# trades: [(alim_tarihi, alim_fiyati, satim_tarihi, satim_fiyati, getiri), ...] (best_k_trades biçimi)
# Zaman: O(işlem sayısı)  Bellek: O(işlem sayısı)
def add_trades(figure, trades):
    buy_dates = []
    buy_prices = []
    sell_dates = []
    sell_prices = []
    for trade in trades:
        figure.add_vrect(x0=trade[0], x1=trade[2], fillcolor=PRICE_COLORS["aralik"], opacity=0.6,
                         layer="below", line_width=0)
        buy_dates.append(trade[0])
        buy_prices.append(trade[1])
        sell_dates.append(trade[2])
        sell_prices.append(trade[3])
    figure.add_trace(go.Scatter(x=buy_dates, y=buy_prices, mode="markers", name="Alım",
                                marker={"symbol": "triangle-up", "size": 13, "color": PRICE_COLORS["alim"]}))
    figure.add_trace(go.Scatter(x=sell_dates, y=sell_prices, mode="markers", name="Satım",
                                marker={"symbol": "triangle-down", "size": 13, "color": PRICE_COLORS["satim"]}))
