import inspect
import math
import random

from max_subarray import max_subarray_brute, max_subarray_divide, max_crossing
from max_subarray import max_subarray_kadane, max_subarray_dp_table
from sliding_window import moving_average_sliding
from inversions import count_inversions_merge
from sorting import quick_sort
from searching import binary_search_first
from k_transactions import best_k_trades

# Web arayüzü (Algoritma Laboratuvarı) için adım kaydeden algoritma sürümleri.
# Her fonksiyon gerçek fonksiyonla AYNI mantıkla çalışır ve (sonuç, adımlar) döndürür.
# Bir adım bir sözlüktür:
#   "satir":    gerçek kaynak dosyadaki satır numarası (find_line ile metin aranarak bulunur)
#   "aciklama": o adımda ne olduğunu anlatan kısa Türkçe cümle
#   "gorsel":   ekranda çizilecek kutu satırları (bkz. make_row)
#   "tablo":    (sadece DP) o ana kadar dolan tablo, "hucre": o anki hücre
#   "fonksiyon": (isteğe bağlı) satırın ait olduğu fonksiyon adı, yoksa algoritmanın ana fonksiyonu
#   diğer anahtarlar: durum değişkenleri (current_sum, best_sum, ...)

BRUTE_MAX_SIZE = 12
QUICK_SORT_SEED = 7


# Fonksiyonun kaynak kodunda text'i içeren İLK satırın dosyadaki numarasını bulur.
# Satır numarası sabit yazılmadığı için algoritma dosyası değişse de eşleşme bozulmaz.
# Zaman: O(fonksiyon satır sayısı)  Bellek: O(fonksiyon satır sayısı)
def find_line(func, text):
    lines, first_line = inspect.getsourcelines(func)
    for index in range(len(lines)):
        if text in lines[index]:
            return first_line + index
    raise ValueError(func.__name__ + " içinde satır bulunamadı: " + text)


# Ekranda kutular halinde çizilecek tek bir dizi satırı.
# aralik: mavi (mevcut aralık / pencere), en_iyi: yeşil çerçeve, isaret: turuncu,
# etkin: bu aralığın dışındaki kutular gri (bu adımda kullanılmıyor). İndeksler dahil.
# Zaman: O(1)  Bellek: O(1)
def make_row(label, values):
    return {"etiket": label, "dizi": values[:], "aralik": None, "en_iyi": None,
            "isaret": [], "etkin": None}


# Kadane: her i için yeniden başla / uzat kararı ve en iyi toplam.
# Zaman: O(n)  Bellek: O(n) (adım listesi)
def kadane_steps(arr):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")

    func = max_subarray_kadane
    line_init = find_line(func, "current_sum = arr[0]")
    line_restart = find_line(func, "current_sum = arr[i]")
    line_extend = find_line(func, "current_sum = current_sum + arr[i]")
    line_best = find_line(func, "best_sum = current_sum")
    line_return = find_line(func, "return best_sum")

    steps = []
    best_sum = arr[0]
    best_start = 0
    best_end = 0
    current_sum = arr[0]
    current_start = 0

    row = make_row("arr", arr)
    row["aralik"] = [0, 0]
    row["en_iyi"] = [0, 0]
    row["isaret"] = [0]
    steps.append({"satir": line_init, "aciklama": "Başlangıç: ilk eleman hem mevcut hem en iyi toplam.",
                  "gorsel": [row], "i": 0, "current_sum": current_sum, "current_start": current_start,
                  "best_sum": best_sum, "best_aralik": [best_start, best_end], "karar": "-"})

    for i in range(1, len(arr)):
        # Gerçek koddaki karar: önceki toplam negatifse yeniden başla
        if current_sum < 0:
            current_sum = arr[i]
            current_start = i
            decision = "yeniden başla"
            line = line_restart
            text = "current_sum negatifti, " + str(i) + ". elemandan yeniden başladık."
        else:
            current_sum = current_sum + arr[i]
            decision = "uzat"
            line = line_extend
            text = "current_sum negatif değil, aralığı " + str(i) + ". elemana uzattık."

        if current_sum > best_sum:
            best_sum = current_sum
            best_start = current_start
            best_end = i
            line = line_best
            text = text + " Yeni en iyi toplam bulundu."

        row = make_row("arr", arr)
        row["aralik"] = [current_start, i]
        row["en_iyi"] = [best_start, best_end]
        row["isaret"] = [i]
        steps.append({"satir": line, "aciklama": text, "gorsel": [row], "i": i,
                      "current_sum": current_sum, "current_start": current_start, "best_sum": best_sum,
                      "best_aralik": [best_start, best_end], "karar": decision})

    row = make_row("arr", arr)
    row["en_iyi"] = [best_start, best_end]
    steps.append({"satir": line_return, "aciklama": "Döngü bitti, en iyi aralık döndürülür.",
                  "gorsel": [row], "best_sum": best_sum, "best_aralik": [best_start, best_end]})
    return (best_sum, best_start, best_end), steps


