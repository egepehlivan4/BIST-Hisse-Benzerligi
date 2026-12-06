# Sıralı listede target'tan BÜYÜK VEYA EŞİT ilk elemanın indeksi. Yoksa -1.
# Zaman: O(log n)  Bellek: O(1)
def binary_search_first(sorted_list, target):
    left = 0
    right = len(sorted_list) - 1
    answer = -1
    while left <= right:
        mid = (left + right) // 2
        if sorted_list[mid] >= target:
            # Aday bulduk, solda daha küçük indeksli aday var mı diye bak
            answer = mid
            right = mid - 1
        else:
            left = mid + 1
    return answer


# Karşılaştırma için doğrusal arama: baştan sona bakar, target'tan BÜYÜK VEYA EŞİT
# ilk elemanın indeksini döndürür (binary_search_first ile aynı sonuç). Yoksa -1.
# Zaman: O(n)  Bellek: O(1)
def linear_search(sorted_list, target):
    for i in range(len(sorted_list)):
        if sorted_list[i] >= target:
            return i
    return -1


# Sıralı listede target'tan KÜÇÜK VEYA EŞİT son elemanın indeksi. Yoksa -1.
# Zaman: O(log n)  Bellek: O(1)
def binary_search_last(sorted_list, target):
    left = 0
    right = len(sorted_list) - 1
    answer = -1
    while left <= right:
        mid = (left + right) // 2
        if sorted_list[mid] <= target:
            # Aday bulduk, sağda daha büyük indeksli aday var mı diye bak
            answer = mid
            left = mid + 1
        else:
            right = mid - 1
    return answer


# [start_date, end_date] aralığındaki tarihlerin başlangıç ve bitiş indeksleri.
# Aralıkta hiç tarih yoksa (-1, -1) döndürür.
# Zaman: O(log n)  Bellek: O(1)
# Not: Tarihler 'YYYY-MM-DD' formatında string. Bu formatta string karşılaştırması
# (sözlük sırası) tarih sırasıyla aynıdır, bu yüzden doğrudan < ve > kullanabiliyoruz.
def find_date_range(dates, start_date, end_date):
    start_index = binary_search_first(dates, start_date)
    end_index = binary_search_last(dates, end_date)

    if start_index == -1 or end_index == -1 or start_index > end_index:
        return -1, -1
    return start_index, end_index
