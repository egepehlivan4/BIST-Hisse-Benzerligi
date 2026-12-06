import os

import yfinance as yf

from data_loader import TICKERS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")

START_DATE = "2010-01-01"


# Yahoo sembolündeki (ör. "THYAO.IS", "USDTRY=X") günlük kapanışları indirip
# data/raw/NAME.csv olarak kaydeder. Başarılıysa True, değilse False döndürür.
def download_series(symbol, name):
    # auto_adjust=True: BIST'te bedelsiz sermaye artırımı ve bölünme çok sık.
    # Düzeltilmemiş fiyatlarda sahte %50 düşüşler görünür ve en kârlı aralık sonucunu bozar.
    data = yf.Ticker(symbol).history(start=START_DATE, auto_adjust=True)
    if len(data) == 0:
        print(name, ": veri gelmedi")
        return False

    # Sadece Date ve Close kalsın, tarih 'YYYY-MM-DD' formatında olsun
    data = data[["Close"]].copy()
    data["Date"] = data.index.strftime("%Y-%m-%d")
    data = data[["Date", "Close"]]

    data.to_csv(os.path.join(RAW_DIR, name + ".csv"), index=False)
    print(name, ":", len(data), "kayıt indirildi")
    return True


def main():
    os.makedirs(RAW_DIR, exist_ok=True)

    # İndirilecek seriler: [Yahoo sembolü, dosya adı]. 25 hisse + dolar bazlı fiyat için USD/TRY kuru
    # (clean_data.py kuru da hisselerle aynı şekilde temizler).
    series = []
    for ticker in TICKERS:
        series.append([ticker + ".IS", ticker])
    series.append(["USDTRY=X", "USDTRY"])

    failed = []
    for item in series:
        # Bir seri inmezse programı durdurma, hatayı yaz ve devam et
        try:
            if not download_series(item[0], item[1]):
                failed.append(item[1])
        except Exception as error:
            print(item[1], ": HATA ->", error)
            failed.append(item[1])

    print()
    print("İnen seri sayısı:", len(series) - len(failed), "/", len(series))
    if len(failed) > 0:
        print("İnmeyenler:", failed)


if __name__ == "__main__":
    main()
