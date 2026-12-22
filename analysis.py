import math
import os

import pandas as pd

from data_loader import TICKERS, load_stock, load_pair, log_returns
from max_subarray import best_trade
from k_transactions import best_k_trades
from sliding_window import moving_average_naive, moving_average_sliding
from sliding_window import period_return_naive, period_return_sliding
from inversions import kendall_tau, similarity_score, y_sorted_by_x
from inversions import count_inversions_naive, count_inversions_merge
from sorting import merge_sort_by_score, quick_sort_by_score
from searching import find_date_range

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
MA_DIR = os.path.join(RESULTS_DIR, "hareketli_ortalama")

MA_WINDOWS = [20, 50, 200]
RETURN_WINDOWS = [5, 20, 60]

# Naive inversion sayımı O(n²): ~4000 gün için çift başına ~8 milyon karşılaştırma.
# 300 çiftin hepsinde yapmak çok yavaş olur; doğruluğu göstermek için ilk 10 çift yeterli.
NAIVE_CHECK_COUNT = 10


# Dosya adı için dönem etiketi: boş tarih "ilk" / "son" olarak yazılır.
# Zaman: O(1)  Bellek: O(1)
def period_label(start, end):
    if start == "":
        start = "ilk"
    if end == "":
        end = "son"
    return start + "_" + end


# Binary search ile [start, end] tarih aralığını bulur, dates ve values listelerini dilimler.
# Boş start/end tüm veriyi seçer. Aralıkta veri yoksa iki boş liste döndürür.
# Zaman: O(log n + m) (m = aralıktaki gün sayısı)  Bellek: O(m)
def slice_by_dates(dates, values, start, end):
    # Boş tarih: 'YYYY-MM-DD' sırasında her tarihten küçük / büyük bir değer kullan
    if start == "":
        start = "0000-01-01"
    if end == "":
        end = "9999-12-31"

    start_index, end_index = find_date_range(dates, start, end)
    if start_index == -1:
        return [], []
    return dates[start_index:end_index + 1], values[start_index:end_index + 1]


# İki best_trade sonucunun aynı getiriyi bulup bulmadığını kontrol eder.
# Tarihleri değil getiriyi karşılaştırıyoruz: aralığın kenarında fiyatın değişmediği bir gün (log getiri = 0)
# varsa, aynı getiriyi veren birden fazla doğru aralık olur ve yöntemler farklı birini seçebilir.
# (Örnek: TTKOM 2024-01-02 ve 2024-01-03 kapanışı aynı; iki alım günü de +%192.07 verir.)
# Zaman: O(1)  Bellek: O(1)
def same_trade(first, second):
    if first["karli"] != second["karli"]:
        return False
    if not first["karli"]:
        return True
    return math.isclose(first["getiri_orani"], second["getiri_orani"], rel_tol=1e-9)


# İki sayı listesinin eleman eleman (küçük kayan nokta farkıyla) eşit olup olmadığını kontrol eder.
# Zaman: O(n)  Bellek: O(1)
def lists_close(first, second):
    if len(first) != len(second):
        return False
    for i in range(len(first)):
        if not math.isclose(first[i], second[i], rel_tol=1e-9, abs_tol=1e-9):
            return False
    return True


# Listenin başına count tane None ekler (pencere dolmayan günler CSV'de boş kalsın diye).
# Zaman: O(n)  Bellek: O(n)
def pad_front(values, count):
    result = []
    for i in range(count):
        result.append(None)
    for value in values:
        result.append(value)
    return result


# Her hisse için en kârlı alım-satım aralığı (kadane), brute ve divide ile kontrol.
# Sonuçlar getiriye göre büyükten küçüğe sıralanır; save=True ise CSV'ye de yazılır
# (web arayüzü save=False ile çağırır, results/ değişmez).
# Zaman: O(H·n²) (kontrol için brute çalıştığı için; H = hisse sayısı)  Bellek: O(n)
def best_trades_all(start, end, currency, save=True):
    items = []
    for ticker in TICKERS:
        dates, prices = load_stock(ticker, currency)
        dates, prices = slice_by_dates(dates, prices, start, end)
        if len(prices) < 2:
            print(ticker, ": bu aralıkta yeterli veri yok, atlandı")
            continue

        kadane = best_trade(prices, dates, "kadane")
        brute = best_trade(prices, dates, "brute")
        divide = best_trade(prices, dates, "divide")
        same = same_trade(kadane, brute) and same_trade(kadane, divide)

        if kadane["karli"]:
            row = {
                "hisse": ticker,
                "alim_tarihi": kadane["alim_tarihi"],
                "alim_fiyati": round(kadane["alim_fiyati"], 4),
                "satim_tarihi": kadane["satim_tarihi"],
                "satim_fiyati": round(kadane["satim_fiyati"], 4),
                "getiri_yuzde": round(kadane["getiri_orani"] * 100, 2),
                "gun_sayisi": kadane["gun_sayisi"],
                "ayni_sonuc": same,
            }
        else:
            # Kârlı işlem yoksa getiri 0, tarih ve fiyatlar boş
            row = {
                "hisse": ticker,
                "alim_tarihi": "",
                "alim_fiyati": None,
                "satim_tarihi": "",
                "satim_fiyati": None,
                "getiri_yuzde": 0.0,
                "gun_sayisi": 0,
                "ayni_sonuc": same,
            }
        # merge_sort_by_score (ad, skor) bekler; ad yerine satırın kendisini koyuyoruz
        items.append((row, row["getiri_yuzde"]))

    sorted_items = merge_sort_by_score(items)
    rows = []
    for item in sorted_items:
        rows.append(item[0])

    if save:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        file_name = "en_karli_araliklar_" + currency + "_" + period_label(start, end) + ".csv"
        pd.DataFrame(rows).to_csv(os.path.join(RESULTS_DIR, file_name), index=False)
        print("Kaydedildi: results/" + file_name)
    return rows