# Kaba kuvvet: her (start, end) çifti için toplam ve en iyi değer.
# Zaman: O(n²)  Bellek: O(n²) (adım listesi). Girdi en fazla BRUTE_MAX_SIZE eleman.
def brute_steps(arr):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")
    if len(arr) > BRUTE_MAX_SIZE:
        raise ValueError("Kaba kuvvet görselleştirmesi en fazla " + str(BRUTE_MAX_SIZE) + " eleman alır")

    func = max_subarray_brute
    line_init = find_line(func, "best_sum = arr[0]")
    line_total = find_line(func, "total = total + arr[end]")
    line_best = find_line(func, "best_sum = total")
    line_return = find_line(func, "return best_sum")

    steps = []
    best_sum = arr[0]
    best_start = 0
    best_end = 0

    row = make_row("arr", arr)
    row["en_iyi"] = [0, 0]
    steps.append({"satir": line_init, "aciklama": "Başlangıç: en iyi toplam ilk eleman.",
                  "gorsel": [row], "best_sum": best_sum, "best_aralik": [0, 0]})

    for start in range(len(arr)):
        total = 0
        for end in range(start, len(arr)):
            total = total + arr[end]
            line = line_total
            text = "[" + str(start) + ", " + str(end) + "] aralığının toplamı hesaplandı."
            if total > best_sum:
                best_sum = total
                best_start = start
                best_end = end
                line = line_best
                text = text + " Yeni en iyi toplam."

            row = make_row("arr", arr)
            row["aralik"] = [start, end]
            row["en_iyi"] = [best_start, best_end]
            row["isaret"] = [end]
            steps.append({"satir": line, "aciklama": text, "gorsel": [row], "start": start, "end": end,
                          "total": total, "best_sum": best_sum, "best_aralik": [best_start, best_end]})

    row = make_row("arr", arr)
    row["en_iyi"] = [best_start, best_end]
    steps.append({"satir": line_return, "aciklama": "Tüm aralıklar denendi, en iyisi döndürülür.",
                  "gorsel": [row], "best_sum": best_sum, "best_aralik": [best_start, best_end]})
    return (best_sum, best_start, best_end), steps


# max_crossing'in adım adım hali: sol tarama (mid'den sola) ve sağ tarama (mid+1'den sağa).
# Adımlar "fonksiyon": "max_crossing" ile işaretlenir, böylece arayüz o fonksiyonun kodunu gösterir.
# Zaman: O(high - low + 1)  Bellek: adım listesi
def crossing_steps(arr, low, mid, high, depth, steps, lines):
    left_sum = float("-inf")
    total = 0
    max_left = mid
    for i in range(mid, low - 1, -1):
        total = total + arr[i]
        line = lines["cross_left_total"]
        text = "Sol tarama: arr[" + str(i) + "] eklendi, total = " + str(round(total, 4)) + "."
        if total > left_sum:
            left_sum = total
            max_left = i
            line = lines["cross_left_best"]
            text = text + " Yeni en iyi sol toplam."
        row = make_row("arr", arr)
        row["etkin"] = [low, high]
        row["aralik"] = [i, mid]
        row["en_iyi"] = [max_left, mid]
        row["isaret"] = [i]
        steps.append({"satir": line, "fonksiyon": "max_crossing", "aciklama": text, "gorsel": [row],
                      "derinlik": depth, "low": low, "high": high, "mid": mid, "i": i, "total": total,
                      "left_sum": left_sum, "max_left": max_left})

    right_sum = float("-inf")
    total = 0
    max_right = mid + 1
    for j in range(mid + 1, high + 1):
        total = total + arr[j]
        line = lines["cross_right_total"]
        text = "Sağ tarama: arr[" + str(j) + "] eklendi, total = " + str(round(total, 4)) + "."
        if total > right_sum:
            right_sum = total
            max_right = j
            line = lines["cross_right_best"]
            text = text + " Yeni en iyi sağ toplam."
        row = make_row("arr", arr)
        row["etkin"] = [low, high]
        row["aralik"] = [mid + 1, j]
        row["en_iyi"] = [max_left, max_right]
        row["isaret"] = [j]
        steps.append({"satir": line, "fonksiyon": "max_crossing", "aciklama": text, "gorsel": [row],
                      "derinlik": depth, "low": low, "high": high, "mid": mid, "j": j, "total": total,
                      "left_sum": left_sum, "max_left": max_left, "right_sum": right_sum,
                      "max_right": max_right})

    row = make_row("arr", arr)
    row["etkin"] = [low, high]
    row["en_iyi"] = [max_left, max_right]
    steps.append({"satir": lines["cross_return"], "fonksiyon": "max_crossing",
                  "aciklama": "Kesen aralık = en iyi sol + en iyi sağ: [" + str(max_left) + ", " + str(max_right) + "].",
                  "gorsel": [row], "derinlik": depth, "low": low, "high": high, "mid": mid,
                  "left_sum": left_sum, "right_sum": right_sum, "kesen_toplam": left_sum + right_sum,
                  "max_left": max_left, "max_right": max_right})
    return left_sum + right_sum, max_left, max_right


