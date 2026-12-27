import pandas as pd
from scipy import stats

# 1. 讀取清洗後的資料並補齊分組欄位
df = pd.read_csv("pm25_clean.csv")
df["dt"] = pd.to_datetime(df["dt"], errors="coerce")
df = df.dropna(subset=["dt", "pm25"]).copy()

# 平日 / 假日（用 day_of_week 避免 pandas 4 淘汰警告）
df["is_weekend"] = df["dt"].dt.day_of_week >= 5
df["day_type"] = df["is_weekend"].map({False: "平日", True: "假日"})

# 季節（曆月：3-5 春、6-8 夏、9-11 秋、12-2 冬）
month = df["dt"].dt.month
df["season"] = pd.cut(
    month,
    bins=[0, 2, 5, 8, 11, 12],
    labels=["冬", "春", "夏", "秋", "冬"],
    ordered=False,
)

# 時段（24 小時切 4 段）
hour = df["dt"].dt.hour
df["period"] = pd.cut(
    hour,
    bins=[-1, 5, 11, 17, 23],
    labels=["深夜(0-5)", "上午(6-11)", "下午(12-17)", "晚間(18-23)"],
)

# 2. 分組對照彙整函式（均值、樣本變異數 ddof=1、標準差、中位數、IQR、CV）
def summarize_group(col: str) -> pd.DataFrame:
    g = df.groupby(col, observed=False)["pm25"]
    summary = g.agg(
        count="count",
        mean="mean",
        var="var",
        std="std",
        median="median",
        q25=lambda s: s.quantile(0.25),
        q75=lambda s: s.quantile(0.75),
    )
    summary["iqr"] = summary["q75"] - summary["q25"]
    summary["cv"] = summary["std"] / summary["mean"]
    return summary.sort_values("mean", ascending=False)

summary_county = summarize_group("county")
summary_site = summarize_group("site")
summary_daytype = summarize_group("day_type")
summary_season = summarize_group("season")
summary_period = summarize_group("period")

summary_county.to_csv("summary_county.csv", encoding="utf-8-sig")
summary_site.to_csv("summary_site.csv", encoding="utf-8-sig")
summary_daytype.to_csv("summary_daytype.csv", encoding="utf-8-sig")
summary_season.to_csv("summary_season.csv", encoding="utf-8-sig")
summary_period.to_csv("summary_period.csv", encoding="utf-8-sig")

# 3. 統計檢定：兩組（平日 vs 假日）
weekday = df.loc[~df["is_weekend"], "pm25"]
weekend = df.loc[df["is_weekend"], "pm25"]

t_stat, t_p = stats.ttest_ind(weekday, weekend, equal_var=False)          # Welch's t-test (scipy內建)
u_stat, u_p = stats.mannwhitneyu(weekday, weekend, alternative="two-sided")  # Mann-Whitney U (scipy內建)

# 4. 統計檢定：多組（季節、時段、縣市 -> Kruskal-Wallis 無母數檢定）
def run_kruskal(col: str):  
    groups = [g["pm25"].to_numpy() for _, g in df.groupby(col, observed=False) if len(g) > 0]
    return stats.kruskal(*groups)   #def run_kruskal(col: str) 自訂函式

kw_season_h, kw_season_p = run_kruskal("season")
kw_period_h, kw_period_p = run_kruskal("period")
kw_county_h, kw_county_p = run_kruskal("county")

print("=== 平日 vs 假日 ===")
print(f"Welch t-test:   t = {t_stat:.4f}, p = {t_p:.4g}")
print(f"Mann-Whitney U: U = {u_stat:.0f}, p = {u_p:.4g}")

print("\n=== 多組差異（Kruskal-Wallis）===")
print(f"季節 (season): H = {kw_season_h:.4f}, p = {kw_season_p:.4g}")
print(f"時段 (period): H = {kw_period_h:.4f}, p = {kw_period_p:.4g}")
print(f"縣市 (county): H = {kw_county_h:.4f}, p = {kw_county_p:.4g}")

#a Welch's t-test（兩組：平日 vs 假日）（scipy套件函式）：在不用硬
#b Mann-Whitney U（兩組：平日 vs 假日）（scipy套件函式）：用排大小名次來比、不假設常態分配的檢定，評估兩組獨立樣本在整體分布／位置上是否存在顯著差異。
#c Kruskal-Wallis（三組以上：季節、時段、縣市）（自訂函式，底層呼叫套件函式 scipy.stats.kruskal）：把比兩組排名的做法擴充成多組，以用排大小名次來檢定三組以上獨立樣本之母體分布是否具顯著差異。