import math


# k'nın geçerli olup olmadığını kontrol eder.
# Zaman: O(1)  Bellek: O(1)
def check_window(arr, k):
    if k < 1 or k > len(arr):
        raise ValueError("k, 1 ile liste uzunluğu arasında olmalı")


# Her pencerenin toplamını baştan hesaplayarak hareketli ortalama bulur.
# Zaman: O(n·k)  Bellek: O(n - k + 1) (sonuç listesi)
def moving_average_naive(arr, k):
    check_window(arr, k)
    result = []
    for start in range(len(arr) - k + 1):
        total = 0
        for i in range(start, start + k):
            total = total + arr[i]
        result.append(total / k)
    return result


# Kayan pencere: yeni elemanı ekle, pencereden çıkan eski elemanı çıkar.
# Zaman: O(n)  Bellek: O(n - k + 1) (sonuç listesi)
def moving_average_sliding(arr, k):
    check_window(arr, k)

    # İlk pencerenin toplamı
    total = 0
    for i in range(k):
        total = total + arr[i]

    result = [total / k]
    for i in range(k, len(arr)):
        # arr[i] pencereye girer, arr[i - k] pencereden çıkar
        total = total + arr[i] - arr[i - k]
        result.append(total / k)
    return result


# k günlük getiriler: her pencerenin log toplamını baştan hesaplar, exp(toplam) - 1.
# Zaman: O(n·k)  Bellek: O(n - k + 1)
def period_return_naive(log_returns, k):
    check_window(log_returns, k)
    result = []
    for start in range(len(log_returns) - k + 1):
        total = 0
        for i in range(start, start + k):
            total = total + log_returns[i]
        result.append(math.exp(total) - 1)
    return result


# k günlük getiriler: kayan pencere ile log toplamını günceller, exp(toplam) - 1.
# Zaman: O(n)  Bellek: O(n - k + 1)
def period_return_sliding(log_returns, k):
    check_window(log_returns, k)

    total = 0
    for i in range(k):
        total = total + log_returns[i]

    result = [math.exp(total) - 1]
    for i in range(k, len(log_returns)):
        total = total + log_returns[i] - log_returns[i - k]
        result.append(math.exp(total) - 1)
    return result
