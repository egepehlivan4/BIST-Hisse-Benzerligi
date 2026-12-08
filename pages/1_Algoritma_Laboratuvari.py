import datetime
import html
import inspect
import math
import os
import random
import time

import streamlit as st

from max_subarray import max_subarray_brute, max_subarray_divide, max_subarray_kadane, max_subarray_dp_table
from max_subarray import max_crossing
from sliding_window import moving_average_sliding
from inversions import count_inversions_merge
from sorting import quick_sort, merge_sort
from searching import binary_search_first
from k_transactions import best_k_trades
from data_loader import TICKERS, log_returns
from ui_common import load_stock_cached, format_tr
import viz_steps

# Algoritma bilgileri: gösterilen kaynak fonksiyon, açıklama, karmaşıklık, girdi türü
ALGORITHMS = {
    "Kadane (max subarray)": {
        "func": max_subarray_kadane, "girdi": "getiri",
        "aciklama": "Dizi soldan sağa bir kez gezilir. current_sum, o anki elemanda biten en iyi toplamdır: "
                    "önceki toplam negatifse yeniden başlanır, değilse aralık uzatılır. "
                    "Görülen en büyük current_sum en kârlı aralığı verir.",
        "zaman": "O(n)", "bellek": "O(1)",
    },
    "Kaba kuvvet (max subarray)": {
        "func": max_subarray_brute, "girdi": "getiri",
        "aciklama": "Her başlangıç noktası için toplam biriktirilerek bütün (start, end) aralıkları denenir. "
                    "Basit ama yavaş; en fazla 12 elemanlık girdi gösterilir.",
        "zaman": "O(n²)", "bellek": "O(1)",
    },
    "Böl ve yönet (max subarray)": {
        "func": max_subarray_divide, "girdi": "getiri",
        "aciklama": "Dizi ortadan ikiye bölünür. En iyi aralık ya sol yarıda, ya sağ yarıda ya da ortayı keser. "
                    "Üç aday hesaplanır ve en büyüğü seçilir.",
        "zaman": "O(n log n)", "bellek": "O(log n)",
    },
    "DP tablosu (max subarray)": {
        "func": max_subarray_dp_table, "girdi": "getiri",
        "aciklama": "dp[i], i. indekste biten en iyi aralığın toplamıdır: dp[i] = max(arr[i], dp[i-1] + arr[i]). "
                    "Tablo soldan sağa dolar, sonra en büyük dp değeri aranır. Kadane bunun yer tasarruflu halidir.",
        "zaman": "O(n)", "bellek": "O(n)",
    },
    "Kayan pencere (hareketli ortalama)": {
        "func": moving_average_sliding, "girdi": "getiri",
        "aciklama": "İlk pencerenin toplamı bir kez hesaplanır. Sonra her adımda pencereye giren eleman eklenir, "
                    "çıkan eleman çıkarılır. Naif yöntem her pencereyi baştan toplar.",
        "zaman": "O(n)", "bellek": "O(n - k + 1)",
    },
    "Merge ile ters çift sayımı": {
        "func": count_inversions_merge, "girdi": "getiri",
        "aciklama": "Merge sort yapılırken ters çiftler sayılır. Birleştirmede sağdaki eleman önce alınırsa, "
                    "soldaki kalan bütün elemanlarla ters çift oluşturur: sayaca len(left) - i eklenir.",
        "zaman": "O(n log n)", "bellek": "O(n)",
    },
    "Quick sort": {
        "func": quick_sort, "girdi": "getiri",
        "aciklama": "Rastgele bir pivot seçilir, liste küçük / eşit / büyük olarak üçe bölünür ve küçük ile "
                    "büyük listeler özyinelemeyle sıralanır. Tekrar edilebilirlik için seed sabittir.",
        "zaman": "ortalama O(n log n), en kötü O(n²)", "bellek": "O(n)",
    },
    "Binary search": {
        "func": binary_search_first, "girdi": "getiri",
        "aciklama": "Sıralı listede target'tan büyük veya eşit ilk eleman aranır. Her adımda ortadaki eleman "
                    "karşılaştırılır ve arama aralığı yarıya iner. Girdi önce kendi merge_sort'umuzla sıralanır.",
        "zaman": "O(log n)", "bellek": "O(1)",
    },
    "En fazla k işlem (DP)": {
        "func": best_k_trades, "girdi": "fiyat",
        "aciklama": "profit[j][i]: en fazla j işlemle 0..i günlerinde elde edilebilecek en iyi log kazanç. "
                    "Tablo satır satır dolar; best_m en iyi alım gününü tek değişkende tutar. "
                    "Sonra choice tablosuyla geri izlenerek işlemler bulunur.",
        "zaman": "O(n·k)", "bellek": "O(n·k)",
    },
}

