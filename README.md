# 空氣品質穩定度分析：以 PM2.5 平均值與變異數比較為例

大數據倉儲 期末專題。以 2025 年全年 PM2.5 小時資料，比較各測站、縣市、平假日、季節與時段的平均值與變異數，並結合氣象資料分析臺北 7 個測站的 PM2.5 與天氣因子關聯。

**啟動入口：`main.py`**（在專案資料夾內執行 `py main.py`）。主程式依序呼叫三組副程式，最後自動驗證結果。

## 資料來源

| 資料 | 來源 | 檔案 |
| --- | --- | --- |
| PM2.5 小時資料（2025 全年，約 80 測站、22 縣市） | 環境部開放資料 aqx_p_02（見 `resource.md`） | `2025_01.csv` ~ `2025_12.csv` |
| 逐時氣象資料（氣溫、濕度、降水量、風速、陣風；11 測站） | 氣象署觀測資料（手動下載 CSV） | `taiwan_islands_weather_2025.csv` |

12 月原始檔同時含中文與英文站名兩套重複資料，清理時只保留中文站名列。

## 檔案與模組

專案由 1 個主程式與 3 組副程式組成，各組依職責分工：

| 角色 | 檔案 | 說明 |
| --- | --- | --- |
| 主程式（啟動入口） | `main.py` | `Pipeline` 類別依序呼叫各副程式、檢查輸入、驗證輸出 |
| 副程式一：資料處理 | `analyze_1.py` | 讀取 12 個月資料、清理（移除 12 月英文站名重複列、缺漏值與負值）、分組統計（縣市、測站、平假日、季節、時段）、Welch t、Mann-Whitney U、Kruskal-Wallis、分組長條圖 |
| | `analyze_2.py` | 逐月趨勢與月增減、24 小時變化、尖峰時段 Top 3、折線圖 |
| 副程式二：臺北氣象分析 | `analyze_3_2.py` | 臺北 7 站日均 PM2.5 與氣象日資料合併，輸出互動月曆 |
| | `analyze_3_factors.py` | Pearson 與 Spearman 相關、天氣型態分群（有雨、悶滯、一般風）、圖表 |
| 副程式三：視覺化 | `box_plot.py` | 天氣型態箱形圖，標示 15 與 35 μg/m³ 門檻 |
| | `scatter_plot.py`、`build_calander_2025.py`、`full_view.py` | 選用（`--html`）：互動式 HTML 儀表板、月曆與完整檢視頁面 |
| 輔助工具 | `rename_file.py` | 把下載的原始檔改名為 `2025_MM.csv` |
| | `prep_taipei_weather_2025.py` | 把臺北站氣象資料整理成每日 JSON（`taipei_daily_2025.json`） |

## 程式設計要素與用途

| 類型 | 名稱與位置 | 用途 |
| --- | --- | --- |
| 類別 | `Step`（`main.py`） | 描述一個流程步驟：名稱、副程式、輸出檔、是否選用 |
| 類別 | `Pipeline`（`main.py`） | 檢查輸入檔、選擇步驟、依序執行、驗證輸出 |
| 函式 | `summarize()`（`analyze_1.py`） | 對任一欄位做分組統計，輸出平均數、變異數、IQR、變異係數 |
| 函式 | `build_group_bar_figure()`（`analyze_1.py`） | 建立分組比較長條圖 |
| 函式 | `load_weather()`、`load_pm25_all_months()`（`analyze_3_2.py`） | 讀取並整理氣象與 PM2.5 資料 |
| lambda | `fmt_seconds`（`main.py`） | 把秒數轉成易讀文字 |
| lambda | `lambda s: s.key in only`（`main.py`） | 篩選要執行的步驟 |
| lambda | `lambda s: s.quantile(0.25)`（`analyze_1.py`） | 在分組統計中計算第 25 百分位 |

## 環境安裝

需要 Python 3.10 以上。

```
pip install -r requirements.txt
```

## 執行方式

請先進入專案資料夾，再執行：

```
python main.py              # 核心流程 + 結果驗證
python main.py --list       # 列出所有步驟
python main.py --only clean trend    # 只執行指定步驟
python main.py --html       # 連同互動式 HTML 步驟
python main.py --verbose    # 顯示各副程式輸出
```

也可以單獨執行任一副程式，例如 `python analyze_1.py`。

## 測試方式

**測試輸入**：專案資料夾內的 `2025_01.csv` ~ `2025_12.csv` 與 `taiwan_islands_weather_2025.csv`。

**執行指令**：`python main.py`

**預期結果與實際結果**（2026-12-28 測試，全部通過，約 13 秒）：

| 項目 | 預期 | 實際 |
| --- | --- | --- |
| 清理後總筆數 | 675,819 | 675,819 |
| 12 月筆數（已排除英文站名重複） | 58,690 | 58,690 |
| 測站數 | 80 | 80 |
| 縣市數 | 22 | 22 |
| 英文站名列數 | 0 | 0 |
| 臺北 7 站日資料天數 | 365 | 365 |

**分析輸出摘錄**（實際執行結果）：

| 項目 | 結果 |
| --- | --- |
| 平日 vs 假日 | Welch t = 27.50；Mann-Whitney U 檢定同樣顯著 |
| 縣市平均最高 | 金門縣 18.04、高雄市 17.61、連江縣 17.03（μg/m³） |
| 月平均最高與最低 | 1 月 18.81；6 月 7.66 |
| 24 小時尖峰時段 | 09 時、10 時、11 時 |
| 臺北 7 站天氣型態日均 PM2.5 | 無雨低風（悶滯）13.55；無雨一般風 10.40；有雨 9.98 |
| 與 PM2.5 Spearman 相關最強的因子 | 前一日風速 -0.365、氣溫 -0.329、當日風速 -0.323 |

## 輸出檔

- 統計表：`summary_county.csv`、`summary_site.csv`、`summary_daytype.csv`、`summary_season.csv`、`summary_period.csv`、`trend_monthly.csv`、`trend_hourly.csv`、`factor_summary_2025.csv`
- 清理後資料：`pm25_clean.csv`、`taipei_7stations_daily_2025.csv`、`taipei_daily_2025.json`（需另行執行 `prep_taipei_weather_2025.py`）
- 圖表：`group_bar.png`、`trend_line.png`、`factor_analysis_2025.png`、`boxplot_regime_2025_h.png`
- 互動頁面：`dashboard_2025.html`、`taipei_7stations_calendar_2025.html`、`full_view.html`

## 已知限制

- 平假日只依週末判斷，未納入國定假日與補假。
- 氣象資料為手動下載，非程式自動擷取。
- 氣象分析僅使用臺北站（466920）對應臺北 7 個 PM2.5 測站。
- 樣本數很大時 p 值會趨近 0，解讀時應同時參考差距大小。
- 圖表中文字型預設 Microsoft JhengHei，macOS 與 Linux 需改用系統已安裝的中文字型。
