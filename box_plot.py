from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(r"C:\Users\user\Desktop\big_data")
CSV_PATH = BASE_DIR / "taipei_7stations_daily_2025.csv"
OUT_PNG = BASE_DIR / "boxplot_regime_2025_h.png"
LOW_WIND_THRESHOLD = 1.8


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    df["pm25_mean"] = pd.to_numeric(df["pm25_mean"], errors="coerce")
    df["wind_mean"] = pd.to_numeric(df["wind_mean"], errors="coerce")
    df["rain_sum"] = pd.to_numeric(df["rain_sum"], errors="coerce").fillna(0)
    df = df.dropna(subset=["pm25_mean"]).copy()

    def classify(row) -> str:
        if row["rain_sum"] > 0:
            return "有雨 (rain>0)"
        if pd.notna(row["wind_mean"]) and row["wind_mean"] < LOW_WIND_THRESHOLD:
            return "無雨+低風 (悶滯)"
        return "無雨+一般/較強風"

    df["regime"] = df.apply(classify, axis=1)

    # 由上到下排列（matplotlib 橫向箱形圖會由下往上畫，因此先反轉）
    order = ["有雨 (rain>0)", "無雨+一般/較強風", "無雨+低風 (悶滯)"]
    colors = ["#22c55e", "#38bdf8", "#f59e0b"]

    data_groups = [df.loc[df["regime"] == name, "pm25_mean"].dropna().values for name in order]

    plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "PingFang TC", "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(9.2, 4.8))
    bp = ax.boxplot(
        data_groups,
        vert=False,
        tick_labels=[f"{k}\n(n={len(v)})" for k, v in zip(order, data_groups)],
        patch_artist=True,
        showfliers=True,
    )

    for patch, color in zip(bp["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.45)

    ax.axvline(15, color="#eab308", linestyle="--", linewidth=1.2, label="黃燈門檻 (15)")
    ax.axvline(35, color="#ef4444", linestyle="--", linewidth=1.2, label="紅燈門檻 (35)")

    ax.set_title("2025 臺北 7 站不同天氣型態的 PM2.5 日均分佈")
    ax.set_xlabel("PM2.5 日均 (μg/m³)")
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    ax.legend(loc="lower right")

    plt.tight_layout()
    plt.savefig(OUT_PNG, dpi=200)
    print(f"Saved: {OUT_PNG}")


if __name__ == "__main__":
    main()