# Böl ve yönet için özyinelemeli yardımcı: max_subarray_divide ile aynı adımlar.
# lines: satır numaraları sözlüğü. Adımlar steps listesine eklenir.
# Zaman: O(n log n)  Bellek: O(log n) yığın + adım listesi
def divide_recursive(arr, low, high, depth, steps, lines):
    if low == high:
        row = make_row("arr", arr)
        row["etkin"] = [low, high]
        row["en_iyi"] = [low, high]
        row["isaret"] = [low]
        steps.append({"satir": lines["base"], "aciklama": "Tek eleman: temel durum, kendisi döner.",
                      "gorsel": [row], "derinlik": depth, "low": low, "high": high, "mid": "-",
                      "sonuc": [arr[low], low, high]})
        return arr[low], low, high

    mid = (low + high) // 2
    row = make_row("arr", arr)
    row["etkin"] = [low, high]
    row["isaret"] = [mid]
    steps.append({"satir": lines["mid"], "aciklama": "[" + str(low) + ", " + str(high) + "] ikiye bölündü, mid = "
                  + str(mid) + ".", "gorsel": [row], "derinlik": depth, "low": low, "high": high, "mid": mid})

    left_result = divide_recursive(arr, low, mid, depth + 1, steps, lines)
    right_result = divide_recursive(arr, mid + 1, high, depth + 1, steps, lines)
    # Kesen aralık: max_crossing adım adım
    cross_result = crossing_steps(arr, low, mid, high, depth, steps, lines)

    row = make_row("arr", arr)
    row["etkin"] = [low, high]
    row["aralik"] = [cross_result[1], cross_result[2]]
    row["isaret"] = [mid]
    steps.append({"satir": lines["cross"], "aciklama": "Ortayı kesen en iyi aralık bulundu.",
                  "gorsel": [row], "derinlik": depth, "low": low, "high": high, "mid": mid,
                  "sol": list(left_result), "sag": list(right_result), "kesen": list(cross_result)})

    # Gerçek koddaki seçim sırası
    if left_result[0] >= right_result[0] and left_result[0] >= cross_result[0]:
        result = left_result
        chosen = "sol"
        line = lines["left"]
    elif right_result[0] >= left_result[0] and right_result[0] >= cross_result[0]:
        result = right_result
        chosen = "sağ"
        line = lines["right"]
    else:
        result = cross_result
        chosen = "kesen"
        line = lines["cross_chosen"]

    row = make_row("arr", arr)
    row["etkin"] = [low, high]
    row["en_iyi"] = [result[1], result[2]]
    steps.append({"satir": line, "aciklama": "Üç adaydan en büyüğü seçildi: " + chosen + ".",
                  "gorsel": [row], "derinlik": depth, "low": low, "high": high, "mid": mid,
                  "sol": list(left_result), "sag": list(right_result), "kesen": list(cross_result),
                  "secilen": chosen})
    return result


# Böl ve yönet: her özyinelemeli çağrının (low, high, mid), max_crossing'in sol/sağ taraması,
# sol/sağ/kesen sonuçları ve seçim. "fonksiyon" anahtarı olan adımlar max_crossing'in satırlarıdır.
# Zaman: O(n log n)  Bellek: O(n log n) (adım listesi)
def divide_steps(arr):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")

    func = max_subarray_divide
    lines = {
        "base": find_line(func, "return arr[low], low, high"),
        "mid": find_line(func, "mid = (low + high) // 2"),
        "cross": find_line(func, "cross_result = max_crossing("),
        "left": find_line(func, "return left_result"),
        "right": find_line(func, "return right_result"),
        "cross_chosen": find_line(func, "return cross_result"),
        "cross_left_total": find_line(max_crossing, "total = total + arr[i]"),
        "cross_left_best": find_line(max_crossing, "max_left = i"),
        "cross_right_total": find_line(max_crossing, "total = total + arr[j]"),
        "cross_right_best": find_line(max_crossing, "max_right = j"),
        "cross_return": find_line(max_crossing, "return left_sum + right_sum"),
    }
    steps = []
    result = divide_recursive(arr, 0, len(arr) - 1, 0, steps, lines)
    return result, steps


