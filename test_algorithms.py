import math
import os
import random

import pytest

from max_subarray import max_subarray_brute, max_subarray_divide, max_subarray_kadane, max_subarray_dp_table, best_trade
from k_transactions import best_k_trades
from sliding_window import moving_average_naive, moving_average_sliding
from sliding_window import period_return_naive, period_return_sliding
from inversions import count_inversions_naive, count_inversions_merge, kendall_tau, similarity_score
from inversions import kendall_tau_naive
from sorting import merge_sort, quick_sort, merge_sort_by_score, quick_sort_by_score
from searching import binary_search_first, binary_search_last, find_date_range, linear_search
from data_loader import CLEAN_DIR, load_stock, log_returns
from main import is_valid_date
from sanity_checks import kendall_tau_pairwise


# Test için rastgele liste üretir: karışık, hepsi negatif veya tek elemanlı.
def make_random_list(case):
    if case % 3 == 0:
        size = random.randint(1, 40)
        low, high = -10, 10
    elif case % 3 == 1:
        size = random.randint(1, 40)
        low, high = -10, -1
    else:
        size = 1
        low, high = -10, 10
    arr = []
    for i in range(size):
        arr.append(random.uniform(low, high))
    return arr


# ---------- max subarray ----------

def test_max_subarray_three_methods_agree():
    random.seed(42)
    for case in range(200):
        arr = make_random_list(case)
        brute = max_subarray_brute(arr)
        divide = max_subarray_divide(arr, 0, len(arr) - 1)
        kadane = max_subarray_kadane(arr)

        assert math.isclose(brute[0], divide[0])
        assert math.isclose(brute[0], kadane[0])

        # Dönen indeksler gerçekten o toplamı veriyor mu?
        for result in [brute, divide, kadane]:
            assert math.isclose(sum(arr[result[1]:result[2] + 1]), result[0])


def test_best_trade_hand_example():
    # Log getiriler: ln(0.8), ln(1.5), ln(1.25), ln(0.6)
    # En iyi aralık: 8 -> 15, getiri = 15/8 - 1 = 0.875
    prices = [10, 8, 12, 15, 9]
    dates = ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"]
    for method in ["brute", "divide", "kadane"]:
        result = best_trade(prices, dates, method)
        assert result["karli"] is True
        assert result["alim_tarihi"] == "2024-01-02"
        assert result["satim_tarihi"] == "2024-01-04"
        assert math.isclose(result["getiri_orani"], 0.875)


def test_best_trade_no_profit():
    prices = [20, 18, 15, 11]
    dates = ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"]
    result = best_trade(prices, dates, "kadane")
    assert result["karli"] is False
    assert result["mesaj"] == "Kârlı işlem yok"


# ---------- sliding window ----------

def test_moving_average_naive_equals_sliding():
    random.seed(1)
    for case in range(50):
        arr = make_random_list(0)
        k = random.randint(1, len(arr))
        naive = moving_average_naive(arr, k)
        sliding = moving_average_sliding(arr, k)
        assert len(naive) == len(sliding)
        for i in range(len(naive)):
            assert math.isclose(naive[i], sliding[i], abs_tol=1e-9)


def test_moving_average_small_example():
    assert moving_average_sliding([1, 2, 3, 4, 5], 2) == [1.5, 2.5, 3.5, 4.5]


def test_period_return_naive_equals_sliding():
    log_returns = [0.01, -0.02, 0.03, 0.005, -0.01, 0.02]
    naive = period_return_naive(log_returns, 3)
    sliding = period_return_sliding(log_returns, 3)
    for i in range(len(naive)):
        assert math.isclose(naive[i], sliding[i], abs_tol=1e-12)
    # İlk pencere: exp(0.01 - 0.02 + 0.03) - 1
    assert math.isclose(naive[0], math.exp(0.02) - 1)


# ---------- inversions / kendall tau ----------

def test_inversions_naive_equals_merge():
    random.seed(7)
    for case in range(100):
        arr = []
        for i in range(random.randint(0, 30)):
            arr.append(random.randint(-5, 5))
        sorted_arr, count = count_inversions_merge(arr)
        assert count == count_inversions_naive(arr)
        assert sorted_arr == sorted(arr)


def test_kendall_tau_same_and_reversed():
    x = [0.01, -0.02, 0.03, 0.005, -0.01]
    assert math.isclose(kendall_tau(x, x), 1.0)
    assert math.isclose(similarity_score(x, x), 1.0)

    y_reversed = [4, 3, 2, 1]
    assert math.isclose(kendall_tau([1, 2, 3, 4], y_reversed), -1.0)
    assert math.isclose(similarity_score([1, 2, 3, 4], y_reversed), 0.0)


