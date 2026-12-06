import math


# En fazla k alım-satım işlemiyle en yüksek toplam getiri (dinamik programlama + geri izleme).
# İşlemler çakışmaz: yeni alım, önceki satımdan SONRAKİ bir günde yapılır.
# Getiri oranları çarpılarak birleştiği için log fiyat kullanılır: lp[i] = ln(prices[i]).
# Bir işlemin log kazancı lp[satış] - lp[alış]; toplam getiri oranı = exp(log kazançların toplamı) - 1.
#
# DP adımları:
# 1) Alt problem: profit[j][i] = en fazla j işlemle, 0..i günleri içinde elde edilebilecek en iyi log kazanç.
# 2) Bağıntı: profit[j][i] = max(profit[j][i-1], lp[i] + best_m)
#      - profit[j][i-1]: i. günde satış yapma (sonuç bir önceki günle aynı)
#      - lp[i] + best_m: j. işlemin satışını i. günde yap, alımı en iyi m. günde (m < i)
#      - best_m = max(profit[j-1][m-1] - lp[m]), m < i  (m. günde alınıyorsa önceki j-1 işlem
#        en geç m-1. günde bitmiş olmalı; m = 0 için profit[j-1][-1] yerine 0 kullanılır)
#      best_m her seferinde baştan aranmaz, i ilerlerken tek değişkende güncellenir: bu yüzden O(n·k).
# 3) Taban durum: profit[0][i] = 0 (işlem yok), profit[j][0] = 0 (tek günde işlem yapılamaz).
# 4) Tablo doldurma sırası: j = 1..k satır satır; her satırda i = 1..n-1 soldan sağa
#    (profit[j][i] sadece aynı satırın solunu ve bir önceki satırı kullanır).
# 5) Geri izleme: choice[j][i] = i. günde satılan j. işlemin alım günü (satış yoksa -1).
#    profit[k][n-1]'den başlayıp choice'a bakarak geriye yürünür ve işlemlerin tarihleri çıkarılır.
#
# Zaman: O(n·k)  Bellek: O(n·k) (profit ve choice tabloları)
# Dönüş: {"toplam_getiri_orani", "islemler": [(alim_tarihi, alim_fiyati, satim_tarihi, satim_fiyati, getiri)],
#         "islem_sayisi"}; kârlı işlem yoksa işlem sayısı k'dan az (0 olabilir).
def best_k_trades(prices, dates, k):
    n = len(prices)
    if n < 2:
        raise ValueError("En az 2 fiyat gerekli")
    if n != len(dates):
        raise ValueError("prices ve dates aynı uzunlukta olmalı")
    if k < 1:
        raise ValueError("k en az 1 olmalı")

    # Log fiyatlar
    lp = []
    for i in range(n):
        if prices[i] <= 0:
            raise ValueError("Fiyatlar pozitif olmalı (indeks " + str(i) + ")")
        lp.append(math.log(prices[i]))

    # Taban durum: profit[0][i] = 0 ve her satırda profit[j][0] = 0
    profit = []
    choice = []
    for j in range(k + 1):
        profit.append([0.0] * n)
        choice.append([-1] * n)

    # Tabloyu doldur: satır satır (j), her satırda soldan sağa (i)
    for j in range(1, k + 1):
        # m = 0'da alım: önceki işlem yok (0) - lp[0]
        best_m = 0.0 - lp[0]
        best_m_day = 0
        for i in range(1, n):
            # max(profit[j][i-1], lp[i] + best_m): eşitlikte satış yapmıyoruz (daha az işlem)
            if lp[i] + best_m > profit[j][i - 1]:
                profit[j][i] = lp[i] + best_m
                choice[j][i] = best_m_day
            else:
                profit[j][i] = profit[j][i - 1]

            # m = i artık sonraki günler için aday alım günü: önceki j-1 işlem en geç i-1'de biter
            if profit[j - 1][i - 1] - lp[i] > best_m:
                best_m = profit[j - 1][i - 1] - lp[i]
                best_m_day = i

    # Geri izleme: sondan başa doğru, satış yapılan günleri bul
    reversed_trades = []
    j = k
    i = n - 1
    while j > 0 and i > 0:
        if choice[j][i] == -1:
            # i. günde satış yok: bir önceki güne bak
            i = i - 1
        else:
            buy = choice[j][i]
            gain = prices[i] / prices[buy] - 1
            reversed_trades.append((dates[buy], prices[buy], dates[i], prices[i], gain))
            # Önceki işlemler alım gününden önce bitmeli
            i = buy - 1
            j = j - 1

    # Listeyi tarih sırasına çevir
    trades = []
    for t in range(len(reversed_trades) - 1, -1, -1):
        trades.append(reversed_trades[t])

    return {
        "toplam_getiri_orani": math.exp(profit[k][n - 1]) - 1,
        "islemler": trades,
        "islem_sayisi": len(trades),
    }