# dp ve start tablosunun o ana kadar dolan hali (dolmayan hücre None).
# Zaman: O(n)  Bellek: O(n)
def dp_snapshot(arr, dp, start):
    dp_row = []
    start_row = []
    for i in range(len(arr)):
        if i < len(dp):
            dp_row.append(dp[i])
            start_row.append(start[i])
        else:
            dp_row.append(None)
            start_row.append(None)
    return {"satir_adlari": ["arr", "dp", "start"], "satirlar": [arr[:], dp_row, start_row]}


# Açık DP tablosu: dp ve start tablolarının dolma sırası, sonra en büyük dp değerinin aranması.
# Zaman: O(n)  Bellek: O(n²) (her adımda tablonun kopyası)
def dp_table_steps(arr):
    if len(arr) == 0:
        raise ValueError("Liste boş olamaz")

    func = max_subarray_dp_table
    line_init = find_line(func, "dp = [arr[0]]")
    line_restart = find_line(func, "dp.append(arr[i])")
    line_extend = find_line(func, "dp.append(dp[i - 1] + arr[i])")
    line_compare = find_line(func, "if dp[i] > dp[best_end]")
    line_best = find_line(func, "best_end = i")
    line_return = find_line(func, "return dp[best_end]")

    steps = []
    dp = [arr[0]]
    start = [0]
    row = make_row("arr", arr)
    row["isaret"] = [0]
    steps.append({"satir": line_init, "aciklama": "Taban durum: dp[0] = arr[0], start[0] = 0.",
                  "gorsel": [row], "tablo": dp_snapshot(arr, dp, start), "hucre": [1, 0],
                  "i": 0, "dp[i]": dp[0], "start[i]": 0})

    for i in range(1, len(arr)):
        if dp[i - 1] < 0:
            dp.append(arr[i])
            start.append(i)
            line = line_restart
            text = "dp[" + str(i - 1) + "] negatif: i'de yeniden başla, dp[i] = arr[i]."
        else:
            dp.append(dp[i - 1] + arr[i])
            start.append(start[i - 1])
            line = line_extend
            text = "dp[" + str(i - 1) + "] negatif değil: uzat, dp[i] = dp[i-1] + arr[i]."

        row = make_row("arr", arr)
        row["aralik"] = [start[i], i]
        row["isaret"] = [i]
        steps.append({"satir": line, "aciklama": text, "gorsel": [row], "tablo": dp_snapshot(arr, dp, start),
                      "hucre": [1, i], "i": i, "dp[i-1]": dp[i - 1], "dp[i]": dp[i], "start[i]": start[i]})

    # Cevap: dp'deki en büyük değer (eşitlikte ilk görülen)
    best_end = 0
    for i in range(1, len(dp)):
        line = line_compare
        text = "dp[" + str(i) + "] ile şu ana kadarki en büyük dp[" + str(best_end) + "] karşılaştırıldı."
        if dp[i] > dp[best_end]:
            best_end = i
            line = line_best
            text = text + " Yeni en büyük."

        row = make_row("arr", arr)
        row["en_iyi"] = [start[best_end], best_end]
        row["isaret"] = [i]
        steps.append({"satir": line, "aciklama": text, "gorsel": [row], "tablo": dp_snapshot(arr, dp, start),
                      "hucre": [1, i], "i": i, "best_end": best_end, "dp[best_end]": dp[best_end]})

    row = make_row("arr", arr)
    row["en_iyi"] = [start[best_end], best_end]
    steps.append({"satir": line_return, "aciklama": "Cevap: dp[best_end] ve aralık start[best_end]..best_end.",
                  "gorsel": [row], "tablo": dp_snapshot(arr, dp, start), "hucre": [1, best_end],
                  "best_end": best_end, "dp[best_end]": dp[best_end], "start[best_end]": start[best_end]})
    return (dp[best_end], start[best_end], best_end), steps


