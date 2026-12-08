import pandas as pd
import streamlit as st

# Web arayüzünün ana dosyası. Çalıştırma: .venv/bin/streamlit run app.py
# st.navigation ile menüdeki sayfa adları Türkçe veriliyor.

ALGORITHM_TABLE = [
    {"Algoritma": "max_subarray_brute", "Yaklaşım": "Kaba kuvvet", "Zaman": "O(n²)", "Bellek": "O(1)"},
    {"Algoritma": "max_subarray_divide", "Yaklaşım": "Böl ve yönet", "Zaman": "O(n log n)", "Bellek": "O(log n)"},
    {"Algoritma": "max_subarray_kadane", "Yaklaşım": "Dinamik programlama (yer optimizasyonlu)", "Zaman": "O(n)", "Bellek": "O(1)"},
    {"Algoritma": "max_subarray_dp_table", "Yaklaşım": "Dinamik programlama (açık tablo)", "Zaman": "O(n)", "Bellek": "O(n)"},
    {"Algoritma": "best_k_trades", "Yaklaşım": "Dinamik programlama + geri izleme", "Zaman": "O(n·k)", "Bellek": "O(n·k)"},
    {"Algoritma": "moving_average_naive / period_return_naive", "Yaklaşım": "Kaba kuvvet", "Zaman": "O(n·k)", "Bellek": "O(n)"},
    {"Algoritma": "moving_average_sliding / period_return_sliding", "Yaklaşım": "Kayan pencere", "Zaman": "O(n)", "Bellek": "O(n)"},
    {"Algoritma": "count_inversions_naive", "Yaklaşım": "Kaba kuvvet", "Zaman": "O(n²)", "Bellek": "O(1)"},
    {"Algoritma": "count_inversions_merge", "Yaklaşım": "Böl ve yönet", "Zaman": "O(n log n)", "Bellek": "O(n)"},
    {"Algoritma": "merge_sort", "Yaklaşım": "Böl ve yönet", "Zaman": "O(n log n)", "Bellek": "O(n)"},
    {"Algoritma": "quick_sort", "Yaklaşım": "Böl ve yönet (rastgele pivot)", "Zaman": "ort. O(n log n), en kötü O(n²)", "Bellek": "O(n)"},
    {"Algoritma": "binary_search_first / _last", "Yaklaşım": "Azalt ve yönet", "Zaman": "O(log n)", "Bellek": "O(1)"},
    {"Algoritma": "linear_search", "Yaklaşım": "Kaba kuvvet", "Zaman": "O(n)", "Bellek": "O(1)"},
]


# Ana sayfa: proje özeti, algoritma tablosu ve kullanım notu.
# Zaman: O(1)  Bellek: O(1) (sabit boyutlu tablo)
def home_page():
    st.title("📈 BIST Hisse Serilerinde Algoritma Analizi", anchor=False)
    st.markdown(
        "BMT317 Algoritmalar dönem projesi. Borsa İstanbul'daki 25 büyük hissenin 2010–2026 günlük fiyatları "
        "üzerinde ders kapsamındaki algoritmaları **hazır fonksiyon kullanmadan** kodladık. "
        "En kârlı alım-satım aralığı (max subarray), en fazla k işlemle en iyi strateji (DP), hareketli ortalama "
        "(kayan pencere) ve hisse benzerliği (Kendall tau, ters çift sayımı) problemlerini çözdük. "
        "Algoritmaları hem gerçek veriye uyguladık hem de süre ve bellek açısından karşılaştırdık."
    )

    st.subheader("Algoritmalar", anchor=False)
    st.table(pd.DataFrame(ALGORITHM_TABLE))

    st.subheader("Nasıl kullanılır", anchor=False)
    st.markdown(
        "- Soldaki menüden **Algoritma Laboratuvarı** sayfasını açın.\n"
        "- Kenar çubuğundan algoritmayı ve girdiyi seçin: elle girin, rastgele üretin ya da gerçek hisse "
        "verisinden 10–15 günlük getiri (k işlemde fiyat) alın.\n"
        "- **İleri ▶ / ◀ Geri** düğmeleri veya kaydırıcı ile algoritmayı adım adım izleyin: kutular, durum "
        "değişkenleri ve gerçek kaynak koddaki çalışan satır birlikte güncellenir."
    )
    st.markdown(
        "**Sayfalar:** Algoritma Laboratuvarı (adım adım izleme), En Kârlı Aralık (tek hisse, k işlem, tüm hisseler), "
        "Hisse Benzerliği (Kendall tau, ısı haritası), Performans (benchmark grafikleri ve canlı ölçüm)."
    )
    st.page_link(lab_page, label="Algoritma Laboratuvarı'na git", icon="🔬")


st.set_page_config(page_title="BIST Algoritma Analizi", page_icon="📈", layout="wide")

home = st.Page(home_page, title="Ana Sayfa", icon="🏠", default=True)
lab_page = st.Page("pages/1_Algoritma_Laboratuvari.py", title="Algoritma Laboratuvarı", icon="🔬")
trade_page = st.Page("pages/2_En_Karli_Aralik.py", title="En Kârlı Aralık", icon="💰")
similarity_page = st.Page("pages/3_Hisse_Benzerligi.py", title="Hisse Benzerliği", icon="🔗")
performance_page = st.Page("pages/4_Performans.py", title="Performans", icon="⏱️")
navigation = st.navigation([home, lab_page, trade_page, similarity_page, performance_page])
navigation.run()
