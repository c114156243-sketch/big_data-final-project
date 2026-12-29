from pathlib import Path
import json
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
SITES_7 = ["中山", "古亭", "士林", "大同", "松山", "萬華", "陽明"]
WEATHER_STATION = "466920"


def load_weather(weather_csv: Path) -> pd.DataFrame:
    w_df = pd.read_csv(weather_csv, low_memory=False)
    tp_w = w_df[w_df["測站代碼"].astype(str) == WEATHER_STATION].copy()
    tp_w["dt"] = pd.to_datetime(tp_w["日期時間"], errors="coerce")

    num_cols = ["氣溫(℃)", "相對濕度(%)", "降水量(mm)", "平均風速(m/s)", "最大陣風(m/s)"]
    for col in num_cols:
        tp_w[col] = pd.to_numeric(tp_w[col], errors="coerce")
        tp_w.loc[tp_w[col] < 0, col] = np.nan

    tp_w["date"] = tp_w["dt"].dt.strftime("%Y-%m-%d")
    return (
        tp_w.dropna(subset=["date"])
        .groupby("date", as_index=False)
        .agg(
            temp_mean=("氣溫(℃)", "mean"),
            temp_max=("氣溫(℃)", "max"),
            temp_min=("氣溫(℃)", "min"),
            rh_mean=("相對濕度(%)", "mean"),
            rain_sum=("降水量(mm)", "sum"),
            wind_mean=("平均風速(m/s)", "mean"),
            gust_max=("最大陣風(m/s)", "max"),
        )
    )


def load_pm25_all_months(base_dir: Path) -> pd.DataFrame:
    # 自動抓 2025_01.csv ~ 2025_12.csv（排除 *_2.csv、*_3.csv 這類副檔名）
    files = sorted(
        p for p in base_dir.glob("2025_[0-9][0-9].csv")
    )
    if not files:
        raise FileNotFoundError(f"找不到 2025_MM.csv 於：{base_dir}")

    frames = []
    for p in files:
        df = pd.read_csv(p, low_memory=False)
        tp = df[
            df["county"].astype(str).str.contains("臺北|台北", na=False)
            & df["site"].isin(SITES_7)
        ].copy()
        tp["pm25"] = pd.to_numeric(tp["pm25"], errors="coerce")
        tp.loc[tp["pm25"] < 0, "pm25"] = np.nan
        tp["date"] = pd.to_datetime(tp["datacreationdate"], errors="coerce").dt.strftime("%Y-%m-%d")
        frames.append(tp[["date", "site", "pm25"]])

    pm_all = pd.concat(frames, ignore_index=True).dropna(subset=["date"])
    piv = pm_all.pivot_table(index="date", columns="site", values="pm25", aggfunc="mean")
    piv = piv.reindex(columns=SITES_7)

    summary = pm_all.groupby("date", as_index=False)["pm25"].agg(
        pm25_mean="mean",
        pm25_max="max",
    )
    return summary.merge(piv.reset_index(), on="date", how="outer"), [p.name for p in files]