# Tek hisse için her k değerinde "en fazla k işlem" stratejisi: toplam getiri ve işlemler.
# Her işlem bir satır; kârlı işlem yoksa o k için işlem bilgisi boş tek satır yazılır.
# Dosya: results/k_islem_{hisse}_{para}_{dönem}.csv (save=True ise; main.py 6. seçenek save=False ile çağırır)
# Zaman: O(n·K) (K = k_list'teki k'ların toplamı)  Bellek: O(n·k_max)
def k_trades_report(ticker, start, end, currency, k_list=[1, 2, 3, 5, 10], save=True):
    dates, prices = load_stock(ticker, currency)
    dates, prices = slice_by_dates(dates, prices, start, end)
    if len(prices) < 2:
        raise ValueError("Bu aralıkta yeterli veri yok")

    rows = []
    results = []
    for k in k_list:
        result = best_k_trades(prices, dates, k)
        results.append(result)
        total_percent = round(result["toplam_getiri_orani"] * 100, 2)
        if result["islem_sayisi"] == 0:
            rows.append({"k": k, "toplam_getiri_yuzde": total_percent, "islem_sayisi": 0, "islem_no": 0,
                         "alim_tarihi": "", "alim_fiyati": None, "satim_tarihi": "", "satim_fiyati": None,
                         "getiri_yuzde": None})
        for t in range(result["islem_sayisi"]):
            trade = result["islemler"][t]
            rows.append({
                "k": k,
                "toplam_getiri_yuzde": total_percent,
                "islem_sayisi": result["islem_sayisi"],
                "islem_no": t + 1,
                "alim_tarihi": trade[0],
                "alim_fiyati": round(trade[1], 4),
                "satim_tarihi": trade[2],
                "satim_fiyati": round(trade[3], 4),
                "getiri_yuzde": round(trade[4] * 100, 2),
            })

    if save:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        file_name = "k_islem_" + ticker + "_" + currency + "_" + period_label(start, end) + ".csv"
        pd.DataFrame(rows).to_csv(os.path.join(RESULTS_DIR, file_name), index=False)
        print("Kaydedildi: results/" + file_name)
    return results


# Tüm hisseler için k = 1, 2, 3, 5 işlemle toplam getiri özeti (k = 5 getirisine göre büyükten küçüğe).
# k1_kadane_ile_ayni: k = 1 sonucu tek işlemli best_trade (Kadane) getirisine eşit mi (kontrol).
# Dosya: results/k_islem_ozet_{para}_{dönem}.csv
# Zaman: O(H·n·11) (H = hisse sayısı, 1+2+3+5 = 11)  Bellek: O(n·5)
def k_trades_summary(start, end, currency):
    items = []
    for ticker in TICKERS:
        dates, prices = load_stock(ticker, currency)
        dates, prices = slice_by_dates(dates, prices, start, end)
        if len(prices) < 2:
            print(ticker, ": bu aralıkta yeterli veri yok, atlandı")
            continue

        row = {"hisse": ticker}
        for k in [1, 2, 3, 5]:
            result = best_k_trades(prices, dates, k)
            row["getiri_yuzde_k" + str(k)] = round(result["toplam_getiri_orani"] * 100, 2)
            row["islem_sayisi_k" + str(k)] = result["islem_sayisi"]
            if k == 1:
                single = best_trade(prices, dates, "kadane")
                single_rate = 0.0
                if single["karli"]:
                    single_rate = single["getiri_orani"]
                row["k1_kadane_ile_ayni"] = math.isclose(result["toplam_getiri_orani"], single_rate,
                                                         rel_tol=1e-9, abs_tol=1e-12)
        items.append((row, row["getiri_yuzde_k5"]))

    sorted_items = merge_sort_by_score(items)
    rows = []
    for item in sorted_items:
        rows.append(item[0])

    os.makedirs(RESULTS_DIR, exist_ok=True)
    file_name = "k_islem_ozet_" + currency + "_" + period_label(start, end) + ".csv"
    pd.DataFrame(rows).to_csv(os.path.join(RESULTS_DIR, file_name), index=False)
    print("Kaydedildi: results/" + file_name)
    return rows


