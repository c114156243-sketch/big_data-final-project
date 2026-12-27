from __future__ import annotations

import json
import re
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(r"C:\Users\user\Desktop\big_data")
CACHE_CSV = BASE_DIR / "taipei_7stations_daily_2025.csv"
WEATHER_CSV = BASE_DIR / "taiwan_islands_weather_2025.csv"
OUT_HTML = BASE_DIR / "taipei_7stations_calendar_2025.html"

STATIONS_7 = ["中山", "古亭", "士林", "大同", "松山", "萬華", "陽明"]
LOW_WIND_THRESHOLD = 1.8  # m/s, 對應 ▼ 標記


def load_weather_daily(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    station_col = "測站代碼" if "測站代碼" in df.columns else df.columns[0]
    df = df[df[station_col].astype(str).str.strip() == "466920"].copy()

    time_col = "日期時間" if "日期時間" in df.columns else "date"
    df["dt"] = pd.to_datetime(df[time_col], errors="coerce")
    df = df.dropna(subset=["dt"])
    df["date"] = df["dt"].dt.strftime("%Y-%m-%d")

    def pick_col(candidates: list[str]) -> str | None:
        for c in candidates:
            if c in df.columns:
                return c
        for col in df.columns:
            norm = re.sub(r"\s+", "", str(col))
            if any(re.sub(r"\s+", "", cand) in norm for cand in candidates):
                return col
        return None

    col_map = {
        "temp": pick_col(["氣溫(℃)", "氣溫"]),
        "rh": pick_col(["相對濕度(%)", "相對濕度"]),
        "rain": pick_col(["降水量(mm)", "降水量"]),
        "wind": pick_col(["平均風速(m/s)", "平均風速"]),
        "gust": pick_col(["最大陣風(m/s)", "最大陣風"]),
    }

    for key, col in col_map.items():
        if col is not None:
            df[key] = pd.to_numeric(df[col], errors="coerce")
            df.loc[df[key] < 0, key] = np.nan
        else:
            df[key] = np.nan

    return (
        df.groupby("date", as_index=False)
        .agg(
            temp_mean=("temp", "mean"),
            temp_max=("temp", "max"),
            temp_min=("temp", "min"),
            rh_mean=("rh", "mean"),
            rain_sum=("rain", "sum"),
            wind_mean=("wind", "mean"),
            gust_max=("gust", "max"),
        )
        .sort_values("date")
    )


def load_pm25_daily(base_dir: Path) -> pd.DataFrame:
    files = sorted(base_dir.glob("2025_*.csv"))
    if not files:
        return pd.DataFrame(columns=["date", "pm25_mean", "pm25_max", *STATIONS_7])

    frames = []
    for f in files:
        sub = pd.read_csv(f, low_memory=False)
        cols_lower = {c.lower(): c for c in sub.columns}
        county_col = cols_lower.get("county") or cols_lower.get("縣市")
        site_col = cols_lower.get("site") or cols_lower.get("sitename") or cols_lower.get("測站")
        pm_col = cols_lower.get("pm25") or cols_lower.get("pm2.5")
        date_col = cols_lower.get("date") or cols_lower.get("monitordate") or cols_lower.get("日期時間")
        if not (site_col and pm_col and date_col):
            continue

        if county_col:
            sub = sub[sub[county_col].astype(str).str.contains("臺北|台北", na=False)]
        sub = sub[sub[site_col].astype(str).str.strip().isin(STATIONS_7)].copy()
        sub["dt"] = pd.to_datetime(sub[date_col], errors="coerce")
        sub = sub.dropna(subset=["dt"])
        sub["date"] = sub["dt"].dt.strftime("%Y-%m-%d")
        sub["pm25"] = pd.to_numeric(sub[pm_col], errors="coerce")
        sub.loc[sub["pm25"] < 0, "pm25"] = np.nan
        sub["site"] = sub[site_col].astype(str).str.strip()
        frames.append(sub[["date", "site", "pm25"]])

    if not frames:
        return pd.DataFrame(columns=["date", "pm25_mean", "pm25_max", *STATIONS_7])

    all_pm = pd.concat(frames, ignore_index=True)
    agg_all = (
        all_pm.groupby("date", as_index=False)
        .agg(pm25_mean=("pm25", "mean"), pm25_max=("pm25", "max"))
    )
    piv = all_pm.pivot_table(index="date", columns="site", values="pm25", aggfunc="mean").reset_index()
    for st in STATIONS_7:
        if st not in piv.columns:
            piv[st] = np.nan
    return agg_all.merge(piv[["date", *STATIONS_7]], on="date", how="outer").sort_values("date")


def build_daily_dataframe() -> pd.DataFrame:
    if CACHE_CSV.exists():
        df = pd.read_csv(CACHE_CSV)
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
        return df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)

    weather = load_weather_daily(WEATHER_CSV)
    pm = load_pm25_daily(BASE_DIR)
    df = weather.merge(pm, on="date", how="left").sort_values("date").reset_index(drop=True)
    df.to_csv(CACHE_CSV, index=False, encoding="utf-8-sig")
    return df