# Durum tablosunda gösterilmeyen (ayrı çizilen) anahtarlar
SPECIAL_KEYS = ["satir", "aciklama", "gorsel", "tablo", "hucre", "fonksiyon"]

# Adımda "fonksiyon" anahtarı varsa (ör. böl-yönet içindeki max_crossing) gösterilecek yardımcı fonksiyon
HELPER_FUNCTIONS = {"max_crossing": max_crossing}

# "Elle gir" için hazır örnekler (raporla aynı). Algoritma adı -> [(seçenek adı, sayılar), ...]
SUBARRAY_EXAMPLE = [("Rapor örneği: [-2, 3, -1, 2, -4, 1]", "-2, 3, -1, 2, -4, 1")]
PRESETS = {
    "Kadane (max subarray)": SUBARRAY_EXAMPLE,
    "Kaba kuvvet (max subarray)": SUBARRAY_EXAMPLE,
    "Böl ve yönet (max subarray)": SUBARRAY_EXAMPLE,
    "DP tablosu (max subarray)": SUBARRAY_EXAMPLE,
    "Merge ile ters çift sayımı": [("Rapor örneği: [2, 4, 1, 3, 5]", "2, 4, 1, 3, 5")],
    "En fazla k işlem (DP)": [("Rapor örneği: [1, 3, 2, 5]", "1, 3, 2, 5")],
}
OWN_NUMBERS = "Kendi sayılarım"

# Elle girilen sayıların sınırları: çok büyük / çok küçük değerlerde math.exp ve float() taşar.
# Fiyatlar 0,01 ile 10^9 arasındaysa en fazla 3 işlemin log kazancı 3·ln(10^11) ≈ 76 olur (exp sınırı ≈ 709).
INPUT_LIMIT = 10 ** 9
PRICE_MIN = 0.01

# Otomatik oynatma hızları (saniye)
SPEEDS = [0.5, 1.0, 2.0]

# Kod penceresinde çalışan satırın üstünde ve altında gösterilen satır sayısı
CODE_CONTEXT = 5

# Başlık ve üst boşluğu küçült: 1440x900 ekranda adım, değişkenler ve kod kaydırmadan sığsın
COMPACT_CSS = "<style>.block-container{padding-top:2.2rem;padding-bottom:1rem}</style>"


# Değeri ekranda kısa göstermek için metne çevirir (listeler ve demetler eleman eleman, boş değer "–").
# Zaman: O(eleman sayısı)  Bellek: O(eleman sayısı)
def fmt(value):
    if value is None or value == "-" or value == "":
        return "–"
    if isinstance(value, float):
        if math.isfinite(value) and value == int(value) and abs(value) < 1e15:
            return str(int(value))
        return str(round(value, 4))
    if isinstance(value, list) or isinstance(value, tuple):
        parts = []
        for item in value:
            parts.append(fmt(item))
        return "[" + ", ".join(parts) + "]"
    return str(value)


# "1, -2.5, 3" gibi metni sayı listesine çevirir (tam sayılar int kalır). Hatalıysa None döner.
# Zaman: O(metin uzunluğu)  Bellek: O(n)
def parse_numbers(text):
    values = []
    for part in text.split(","):
        part = part.strip()
        if part == "":
            continue
        try:
            values.append(int(part))
        except ValueError:
            try:
                number = float(part)
            except ValueError:
                return None
            # "nan", "inf" gibi değerler geçerli girdi değil
            if not math.isfinite(number):
                return None
            values.append(number)
    return values