# Tek hisse için 20/50/200 günlük hareketli ortalama ve 5/20/60 günlük dönemsel getiri.
# Hesap hissenin TÜM verisi üzerinde yapılır, sonra seçilen tarih aralığı kesilir; böylece aralığın
# başında MA200 gibi uzun pencereler, aralıktan önceki günleri kullanarak dolu gelir.
# Sliding sonuçları naive ile karşılaştırılır. Dönüş: (tablo sözlüğü, kontroller_gecti_mi)
# Zaman: O(n·k) (kontrol için naive çalıştığı için)  Bellek: O(n)
def moving_average_report(ticker, start, end, currency):
    dates, prices = load_stock(ticker, currency)
    if len(prices) < 2:
        raise ValueError(ticker + " için yeterli veri yok")

    n = len(prices)
    table = {"tarih": dates, "fiyat": prices}
    all_ok = True

    for k in MA_WINDOWS:
        if n >= k:
            sliding = moving_average_sliding(prices, k)
            naive = moving_average_naive(prices, k)
            if not lists_close(sliding, naive):
                print("UYARI:", ticker, "ma" + str(k), "naive ve sliding farklı!")
                all_ok = False
            # sliding[0], ilk k günün ortalaması -> (k-1). indeksteki güne ait
            table["ma" + str(k)] = pad_front(sliding, k - 1)
        else:
            table["ma" + str(k)] = pad_front([], n)

    returns = log_returns(prices)
    for k in RETURN_WINDOWS:
        if len(returns) >= k:
            sliding = period_return_sliding(returns, k)
            naive = period_return_naive(returns, k)
            if not lists_close(sliding, naive):
                print("UYARI:", ticker, "getiri" + str(k), "naive ve sliding farklı!")
                all_ok = False
            # sliding[0] = fiyat[0] -> fiyat[k] getirisi -> k. indeksteki güne ait
            table["getiri" + str(k)] = pad_front(sliding, k)
        else:
            table["getiri" + str(k)] = pad_front([], n)

    # Tüm veri üzerinde hesaplanan sütunlardan seçilen tarih aralığını kes (binary search ile)
    for column in table:
        sliced_dates, table[column] = slice_by_dates(dates, table[column], start, end)
    if len(table["tarih"]) == 0:
        raise ValueError(ticker + " için bu aralıkta veri yok")

    os.makedirs(MA_DIR, exist_ok=True)
    file_name = "hareketli_ortalama_" + ticker + "_" + currency + "_" + period_label(start, end) + ".csv"
    pd.DataFrame(table).to_csv(os.path.join(MA_DIR, file_name), index=False)
    return table, all_ok