def build_html(df: pd.DataFrame) -> str:
    records = []
    for _, row in df.iterrows():
        stations = {}
        for st in STATIONS_7:
            val = row.get(st, np.nan)
            stations[st] = None if pd.isna(val) else round(float(val), 1)

        def clean_num(col: str, ndigits: int = 1):
            v = row.get(col, np.nan)
            return None if pd.isna(v) else round(float(v), ndigits)

        records.append({
            "date": str(row["date"]),
            "temp_mean": clean_num("temp_mean", 1),
            "temp_max": clean_num("temp_max", 1),
            "temp_min": clean_num("temp_min", 1),
            "rh_mean": clean_num("rh_mean", 1),
            "rain_sum": clean_num("rain_sum", 1),
            "wind_mean": clean_num("wind_mean", 2),
            "gust_max": clean_num("gust_max", 1),
            "pm25_mean": clean_num("pm25_mean", 1),
            "pm25_max": clean_num("pm25_max", 1),
            "stations": stations,
        })

    data_json = json.dumps(records, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2025 臺北 7 站 PM2.5 × 氣象互動日曆</title>
  <style>
    :root {{
      --bg: #0f172a;
      --panel: #1e293b;
      --card: #111827;
      --text: #e5e7eb;
      --muted: #94a3b8;
      --border: #334155;
      --green: #22c55e;
      --yellow: #eab308;
      --red: #ef4444;
      --gray: #64748b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Microsoft JhengHei", "PingFang TC", system-ui, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 20px;
    }}
    .wrap {{ max-width: 1360px; margin: 0 auto; }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 12px;
      margin-bottom: 16px;
    }}
    h1 {{ margin: 0; font-size: 24px; }}
    .sub {{ color: var(--muted); font-size: 13px; margin-top: 4px; }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      background: var(--panel);
      padding: 10px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      font-size: 13px;
    }}
    .dot {{
      display: inline-block;
      width: 11px;
      height: 11px;
      border-radius: 50%;
      margin-right: 5px;
      vertical-align: -1px;
    }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 10px;
      margin-bottom: 18px;
    }}
    .stat-card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
    }}
    .stat-label {{ color: var(--muted); font-size: 12px; }}
    .stat-val {{ font-size: 20px; font-weight: 700; margin-top: 4px; }}
    .months {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
      gap: 16px;
    }}
    .month {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px;
    }}
    .month-title {{ font-weight: 700; font-size: 16px; margin-bottom: 8px; }}
    .dow, .grid {{
      display: grid;
      grid-template-columns: repeat(7, 1fr);
      gap: 4px;
    }}
    .dow div {{
      text-align: center;
      font-size: 12px;
      color: var(--muted);
      padding-bottom: 4px;
    }}
    .day {{
      background: var(--card);
      border: 1px solid #263244;
      border-radius: 7px;
      min-height: 54px;
      padding: 4px 5px;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      transition: transform 0.1s, border-color 0.1s;
    }}
    .day:hover {{ transform: translateY(-1px); border-color: #60a5fa; }}
    .day.empty {{ background: transparent; border-color: transparent; cursor: default; }}
    .day-top {{ display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--muted); }}
    .day-marks {{ display: flex; align-items: center; justify-content: space-between; gap: 2px; }}
    .badge {{ font-size: 10px; line-height: 1; padding: 1px 3px; border-radius: 3px; background: rgba(148,163,184,0.16); }}
    .rain {{ color: #7dd3fc; }}
    .wind {{ color: #fde68a; }}
    .modal-backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(2, 6, 23, 0.72);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 16px;
      z-index: 50;
    }}
    .modal {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      max-width: 540px;
      width: 100%;
      padding: 18px;
    }}
    .modal h3 {{ margin: 0 0 10px; }}
    .kv {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; font-size: 14px; margin-bottom: 12px; }}
    .stations {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; font-size: 13px; }}
    .st-box {{ background: var(--card); border: 1px solid var(--border); border-radius: 6px; padding: 6px 8px; }}
    .close-btn {{
      margin-top: 14px;
      background: #334155;
      color: var(--text);
      border: 0;
      border-radius: 8px;
      padding: 8px 14px;
      cursor: pointer;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>2025 臺北 7 站 PM2.5 × 氣象互動日曆</h1>
        <div class="sub">主口徑：日均 PM2.5（pm25_mean）、日均氣溫（temp_mean）、日均風速（wind_mean）、日總雨量（rain_sum）；測站：466920 臺北站</div>
      </div>
      <div class="legend">
        <span><i class="dot" style="background:var(--green)"></i>綠 (&lt; 15)</span>
        <span><i class="dot" style="background:var(--yellow)"></i>黃 (15–35)</span>
        <span><i class="dot" style="background:var(--red)"></i>紅 (&gt; 35)</span>
        <span class="wind">▼ 低風速 (&lt; {LOW_WIND_THRESHOLD} m/s)</span>
        <span class="rain">雨 (rain_sum &gt; 0)</span>
      </div>
    </header>

    <section class="stats" id="stats"></section>
    <main class="months" id="months"></main>
  </div>

  <div class="modal-backdrop" id="backdrop" onclick="if(event.target===this)closeModal()">
    <div class="modal" id="modal"></div>
  </div>

  <script>
    const DATA = {data_json};
    const LOW_WIND = {LOW_WIND_THRESHOLD};
    const BY_DATE = Object.fromEntries(DATA.map(d => [d.date, d]));
    const DOW = ["日", "一", "二", "三", "四", "五", "六"];

    function colorByPm(v) {{
      if (v === null || v === undefined) return "var(--gray)";
      if (v < 15) return "var(--green)";
      if (v <= 35) return "var(--yellow)";
      return "var(--red)";
    }}

    function renderStats() {{
      const validPm = DATA.map(d => d.pm25_mean).filter(v => v !== null);
      const avgPm = validPm.length ? (validPm.reduce((a, b) => a + b, 0) / validPm.length).toFixed(1) : "-";
      const rainDays = DATA.filter(d => (d.rain_sum ?? 0) > 0).length;
      const lowWindDays = DATA.filter(d => d.wind_mean !== null && d.wind_mean < LOW_WIND).length;
      const stagnantDays = DATA.filter(d => (d.rain_sum ?? 0) === 0 && d.wind_mean !== null && d.wind_mean < LOW_WIND).length;
      const redDays = DATA.filter(d => d.pm25_mean !== null && d.pm25_mean > 35).length;

      const cards = [
        ["有效天數", `${{DATA.length}} 天`],
        ["全年日均 PM2.5", `${{avgPm}} µg/m³`],
        ["紅燈天數 (>35)", `${{redDays}} 天`],
        ["降雨天數 (rain>0)", `${{rainDays}} 天`],
        ["低風速天數 (<1.8)", `${{lowWindDays}} 天`],
        ["無雨＋低風 (悶滯)", `${{stagnantDays}} 天`],
      ];
      document.getElementById("stats").innerHTML = cards.map(([k, v]) =>
        `<div class="stat-card"><div class="stat-label">${{k}}</div><div class="stat-val">${{v}}</div></div>`
      ).join("");
    }}

    function renderCalendar() {{
      const container = document.getElementById("months");
      const year = 2025;
      let html = "";

      for (let m = 0; m < 12; m++) {{
        const firstDow = new Date(year, m, 1).getDay();
        const daysInMonth = new Date(year, m + 1, 0).getDate();

        html += `<section class="month"><div class="month-title">${{year}} 年 ${{m + 1}} 月</div>`;
        html += `<div class="dow">${{DOW.map(d => `<div>${{d}}</div>`).join("")}}</div><div class="grid">`;

        for (let i = 0; i < firstDow; i++) html += `<div class="day empty"></div>`;

        for (let day = 1; day <= daysInMonth; day++) {{
          const mm = String(m + 1).padStart(2, "0");
          const dd = String(day).padStart(2, "0");
          const key = `${{year}}-${{mm}}-${{dd}}`;
          const rec = BY_DATE[key] || {{ date: key, stations: {{}} }};
          const col = colorByPm(rec.pm25_mean);
          const isRain = (rec.rain_sum ?? 0) > 0;
          const isLowWind = rec.wind_mean !== null && rec.wind_mean !== undefined && rec.wind_mean < LOW_WIND;

          html += `
            <div class="day" onclick="openModal('${{key}}')">
              <div class="day-top">
                <span>${{day}}</span>
                <span>${{rec.pm25_mean !== null && rec.pm25_mean !== undefined ? rec.pm25_mean.toFixed(0) : ""}}</span>
              </div>
              <div class="day-marks">
                <i class="dot" style="background:${{col}};margin:0"></i>
                <span>
                  ${{isLowWind ? '<span class="badge wind">▼</span>' : ""}}
                  ${{isRain ? '<span class="badge rain">雨</span>' : ""}}
                </span>
              </div>
            </div>`;
        }}
        html += `</div></section>`;
      }}
      container.innerHTML = html;
    }}

    function openModal(dateStr) {{
      const rec = BY_DATE[dateStr];
      if (!rec) return;
      const stHtml = Object.entries(rec.stations || {{}}).map(([k, v]) =>
        `<div class="st-box"><b>${{k}}</b><br>${{v ?? "-"}}</div>`
      ).join("");

      document.getElementById("modal").innerHTML = `
        <h3>${{rec.date}} 詳細數據</h3>
        <div class="kv">
          <div>PM2.5 日均 / 最高：<b>${{rec.pm25_mean ?? "-"}}</b> / ${{rec.pm25_max ?? "-"}}</div>
          <div>氣溫 日均 (高/低)：<b>${{rec.temp_mean ?? "-"}}</b> (${{rec.temp_max ?? "-"}} / ${{rec.temp_min ?? "-"}})</div>
          <div>平均風速 / 最大陣風：<b>${{rec.wind_mean ?? "-"}}</b> / ${{rec.gust_max ?? "-"}} m/s</div>
          <div>日總雨量 / 平均濕度：<b>${{rec.rain_sum ?? "-"}}</b> mm / ${{rec.rh_mean ?? "-"}}%</div>
        </div>
        <div class="stations">${{stHtml}}</div>
        <button class="close-btn" onclick="closeModal()">關閉</button>
      `;
      document.getElementById("backdrop").style.display = "flex";
    }}

    function closeModal() {{
      document.getElementById("backdrop").style.display = "none";
    }}

    renderStats();
    renderCalendar();
  </script>
</body>
</html>
"""


def main() -> None:
    df = build_daily_dataframe()
    OUT_HTML.write_text(build_html(df), encoding="utf-8")
    print(f"Rows: {len(df)} | Saved: {OUT_HTML}")


if __name__ == "__main__":
    main()