# Kayan pencere hareketli ortalama: pencere sınırları, eklenen/çıkarılan eleman, toplam.
# Naif yöntemin işlem sayısı ((n-k+1)·k toplama) ile karşılaştırma da kaydedilir.
# Zaman: O(n)  Bellek: O(n) (adım listesi)
def sliding_window_steps(arr, k):
    if k < 1 or k > len(arr):
        raise ValueError("k, 1 ile liste uzunluğu arasında olmalı")

    func = moving_average_sliding
    line_first = find_line(func, "total = total + arr[i]")
    line_slide = find_line(func, "total = total + arr[i] - arr[i - k]")
    line_return = find_line(func, "return result")

    steps = []
    total = 0
    operations = 0
    naive_total = (len(arr) - k + 1) * k

    for i in range(k):
        total = total + arr[i]
        operations = operations + 1
        row = make_row("arr", arr)
        row["aralik"] = [0, i]
        row["isaret"] = [i]
        steps.append({"satir": line_first, "aciklama": "İlk pencere: arr[" + str(i) + "] toplama eklendi.",
                      "gorsel": [row], "pencere": [0, k - 1], "eklenen": arr[i], "cikarilan": "-",
                      "total": total, "ortalama": "-", "islem_sliding": operations,
                      "islem_naive_toplam": naive_total})

    result = [total / k]
    for i in range(k, len(arr)):
        # arr[i] pencereye girer, arr[i - k] çıkar: 2 işlem
        total = total + arr[i] - arr[i - k]
        operations = operations + 2
        result.append(total / k)
        row = make_row("arr", arr)
        row["aralik"] = [i - k + 1, i]
        row["isaret"] = [i]
        steps.append({"satir": line_slide, "aciklama": "Pencere kaydı: arr[" + str(i) + "] girdi, arr["
                      + str(i - k) + "] çıktı.", "gorsel": [row], "pencere": [i - k + 1, i],
                      "eklenen": arr[i], "cikarilan": arr[i - k], "total": total, "ortalama": total / k,
                      "islem_sliding": operations, "islem_naive_toplam": naive_total})

    row = make_row("arr", arr)
    steps.append({"satir": line_return, "aciklama": "Bitti: kayan pencere " + str(operations)
                  + " işlem, naif yöntem " + str(naive_total) + " toplama yapardı.", "gorsel": [row],
                  "islem_sliding": operations, "islem_naive_toplam": naive_total})
    return result, steps


# Merge ile ters çift sayımı için özyinelemeli yardımcı (count_inversions_merge ile aynı mantık).
# offset: bu alt listenin orijinal dizideki başlangıç indeksi; counter: [toplam ters çift] (paylaşılan).
# Zaman: O(n log n)  Bellek: O(n) + adım listesi
def merge_recursive(arr, original, offset, depth, steps, lines, counter):
    end = offset + len(arr) - 1
    if len(arr) <= 1:
        row = make_row("dizi", original)
        row["etkin"] = [offset, end]
        steps.append({"satir": lines["base"], "aciklama": "Tek eleman (veya boş): zaten sıralı, 0 ters çift.",
                      "gorsel": [row], "derinlik": depth, "bas": offset, "son": end,
                      "toplam_sayac": counter[0]})
        return arr[:], 0

    mid = len(arr) // 2
    row = make_row("dizi", original)
    row["etkin"] = [offset, end]
    row["aralik"] = [offset, offset + mid - 1]
    steps.append({"satir": lines["mid"], "aciklama": "Liste ikiye bölündü: sol " + str(mid) + ", sağ "
                  + str(len(arr) - mid) + " eleman.", "gorsel": [row], "derinlik": depth, "bas": offset,
                  "son": end, "toplam_sayac": counter[0]})

    left, left_count = merge_recursive(arr[:mid], original, offset, depth + 1, steps, lines, counter)
    right, right_count = merge_recursive(arr[mid:], original, offset + mid, depth + 1, steps, lines, counter)

    merged = []
    split_count = 0
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        left_row = make_row("left", left)
        left_row["isaret"] = [i]
        right_row = make_row("right", right)
        right_row["isaret"] = [j]
        if left[i] <= right[j]:
            taken = "left[" + str(i) + "] = " + str(left[i])
            added = 0
            merged.append(left[i])
            i = i + 1
            line = lines["take_left"]
            text = "left[i] <= right[j]: soldaki alındı, ters çift yok."
        else:
            # right[j], soldaki kalan tüm elemanlardan küçük
            taken = "right[" + str(j) + "] = " + str(right[j])
            added = len(left) - i
            split_count = split_count + added
            counter[0] = counter[0] + added
            left_row["aralik"] = [i, len(left) - 1]
            merged.append(right[j])
            j = j + 1
            line = lines["count"]
            text = "right[j] daha küçük: soldaki kalan " + str(added) + " elemanla ters çift oluşturur."

        merged_row = make_row("merged", merged)
        steps.append({"satir": line, "aciklama": text, "gorsel": [left_row, right_row, merged_row],
                      "derinlik": depth, "bas": offset, "son": end, "left": left[:], "right": right[:],
                      "i": i, "j": j, "alinan": taken, "eklenen": added, "split_count": split_count,
                      "toplam_sayac": counter[0]})

    while i < len(left):
        merged.append(left[i])
        i = i + 1
    while j < len(right):
        merged.append(right[j])
        j = j + 1

    total = left_count + right_count + split_count
    row = make_row("merged", merged)
    row["en_iyi"] = [0, len(merged) - 1]
    steps.append({"satir": lines["return"], "aciklama": "Kalanlar eklendi, birleşmiş liste ve "
                  + str(total) + " ters çift döner.", "gorsel": [row], "derinlik": depth, "bas": offset,
                  "son": end, "split_count": split_count, "alt_toplam": total, "toplam_sayac": counter[0]})
    return merged, total