# Kenar çubuğundan girdiyi okur.
# Dönüş: (değerler, hata_mesajı, gün_etiketleri) — gün etiketleri sadece gerçek veride (gg.aa), yoksa None.
# Zaman: O(log N + gün) (N = hissenin gün sayısı; binary search)  Bellek: O(gün)
def read_input(name, input_type):
    mode = st.sidebar.radio("Girdi", ["Elle gir", "Rastgele üret", "Gerçek veriden"], key="girdi_modu")

    if mode == "Elle gir":
        if input_type == "fiyat":
            own_text = "10, 12, 11, 15, 9, 13, 14, 8, 12"
        else:
            own_text = "-2, 1, -3, 4, -1, 2, 1, -5, 4"
        options = []
        texts = {}
        for preset in PRESETS.get(name, []):
            options.append(preset[0])
            texts[preset[0]] = preset[1]
        options.append(OWN_NUMBERS)
        texts[OWN_NUMBERS] = own_text
        choice = st.sidebar.selectbox("Hazır örnek", options)
        # Seçenek değişince metin kutusu o örnekle yeniden dolsun diye anahtar seçeneğe bağlı
        text = st.sidebar.text_input("Sayılar (virgülle)", texts[choice], key="sayilar_" + choice)
        values = parse_numbers(text)
        if values is None or len(values) == 0:
            return None, "Sayılar virgülle ayrılmış olmalı, ör. 1, -2, 3.5", None
        for value in values:
            if abs(value) > INPUT_LIMIT:
                return None, "Sayılar −1.000.000.000 ile 1.000.000.000 arasında olmalı.", None
        if input_type == "fiyat":
            if len(values) < 2:
                return None, "En az 2 fiyat girin.", None
            for value in values:
                if value < PRICE_MIN:
                    return None, "Fiyatlar 0,01 veya daha büyük olmalı.", None
        return values, None, None

    if mode == "Rastgele üret":
        size = st.sidebar.slider("Boyut", 2, 12, 8)
        seed = st.sidebar.number_input("Seed", 0, 10000, 42)
        generator = random.Random(int(seed))
        values = []
        price = 20
        for i in range(size):
            if input_type == "fiyat":
                # Rastgele yürüyüş: fiyat her gün biraz değişir, 1'in altına düşmez
                price = max(1, price + generator.randint(-3, 3))
                values.append(price)
            else:
                values.append(generator.randint(-9, 9))
        return values, None, None

    # Gerçek veriden
    ticker = st.sidebar.selectbox("Hisse", TICKERS)
    start_date = st.sidebar.date_input("Başlangıç tarihi", datetime.date(2024, 1, 2),
                                       min_value=datetime.date(2010, 1, 4), max_value=datetime.date(2026, 11, 1))
    days = st.sidebar.slider("Gün sayısı", 10, 15, 12)
    try:
        dates, prices = load_stock_cached(ticker)
    except FileNotFoundError:
        return None, "Temiz veri bulunamadı (data/clean). Önce veri hattını çalıştırın.", None

    # Başlangıç indeksini kendi binary search'ümüzle buluyoruz
    start_index = binary_search_first(dates, str(start_date))
    # Fiyat modunda days fiyat, getiri modunda days + 1 fiyat gerekir
    needed = days + 1
    if input_type == "fiyat":
        needed = days
    if start_index == -1 or start_index + needed > len(prices):
        return None, "Bu tarihten sonra yeterli veri yok.", None

    if input_type == "fiyat":
        # Fiyat modunda days fiyat kullanılır: son gün start_index + days - 1
        st.sidebar.caption(dates[start_index] + " – " + dates[start_index + days - 1])
        values = []
        labels = []
        for i in range(start_index, start_index + days):
            values.append(round(prices[i], 2))
            # 'YYYY-MM-DD' -> 'gg.aa'
            labels.append(dates[i][8:10] + "." + dates[i][5:7])
        return values, None, labels

    # days + 1 fiyattan days tane log getiri, yüzde olarak
    st.sidebar.caption(dates[start_index] + " – " + dates[start_index + days])
    returns = log_returns(prices[start_index:start_index + days + 1])
    values = []
    for value in returns:
        values.append(round(value * 100, 2))
    return values, None, None


