import datetime
import time

from analysis import best_trades_all, moving_average_report, similarity_all, slice_by_dates, period_label
from analysis import k_trades_report
from data_loader import TICKERS, load_stock
from max_subarray import best_trade

METHODS = ["brute", "divide", "kadane", "dp_table"]


# Metnin 'YYYY-MM-DD' biçiminde GERÇEK bir tarih olup olmadığını kontrol eder (ör. 2024-02-31 geçersiz).
def is_valid_date(text):
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


# Tarih sorar. Boş bırakılırsa "" döner (tüm veri kullanılır).
def ask_date(message):
    text = input(message + " (YYYY-MM-DD, boş = tüm veri): ").strip()
    if text != "" and not is_valid_date(text):
        raise ValueError("Tarih YYYY-MM-DD biçiminde olmalı: " + text)
    return text


# Hisse kodu sorar ve listede olup olmadığını kontrol eder.
def ask_ticker():
    ticker = input("Hisse kodu (ör. THYAO): ").strip().upper()
    if ticker not in TICKERS:
        raise ValueError("Bilinmeyen hisse: " + ticker)
    return ticker


# Para birimi sorar. Boş bırakılırsa TL.
def ask_currency():
    currency = input("Para birimi (TL/USD, boş = TL): ").strip().upper()
    if currency == "":
        currency = "TL"
    if currency != "TL" and currency != "USD":
        raise ValueError("Para birimi TL veya USD olmalı")
    return currency


# Tek bir best_trade sonucunu ekrana yazar.
def print_trade(method, result, seconds):
    if result["karli"]:
        print("  ", method, ": alım", result["alim_tarihi"], format(result["alim_fiyati"], ".4f"),
              "| satım", result["satim_tarihi"], format(result["satim_fiyati"], ".4f"),
              "| getiri", format(result["getiri_orani"] * 100, ".2f") + "%",
              "|", result["gun_sayisi"], "işlem günü",
              "| süre", format(seconds * 1000, ".2f"), "ms")
    else:
        print("  ", method, ":", result["mesaj"], "| süre", format(seconds * 1000, ".2f"), "ms")


# 1) Tek hisse için en kârlı alım-satım aralığı.
def option_single_trade():
    ticker = ask_ticker()
    start = ask_date("Başlangıç tarihi")
    end = ask_date("Bitiş tarihi")
    currency = ask_currency()
    method = input("Yöntem (brute/divide/kadane/dp_table/hepsi): ").strip().lower()
    if method != "hepsi" and method not in METHODS:
        raise ValueError("Yöntem brute, divide, kadane, dp_table veya hepsi olmalı")

    dates, prices = load_stock(ticker, currency)
    dates, prices = slice_by_dates(dates, prices, start, end)
    if len(prices) < 2:
        raise ValueError("Bu aralıkta yeterli veri yok")

    print()
    print(ticker, currency, dates[0], "-", dates[-1], "(", len(prices), "gün )")
    if method == "hepsi":
        chosen = METHODS
    else:
        chosen = [method]
    for name in chosen:
        begin = time.perf_counter()
        result = best_trade(prices, dates, name)
        seconds = time.perf_counter() - begin
        print_trade(name, result, seconds)


# Sıralı sonuç satırlarının ilk count tanesini ekrana yazar.
def print_trade_rows(rows, count):
    for k in range(min(count, len(rows))):
        row = rows[k]
        print("  ", k + 1, row["hisse"], row["alim_tarihi"], "->", row["satim_tarihi"],
              " getiri %", row["getiri_yuzde"], " ayni_sonuc:", row["ayni_sonuc"])


# False içeren ayni_sonuc satırlarını sayar.
def count_mismatches(rows):
    count = 0
    for row in rows:
        if not row["ayni_sonuc"]:
            count = count + 1
    return count


# 2) Tüm hisseler için en kârlı aralıklar.
def option_all_trades():
    start = ask_date("Başlangıç tarihi")
    end = ask_date("Bitiş tarihi")
    currency = ask_currency()
    print("Hesaplanıyor (kontrol için brute da çalıştığından biraz sürebilir)...")
    rows = best_trades_all(start, end, currency)
    print_trade_rows(rows, len(rows))
    print("ayni_sonuc = False olan hisse sayısı:", count_mismatches(rows))


# 3) Tek hisse için hareketli ortalama ve dönemsel getiri.
def option_moving_average():
    ticker = ask_ticker()
    start = ask_date("Başlangıç tarihi")
    end = ask_date("Bitiş tarihi")
    currency = ask_currency()
    table, all_ok = moving_average_report(ticker, start, end, currency)
    print("Kaydedildi: results/hareketli_ortalama/hareketli_ortalama_" + ticker + "_" + currency + "_"
          + period_label(start, end) + ".csv")
    print("Son gün:", table["tarih"][-1], "fiyat", format(table["fiyat"][-1], ".4f"))
    print("Kontrol - naive/sliding aynı:", "GEÇTİ" if all_ok else "KALDI")