# Merge sort ile ters çift sayımı: her birleştirme adımında left, right, i, j, alınan eleman,
# eklenen (len(left) - i) ve toplam sayaç.
# Zaman: O(n log n)  Bellek: O(n log n) (adım listesi)
def merge_inversions_steps(arr):
    func = count_inversions_merge
    lines = {
        "base": find_line(func, "return arr[:], 0"),
        "mid": find_line(func, "mid = len(arr) // 2"),
        "take_left": find_line(func, "merged.append(left[i])"),
        "count": find_line(func, "split_count = split_count + (len(left) - i)"),
        "return": find_line(func, "return merged, left_count"),
    }
    steps = []
    counter = [0]
    result = merge_recursive(arr, arr, 0, 0, steps, lines, counter)
    return result, steps


# Quick sort için özyinelemeli yardımcı (quick_sort ile aynı mantık).
# current: dizinin o anki genel hali; offset: bu alt listenin current içindeki başlangıcı.
# Zaman: ortalama O(n log n)  Bellek: O(n) + adım listesi
def quick_recursive(arr, current, offset, depth, steps, lines, generator):
    end = offset + len(arr) - 1
    if len(arr) <= 1:
        row = make_row("dizi", current)
        row["etkin"] = [offset, end]
        row["en_iyi"] = [offset, end]
        steps.append({"satir": lines["base"], "aciklama": "En fazla 1 eleman: zaten sıralı.",
                      "gorsel": [row], "derinlik": depth, "bas": offset, "son": end})
        return arr[:]

    pivot_index = generator.randint(0, len(arr) - 1)
    pivot = arr[pivot_index]
    row = make_row("dizi", current)
    row["etkin"] = [offset, end]
    row["isaret"] = [offset + pivot_index]
    steps.append({"satir": lines["pivot"], "aciklama": "Rastgele pivot seçildi: " + str(pivot) + ".",
                  "gorsel": [row], "derinlik": depth, "bas": offset, "son": end, "pivot": pivot})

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

    # Bölmeden sonra genel dizide bu parça küçük + eşit + büyük sırasına girer
    position = offset
    for value in smaller + equal + bigger:
        current[position] = value
        position = position + 1

    row = make_row("dizi", current)
    row["etkin"] = [offset, end]
    row["aralik"] = [offset, offset + len(smaller) - 1]
    row["isaret"] = []
    for p in range(len(equal)):
        row["isaret"].append(offset + len(smaller) + p)
    steps.append({"satir": lines["split"], "aciklama": "Üç listeye bölündü: küçükler (mavi), pivot(lar) "
                  "(turuncu), büyükler.", "gorsel": [row, make_row("smaller", smaller),
                  make_row("equal", equal), make_row("bigger", bigger)], "derinlik": depth, "bas": offset,
                  "son": end, "pivot": pivot, "smaller": smaller[:], "equal": equal[:], "bigger": bigger[:]})

    sorted_smaller = quick_recursive(smaller, current, offset, depth + 1, steps, lines, generator)
    sorted_bigger = quick_recursive(bigger, current, offset + len(smaller) + len(equal), depth + 1, steps, lines,
                                    generator)
    result = sorted_smaller + equal + sorted_bigger

    row = make_row("dizi", current)
    row["etkin"] = [offset, end]
    row["en_iyi"] = [offset, end]
    steps.append({"satir": lines["return"], "aciklama": "Parça sıralandı: sıralı küçükler + eşitler + sıralı büyükler.",
                  "gorsel": [row], "derinlik": depth, "bas": offset, "son": end, "sonuc": result[:]})
    return result


