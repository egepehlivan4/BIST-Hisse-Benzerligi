# Projenin tüm adımlarını sırayla çalıştırır (indirme ve benchmark HARİÇ).
# - download_data.py ayrı: internet gerektiriyor; data/raw onunla oluşturulur (önce bir kez çalıştırın).
# - benchmark.py ayrı: uzun sürüyor (~13 dk); plots.py onun results/benchmark çıktılarını kullanır.
# Çalıştırma: .venv/bin/python run_all.py

import analysis
import check_data
import clean_data
import main
import make_benchmark_data
import plots


def run_everything():
    print("===== 1) Veri temizleme =====")
    clean_data.main()

    print()
    print("===== 2) Benchmark verisi =====")
    make_benchmark_data.main()

    print()
    print("===== 3) Veri kontrolü =====")
    check_data.main()

    print()
    print("===== 4) Analizler (main.py 5. seçenek) =====")
    main.run_all("", "", "USD")
    main.run_all("2024-01-01", "2026-12-04", "TL")
    main.run_all("2024-01-01", "2026-12-04", "USD")

    print()
    print("===== 5) En fazla k işlem (dinamik programlama, USD) =====")
    analysis.k_trades_report("THYAO", "", "", "USD")
    analysis.k_trades_report("THYAO", "2024-01-01", "2026-12-04", "USD")
    analysis.k_trades_summary("", "", "USD")
    analysis.k_trades_summary("2024-01-01", "2026-12-04", "USD")

    print()
    print("===== 6) Grafikler =====")
    plots.main()

    print()
    print("Tüm adımlar tamamlandı.")


if __name__ == "__main__":
    run_everything()
