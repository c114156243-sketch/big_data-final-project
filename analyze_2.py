# ==========================================
# 6. 趨勢分析：逐月（含月增減）、24 小時日變化、尖峰時段（含內嵌折線圖）
# ==========================================
import os
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

data_path = Path("pm25_clean.csv")
df = pd.read_csv(data_path, parse_dates=["dt"])

# 防呆：若 dt 仍有解析不到的字串，先轉型並丟掉 NaT
df["dt"] = pd.to_datetime(df["dt"], errors="coerce")
df = df.dropna(subset=["dt", "pm25"]).copy()

df["year_month"] = df["dt"].dt.to_period("M").astype(str)
df["hour"] = df["dt"].dt.hour
df["小時"] = df["hour"].map(lambda h: f"{h:02d}時")

# 6-1. 逐月變化與月增減幅度
trend_monthly = (
    df.groupby("year_month", observed=False)["pm25"]
    .agg(資料筆數="count", 平均數="mean", 中位數="median", 標準差="std")
    .sort_index()
)
trend_monthly["月增減量"] = trend_monthly["平均數"].diff()
trend_monthly["月增減幅度_pct"] = trend_monthly["平均數"].pct_change() * 100

num_cols_m = ["平均數", "中位數", "標準差", "月增減量", "月增減幅度_pct"]
trend_monthly[num_cols_m] = trend_monthly[num_cols_m].round(2)
trend_monthly.index.name = "年月"
trend_monthly.to_csv("trend_monthly.csv", encoding="utf-8-sig")

# 6-2. 24 小時日變化與尖峰時段（索引改為中文「00時～23時」）
hour_order = [f"{h:02d}時" for h in range(24)]
trend_hourly = (
    df.groupby("小時", observed=False)["pm25"]
    .agg(資料筆數="count", 平均數="mean", 中位數="median", 標準差="std")
    .reindex(hour_order)
)
trend_hourly[["平均數", "中位數", "標準差"]] = trend_hourly[["平均數", "中位數", "標準差"]].round(2)
trend_hourly.index.name = "小時"

peak_hours = trend_hourly.sort_values("平均數", ascending=False).head(3)
trend_hourly.to_csv("trend_hourly.csv", encoding="utf-8-sig")

print("=== 逐月趨勢 ===")
print(trend_monthly)
print("\n=== 尖峰時段 Top 3 ===")
print(peak_hours[["資料筆數", "平均數", "中位數", "標準差"]])


def setup_chinese_font():
    for font_name in ("Microsoft JhengHei", "Noto Sans TC", "PingFang TC", "Arial Unicode MS"):
        try:
            plt.rcParams["font.sans-serif"] = [font_name]
            plt.rcParams["axes.unicode_minus"] = False
            return
        except Exception:
            continue


def build_trend_figure(monthly_df: pd.DataFrame, hourly_df: pd.DataFrame, peaks_df: pd.DataFrame) -> plt.Figure:
    """建立趨勢分析折線圖（逐月平均 + 24 小時平均，標示尖峰前 3 名）。"""
    setup_chinese_font()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 8.2), dpi=150)
    fig.patch.set_facecolor("white")

    # 上圖：2025 年逐月平均折線
    raw_x_m = monthly_df.index.astype(str)
    x_m = raw_x_m.str.removeprefix("2025-")
    # 若想改成「01月～12月」，可改用下面這行：
    # x_m = [f"{s.removeprefix('2025-')}月" for s in raw_x_m]

    y_m = monthly_df["平均數"]
    ax1.plot(x_m, y_m, marker="o", linewidth=2, color="#1f77b4", label="月平均 PM2.5")
    for x, y in zip(x_m, y_m):
        if pd.notna(y):
            ax1.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
    ax1.set_title("2025年逐月 PM2.5 平均趨勢", fontsize=12, fontweight="bold", pad=12)
    ax1.set_xlabel("月份")
    ax1.set_ylabel("PM2.5\n平均數", rotation=0, labelpad=30, va="center", ha="right")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.tick_params(axis="x", rotation=0)

    # 下圖：2025 年全天時段日變化折線
    x_h = hourly_df.index.astype(str)
    y_h = hourly_df["平均數"]
    ax2.plot(x_h, y_h, marker="o", markersize=4.5, linewidth=2, color="#d95f02", label="小時平均 PM2.5")

    # 放大下圖 Y 軸上限，替頂部標註留出安全空間
    y_min = float(y_h.min())
    y_max = float(y_h.max())
    y_pad = max((y_max - y_min) * 0.35, 0.35)
    ax2.set_ylim(y_min - (y_max - y_min) * 0.08, y_max + y_pad)

    peak_df_sorted = peaks_df.reindex([h for h in hour_order if h in peaks_df.index])
    peak_configs = [
        (-42, 18, "right"),
        (8, 22, "left"),
        (36, 10, "left"),
    ]
    for idx, (x, row) in enumerate(peak_df_sorted.iterrows()):
        y = row["平均數"]
        dx, dy, ha = peak_configs[idx % len(peak_configs)]
        ax2.scatter([x], [y], color="#b2182b", zorder=5, s=55, label="尖峰時段 Top 3" if idx == 0 else "")
        ax2.annotate(
            f"{x} ({y:.2f})",
            (x, y),
            textcoords="offset points",
            xytext=(dx, dy),
            ha=ha,
            va="center",
            fontsize=8.5,
            color="#b2182b",
            arrowprops=dict(arrowstyle="-", color="#b2182b", lw=0.8, alpha=0.75),
        )

    ax2.set_title("2025年全天時段 PM2.5 變化折線圖", fontsize=12, fontweight="bold", pad=16)
    ax2.set_xlabel("小時")
    ax2.set_ylabel("PM2.5\n平均數", rotation=0, labelpad=30, va="center", ha="right")
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.85, edgecolor="none")
    ax2.tick_params(axis="x", rotation=45)

    fig.subplots_adjust(hspace=0.45, left=0.14, right=0.97, top=0.93, bottom=0.10)
    return fig


def save_trend_figure(output_path: str = "trend_line.png", open_after: bool = False) -> Path:
    fig = build_trend_figure(trend_monthly, trend_hourly, peak_hours)
    out = Path(output_path)
    fig.savefig(out, dpi=150, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    if open_after and os.name == "nt":
        os.startfile(out)
    return out


if __name__ == "__main__":
    save_trend_figure("trend_line.png", open_after=True)
