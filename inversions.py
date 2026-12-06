from sorting import merge_sort


# Tüm (i, j) çiftlerini dener; i < j ve arr[i] > arr[j] ise ters çifttir.
# Zaman: O(n²)  Bellek: O(1)
def count_inversions_naive(arr):
    count = 0
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            if arr[i] > arr[j]:
                count = count + 1
    return count


# Merge sort yaparken ters çiftleri sayar.
# Zaman: O(n log n)  Bellek: O(n)
# Dönüş: (sıralı_liste, ters_çift_sayısı)
def count_inversions_merge(arr):
    if len(arr) <= 1:
        return arr[:], 0

    mid = len(arr) // 2
    left, left_count = count_inversions_merge(arr[:mid])
    right, right_count = count_inversions_merge(arr[mid:])

    merged = []
    split_count = 0
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i = i + 1
        else:
            # right[j], soldaki kalan tüm elemanlardan küçük:
            # left[i], left[i+1], ... hepsi right[j] ile ters çift oluşturur
            split_count = split_count + (len(left) - i)
            merged.append(right[j])
            j = j + 1

    while i < len(left):
        merged.append(left[i])
        i = i + 1
    while j < len(right):
        merged.append(right[j])
        j = j + 1

    return merged, left_count + right_count + split_count


# Kendall tau'nun a-c adımları: (x, y) çiftlerini x'e göre sıralar, y değerlerini sırayla döndürür.
# Bu listedeki ters çift sayısı = uyumsuz çift sayısı. (analysis.py naive kontrolü için de kullanır)
# Zaman: O(n log n)  Bellek: O(n)
def y_sorted_by_x(x, y):
    # a) (x[i], y[i]) çiftleri
    pairs = []
    for i in range(len(x)):
        pairs.append((x[i], y[i]))

    # b) Kendi merge_sort'umuzla x'e göre sırala (tuple'lar önce ilk elemana göre karşılaştırılır)
    sorted_pairs = merge_sort(pairs)

    # c) Sıralanmış çiftlerden y değerlerini al
    y_values = []
    for pair in sorted_pairs:
        y_values.append(pair[1])
    return y_values


# İki hissenin günlük getirileri arasındaki Kendall tau korelasyonu (-1 ile 1 arası).
# Zaman: O(n log n)  Bellek: O(n)
# Not: Eşit değerler (ör. 0 getirili günler) basitlik için ayrıca ele alınmıyor: x'te veya y'de eşit olan
# çiftler ters çift sayılmadığı için "uyumlu" tarafa düşer ve tau biraz yukarı çıkar. Payda tau-a ile aynı
# (n(n-1)/2), ama eşit çiftler uyumlu sayılıyor. Eşitlikleri düzelten tau-b ile fark için check_data.py çıktısına bakın.
def kendall_tau(x, y):
    if len(x) != len(y):
        raise ValueError("x ve y aynı uzunlukta olmalı")
    n = len(x)
    if n < 2:
        raise ValueError("En az 2 gözlem gerekli")

    # a-c) x'e göre sıralanmış çiftlerin y değerleri
    y_values = y_sorted_by_x(x, y)

    # d) y listesindeki ters çift sayısı = uyumsuz çift sayısı
    result = count_inversions_merge(y_values)
    inversions = result[1]

    # e) tau'yu ters çift sayısından hesapla
    return tau_from_inversions(inversions, n)


# Kendall tau'nun e) adımı: toplam çift sayısı n(n-1)/2;
# tau = (uyumlu - uyumsuz) / toplam = 1 - 4·uyumsuz / (n(n-1))
# Zaman: O(1)  Bellek: O(1)
def tau_from_inversions(inversions, n):
    return 1 - 4 * inversions / (n * (n - 1))


# Kendall tau'nun naive versiyonu (benchmark karşılaştırması için): a-c adımları aynı,
# ters çiftler merge yerine iç içe döngüyle (count_inversions_naive) sayılır.
# Zaman: O(n²)  Bellek: O(n)
def kendall_tau_naive(x, y):
    if len(x) != len(y):
        raise ValueError("x ve y aynı uzunlukta olmalı")
    n = len(x)
    if n < 2:
        raise ValueError("En az 2 gözlem gerekli")

    y_values = y_sorted_by_x(x, y)
    inversions = count_inversions_naive(y_values)
    return tau_from_inversions(inversions, n)


# Kendall tau'yu 0 ile 1 arası bir benzerlik skoruna çevirir.
# Zaman: O(n log n)  Bellek: O(n)
def similarity_score(x, y):
    tau = kendall_tau(x, y)
    return (tau + 1) / 2