# 4) Hisse benzerlik analizi.
def option_similarity():
    start = ask_date("Başlangıç tarihi")
    end = ask_date("Bitiş tarihi")
    print("Hesaplanıyor (300 çift)...")
    similarity_all(start, end)


# 5) Verilen dönem ve para birimi için tüm analizleri çalıştırıp kaydeder.
def run_all(start, end, currency):
    print()
    print("=== Tüm analizler:", period_label(start, end), currency, "===")

    print()
    print("--- En kârlı aralıklar ---")
    rows = best_trades_all(start, end, currency)
    print_trade_rows(rows, 5)
    print("ayni_sonuc = False olan hisse sayısı:", count_mismatches(rows))

    print()
    print("--- Hareketli ortalama ve dönemsel getiri (", len(TICKERS), "hisse ) ---")
    ma_ok = True
    for ticker in TICKERS:
        table, all_ok = moving_average_report(ticker, start, end, currency)
        if not all_ok:
            ma_ok = False
    print("Kaydedildi: results/hareketli_ortalama/")
    print("Kontrol - naive/sliding aynı (tüm hisseler):", "GEÇTİ" if ma_ok else "KALDI")

    print()
    print("--- Benzerlik (TL getiriler) ---")
    similarity_all(start, end)


# 6) En fazla k işlemle en kârlı strateji (dinamik programlama).
def option_k_trades():
    ticker = ask_ticker()
    start = ask_date("Başlangıç tarihi")
    end = ask_date("Bitiş tarihi")
    currency = ask_currency()
    text = input("En fazla işlem sayısı k (ör. 3): ").strip()
    if not text.isdigit():
        raise ValueError("k pozitif bir tam sayı olmalı")
    k = int(text)

    # k, 1 ile gün sayısının yarısı arasında olmalı (bir işlem en az 2 gün sürer)
    dates, prices = load_stock(ticker, currency)
    dates, prices = slice_by_dates(dates, prices, start, end)
    max_k = len(prices) // 2
    if k < 1 or k > max_k:
        print("Uyarı: k, 1 ile", max_k, "arasında olmalı (aralıkta", len(prices), "gün var). Hesaplama yapılmadı.")
        return

    # save=False: sonuç sadece ekrana yazılır, results/ altındaki CSV değişmez
    results = k_trades_report(ticker, start, end, currency, [k], save=False)
    result = results[0]
    print()
    print(ticker, currency, "en fazla", k, "işlem: toplam getiri",
          format(result["toplam_getiri_orani"] * 100, ".2f") + "%", "|", result["islem_sayisi"], "işlem")
    for t in range(result["islem_sayisi"]):
        trade = result["islemler"][t]
        print("  ", t + 1, ": alım", trade[0], format(trade[1], ".4f"), "| satım", trade[2], format(trade[3], ".4f"),
              "| getiri", format(trade[4] * 100, ".2f") + "%")


def option_run_all():
    start = ask_date("Başlangıç tarihi")
    end = ask_date("Bitiş tarihi")
    currency = ask_currency()
    run_all(start, end, currency)


def print_menu():
    print()
    print("===== BIST Algoritma Analizi =====")
    print("1) En kârlı alım-satım aralığı (tek hisse)")
    print("2) Tüm hisseler için en kârlı aralıklar")
    print("3) Hareketli ortalama ve dönemsel getiri (tek hisse)")
    print("4) Hisse benzerlik analizi")
    print("5) Tüm analizleri çalıştır ve kaydet")
    print("6) En fazla k işlemle en kârlı strateji")
    print("0) Çıkış")


def main():
    while True:
        print_menu()
        try:
            choice = input("Seçiminiz: ").strip()
            if choice == "0":
                print("Çıkılıyor.")
                break
            elif choice == "1":
                option_single_trade()
            elif choice == "2":
                option_all_trades()
            elif choice == "3":
                option_moving_average()
            elif choice == "4":
                option_similarity()
            elif choice == "5":
                option_run_all()
            elif choice == "6":
                option_k_trades()
            else:
                print("Geçersiz seçim, 0-6 arası bir sayı girin.")
        except EOFError:
            # Girdi akışı kapandı (ör. Ctrl+D): döngüden çık
            print()
            break
        except ValueError as error:
            print("Hatalı girdi:", error)
        except Exception as error:
            # Program çökmesin: hatayı yaz ve menüye dön
            print("Beklenmeyen hata:", type(error).__name__, error)


if __name__ == "__main__":
    main()