def build_html(records: list[dict], out_html: Path) -> None:
    html = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2025 臺北市 7 站 PM2.5 ＋ 氣象日曆</title>
  <style>
    :root {
      --bg: #0f172a; --card: #1e293b; --card-2: #0b1220;
      --text: #f8fafc; --muted: #94a3b8; --border: #334155; --accent: #38bdf8;
    }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: "Noto Sans TC", system-ui, sans-serif; background: var(--bg); color: var(--text); padding: 24px; }
    .wrap { max-width: 1160px; margin: 0 auto; }
    h1 { margin: 0; font-size: 24px; }
    .sub { color: var(--muted); font-size: 13px; margin-top: 4px; }
    .controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 14px 0; }
    .btn-group { display: flex; flex-wrap: wrap; gap: 8px; }
    button.btn { background: var(--card); color: var(--text); border: 1px solid var(--border); padding: 9px 14px; border-radius: 10px; cursor: pointer; font-size: 13px; font-weight: 600; }
    button.btn.active { background: var(--accent); color: #061326; border-color: var(--accent); }
    select { background: var(--card); color: var(--text); border: 1px solid var(--border); padding: 9px 12px; border-radius: 10px; font-size: 13px; }
    .calendar-card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
    .cal-head { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; font-size: 13px; color: var(--muted); }
    .grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; }
    .dow { text-align: center; color: var(--muted); font-size: 12px; font-weight: 700; padding: 6px 0; }
    .cell { min-height: 104px; border-radius: 10px; padding: 8px; border: 1px solid rgba(255,255,255,.1); background: rgba(15,23,42,.65); display: flex; flex-direction: column; justify-content: space-between; }
    .cell.empty { background: transparent; border-color: transparent; }
    .top { display: flex; justify-content: space-between; align-items: center; font-size: 12px; font-weight: 700; }
    .badges { display: flex; gap: 4px; align-items: center; font-size: 11px; }
    .mini-dots { display: grid; grid-template-columns: repeat(7, 1fr); gap: 3px; margin: 6px 0; }
    .s-dot { height: 10px; border-radius: 3px; border: 1px solid rgba(255,255,255,.25); }
    .meta { font-size: 11px; color: var(--muted); display: flex; justify-content: space-between; }
    .tooltip { position: fixed; pointer-events: none; background: var(--card-2); border: 1px solid var(--accent); border-radius: 10px; padding: 10px 12px; font-size: 12px; line-height: 1.5; z-index: 999; display: none; max-width: 300px; }
    .dot-lg { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:3px; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>2025 臺北市 7 站 PM2.5 ＋ 氣象日曆</h1>
    <div class="sub">7 站：中山、古亭、士林、大同、松山、萬華、陽明｜氣象：臺北站 466920</div>
    <div class="controls">
      <div class="btn-group" id="viewButtons">
        <button class="btn active" data-view="all7">7 站各自色塊（預設）</button>
        <button class="btn" data-view="temp">溫度底色</button>
        <button class="btn" data-view="rain">降雨底色</button>
        <button class="btn" data-view="wind">風速底色</button>
        <button class="btn" data-view="humidity">濕度底色</button>
      </div>
      <select id="monthSelect"></select>
      <select id="siteSelect">
        <option value="ALL">看 7 站總覽</option>
        <option value="中山">只看：中山</option>
        <option value="古亭">只看：古亭</option>
        <option value="士林">只看：士林</option>
        <option value="大同">只看：大同</option>
        <option value="松山">只看：松山</option>
        <option value="萬華">只看：萬華</option>
        <option value="陽明">只看：陽明</option>
      </select>
    </div>
    <div class="calendar-card">
      <div class="cal-head">
        <strong id="calTitle">2025 年 1 月</strong>
        <div>
          <i class="dot-lg" style="background:#22c55e"></i>&lt;15.5
          <i class="dot-lg" style="background:#eab308;margin-left:6px"></i>15.5~35.4
          <i class="dot-lg" style="background:#ef4444;margin-left:6px"></i>&gt;35.4
          <span style="margin-left:8px">雨 = 降雨&gt;0mm｜▼ = 日均風速&lt;1.8 m/s</span>
        </div>
      </div>
      <div class="grid" id="grid"></div>
    </div>
  </div>
  <div class="tooltip" id="tooltip"></div>
  <script>
    const SITES = ["中山", "古亭", "士林", "大同", "松山", "萬華", "陽明"];
    const DATA = __DATA_JSON__;
    const byDate = Object.fromEntries(DATA.map(d => [d.date, d]));
    let view = "all7", month = 1, siteFilter = "ALL";

    const monthSel = document.getElementById("monthSelect");
    for (let m = 1; m <= 12; m++) {
      const o = document.createElement("option"); o.value = m; o.textContent = `2025 年 ${m} 月`;
      monthSel.appendChild(o);
    }
    monthSel.addEventListener("change", () => { month = +monthSel.value; render(); });
    document.getElementById("siteSelect").addEventListener("change", (e) => { siteFilter = e.target.value; render(); });
    document.querySelectorAll("#viewButtons .btn").forEach(b => b.addEventListener("click", () => {
      document.querySelectorAll("#viewButtons .btn").forEach(x => x.classList.remove("active"));
      b.classList.add("active"); view = b.dataset.view; render();
    }));

    function pmColor(v) {
      if (v == null) return "#334155";
      if (v < 15.5) return "#22c55e";
      if (v <= 35.4) return "#eab308";
      return "#ef4444";
    }
    function weatherBg(row) {
      if (view === "all7") return "rgba(15,23,42,.65)";
      const v = row[view];
      if (v == null) return "rgba(15,23,42,.45)";
      if (view === "temp") return `hsla(${(1 - Math.max(0,Math.min(1,(v-10)/23)))*220},70%,32%,.9)`;
      if (view === "rain") return v <= 0 ? "rgba(30,41,59,.7)" : `hsla(202,90%,${25+Math.min(1,Math.log1p(v)/Math.log1p(60))*32}%,.92)`;
      if (view === "wind") return `hsla(${175-Math.max(0,Math.min(1,(v-0.8)/4.2))*170},70%,30%,.9)`;
      return `hsla(${215-Math.max(0,Math.min(1,(v-45)/51))*25},78%,${42-Math.max(0,Math.min(1,(v-45)/51))*16}%,.92)`;
    }

    const tip = document.getElementById("tooltip");
    function render() {
      document.getElementById("calTitle").textContent = `2025 年 ${month} 月（${siteFilter === "ALL" ? "7 站總覽" : siteFilter + "站"}）`;
      const grid = document.getElementById("grid"); grid.innerHTML = "";
      ["日","一","二","三","四","五","六"].forEach(d => {
        const el = document.createElement("div"); el.className = "dow"; el.textContent = d; grid.appendChild(el);
      });
      const first = new Date(2025, month - 1, 1).getDay();
      const days = new Date(2025, month, 0).getDate();
      for (let i = 0; i < first; i++) { const e = document.createElement("div"); e.className = "cell empty"; grid.appendChild(e); }

      for (let d = 1; d <= days; d++) {
        const key = `2025-${String(month).padStart(2,"0")}-${String(d).padStart(2,"0")}`;
        const row = byDate[key] || { date: key, stations: {} };
        const st = row.stations || {};
        const targetSites = siteFilter === "ALL" ? SITES : [siteFilter];
        const dotsHtml = targetSites.map(s => {
          const val = st[s];
          return `<div class="s-dot" title="${s}: ${val ?? '無資料'}" style="background:${pmColor(val)}"></div>`;
        }).join("");
        const hasRain = row.rain != null && row.rain > 0;
        const lowWind = row.wind != null && row.wind < 1.8;

        const cell = document.createElement("div");
        cell.className = "cell";
        cell.style.background = weatherBg(row);
        cell.innerHTML = `
          <div class="top"><span>${d}</span><span class="badges">${hasRain?"<span>雨</span>":""}${lowWind?"<span>▼</span>":""}</span></div>
          <div class="mini-dots" style="grid-template-columns:repeat(${targetSites.length},1fr)">${dotsHtml}</div>
          <div class="meta"><span>均 ${row.pm25 ?? "-"}</span><span>${row.temp ?? "-"}°</span></div>
        `;
        cell.addEventListener("mousemove", (e) => {
          tip.style.display = "block";
          tip.style.left = (e.clientX + 14) + "px";
          tip.style.top = (e.clientY + 14) + "px";
          const lines = SITES.map(s => `${s}：${st[s] != null ? st[s] + " μg/m³" : "未匯入"}`).join("<br/>");
          tip.innerHTML = `<strong>${key}</strong><br/>${lines}<hr style="border-color:#334155;margin:5px 0"/>氣溫 ${row.temp ?? "-"}℃｜雨 ${row.rain ?? "-"}mm｜風 ${row.wind ?? "-"}m/s｜濕 ${row.humidity ?? "-"}%`;
        });
        cell.addEventListener("mouseleave", () => { tip.style.display = "none"; });
        grid.appendChild(cell);
      }
    }
    render();
  </script>
</body>
</html>
"""
    out_html.write_text(
        html.replace("__DATA_JSON__", json.dumps(records, ensure_ascii=False)),
        encoding="utf-8",
    )


def main() -> None:
    weather_csv = BASE_DIR / "taiwan_islands_weather_2025.csv"
    daily_w = load_weather(weather_csv)
    pm_daily, used_files = load_pm25_all_months(BASE_DIR)

    merged = daily_w.merge(pm_daily, on="date", how="left").sort_values("date")

    out_csv = BASE_DIR / "taipei_7stations_daily_2025.csv"
    merged.to_csv(out_csv, index=False, encoding="utf-8-sig")

    records = []
    for _, r in merged.iterrows():
        stations = {
            s: (None if pd.isna(r.get(s)) else round(float(r.get(s)), 1))
            for s in SITES_7
        }
        records.append({
            "date": r["date"],
            "temp": None if pd.isna(r["temp_mean"]) else round(float(r["temp_mean"]), 1),
            "temp_max": None if pd.isna(r["temp_max"]) else round(float(r["temp_max"]), 1),
            "temp_min": None if pd.isna(r["temp_min"]) else round(float(r["temp_min"]), 1),
            "rain": None if pd.isna(r["rain_sum"]) else round(float(r["rain_sum"]), 1),
            "wind": None if pd.isna(r["wind_mean"]) else round(float(r["wind_mean"]), 2),
            "gust": None if pd.isna(r["gust_max"]) else round(float(r["gust_max"]), 1),
            "humidity": None if pd.isna(r["rh_mean"]) else round(float(r["rh_mean"]), 1),
            "pm25": None if pd.isna(r["pm25_mean"]) else round(float(r["pm25_mean"]), 1),
            "pm25_max": None if pd.isna(r["pm25_max"]) else round(float(r["pm25_max"]), 1),
            "stations": stations,
        })

    out_html = BASE_DIR / "taipei_7stations_calendar_2025.html"
    build_html(records, out_html)

    print("已載入 PM2.5 檔案：", ", ".join(used_files))
    print("日表快取輸出：", out_csv)
    print("互動月曆輸出：", out_html)


if __name__ == "__main__":
    main()