# Seçilen algoritmayı viz_steps ile ve gerçek fonksiyonla çalıştırır. Dönüş: (viz_sonuç, adımlar, gerçek_sonuç).
# Zaman: seçilen algoritmanın karmaşıklığı  Bellek: O(adım sayısı)
def run_algorithm(name, values, params):
    if name == "Kadane (max subarray)":
        result, steps = viz_steps.kadane_steps(values)
        return result, steps, max_subarray_kadane(values)
    if name == "Kaba kuvvet (max subarray)":
        result, steps = viz_steps.brute_steps(values)
        return result, steps, max_subarray_brute(values)
    if name == "Böl ve yönet (max subarray)":
        result, steps = viz_steps.divide_steps(values)
        return result, steps, max_subarray_divide(values, 0, len(values) - 1)
    if name == "DP tablosu (max subarray)":
        result, steps = viz_steps.dp_table_steps(values)
        return result, steps, max_subarray_dp_table(values)
    if name == "Kayan pencere (hareketli ortalama)":
        result, steps = viz_steps.sliding_window_steps(values, params["k"])
        return result, steps, moving_average_sliding(values, params["k"])
    if name == "Merge ile ters çift sayımı":
        result, steps = viz_steps.merge_inversions_steps(values)
        return result, steps, count_inversions_merge(values)
    if name == "Quick sort":
        result, steps = viz_steps.quick_sort_steps(values)
        return result, steps, quick_sort(values)
    if name == "Binary search":
        result, steps = viz_steps.binary_search_steps(values, params["target"])
        return result, steps, binary_search_first(values, params["target"])
    days = list(range(len(values)))
    result, steps = viz_steps.k_trades_steps(values, params["k"])
    return result, steps, best_k_trades(values, days, params["k"])


# Bir kutu satırını HTML olarak çizer (renk anlamları: bkz. LEGEND).
# label: satır başlığı; index_labels: kutuların altındaki yazılar (None ise indeks).
# Zaman: O(n)  Bellek: O(n)
def render_row(row, label, index_labels):
    boxes = ""
    for index in range(len(row["dizi"])):
        background = "#ffffff"
        border = "1px solid #999"
        opacity = "1"
        if row["aralik"] is not None and row["aralik"][0] <= index <= row["aralik"][1]:
            background = "#cfe8ff"
        if index in row["isaret"]:
            background = "#ffb74d"
        if row["en_iyi"] is not None and row["en_iyi"][0] <= index <= row["en_iyi"][1]:
            border = "3px solid #2e7d32"
        if row["etkin"] is not None and not (row["etkin"][0] <= index <= row["etkin"][1]):
            background = "#eeeeee"
            opacity = "0.35"
        under = str(index)
        if index_labels is not None and len(index_labels) == len(row["dizi"]):
            under = index_labels[index]
        boxes = boxes + ("<div style='display:inline-block;text-align:center;margin:2px;opacity:" + opacity + "'>"
                         "<div style='min-width:52px;padding:7px 4px;background:" + background + ";border:" + border
                         + ";border-radius:6px;font-family:monospace;color:#000'>" + html.escape(fmt(row["dizi"][index]))
                         + "</div><div style='font-size:11px;color:#888'>" + html.escape(under) + "</div></div>")
    if len(row["dizi"]) == 0:
        boxes = "<span style='color:#888'>(boş)</span>"
    return ("<div style='margin-bottom:4px'><b style='font-family:monospace'>" + html.escape(label)
            + "</b><br>" + boxes + "</div>")


LEGEND = ("<div style='font-size:12px;color:#666;white-space:nowrap'>"
          "<span style='background:#ffb74d;padding:0 8px'>&nbsp;</span> bakılan / mid / pivot &nbsp;&nbsp;"
          "<span style='background:#cfe8ff;padding:0 8px'>&nbsp;</span> aralık / pencere &nbsp;&nbsp;"
          "<span style='border:2px solid #2e7d32;padding:0 6px'>&nbsp;</span> en iyi / sonuç &nbsp;&nbsp;"
          "<span style='background:#eee;opacity:0.5;padding:0 8px'>&nbsp;</span> bu çağrının dışında</div>")


