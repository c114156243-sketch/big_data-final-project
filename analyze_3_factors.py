from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:  # 在 Interactive 視窗執行時沒有 __file__
    BASE_DIR = Path.cwd()
CSV_PATH = BASE_DIR / "taipei_7stations_daily_2025.csv"

df = pd.read_csv(CSV_PATH)
df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
df = df.dropna(subset=["date_dt", "pm25_mean"]).sort_values("date_dt").reset_index(drop=True)

# 衍生欄位：降雨、低風速、悶滯日、前一日降雨/風速（滯後 1 天）
df["is_rain"] = df["rain_sum"].fillna(0) > 0
df["low_wind"] = df["wind_mean"] < 1.8
df["stagnant"] = (~df["is_rain"]) & df["low_wind"]
df["log1p_rain"] = np.log1p(df["rain_sum"].clip(lower=0))
df["rain_lag1"] = df["rain_sum"].shift(1)
df["wind_lag1"] = df["wind_mean"].shift(1)

factors = [
    "temp_mean",
    "rain_sum",
    "log1p_rain",
    "rh_mean",
    "wind_mean",
    "gust_max",
    "rain_lag1",
    "wind_lag1",
]

# 1. 相關係數表（Pearson 與 Spearman）
rows = []
for col in factors:
    sub = df[["pm25_mean", col]].dropna()
    rows.append({
        "factor": col,
        "n": len(sub),
        "pearson_r": sub["pm25_mean"].corr(sub[col], method="pearson"),
        "spearman_rho": sub["pm25_mean"].corr(sub[col], method="spearman"),
    })
corr_df = pd.DataFrame(rows)

# 2. 天氣型態分群統計
def regime(row):
    if row["is_rain"]:
        return "有雨 (rain>0)"
    if row["low_wind"]:
        return "無雨+低風 (悶滯)"
    return "無雨+一般/較強風"

df["regime"] = df.apply(regime, axis=1)
regime_df = (
    df.groupby("regime", as_index=False)
    .agg(
        days=("pm25_mean", "count"),
        pm25_mean=("pm25_mean", "mean"),
        pm25_median=("pm25_mean", "median"),
        pm25_p75=("pm25_mean", lambda s: s.quantile(0.75)),
        wind_mean=("wind_mean", "mean"),
        rain_sum_mean=("rain_sum", "mean"),
        rh_mean=("rh_mean", "mean"),
    )
)

# 3. 匯出摘要 CSV（分兩段或另存兩檔，這裡先存總表）
corr_out = corr_df.copy()
corr_out.insert(0, "table", "correlation")
regime_out = regime_df.copy()
regime_out.insert(0, "table", "regime")
summary_out = pd.concat([corr_out, regime_out], ignore_index=True)
summary_out.to_csv(BASE_DIR / "factor_summary_2025.csv", index=False, encoding="utf-8-sig")

# 4. 畫圖（中文字型視系統可用性調整）
plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "PingFang TC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# (a) Spearman 相關長條圖
plot_corr = corr_df[corr_df["factor"].isin(["temp_mean", "rain_sum", "rh_mean", "wind_mean", "gust_max"])]
axes[0, 0].barh(plot_corr["factor"], plot_corr["spearman_rho"])
axes[0, 0].axvline(0, color="gray", linewidth=0.8)
axes[0, 0].set_title("Spearman 相關係數（vs pm25_mean）")

# (b) 分群箱型圖
order = ["無雨+低風 (悶滯)", "無雨+一般/較強風", "有雨 (rain>0)"]
box_data = [df.loc[df["regime"] == k, "pm25_mean"].dropna() for k in order]
axes[0, 1].boxplot(box_data, tick_labels=order)
axes[0, 1].set_title("不同天氣型態的 PM2.5 日均分佈")
axes[0, 1].set_ylabel("μg/m³")

# (c) 平均風速 vs PM2.5
axes[1, 0].scatter(df["wind_mean"], df["pm25_mean"], alpha=0.5, s=18)
axes[1, 0].set_xlabel("wind_mean (m/s)")
axes[1, 0].set_ylabel("pm25_mean (μg/m³)")
axes[1, 0].set_title("平均風速 vs PM2.5 日均")

# (d) 相對濕度 vs PM2.5
axes[1, 1].scatter(df["rh_mean"], df["pm25_mean"], alpha=0.5, s=18)
axes[1, 1].set_xlabel("rh_mean (%)")
axes[1, 1].set_ylabel("pm25_mean (μg/m³)")
axes[1, 1].set_title("平均相對濕度 vs PM2.5 日均")

plt.tight_layout()
plt.savefig(BASE_DIR / "factor_analysis_2025.png", dpi=180)
print("Saved factor_summary_2025.csv and factor_analysis_2025.png")
print(corr_df.to_string(index=False))
print(regime_df.to_string(index=False))