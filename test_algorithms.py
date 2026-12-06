import math
import random

import pytest

from max_subarray import max_subarray_brute, max_subarray_divide, max_subarray_kadane, best_trade
from sliding_window import moving_average_naive, moving_average_sliding
from sliding_window import period_return_naive, period_return_sliding
from inversions import count_inversions_naive, count_inversions_merge, kendall_tau, similarity_score
from inversions import kendall_tau_naive
from sorting import merge_sort, quick_sort, merge_sort_by_score, quick_sort_by_score
from searching import binary_search_first, binary_search_last, find_date_range, linear_search
from data_loader import log_returns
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
