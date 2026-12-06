import random


# İki sıralı listeyi tek bir sıralı listede birleştirir.
# Zaman: O(len(left) + len(right))  Bellek: O(len(left) + len(right))
def merge(left, right):
    merged = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        # <= kullanınca eşitlerde soldaki önce gelir (kararlı sıralama)
        if left[i] <= right[j]:
            merged.append(left[i])
            i = i + 1
        else:
            merged.append(right[j])
            j = j + 1

    # Kalan elemanları ekle (sadece biri kalmış olabilir)
    while i < len(left):
        merged.append(left[i])
        i = i + 1
    while j < len(right):
        merged.append(right[j])
        j = j + 1
    return merged


# Klasik özyinelemeli merge sort, küçükten büyüğe. Yeni liste döndürür.
# Zaman: O(n log n)  Bellek: O(n)
def merge_sort(arr):
    if len(arr) <= 1:
        return arr[:]

    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return merge(left, right)


# Basit quick sort: rastgele pivot, küçük / eşit / büyük üç liste.
# Zaman: ortalama O(n log n), en kötü O(n²)  Bellek: O(n)
def quick_sort(arr):
    if len(arr) <= 1:
        return arr[:]

    # Rastgele pivot, sıralı girdide en kötü duruma düşme ihtimalini azaltır
    pivot = arr[random.randint(0, len(arr) - 1)]

    smaller = []
    equal = []
    bigger = []
    for value in arr:
        if value < pivot:
            smaller.append(value)
        elif value == pivot:
            equal.append(value)
        else:
            bigger.append(value)

    return quick_sort(smaller) + equal + quick_sort(bigger)


# (hisse_adi, skor) listelerini skora göre BÜYÜKTEN KÜÇÜĞE birleştirir.
# Zaman: O(len(left) + len(right))  Bellek: O(len(left) + len(right))
def merge_by_score(left, right):
    merged = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        # Skor = item[1]; büyük olan önce gelir
        if left[i][1] >= right[j][1]:
            merged.append(left[i])
            i = i + 1
        else:
            merged.append(right[j])
            j = j + 1

    while i < len(left):
        merged.append(left[i])
        i = i + 1
    while j < len(right):
        merged.append(right[j])
        j = j + 1
    return merged


# items = [(hisse_adi, skor), ...] listesini merge sort ile büyükten küçüğe sıralar.
# Zaman: O(n log n)  Bellek: O(n)
def merge_sort_by_score(items):
    if len(items) <= 1:
        return items[:]

    mid = len(items) // 2
    left = merge_sort_by_score(items[:mid])
    right = merge_sort_by_score(items[mid:])
    return merge_by_score(left, right)


# items = [(hisse_adi, skor), ...] listesini quick sort ile büyükten küçüğe sıralar.
# Zaman: ortalama O(n log n), en kötü O(n²)  Bellek: O(n)
def quick_sort_by_score(items):
    if len(items) <= 1:
        return items[:]

    pivot_score = items[random.randint(0, len(items) - 1)][1]

    bigger = []
    equal = []
    smaller = []
    for item in items:
        if item[1] > pivot_score:
            bigger.append(item)
        elif item[1] == pivot_score:
            equal.append(item)
        else:
            smaller.append(item)

    # Büyükten küçüğe: önce büyükler
    return quick_sort_by_score(bigger) + equal + quick_sort_by_score(smaller)