# DP tablosunu HTML tablo olarak çizer; o anki hücre sarı.
# Zaman: O(satır × sütun)  Bellek: O(satır × sütun)
def render_table(table, cell, column_labels):
    text = "<table style='border-collapse:collapse;font-family:monospace;font-size:13px'><tr><th></th>"
    for column_label in column_labels:
        text = text + "<th style='padding:3px 7px;border:1px solid #ccc'>" + html.escape(str(column_label)) + "</th>"
    text = text + "</tr>"
    for r in range(len(table["satirlar"])):
        text = text + "<tr><th style='padding:3px 7px;border:1px solid #ccc'>" + table["satir_adlari"][r] + "</th>"
        for c in range(len(table["satirlar"][r])):
            value = table["satirlar"][r][c]
            style = "padding:3px 7px;border:1px solid #ccc;text-align:right"
            if cell is not None and cell[0] == r and cell[1] == c:
                style = style + ";background:#fff176;font-weight:bold;color:#000"
            shown = ""
            if value is not None:
                shown = fmt(value)
            text = text + "<td style='" + style + "'>" + shown + "</td>"
        text = text + "</tr>"
    return text + "</table>"


# Merge sort özyineleme ağacı: her seviyedeki parçalar; o anki parça sarı.
# Zaman: O(adım sayısı × çağrı sayısı)  Bellek: O(çağrı sayısı)
def render_merge_tree(values, steps, step):
    calls = []
    for s in steps:
        call = (s["derinlik"], s["bas"], s["son"])
        if call not in calls:
            calls.append(call)
    max_depth = 0
    for call in calls:
        max_depth = max(max_depth, call[0])

    text = "<div style='font-family:monospace;font-size:13px'>"
    for depth in range(max_depth + 1):
        text = text + "<div style='margin:3px 0'>seviye " + str(depth) + ": "
        for call in calls:
            if call[0] != depth or call[2] < call[1]:
                continue
            style = "display:inline-block;margin:0 4px;padding:2px 6px;border:1px solid #999;border-radius:4px"
            if call[0] == step["derinlik"] and call[1] == step["bas"] and call[2] == step["son"]:
                style = style + ";background:#fff176;color:#000;font-weight:bold"
            text = text + "<span style='" + style + "'>" + html.escape(fmt(values[call[1]:call[2] + 1])) + "</span>"
        text = text + "</div>"
    return text + "</div>"


# Değişkenler tablosu: küçük HTML tablo (st.table'dan daha az yer kaplar).
# Zaman: O(değişken sayısı)  Bellek: O(değişken sayısı)
def render_variables(rows):
    text = "<table style='border-collapse:collapse;font-size:13px;width:100%'>"
    for row in rows:
        text = (text + "<tr><td style='padding:2px 8px;border-bottom:1px solid #e5e5e5;font-family:monospace;"
                "color:#555'>" + html.escape(row[0]) + "</td><td style='padding:2px 8px;border-bottom:1px solid "
                "#e5e5e5;font-family:monospace;font-weight:bold'>" + html.escape(row[1]) + "</td></tr>")
    return text + "</table>"


# Gerçek kaynak kodu satır numaralarıyla çizer; o adımda çalışan satır sarı.
# context None ise tüm fonksiyon, sayıysa çalışan satırın context satır üstü ve altı.
# Zaman: O(fonksiyon satır sayısı)  Bellek: O(fonksiyon satır sayısı)
def render_source(func, active_line, context):
    lines, first_line = inspect.getsourcelines(func)
    first_index = 0
    last_index = len(lines) - 1
    if context is not None:
        active_index = active_line - first_line
        first_index = max(0, active_index - context)
        last_index = min(len(lines) - 1, active_index + context)

    # pre-wrap: uzun satır kesilmez, alt satıra kayar; boşluklar (girinti) korunur.
    # padding-left + negatif text-indent: kayan devam satırı numara sütununun sağından başlar.
    text = ("<pre style='font-size:11.5px;line-height:1.4;background:#f7f7f7;color:#222;padding:6px 8px;"
            "border-radius:6px;margin:0;white-space:pre-wrap;word-break:break-word'>")
    line_style = "display:block;padding-left:6ch;text-indent:-6ch"
    for index in range(first_index, last_index + 1):
        number = first_line + index
        line_text = html.escape(lines[index].rstrip("\n"))
        if number == active_line:
            text = (text + "<span style='" + line_style + ";background:#fff176;font-weight:bold'>"
                    + str(number).rjust(4) + "  " + line_text + "</span>")
        else:
            text = text + "<span style='" + line_style + "'>" + str(number).rjust(4) + "  " + line_text + "</span>"
    return text + "</pre>"


