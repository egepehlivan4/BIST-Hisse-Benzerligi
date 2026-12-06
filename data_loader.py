import math
import os

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")

# Projede kullanılan 25 BIST hissesi
TICKERS = [
    "AKBNK", "ARCLK", "ASELS", "BIMAS", "EKGYO", "ENKAI", "EREGL", "FROTO", "GARAN",
    "HALKB", "ISCTR", "KCHOL", "KRDMD", "PETKM", "PGSUS", "SAHOL", "SISE", "TAVHL",
    "TCELL", "THYAO", "TOASO", "TTKOM", "TUPRS", "VAKBN", "YKBNK",
]


# data/clean/NAME.csv dosyasını okur (tarih sütunu metin olarak kalsın).
def read_clean(name):
    return pd.read_csv(os.path.join(CLEAN_DIR, name + ".csv"), dtype={"Date": str})


# Bir hissenin temiz verisini okur. Dönüş: (dates, prices), ikisi de düz Python listesi.
# currency="USD" ise fiyat = hisse_fiyatı / USDTRY kuru (sadece ortak tarihler).
# Dolar bazlı fiyat, TL enflasyonunun etkisini azaltır.
def load_stock(ticker, currency="TL"):
    data = read_clean(ticker)

    if currency == "USD":
        rate = read_clean("USDTRY")
        data = pd.merge(data, rate, on="Date", how="inner", suffixes=("", "_kur"))
        data["Close"] = data["Close"] / data["Close_kur"]
    elif currency != "TL":
        raise ValueError("currency 'TL' veya 'USD' olmalı")

    dates = data["Date"].tolist()
    prices = data["Close"].tolist()
    return dates, prices


# İki hissenin sadece ORTAK tarihlerini alır. Dönüş: (dates, prices1, prices2).
# Kendall tau i. günde iki hissenin getirisini karşılaştırır; bu yüzden iki dizinin
# aynı indekste aynı güne ait olması şart. Bir hisse işlem görmediği günler (tavan/taban
# kilit, işlem durdurma, halka arz öncesi) inner join ile atılır.
def load_pair(ticker1, ticker2):
    data1 = read_clean(ticker1)
    data2 = read_clean(ticker2)

    merged = pd.merge(data1, data2, on="Date", how="inner", suffixes=("_1", "_2"))
    dates = merged["Date"].tolist()
    prices1 = merged["Close_1"].tolist()
    prices2 = merged["Close_2"].tolist()
    return dates, prices1, prices2


# Fiyat listesinden günlük log getiri listesi: r[i] = ln(prices[i+1] / prices[i]).
# Zaman: O(n)  Bellek: O(n)
def log_returns(prices):
    result = []
    for i in range(len(prices) - 1):
        # Log getiri için fiyatlar pozitif olmalı; temiz veride hep öyle, yine de açık hata verelim
        if prices[i] <= 0 or prices[i + 1] <= 0:
            raise ValueError("Fiyatlar pozitif olmalı (indeks " + str(i) + ")")
        result.append(math.log(prices[i + 1] / prices[i]))
    return result