# Tüm hisse çiftleri için Kendall tau ve benzerlik skoru; save=True ise çiftler ve hisse ortalamaları
# CSV'ye yazılır (web arayüzü save=False ile çağırır). Dönüş: {"pairs", "averages", "naive_ok", "sort_ok"}
# Zaman: O(Ç·n log n) (Ç = çift sayısı) + ilk 10 çift için O(n²)  Bellek: O(n + Ç)
def similarity_all(start, end, save=True):
    pair_items = []
    naive_ok = True
    checked = 0

    for i in range(len(TICKERS)):
        for j in range(i + 1, len(TICKERS)):
            ticker1 = TICKERS[i]
            ticker2 = TICKERS[j]
            dates, prices1, prices2 = load_pair(ticker1, ticker2)
            common_dates, prices1 = slice_by_dates(dates, prices1, start, end)
            common_dates, prices2 = slice_by_dates(dates, prices2, start, end)
            if len(common_dates) < 3:
                print(ticker1, "-", ticker2, ": yeterli ortak gün yok, atlandı")
                continue

            returns1 = log_returns(prices1)
            returns2 = log_returns(prices2)
            tau = kendall_tau(returns1, returns2)
            score = similarity_score(returns1, returns2)

            # İlk NAIVE_CHECK_COUNT çiftte inversion sayısını naive yöntemle de kontrol et
            if checked < NAIVE_CHECK_COUNT:
                y_values = y_sorted_by_x(returns1, returns2)
                naive_count = count_inversions_naive(y_values)
                merge_count = count_inversions_merge(y_values)[1]
                if naive_count != merge_count:
                    print("UYARI:", ticker1, "-", ticker2, "naive", naive_count, "merge", merge_count)
                    naive_ok = False
                checked = checked + 1

            row = {
                "hisse1": ticker1,
                "hisse2": ticker2,
                "ortak_gun": len(common_dates),
                "tau": round(tau, 6),
                "benzerlik": round(score, 6),
            }
            pair_items.append((row, row["benzerlik"]))

    # İki sıralama algoritmasıyla sırala ve karşılaştır.
    # Quick sort kararlı değil: eşit skorlu çiftlerin sırası değişebilir, bu yüzden skor dizilerini karşılaştırıyoruz.
    merge_result = merge_sort_by_score(pair_items)
    quick_result = quick_sort_by_score(pair_items)
    sort_ok = same_score_order(merge_result, quick_result)
    if not sort_ok:
        print("UYARI: merge_sort_by_score ve quick_sort_by_score farklı sonuç verdi!")

    pair_rows = []
    for item in merge_result:
        pair_rows.append(item[0])

    average_rows = average_similarity(pair_rows)

    if save:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        label = period_label(start, end)
        pd.DataFrame(pair_rows).to_csv(os.path.join(RESULTS_DIR, "benzerlik_ciftleri_" + label + ".csv"), index=False)
        pd.DataFrame(average_rows).to_csv(os.path.join(RESULTS_DIR, "hisse_ortalama_benzerlik_" + label + ".csv"),
                                          index=False)
        print("Kaydedildi: results/benzerlik_ciftleri_" + label + ".csv, results/hisse_ortalama_benzerlik_" + label
              + ".csv")

    print_similarity_summary(pair_rows, average_rows)
    print("Kontrol - naive/merge inversion (ilk", checked, "çift):", "GEÇTİ" if naive_ok else "KALDI")
    print("Kontrol - merge/quick sort aynı sıra:", "GEÇTİ" if sort_ok else "KALDI")

    return {"pairs": pair_rows, "averages": average_rows, "naive_ok": naive_ok, "sort_ok": sort_ok}


# İki sıralı (satır, skor) listesinin skor sırası aynı mı?
# Zaman: O(n)  Bellek: O(1)
def same_score_order(first, second):
    if len(first) != len(second):
        return False
    for k in range(len(first)):
        if first[k][1] != second[k][1]:
            return False
    return True


# Her hissenin diğer hisselerle ortalama benzerliği, küçükten büyüğe sıralı
# (en düşük = çeşitlendirme için en iyi aday).
# Zaman: O(Ç + H log H) (Ç = çift, H = hisse sayısı)  Bellek: O(H)
def average_similarity(pair_rows):
    totals = {}
    counts = {}
    for ticker in TICKERS:
        totals[ticker] = 0
        counts[ticker] = 0
    for row in pair_rows:
        totals[row["hisse1"]] = totals[row["hisse1"]] + row["benzerlik"]
        totals[row["hisse2"]] = totals[row["hisse2"]] + row["benzerlik"]
        counts[row["hisse1"]] = counts[row["hisse1"]] + 1
        counts[row["hisse2"]] = counts[row["hisse2"]] + 1

    average_items = []
    for ticker in TICKERS:
        if counts[ticker] > 0:
            average_items.append((ticker, round(totals[ticker] / counts[ticker], 6)))

    # Fonksiyon büyükten küçüğe sıralıyor; küçükten büyüğe için sondan başa okuyoruz
    descending = merge_sort_by_score(average_items)
    average_rows = []
    for k in range(len(descending) - 1, -1, -1):
        average_rows.append({"hisse": descending[k][0], "ortalama_benzerlik": descending[k][1]})
    return average_rows


# En çok / en az benzeyen 10 çifti ve en bağımsız 5 hisseyi ekrana yazar.
# Zaman: O(1) (sabit sayıda satır)  Bellek: O(1)
def print_similarity_summary(pair_rows, average_rows):
    print()
    print("En çok benzeyen 10 çift:")
    for k in range(min(10, len(pair_rows))):
        row = pair_rows[k]
        print("  ", row["hisse1"], "-", row["hisse2"], " tau =", row["tau"], " benzerlik =", row["benzerlik"])

    print("En az benzeyen 10 çift:")
    for k in range(len(pair_rows) - 1, max(-1, len(pair_rows) - 11), -1):
        row = pair_rows[k]
        print("  ", row["hisse1"], "-", row["hisse2"], " tau =", row["tau"], " benzerlik =", row["benzerlik"])

    print("En bağımsız 5 hisse (en düşük ortalama benzerlik):")
    for k in range(min(5, len(average_rows))):
        print("  ", average_rows[k]["hisse"], ":", average_rows[k]["ortalama_benzerlik"])
