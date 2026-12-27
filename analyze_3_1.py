import numpy as np
import pandas as pd

SITES_7 = ["中山", "古亭", "士林", "大同", "松山", "萬華", "陽明"]

pm_df = pd.read_csv("2025_01.csv", low_memory=False)
tp_pm = pm_df[
    pm_df["county"].astype(str).str.contains("臺北|台北", na=False)
    & pm_df["site"].isin(SITES_7)
].copy()
tp_pm["pm25"] = pd.to_numeric(tp_pm["pm25"], errors="coerce")
tp_pm.loc[tp_pm["pm25"] < 0, "pm25"] = np.nan
tp_pm["date"] = pd.to_datetime(tp_pm["datacreationdate"], errors="coerce").dt.strftime("%Y-%m-%d")

# 7 站各自日均寬表 + 7 站總平均
piv_7 = tp_pm.pivot_table(index="date", columns="site", values="pm25", aggfunc="mean")
daily_7 = tp_pm.groupby("date")["pm25"].agg(pm25_mean="mean", pm25_max="max").reset_index()