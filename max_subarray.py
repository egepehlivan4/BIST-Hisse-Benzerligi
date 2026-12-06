import math

from data_loader import log_returns


# Kaba kuvvet: her başlangıç noktasından itibaren toplamı biriktirerek tüm aralıkları dener.
# Zaman: O(n²)  Bellek: O(1)
# Dönüş: (en_iyi_toplam, baslangic, bitis)
def max_subarray_brute(arr):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")

    best_sum = arr[0]
    best_start = 0
    best_end = 0

    for start in range(len(arr)):
        total = 0
        for end in range(start, len(arr)):
            # Toplamı baştan hesaplamak yerine bir önceki toplama ekliyoruz
            total = total + arr[end]
            if total > best_sum:
                best_sum = total
                best_start = start
                best_end = end

    return best_sum, best_start, best_end


# Ortadaki noktayı kesen en büyük aralığı bulur (CLRS FIND-MAX-CROSSING-SUBARRAY).
# Zaman: O(high - low + 1)  Bellek: O(1)
def max_crossing(arr, low, mid, high):
    # Sol taraf: mid'den sola doğru genişle
    left_sum = float("-inf")
    total = 0
    max_left = mid
    for i in range(mid, low - 1, -1):
        total = total + arr[i]
        if total > left_sum:
            left_sum = total
            max_left = i

    # Sağ taraf: mid+1'den sağa doğru genişle
    right_sum = float("-inf")
    total = 0
    max_right = mid + 1
    for j in range(mid + 1, high + 1):
        total = total + arr[j]
        if total > right_sum:
            right_sum = total
            max_right = j

    return left_sum + right_sum, max_left, max_right


# Böl ve yönet: en iyi aralık ya sol yarıda, ya sağ yarıda ya da ortayı kesiyor.
# Zaman: O(n log n)  Bellek: O(log n) (özyineleme yığını)
# İlk çağrı: max_subarray_divide(arr, 0, len(arr) - 1)
def max_subarray_divide(arr, low, high):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")

    # Temel durum: tek eleman
    if low == high:
        return arr[low], low, high

    mid = (low + high) // 2
    left_result = max_subarray_divide(arr, low, mid)
    right_result = max_subarray_divide(arr, mid + 1, high)
    cross_result = max_crossing(arr, low, mid, high)

    # Üçünden toplamı en büyük olanı seç
    if left_result[0] >= right_result[0] and left_result[0] >= cross_result[0]:
        return left_result
    elif right_result[0] >= left_result[0] and right_result[0] >= cross_result[0]:
        return right_result
    else:
        return cross_result


# Kadane: tek geçişte, o ana kadar biten en iyi toplamı tutar.
# Zaman: O(n)  Bellek: O(1)
def max_subarray_kadane(arr):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")

    best_sum = arr[0]
    best_start = 0
    best_end = 0

    current_sum = arr[0]
    current_start = 0

    for i in range(1, len(arr)):
        # Önceki toplam negatifse işe yaramaz, i'den yeniden başla
        if current_sum < 0:
            current_sum = arr[i]
            current_start = i
        else:
            current_sum = current_sum + arr[i]

        if current_sum > best_sum:
            best_sum = current_sum
            best_start = current_start
            best_end = i

    return best_sum, best_start, best_end


# Açık dinamik programlama (DP tablosu) ile max subarray.
# Alt problem: dp[i] = i. indekste BİTEN en iyi aralığın toplamı; start[i] = o aralığın başlangıcı.
# Taban durum: dp[0] = arr[0], start[0] = 0.
# Bağıntı: dp[i] = max(arr[i], dp[i-1] + arr[i])  -> i'de yeniden başla ya da önceki aralığı uzat.
# Cevap: dp'deki en büyük değer ve onun indeksi (aralık start[i]..i).
# Zaman: O(n)  Bellek: O(n) (dp ve start listeleri)
# max_subarray_kadane aynı bağıntının yer optimizasyonlu hali: dp[i] için sadece dp[i-1] gerektiği için
# listenin yerine tek değişken (current_sum) yeterli, bellek O(1) olur.
def max_subarray_dp_table(arr):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")

    dp = [arr[0]]
    start = [0]

    for i in range(1, len(arr)):
        # max(arr[i], dp[i-1] + arr[i]): dp[i-1] negatifse arr[i] daha büyüktür, i'den yeniden başla.
        # dp[i-1] = 0 iken uzatıyoruz (Kadane ile aynı eşitlik kuralı, böylece aynı aralık bulunur).
        if dp[i - 1] < 0:
            dp.append(arr[i])
            start.append(i)
        else:
            dp.append(dp[i - 1] + arr[i])
            start.append(start[i - 1])

    # Cevap: dp'deki en büyük değer (eşitlikte ilk görülen, Kadane gibi)
    best_end = 0
    for i in range(1, len(dp)):
        if dp[i] > dp[best_end]:
            best_end = i

    return dp[best_end], start[best_end], best_end


# Fiyat serisinde en kârlı tek alım-satım aralığını bulur.
# Zaman: seçilen yönteme göre O(n²) / O(n log n) / O(n) / O(n)  Bellek: O(n) (log getiri listesi)
# Neden log getiri: r[i] = ln(P[i+1] / P[i]) olursa r[a] + ... + r[b] = ln(P[b+1] / P[a]) olur.
# Yani en büyük toplam = en yüksek getiri oranı. Getiri oranı = exp(toplam) - 1.
def best_trade(prices, dates, method):
    if len(prices) < 2:
        raise ValueError("En az 2 fiyat gerekli")
    if len(prices) != len(dates):
        raise ValueError("prices ve dates aynı uzunlukta olmalı")

    # Günlük log getirileri
    returns = log_returns(prices)

    if method == "brute":
        result = max_subarray_brute(returns)
    elif method == "divide":
        result = max_subarray_divide(returns, 0, len(returns) - 1)
    elif method == "kadane":
        result = max_subarray_kadane(returns)
    elif method == "dp_table":
        result = max_subarray_dp_table(returns)
    else:
        raise ValueError("method 'brute', 'divide', 'kadane' veya 'dp_table' olmalı")

    best_sum = result[0]
    start = result[1]
    end = result[2]

    if best_sum <= 0:
        return {"karli": False, "mesaj": "Kârlı işlem yok"}

    # r[start] P[start] -> P[start+1] arasıdır, r[end] ise P[end] -> P[end+1]
    # Bu yüzden alım günü dates[start], satım günü dates[end + 1]
    return {
        "karli": True,
        "alim_tarihi": dates[start],
        "satim_tarihi": dates[end + 1],
        "alim_fiyati": prices[start],
        "satim_fiyati": prices[end + 1],
        "getiri_orani": math.exp(best_sum) - 1,
        # Elde tutulan işlem günü sayısı (takvim günü değil)
        "gun_sayisi": end + 1 - start,
        "mesaj": "Kârlı işlem bulundu",
    }