# Adım düğmeleri ve kaydırıcı için geri çağırmalar.
# "adim" 0'dan başlayan gerçek adım indeksi; kaydırıcı ("kaydirici") 1..N gösterir.
# Zaman: O(1)  Bellek: O(1)
def go_back():
    st.session_state["adim"] = max(0, st.session_state["adim"] - 1)
    st.session_state["oynuyor"] = False


# Zaman: O(1)  Bellek: O(1)
def go_forward(last_step):
    st.session_state["adim"] = min(last_step, st.session_state["adim"] + 1)
    st.session_state["oynuyor"] = False


# Zaman: O(1)  Bellek: O(1)
def go_start():
    st.session_state["adim"] = 0
    st.session_state["oynuyor"] = False


# Zaman: O(1)  Bellek: O(1)
def slider_changed():
    st.session_state["adim"] = st.session_state["kaydirici"] - 1
    st.session_state["oynuyor"] = False


# Oynat / Durdur: sondayken Oynat'a basılırsa baştan başlar.
# Zaman: O(1)  Bellek: O(1)
def toggle_play(last_step):
    if st.session_state["oynuyor"]:
        st.session_state["oynuyor"] = False
    else:
        if st.session_state["adim"] >= last_step:
            st.session_state["adim"] = 0
        st.session_state["oynuyor"] = True


# ---------- Sayfa ----------

st.html(COMPACT_CSS)
st.title("🔬 Algoritma Laboratuvarı", anchor=False)

name = st.sidebar.selectbox("Algoritma", list(ALGORITHMS.keys()))
info = ALGORITHMS[name]
values, error, day_labels = read_input(name, info["girdi"])
if values is None:
    st.warning(error)
    st.stop()

# Gerçek veriden mi? (satır başlıkları buna göre)
real_data = st.session_state.get("girdi_modu") == "Gerçek veriden"

# Algoritmaya özel parametreler
params = {}
if name == "Kayan pencere (hareketli ortalama)":
    if len(values) < 2:
        # Tek elemanda kaydırıcının alt ve üst sınırı aynı olur; k = 1 tek seçenek
        params["k"] = 1
    else:
        params["k"] = st.sidebar.slider("Pencere boyutu k", 1, len(values), min(3, len(values)))
