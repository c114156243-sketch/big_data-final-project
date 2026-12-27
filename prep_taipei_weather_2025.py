import json
import numpy as np
import pandas as pd

# 1. 讀取原始逐時氣象資料（保留 raw 檔不被手動修改）
df = pd.read_csv("taiwan_islands_weather_2025.csv", low_memory=False)

# 2. 篩選臺北站（測站代碼 466920），避免多站資料混入單站日曆
tp = df[df["測站代碼"].astype(str) == "466920"].copy()

# 3. 解析日期時間欄位；無法解析的轉為 NaT
tp["dt"] = pd.to_datetime(tp["日期時間"], errors="coerce")

# 4. 數值欄位轉型並清洗異常缺測碼（如 2025/4/22 20:00 的 -99.5、-9995.0）
num_cols = ["氣溫(℃)", "相對濕度(%)", "降水量(mm)", "平均風速(m/s)", "最大陣風(m/s)"]
for c in num_cols:
    tp[c] = pd.to_numeric(tp[c], errors="coerce")
    tp.loc[tp[c] < 0, c] = np.nan

# 5. 逐時聚合至每日口徑：
#    - 溫度/濕度/平均風速取日均，並保留高低溫與最大陣風供 hover 檢視
#    - 降水量取日累積（sum），讓 0.0 mm 保留為「無雨」而非缺測
tp["date"] = tp["dt"].dt.strftime("%Y-%m-%d")
daily = (
    tp.groupby("date")
    .agg(
        temp_mean=("氣溫(℃)", "mean"),
        temp_max=("氣溫(℃)", "max"),
        temp_min=("氣溫(℃)", "min"),
        rh_mean=("相對濕度(%)", "mean"),
        rain_sum=("降水量(mm)", "sum"),
        wind_mean=("平均風速(m/s)", "mean"),
        gust_max=("最大陣風(m/s)", "max"),
    )
    .reset_index()
)

# 6. 轉為前端日曆好用的 JSON 陣列（NaN 轉為 JSON null）
records = [
    {
        "date": r["date"],
        "temp": None if pd.isna(r["temp_mean"]) else round(float(r["temp_mean"]), 1),
        "temp_max": None if pd.isna(r["temp_max"]) else round(float(r["temp_max"]), 1),
        "temp_min": None if pd.isna(r["temp_min"]) else round(float(r["temp_min"]), 1),
        "rain": None if pd.isna(r["rain_sum"]) else round(float(r["rain_sum"]), 1),
        "wind": None if pd.isna(r["wind_mean"]) else round(float(r["wind_mean"]), 2),
        "gust": None if pd.isna(r["gust_max"]) else round(float(r["gust_max"]), 1),
        "humidity": None if pd.isna(r["rh_mean"]) else round(float(r["rh_mean"]), 1),
    }
    for _, r in daily.iterrows()
]

with open("taipei_daily_2025.json", "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)