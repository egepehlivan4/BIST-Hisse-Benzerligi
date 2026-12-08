import inspect
import os
import random

import pytest

from max_subarray import max_subarray_brute, max_subarray_divide, max_subarray_kadane, max_subarray_dp_table
from max_subarray import max_crossing
from sliding_window import moving_average_sliding
from inversions import count_inversions_merge
from sorting import quick_sort
from searching import binary_search_first
from k_transactions import best_k_trades
from viz_steps import kadane_steps, brute_steps, divide_steps, dp_table_steps, sliding_window_steps
from viz_steps import merge_inversions_steps, quick_sort_steps, binary_search_steps, k_trades_steps
from viz_steps import find_line

CASES = 200

# Sayfadaki HELPER_FUNCTIONS ile aynı: adımın "fonksiyon" anahtarı -> gösterilen fonksiyon
HELPER_FUNCTIONS = {"max_crossing": max_crossing}


# Test için küçük rastgele liste (1-12 eleman, tam sayı ki eşitlikler de denensin).
def small_list():
    size = random.randint(1, 12)
    arr = []
    for i in range(size):
        arr.append(random.randint(-9, 9))
    return arr


# Her adımda zorunlu anahtarlar var mı ve vurgulanan satır, arayüzün gösterdiği fonksiyonun içinde mi?
# Adımda "fonksiyon" anahtarı varsa arayüz o yardımcı fonksiyonu gösterir (ör. max_crossing).
def check_steps(steps, shown_function):
    for step in steps:
        assert step["aciklama"] != ""
        function = shown_function
        if "fonksiyon" in step:
            function = HELPER_FUNCTIONS[step["fonksiyon"]]
        lines, first_line = inspect.getsourcelines(function)
        assert first_line <= step["satir"] < first_line + len(lines)
    assert len(steps) > 0


def test_max_subarray_steps_match_real_functions():
    random.seed(1)
    for case in range(CASES):
        arr = small_list()
        result, steps = kadane_steps(arr)
        assert result == max_subarray_kadane(arr)
        check_steps(steps, max_subarray_kadane)

        result, steps = brute_steps(arr)
        assert result == max_subarray_brute(arr)
        check_steps(steps, max_subarray_brute)

        result, steps = divide_steps(arr)
        assert result == max_subarray_divide(arr, 0, len(arr) - 1)
        check_steps(steps, max_subarray_divide)

        result, steps = dp_table_steps(arr)
        assert result == max_subarray_dp_table(arr)
        check_steps(steps, max_subarray_dp_table)


def test_divide_steps_crossing_matches_max_crossing():
    random.seed(7)
    crossing_line = find_line(max_crossing, "return left_sum + right_sum")
    for case in range(CASES):
        arr = small_list()
        result, steps = divide_steps(arr)
        checked = 0
        for step in steps:
            # max_crossing'in dönüş adımı: adım adım bulunan sonuç gerçek fonksiyonla aynı olmalı
            if step.get("fonksiyon") == "max_crossing" and step["satir"] == crossing_line:
                expected = max_crossing(arr, step["low"], step["mid"], step["high"])
                assert (step["kesen_toplam"], step["max_left"], step["max_right"]) == expected
                checked = checked + 1
        # Tek elemanlı olmayan her çağrıda bir kesen aralık hesaplanır: n - 1 tane
        assert checked == len(arr) - 1


def test_brute_steps_rejects_big_input():
    with pytest.raises(ValueError):
        brute_steps(list(range(13)))


def test_sliding_window_steps_match_real_function():
    random.seed(2)
    for case in range(CASES):
        arr = small_list()
        k = random.randint(1, len(arr))
        result, steps = sliding_window_steps(arr, k)
        assert result == moving_average_sliding(arr, k)
        check_steps(steps, moving_average_sliding)
        # İşlem sayıları: kayan pencere k + 2(n-k), naif (n-k+1)·k
        assert steps[-1]["islem_sliding"] == k + 2 * (len(arr) - k)
        assert steps[-1]["islem_naive_toplam"] == (len(arr) - k + 1) * k


def test_merge_inversions_steps_match_real_function():
    random.seed(3)
    for case in range(CASES):
        arr = small_list()
        result, steps = merge_inversions_steps(arr)
        assert result == count_inversions_merge(arr)
        check_steps(steps, count_inversions_merge)
        # Son adımdaki toplam sayaç gerçek ters çift sayısına eşit olmalı
        assert steps[-1]["toplam_sayac"] == result[1]


def test_quick_sort_steps_match_real_function():
    random.seed(4)
    for case in range(CASES):
        arr = small_list()
        result, steps = quick_sort_steps(arr)
        assert result == quick_sort(arr)
        assert result == sorted(arr)
        check_steps(steps, quick_sort)


def test_quick_sort_steps_repeatable_and_keeps_global_random():
    arr = [5, 3, 8, 1, 9, 2, 7]
    random.seed(123)
    state_before = random.getstate()
    first = quick_sort_steps(arr)[1]
    # Yerel üreteç kullanıldığı için global random durumu değişmemeli
    assert random.getstate() == state_before
    second = quick_sort_steps(arr)[1]
    assert first == second


def test_binary_search_steps_match_real_function():
    random.seed(5)
    for case in range(CASES):
        sorted_list = sorted(small_list())
        target = random.randint(-10, 10)
        result, steps = binary_search_steps(sorted_list, target)
        assert result == binary_search_first(sorted_list, target)
        check_steps(steps, binary_search_first)


def test_k_trades_steps_match_real_function():
    random.seed(6)
    for case in range(CASES):
        size = random.randint(2, 12)
        prices = []
        for i in range(size):
            prices.append(random.randint(1, 20))
        k = random.randint(1, 3)
        dates = list(range(size))
        result, steps = k_trades_steps(prices, k)
        assert result == best_k_trades(prices, dates, k)
        check_steps(steps, best_k_trades)


def test_find_line_points_to_real_source_line():
    line = find_line(max_subarray_kadane, "current_sum = arr[i]")
    with open(os.path.join(os.path.dirname(__file__), "max_subarray.py"), encoding="utf-8") as file:
        source_lines = file.read().split("\n")
    assert "current_sum = arr[i]" in source_lines[line - 1]
    with pytest.raises(ValueError):
        find_line(max_subarray_kadane, "bu metin kodda yok")
