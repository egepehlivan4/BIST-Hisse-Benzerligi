import os

import pandas as pd

from sorting import merge_sort

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")
RESULTS_DIR = os.path.join(BASE_DIR, "results")

# BIST'te günlük fiyat limiti ±%10; bundan çok büyük hareketler veri hatası olabilir
SUSPICIOUS_LIMIT = 0.25


# Bir hissenin ham verisini temizler ve temiz DataFrame'i döndürür.
def clean_stock(path, ticker):
    data = pd.read_csv(path, dtype={"Date": str})

    # 2010-01-01'de borsa kapalıydı (yılbaşı) ama Yahoo bu gün için sahte bir satır veriyor.
    # İlk gerçek işlem günü 2010-01-04; öncesini siliyoruz. ('YYYY-MM-DD' string karşılaştırması doğru çalışır)
    data = data[data["Date"] >= "2010-01-04"]

    # PGSUS: Yahoo verisinde 2013-04-26'dan (halka arz günü) sonra 2013-07-23'e kadar satır yok.
    # Bu 3 aylık boşluk tek adımda +%53'lük sahte bir "günlük" getiri gibi görünüp en kârlı aralık ve
    # Kendall sonuçlarını bozacağı için PGSUS'ta 2013-07-24'ten önceki satırları siliyoruz.
    if ticker == "PGSUS":
        data = data[data["Date"] >= "2013-07-24"]

    # Boş satırları ve 0 / negatif fiyatları sil
    data = data.dropna()
    data = data[data["Close"] > 0]

    # Not: sort_values ve drop_duplicates burada sadece VERİ TEMİZLİĞİ için kullanılıyor,
    # projenin algoritmaları (sıralama, arama vb.) kendi yazdığımız fonksiyonlarla yapılıyor.
    data = data.sort_values("Date")
    data = data.drop_duplicates(subset="Date", keep="last")
    data = data.reset_index(drop=True)
    return data


# Günlük getirisi ±%25'i aşan günleri bulur (SİLMEZ, sadece listeler).
# Dönüş: [(tarih, önceki_fiyat, fiyat, getiri), ...]
def find_suspicious_days(dates, prices):
    suspicious = []
    for i in range(1, len(prices)):
        daily_return = prices[i] / prices[i - 1] - 1
        if daily_return > SUSPICIOUS_LIMIT or daily_return < -SUSPICIOUS_LIMIT:
            suspicious.append((dates[i], prices[i - 1], prices[i], daily_return))
    return suspicious


def main():
    os.makedirs(CLEAN_DIR, exist_ok=True)
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # Dosya adlarını kendi merge_sort'umuzla alfabetik sıralıyoruz
    file_names = merge_sort(os.listdir(RAW_DIR))

    report_lines = ["Günlük getirisi ±%25'i aşan günler (silinmedi, sadece listelendi)", ""]
    summary_rows = []
    total_suspicious = 0

    for file_name in file_names:
        if not file_name.endswith(".csv"):
            continue
        ticker = file_name[:-4]

        data = clean_stock(os.path.join(RAW_DIR, file_name), ticker)
        data.to_csv(os.path.join(CLEAN_DIR, file_name), index=False)

        dates = data["Date"].tolist()
        prices = data["Close"].tolist()

        suspicious = find_suspicious_days(dates, prices)
        total_suspicious = total_suspicious + len(suspicious)
        for day in suspicious:
            line = ticker + "  " + day[0] + "  önceki=" + format(day[1], ".4f")
            line = line + "  fiyat=" + format(day[2], ".4f") + "  getiri=" + format(day[3] * 100, ".2f") + "%"
            report_lines.append(line)

        summary_rows.append({
            "hisse": ticker,
            "kayit_sayisi": len(data),
            "ilk_tarih": dates[0],
            "son_tarih": dates[-1],
        })
        print(ticker, ":", len(data), "kayıt,", len(suspicious), "şüpheli gün")

    report_lines.append("")
    report_lines.append("Toplam şüpheli gün: " + str(total_suspicious))

    with open(os.path.join(RESULTS_DIR, "veri_kontrol.txt"), "w", encoding="utf-8") as report_file:
        report_file.write("\n".join(report_lines) + "\n")

    pd.DataFrame(summary_rows).to_csv(os.path.join(RESULTS_DIR, "veri_ozet.csv"), index=False)
    print()
    print("Toplam şüpheli gün:", total_suspicious)


if __name__ == "__main__":
    main()