# Quick sort: her çağrıda pivot ve smaller/equal/bigger listeleri.
# Yerel üreteç random.Random(QUICK_SORT_SEED): aynı girdi her zaman aynı adımları verir ve
# global random durumu değişmez. (Gerçek quick_sort ile sadece sıralı sonuç karşılaştırılır.)
# Zaman: ortalama O(n log n)  Bellek: O(n log n) (adım listesi)
def quick_sort_steps(arr):
    func = quick_sort
    lines = {
        "base": find_line(func, "return arr[:]"),
        "pivot": find_line(func, "pivot = arr[random.randint"),
        "split": find_line(func, "for value in arr:"),
        "return": find_line(func, "return quick_sort(smaller)"),
    }
    generator = random.Random(QUICK_SORT_SEED)
    steps = []
    current = arr[:]
    result = quick_recursive(arr, current, 0, 0, steps, lines, generator)
    return result, steps


# Binary search (target'tan büyük veya eşit ilk eleman): her turda left, mid, right ve karşılaştırma.
# Zaman: O(log n)  Bellek: O(log n) (adım listesi)
def binary_search_steps(sorted_list, target):
    func = binary_search_first
    line_init = find_line(func, "answer = -1")
    line_found = find_line(func, "answer = mid")
    line_left = find_line(func, "left = mid + 1")
    line_return = find_line(func, "return answer")

    steps = []
    left = 0
    right = len(sorted_list) - 1
    answer = -1
    row = make_row("sorted_list", sorted_list)
    if right >= 0:
        row["aralik"] = [left, right]
    steps.append({"satir": line_init, "aciklama": "Arama aralığı tüm liste, henüz cevap yok.",
                  "gorsel": [row], "target": target, "left": left, "right": right, "answer": answer})

    while left <= right:
        mid = (left + right) // 2
        row = make_row("sorted_list", sorted_list)
        row["aralik"] = [left, right]
        row["isaret"] = [mid]
        if sorted_list[mid] >= target:
            answer = mid
            right = mid - 1
            comparison = str(sorted_list[mid]) + " >= " + str(target)
            line = line_found
            text = "sorted_list[mid] >= target: aday bulundu, solda daha küçük indeksli aday aranır."
        else:
            left = mid + 1
            comparison = str(sorted_list[mid]) + " < " + str(target)
            line = line_left
            text = "sorted_list[mid] < target: cevap sağ tarafta."
        steps.append({"satir": line, "aciklama": text, "gorsel": [row], "target": target, "mid": mid,
                      "karsilastirma": comparison, "left": left, "right": right, "answer": answer})

    row = make_row("sorted_list", sorted_list)
    if answer != -1:
        row["en_iyi"] = [answer, answer]
    steps.append({"satir": line_return, "aciklama": "left > right: arama bitti, sonuç " + str(answer) + ".",
                  "gorsel": [row], "target": target, "left": left, "right": right, "answer": answer})
    return answer, steps


# profit tablosunun o ana kadar dolan hali (dolmayan hücre None). Taban satır/sütun 0 ile dolu sayılır.
# Zaman: O(n·k)  Bellek: O(n·k)
def profit_snapshot(profit, last_j, last_i):
    rows = []
    names = []
    for j in range(len(profit)):
        names.append("j=" + str(j))
        row = []
        for i in range(len(profit[j])):
            filled = j == 0 or i == 0 or j < last_j or (j == last_j and i <= last_i)
            if filled:
                row.append(profit[j][i])
            else:
                row.append(None)
        rows.append(row)
    return {"satir_adlari": names, "satirlar": rows}


