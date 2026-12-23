from pathlib import Path
import pandas as pd
from scipy import stats

# 台灣縣市名稱中英對照（涵蓋常見 City / County 與無後綴寫法）
COUNTY_MAP = {
    "Taipei City": "臺北市",
    "New Taipei City": "新北市",
    "Keelung City": "基隆市",
    "Taoyuan City": "桃園市",
    "Hsinchu City": "新竹市",
    "Hsinchu County": "新竹縣",
    "Miaoli County": "苗栗縣",
    "Taichung City": "臺中市",
    "Changhua County": "彰化縣",
    "Nantou County": "南投縣",
    "Yunlin County": "雲林縣",
    "Chiayi City": "嘉義市",
    "Chiayi County": "嘉義縣",
    "Tainan City": "臺南市",
    "Kaohsiung City": "高雄市",
    "Pingtung County": "屏東縣",
    "Yilan County": "宜蘭縣",
    "Hualien County": "花蓮縣",
    "Taitung County": "臺東縣",
    "Penghu County": "澎湖縣",
    "Kinmen County": "金門縣",
    "Lienchiang County": "連江縣",
}

# ==========================================
# 1. 讀取 2025 全年 CSV
# ==========================================
files = sorted(Path(".").glob("*.csv"))
# 【易錯點 1】排除自己產出的摘要檔與清洗檔，否則重跑時會「自己吃自己」造成重複累加或欄位錯亂
files = [f for f in files if not f.name.startswith("summary_") and f.name != "pm25_clean.csv"]

dfs = []
for f in files:
    # 【易錯點 2】編碼不一致：政府開放資料常混用 utf-8-sig / utf-8 / cp950，逐一嘗試可避免 UnicodeDecodeError
    for enc in ("utf-8-sig", "utf-8", "cp950"):
        try:
            dfs.append(pd.read_csv(f, encoding=enc))
            break
        except Exception:
            continue

# 垂直合併 12 個月資料；若各月欄名大小寫或空白不同，先在迴圈內統一會更穩
df = pd.concat(dfs, ignore_index=True)

# ==========================================
# 2. 資料清理
# ==========================================
# 統一欄名為小寫並去頭尾空白，避免 'PM2.5' / ' pm25 ' 造成 KeyError
df.columns = [c.strip().lower() for c in df.columns]

# 統一測站與縣市字串格式，並將縣市英文轉為中文
df["site"] = df["site"].astype(str).str.strip()
df["county"] = df["county"].astype(str).str.strip().replace(COUNTY_MAP)

# 【易錯點 3】日期時間與數值先轉型再過濾：errors="coerce" 會把無法解析的字串轉成 NaT/NaN，不會直接炸掉
df["dt"] = pd.to_datetime(df["datacreationdate"], errors="coerce")
df["pm25"] = pd.to_numeric(df["pm25"], errors="coerce")

# 【易錯點 4】清理順序：先丟掉時間/數值缺漏與負值異常，再依 (site, dt) 去重（避免跨月重疊快照把同一測站同小時算兩次）
df = (
    df.dropna(subset=["dt", "pm25"])
    .query("pm25 >= 0")
    .drop_duplicates(subset=["site", "dt"])
    .copy()
)

# ==========================================
# 3. 衍生分組欄位：平日/假日、季節、時段
# ==========================================
# dayofweek: 0=週一 ... 4=週五, 5=週六, 6=週日（未納入國定假日補假，報告限制條件可註明）
df["is_weekend"] = df["dt"].dt.day_of_week >= 5
df["day_type"] = df["is_weekend"].map({False: "平日", True: "假日"})

# 【易錯點 5】季節分箱：12 月跨年會同時落在「冬」標籤，pandas.cut 必須加 ordered=False 才不會報重複標籤錯
month = df["dt"].dt.month
df["season"] = pd.cut(
    month,
    bins=[0, 2, 5, 8, 11, 12],
    labels=["冬", "春", "夏", "秋", "冬"],
    ordered=False,
)