# ---------- sorting ----------

def test_sorts_match_builtin():
    random.seed(3)
    test_lists = [[], [5], [3, 3, 3], [5, 1, 4, 1, 5, 9, 2, 6, 5, 3]]
    for case in range(50):
        arr = []
        for i in range(random.randint(0, 40)):
            arr.append(random.randint(-10, 10))
        test_lists.append(arr)

    for arr in test_lists:
        assert merge_sort(arr) == sorted(arr)
        assert quick_sort(arr) == sorted(arr)


def test_sort_by_score_descending():
    items = [("THYAO", 0.4), ("GARAN", 0.9), ("ASELS", 0.1), ("AKBNK", 0.9), ("SISE", 0.5)]
    merge_result = merge_sort_by_score(items)
    quick_result = quick_sort_by_score(items)

    expected_scores = [0.9, 0.9, 0.5, 0.4, 0.1]
    for result in [merge_result, quick_result]:
        scores = []
        for item in result:
            scores.append(item[1])
        assert scores == expected_scores
        assert len(result) == len(items)
    assert merge_sort_by_score([]) == []
    assert quick_sort_by_score([]) == []


# ---------- searching ----------

def test_binary_search_basic():
    arr = [1, 3, 3, 5, 8]
    assert binary_search_first(arr, 3) == 1
    assert binary_search_last(arr, 3) == 2
    # Hedef yok: en yakın uygun eleman
    assert binary_search_first(arr, 4) == 3
    assert binary_search_last(arr, 4) == 2


def test_binary_search_not_found_and_empty():
    arr = [1, 3, 5]
    assert binary_search_first(arr, 10) == -1
    assert binary_search_last(arr, 0) == -1
    assert binary_search_first([], 5) == -1
    assert binary_search_last([], 5) == -1


def test_find_date_range():
    dates = ["2024-01-02", "2024-01-03", "2024-01-05", "2024-01-08", "2024-01-09"]
    # Tam eşleşme
    assert find_date_range(dates, "2024-01-03", "2024-01-08") == (1, 3)
    # Hafta sonu gibi olmayan günler: en yakın iş günlerine yuvarlanır
    assert find_date_range(dates, "2024-01-04", "2024-01-07") == (2, 2)
    # Aralık verinin tamamını kapsıyor
    assert find_date_range(dates, "2023-01-01", "2025-01-01") == (0, 4)
    # Aralık verinin tamamen dışında
    assert find_date_range(dates, "2025-01-01", "2025-12-31") == (-1, -1)
    assert find_date_range(dates, "2020-01-01", "2020-12-31") == (-1, -1)
    # Aralıkta hiç işlem günü yok
    assert find_date_range(dates, "2024-01-06", "2024-01-07") == (-1, -1)
    # Boş liste
    assert find_date_range([], "2024-01-01", "2024-12-31") == (-1, -1)


def test_kendall_naive_equals_merge():
    random.seed(11)
    for case in range(30):
        x = []
        y = []
        for i in range(random.randint(2, 40)):
            # Küçük aralıktan tam sayı: eşit değerler (ties) de olsun
            x.append(random.randint(-3, 3))
            y.append(random.randint(-3, 3))
        assert kendall_tau_naive(x, y) == kendall_tau(x, y)


def test_linear_search_equals_binary_search():
    arr = [1, 3, 3, 5, 8]
    for target in [0, 1, 2, 3, 4, 5, 8, 9]:
        assert linear_search(arr, target) == binary_search_first(arr, target)
    assert linear_search([], 5) == -1


def test_is_valid_date_rejects_impossible_dates():
    assert is_valid_date("2024-02-29")
    assert not is_valid_date("2024-02-31")
    assert not is_valid_date("2024-13-01")
    assert not is_valid_date("2024/01/01")


def test_log_returns_rejects_nonpositive_prices():
    with pytest.raises(ValueError):
        log_returns([10, 0, 5])


def test_kendall_matches_pairwise_definition():
    # Bağımsız referans: projenin sıralama / inversion koduna dokunmadan, tanımdan hesap (eşitler dahil)
    random.seed(13)
    for case in range(40):
        x = []
        y = []
        for i in range(random.randint(2, 30)):
            x.append(random.randint(-4, 4))
            y.append(random.randint(-4, 4))
        assert math.isclose(kendall_tau(x, y), kendall_tau_pairwise(x, y), abs_tol=1e-12)