if name == "Binary search":
    values = merge_sort(values)
    params["target"] = st.sidebar.number_input("Aranan değer (target)", value=float(values[len(values) // 2]))
if name == "En fazla k işlem (DP)":
    params["k"] = st.sidebar.slider("En fazla işlem sayısı k", 1, 3, 2)
if name == "Kaba kuvvet (max subarray)" and len(values) > viz_steps.BRUTE_MAX_SIZE:
    st.warning("Kaba kuvvet görselleştirmesi en fazla " + str(viz_steps.BRUTE_MAX_SIZE) + " eleman alır.")
    st.stop()
speed = st.sidebar.select_slider("Oynatma hızı (sn / adım)", SPEEDS, value=1.0)

st.caption(info["aciklama"] + " **Zaman:** " + info["zaman"] + " · **Bellek:** " + info["bellek"])

viz_result, steps, real_result = run_algorithm(name, values, params)
last_step = len(steps) - 1

# Girdi ya da algoritma değişince adımı başa al ve oynatmayı durdur
signature = name + str(values) + str(params)
if st.session_state.get("imza") != signature:
    st.session_state["imza"] = signature
    st.session_state["adim"] = 0
    st.session_state["oynuyor"] = False
st.session_state["adim"] = min(st.session_state.get("adim", 0), last_step)
if "oynuyor" not in st.session_state:
    st.session_state["oynuyor"] = False

# Adım kontrolü: düğmeler + 1..N kaydırıcı
col1, col2, col3, col4, col5 = st.columns([1, 1, 1, 1.2, 1.6])
col1.button("◀ Geri", on_click=go_back, width="stretch")
col2.button("İleri ▶", on_click=go_forward, args=(last_step,), width="stretch")
col3.button("Başa dön", on_click=go_start, width="stretch")
play_label = "▶ Oynat"
if st.session_state["oynuyor"]:
    play_label = "⏸ Durdur"
col4.button(play_label, on_click=toggle_play, args=(last_step,), width="stretch")
col5.html("<div style='font-size:1.4rem;font-weight:600;padding-top:2px'>Adım " + str(st.session_state["adim"] + 1)
          + " / " + str(len(steps)) + "</div>")
if last_step > 0:
    st.session_state["kaydirici"] = st.session_state["adim"] + 1
    st.slider("Adım", 1, len(steps), key="kaydirici", on_change=slider_changed, label_visibility="collapsed")

step = steps[st.session_state["adim"]]
# Açıklama HTML olarak gösterilir: "2. günde" gibi metinler Markdown numaralı listesi sanılmasın
st.html("<div style='background:#e8f1fb;color:#0b3d6e;border-radius:8px;padding:10px 14px;font-size:15px'>"
        + html.escape(step["aciklama"]) + "</div>")

# Sol: dizi görselleştirmesi ve tablolar. Sağ: değişkenler ve kısa kod penceresi.
left_col, right_col = st.columns([3, 2])
with left_col:
    boxes = ""
    for row in step["gorsel"]:
        label = row["etiket"]
        if real_data and (label == "arr" or label == "dizi"):
            label = "arr (günlük log getiri, %)"
        if real_data and label == "prices":
            label = "prices (fiyat, TL)"
        boxes = boxes + render_row(row, label, day_labels)
    st.html(boxes)
    st.html(LEGEND)

    if "tablo" in step:
        column_labels = list(range(len(values)))
        if name == "En fazla k işlem (DP)":
            st.markdown("**profit tablosu** (satır j = işlem sayısı, sütun = gün; log kazanç; "
                        "toplam getiri = e^değer − 1)")
            if day_labels is not None:
                column_labels = day_labels
        else:
            st.markdown("**dp ve start tabloları** (sütun i = indeks)")
        st.html(render_table(step["tablo"], step["hucre"], column_labels))
    if name == "Merge ile ters çift sayımı":
        st.markdown("**Özyineleme ağacı** (sarı: şu anki çağrı, seviye " + str(step["derinlik"]) + ")")
        st.html(render_merge_tree(values, steps, step))

with right_col:
    variable_rows = []
    for key in step:
        if key not in SPECIAL_KEYS:
            variable_rows.append([key, fmt(step[key])])
    # k işlem: o anki hücrenin log kazancını getiri yüzdesine çevir
    if name == "En fazla k işlem (DP)":
        percent = "–"
        if step["hucre"] is not None:
            log_gain = step["tablo"]["satirlar"][step["hucre"][0]][step["hucre"][1]]
            if log_gain is not None:
                percent = "%" + format_tr((math.exp(log_gain) - 1) * 100, 2)
        variable_rows.append(["toplam getiri %", percent])
    st.markdown("**Değişkenler**")
    if len(variable_rows) > 0:
        st.html(render_variables(variable_rows))

    # Gerçek kaynak kod (adım bir yardımcı fonksiyondaysa onun kodu): kısa pencere + tümü expander'da
    shown_func = info["func"]
    if "fonksiyon" in step:
        shown_func = HELPER_FUNCTIONS[step["fonksiyon"]]
    st.markdown("**Kod** · `" + inspect.getsourcefile(shown_func).split(os.sep)[-1] + "` → `" + shown_func.__name__
                + "` (sarı: çalışan satır)")
    st.html(render_source(shown_func, step["satir"], CODE_CONTEXT))
    with st.expander("Tüm fonksiyonu göster"):
        st.html(render_source(shown_func, step["satir"], None))

# Sonuç
st.subheader("Sonuç", anchor=False)
st.write("Gerçek fonksiyonun sonucu (`" + info["func"].__name__ + "`):")
st.code(fmt(real_result))
if real_result == viz_result:
    st.success("viz_steps sonucu ile aynı ✓")
else:
    st.error("viz_steps sonucu farklı ✗: " + fmt(viz_result))

# Otomatik oynatma: bekle, bir adım ilerle, sayfayı yeniden çalıştır; sonda dur
if st.session_state["oynuyor"]:
    if st.session_state["adim"] < last_step:
        time.sleep(speed)
        st.session_state["adim"] = st.session_state["adim"] + 1
        st.rerun()
    else:
        st.session_state["oynuyor"] = False
        st.rerun()