# En fazla k işlem: profit tablosunun hücre hücre dolması, best_m değeri ve geri izleme.
# Tarih yerine gün indeksleri (0, 1, 2, ...) kullanılır.
# Zaman: O(n·k)  Bellek: O((n·k)²) (her adımda tablonun kopyası; girdi küçük)
def k_trades_steps(prices, k):
    n = len(prices)
    if n < 2:
        raise ValueError("En az 2 fiyat gerekli")
    if k < 1:
        raise ValueError("k en az 1 olmalı")

    func = best_k_trades
    line_base = find_line(func, "profit.append([0.0] * n)")
    line_sell = find_line(func, "profit[j][i] = lp[i] + best_m")
    line_keep = find_line(func, "profit[j][i] = profit[j][i - 1]")
    line_best_m = find_line(func, "best_m = profit[j - 1][i - 1] - lp[i]")
    line_back_skip = find_line(func, "i = i - 1")
    line_back_trade = find_line(func, "reversed_trades.append(")
    line_return = find_line(func, "return {")

    dates = []
    lp = []
    for i in range(n):
        if prices[i] <= 0:
            raise ValueError("Fiyatlar pozitif olmalı (indeks " + str(i) + ")")
        dates.append(i)
        lp.append(math.log(prices[i]))

    profit = []
    choice = []
    for j in range(k + 1):
        profit.append([0.0] * n)
        choice.append([-1] * n)

    steps = []
    row = make_row("prices", prices)
    steps.append({"satir": line_base, "aciklama": "Taban durum: işlem yok (j=0) ve ilk gün (i=0) satırları 0.",
                  "gorsel": [row], "tablo": profit_snapshot(profit, 0, n - 1), "hucre": None})

    for j in range(1, k + 1):
        best_m = 0.0 - lp[0]
        best_m_day = 0
        for i in range(1, n):
            row = make_row("prices", prices)
            row["isaret"] = [i]
            if lp[i] + best_m > profit[j][i - 1]:
                profit[j][i] = lp[i] + best_m
                choice[j][i] = best_m_day
                row["aralik"] = [best_m_day, i]
                line = line_sell
                text = "Gün " + str(i) + ": " + str(j) + ". işlemin satışı bu günde, alışı gün " + str(best_m_day) + "."
            else:
                profit[j][i] = profit[j][i - 1]
                line = line_keep
                text = "Gün " + str(i) + ": satış kârlı değil, soldaki değer kopyalandı."
            steps.append({"satir": line, "aciklama": text, "gorsel": [row],
                          "tablo": profit_snapshot(profit, j, i), "hucre": [j, i], "j": j, "i": i,
                          "profit[j][i]": profit[j][i], "best_m": best_m, "best_m_day": best_m_day})

            # i. gün sonraki günler için aday alım günü
            if profit[j - 1][i - 1] - lp[i] > best_m:
                best_m = profit[j - 1][i - 1] - lp[i]
                best_m_day = i
                row = make_row("prices", prices)
                row["isaret"] = [i]
                steps.append({"satir": line_best_m, "aciklama": "best_m güncellendi: yeni en iyi alım günü "
                              + str(i) + ".", "gorsel": [row], "tablo": profit_snapshot(profit, j, i),
                              "hucre": [j, i], "j": j, "i": i, "best_m": best_m, "best_m_day": best_m_day})

    # Geri izleme
    reversed_trades = []
    j = k
    i = n - 1
    while j > 0 and i > 0:
        row = make_row("prices", prices)
        row["isaret"] = [i]
        cell = [j, i]
        if choice[j][i] == -1:
            i = i - 1
            line = line_back_skip
            text = "Geri izleme, gün " + str(cell[1]) + ": satış yok, bir önceki güne bakılır."
        else:
            buy = choice[j][i]
            gain = prices[i] / prices[buy] - 1
            reversed_trades.append((dates[buy], prices[buy], dates[i], prices[i], gain))
            row["en_iyi"] = [buy, i]
            line = line_back_trade
            text = "Geri izleme: işlem bulundu, gün " + str(buy) + " al, gün " + str(i) + " sat."
            i = buy - 1
            j = j - 1
        steps.append({"satir": line, "aciklama": text, "gorsel": [row],
                      "tablo": profit_snapshot(profit, k, n - 1), "hucre": cell, "j": j, "i": i,
                      "bulunan_islem": len(reversed_trades)})

    trades = []
    for t in range(len(reversed_trades) - 1, -1, -1):
        trades.append(reversed_trades[t])

    result = {
        "toplam_getiri_orani": math.exp(profit[k][n - 1]) - 1,
        "islemler": trades,
        "islem_sayisi": len(trades),
    }
    row = make_row("prices", prices)
    for trade in trades:
        row["isaret"].append(trade[0])
        row["isaret"].append(trade[2])
    steps.append({"satir": line_return, "aciklama": "Sonuç: " + str(len(trades)) + " işlem, toplam getiri %"
                  + str(round(result["toplam_getiri_orani"] * 100, 2)) + ".", "gorsel": [row],
                  "tablo": profit_snapshot(profit, k, n - 1), "hucre": [k, n - 1],
                  "toplam_getiri_orani": result["toplam_getiri_orani"]})
    return result, steps