# ---------- dinamik programlama ----------

def test_dp_table_equals_brute_and_kadane():
    random.seed(7)
    for case in range(200):
        arr = make_random_list(case)
        brute = max_subarray_brute(arr)
        kadane = max_subarray_kadane(arr)
        dp = max_subarray_dp_table(arr)
        # Aynı aralık (başlangıç, bitiş) ve aynı toplam
        assert dp == kadane
        assert dp[1] == brute[1] and dp[2] == brute[2]
        assert math.isclose(dp[0], brute[0])


# Test için rastgele pozitif fiyat serisi ve sıralı tarih listesi üretir.
def make_random_prices(size):
    prices = []
    dates = []
    for i in range(size):
        prices.append(random.uniform(1, 100))
        dates.append("d" + str(i).zfill(5))
    return prices, dates


# Kaba kuvvet referans (sadece test): start gününden itibaren en fazla left işlemle elde edilebilecek
# en iyi getiri çarpanını (1 + oran), tüm çakışmayan (alım, satım) seçimlerini deneyerek bulur.
def best_k_brute(prices, start, left):
    best = 1.0
    if left == 0:
        return best
    for buy in range(start, len(prices)):
        for sell in range(buy + 1, len(prices)):
            # Sonraki işlemin alımı bu satımdan sonraki günden başlar
            value = prices[sell] / prices[buy] * best_k_brute(prices, sell + 1, left - 1)
            if value > best:
                best = value
    return best


def test_k_trades_k1_equals_best_trade_random():
    random.seed(11)
    for case in range(100):
        prices, dates = make_random_prices(random.randint(2, 60))
        single = best_trade(prices, dates, "kadane")
        multi = best_k_trades(prices, dates, 1)
        if single["karli"]:
            assert multi["islem_sayisi"] == 1
            trade = multi["islemler"][0]
            assert trade[0] == single["alim_tarihi"] and trade[2] == single["satim_tarihi"]
            assert math.isclose(multi["toplam_getiri_orani"], single["getiri_orani"])
        else:
            assert multi["islem_sayisi"] == 0
            assert multi["toplam_getiri_orani"] == 0


def test_k_trades_k1_equals_best_trade_thyao():
    # Gerçek veri: data/clean yoksa (repo yeni klonlandıysa, download_data.py çalışmadıysa) atla
    if not os.path.exists(os.path.join(CLEAN_DIR, "THYAO.csv")):
        pytest.skip("data/clean/THYAO.csv yok (önce download_data.py ve clean_data.py)")
    for currency in ["TL", "USD"]:
        dates, prices = load_stock("THYAO", currency)
        single = best_trade(prices, dates, "kadane")
        trade = best_k_trades(prices, dates, 1)["islemler"][0]
        assert trade[0] == single["alim_tarihi"] and trade[2] == single["satim_tarihi"]
        assert math.isclose(trade[4], single["getiri_orani"])


def test_k_trades_equals_brute_force_small():
    random.seed(12)
    for case in range(60):
        prices, dates = make_random_prices(random.randint(2, 12))
        for k in [2, 3]:
            result = best_k_trades(prices, dates, k)
            assert math.isclose(result["toplam_getiri_orani"] + 1, best_k_brute(prices, 0, k))


def test_k_trades_monotonic_and_non_overlapping():
    random.seed(13)
    for case in range(50):
        prices, dates = make_random_prices(random.randint(2, 80))
        previous = 0.0
        for k in [1, 2, 3, 5, 10]:
            result = best_k_trades(prices, dates, k)
            # k arttıkça getiri azalmamalı
            assert result["toplam_getiri_orani"] >= previous - 1e-12
            previous = result["toplam_getiri_orani"]

            trades = result["islemler"]
            assert result["islem_sayisi"] == len(trades) and len(trades) <= k
            total = 1.0
            for t in range(len(trades)):
                # Her işlemde alım satımdan önce, kârlı; bir sonraki alım bu satımdan sonra
                assert trades[t][0] < trades[t][2]
                assert trades[t][4] > 0
                if t > 0:
                    assert trades[t - 1][2] < trades[t][0]
                total = total * (1 + trades[t][4])
            # İşlemlerin getirileri çarpılınca toplam getiri çıkmalı
            assert math.isclose(total - 1, result["toplam_getiri_orani"], abs_tol=1e-9)
