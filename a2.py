# ==========================================
# 6. 趨勢分析：逐月（含月增減）、24 小時日變化、尖峰時段
# ==========================================
from pathlib import Path
import pandas as pd

data_path = Path("pm25_clean.csv")
df = pd.read_csv(data_path, parse_dates=["dt"])

# 防呆：若 dt 仍有解析不到的字串，先轉型並丟掉 NaT
df["dt"] = pd.to_datetime(df["dt"], errors="coerce")
df = df.dropna(subset=["dt", "pm25"]).copy()

df["year_month"] = df["dt"].dt.to_period("M").astype(str)
df["hour"] = df["dt"].dt.hour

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

# 建議順手存檔，方便後續折線圖或報告直接取用
trend_monthly.to_csv("trend_monthly.csv", encoding="utf-8-sig")

# 6-2. 24 小時日變化與尖峰時段（可接後續折線圖）
trend_hourly = (
    df.groupby("hour", observed=False)["pm25"]
    .agg(資料筆數="count", 平均數="mean", 中位數="median", 標準差="std")
    .sort_index()
)
trend_hourly[["平均數", "中位數", "標準差"]] = trend_hourly[["平均數", "中位數", "標準差"]].round(2)
peak_hours = trend_hourly.sort_values("平均數", ascending=False).head(3)
trend_hourly.to_csv("trend_hourly.csv", encoding="utf-8-sig")
print("=== 逐月趨勢 ===")
print(trend_monthly)
print("\n=== 尖峰時段 Top 3 ===")
print(peak_hours[["資料筆數", "平均數", "中位數", "標準差"]])