# 24 小時切 4 個時段；bins 起點用 -1 是為了包含 0 點（左開右閉區間 (-1, 5]）
hour = df["dt"].dt.hour
df["period"] = pd.cut(
    hour,
    bins=[-1, 5, 11, 17, 23],
    labels=["深夜(0-5)", "上午(6-11)", "下午(12-17)", "晚間(18-23)"],
)

# 存出清洗後主檔，方便後續畫圖或重用，不用每次重跑前處理
df.to_csv("pm25_clean.csv", index=False, encoding="utf-8-sig")

# ==========================================
# 4. 分組與對照彙整
# ==========================================
def summarize(col, label):
    # observed=False 保留 Categorical 裡即使某組為 0 筆的分類，避免漏列
    g = df.groupby(col, observed=False)["pm25"]
    out = g.agg(
        資料筆數="count",
        平均數="mean",
        樣本變異數="var",          # 【易錯點 6】pandas 預設為「樣本變異數」(ddof=1)；若要母體變異數需另外算 ddof=0
        標準差="std",
        中位數="median",
        第25百分位=lambda s: s.quantile(0.25),
        第75百分位=lambda s: s.quantile(0.75),
    )
    out["四分位距"] = out["第75百分位"] - out["第25百分位"]   # 四分位距：抗離群值
    out["變異係數"] = out["標準差"] / out["平均數"]           # 變異係數：均值不同時用來比「相對波動」

    num_cols = [c for c in out.columns if c != "資料筆數"]
    out[num_cols] = out[num_cols].round(2)

    out = out.sort_values("平均數", ascending=False)
    out.index.name = label
    return out

summary_county = summarize("county", "縣市")
summary_site = summarize("site", "測站")
summary_daytype = summarize("day_type", "平假日")
summary_season = summarize("season", "季節")
summary_period = summarize("period", "時段")

summary_county.to_csv("summary_county.csv", encoding="utf-8-sig")
summary_site.to_csv("summary_site.csv", encoding="utf-8-sig")
summary_daytype.to_csv("summary_daytype.csv", encoding="utf-8-sig")
summary_season.to_csv("summary_season.csv", encoding="utf-8-sig")
summary_period.to_csv("summary_period.csv", encoding="utf-8-sig")

# ==========================================
# 5. 統計檢定
# ==========================================
weekday_vals = df.loc[~df["is_weekend"], "pm25"]
weekend_vals = df.loc[df["is_weekend"], "pm25"]

# 【易錯點 7】樣本數極大時 p 值常小到趨近 0：Welch t-test 看均值差，Mann-Whitney U 看分配位置（較不怕偏態）
t_stat, t_p = stats.ttest_ind(weekday_vals, weekend_vals, equal_var=False)
u_stat, u_p = stats.mannwhitneyu(weekday_vals, weekend_vals, alternative="two-sided")

# 多組無母數檢定（Kruskal-Wallis）：適合季節、時段這種超過 2 組且常右偏的空氣品質資料
season_groups = [g["pm25"].values for _, g in df.groupby("season", observed=False)]
kw_season_stat, kw_season_p = stats.kruskal(*season_groups)

period_groups = [g["pm25"].values for _, g in df.groupby("period", observed=False)]
kw_period_stat, kw_period_p = stats.kruskal(*period_groups)

print("=== 平日 vs 假日 ===")
print(f"Welch t-test: t={t_stat:.2f}, p={t_p:.4g}")
print(f"Mann-Whitney U: U={u_stat:.0f}, p={u_p:.4g}")
print("=== 季節 / 時段 Kruskal-Wallis ===")
print(f"Season: H={kw_season_stat:.2f}, p={kw_season_p:.4g}")
print(f"Period: H={kw_period_stat:.2f}, p={kw_period_p:.4g}")
print("\n=== 縣市均值與變異數 Top 5 ===")
print(summary_county[["資料筆數", "平均數", "樣本變異數", "變異係數"]].head())

