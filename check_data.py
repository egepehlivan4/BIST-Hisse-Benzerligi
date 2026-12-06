import os

from scipy.stats import kendalltau  # SADECE kontrol için, algoritmada kullanılmıyor

from data_loader import CLEAN_DIR, load_stock, load_pair, log_returns
from analysis import same_trade
from max_subarray import best_trade
from inversions import kendall_tau
from sorting import merge_sort


# Temiz veriye sahip hisseleri ve kayıt sayılarını yazar.
def print_stock_counts():
    # Dosya adlarını kendi merge_sort'umuzla alfabetik sıralıyoruz
    file_names = merge_sort(os.listdir(CLEAN_DIR))
    tickers = []
    for file_name in file_names:
        # USDTRY hisse değil, döviz kuru; sayıma katmıyoruz
        if file_name.endswith(".csv") and file_name != "USDTRY.csv":
            tickers.append(file_name[:-4])

    print("Temiz veriye sahip hisse sayısı:", len(tickers))
    for ticker in tickers:
        dates, prices = load_stock(ticker)
        print("  ", ticker, ":", len(dates), "kayıt")


# THYAO için üç yöntemle best_trade; sonuçlar farklıysa UYARI yazar.
def check_best_trade(ticker):
    dates, prices = load_stock(ticker)
    print()
    print(ticker, "için en kârlı işlem aralığı:")

    results = []
    for method in ["brute", "divide", "kadane"]:
        result = best_trade(prices, dates, method)
        results.append(result)
        if result["karli"]:
            print("  ", method, ": alım", result["alim_tarihi"], "satım", result["satim_tarihi"],
                  "getiri", format(result["getiri_orani"] * 100, ".2f") + "%")
        else:
            print("  ", method, ":", result["mesaj"])

    if same_trade(results[0], results[1]) and same_trade(results[0], results[2]):
        print("  Üç yöntem aynı sonucu verdi.")
    else:
        print("  UYARI: yöntemler farklı sonuç verdi!")


# İki hisse için bizim kendall_tau ile scipy değerini yan yana yazar.
def check_kendall(ticker1, ticker2):
    dates, prices1, prices2 = load_pair(ticker1, ticker2)
    returns1 = log_returns(prices1)
    returns2 = log_returns(prices2)

    our_tau = kendall_tau(returns1, returns2)
    scipy_tau = kendalltau(returns1, returns2).statistic

    print()
    print(ticker1, "-", ticker2, "Kendall tau (", len(returns1), "ortak getiri günü ):")
    print("   bizim  :", format(our_tau, ".6f"))
    print("   scipy  :", format(scipy_tau, ".6f"), "(tau-b, eşit değerleri düzeltir; küçük fark normal)")


def main():
    print_stock_counts()
    check_best_trade("THYAO")
    check_kendall("THYAO", "GARAN")


if __name__ == "__main__":
    main()
