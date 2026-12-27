import json
import webbrowser
from pathlib import Path
import pandas as pd

BASE_DIR = Path(r"C:\Users\user\Desktop\big_data")
CSV_PATH = BASE_DIR / "taipei_7stations_daily_2025.csv"
OUT_HTML = BASE_DIR / "dashboard_2025.html"
LOW_WIND = 1.8


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.sort_values("date_dt").reset_index(drop=True)

    for col in ["pm25_mean", "wind_mean", "rain_sum", "temp_mean", "rh_mean"]:
        if col not in df.columns:
            df[col] = None
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["rain_sum"] = df["rain_sum"].fillna(0)
    df["ma3_pm25"] = df["pm25_mean"].rolling(3, min_periods=1).mean()
    df["ma7_pm25"] = df["pm25_mean"].rolling(7, min_periods=1).mean()
    df["wind_lag1"] = df["wind_mean"].shift(1)

    records = []
    for _, r in df.iterrows():
        is_rain = float(r["rain_sum"]) > 0
        is_low_wind = pd.notna(r["wind_mean"]) and float(r["wind_mean"]) < LOW_WIND
        regime = "rain" if is_rain else ("stagnant" if is_low_wind else "windy")
        records.append({
            "date": str(r["date"])[:10],
            "pm25_mean": None if pd.isna(r["pm25_mean"]) else round(float(r["pm25_mean"]), 2),
            "ma3_pm25": None if pd.isna(r["ma3_pm25"]) else round(float(r["ma3_pm25"]), 2),
            "ma7_pm25": None if pd.isna(r["ma7_pm25"]) else round(float(r["ma7_pm25"]), 2),
            "wind_mean": None if pd.isna(r["wind_mean"]) else round(float(r["wind_mean"]), 2),
            "wind_lag1": None if pd.isna(r["wind_lag1"]) else round(float(r["wind_lag1"]), 2),
            "rain_sum": round(float(r["rain_sum"]), 2),
            "temp_mean": None if pd.isna(r["temp_mean"]) else round(float(r["temp_mean"]), 2),
            "rh_mean": None if pd.isna(r["rh_mean"]) else round(float(r["rh_mean"]), 2),
            "regime": regime,
        })

    html = f"""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>2025 臺北 7 站動態分析（MA/ACF + 散佈圖）</title>
<style>
  body {{ margin:0; font-family: "Microsoft JhengHei", system-ui, sans-serif; background:#0b1120; color:#e5e7eb; padding:20px; }}
  .wrap {{ max-width:1120px; margin:0 auto; display:grid; gap:18px; }}
  .card {{ background:#111827; border:1px solid #1f2937; border-radius:12px; padding:16px; }}
  .head {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; margin-bottom:10px; }}
  .title {{ font-size:16px; font-weight:700; }}
  .controls {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; font-size:13px; }}
  select, button {{ background:#0f172a; color:#e5e7eb; border:1px solid #334155; border-radius:8px; padding:6px 10px; cursor:pointer; }}
  button.active {{ background:#2563eb; border-color:#60a5fa; }}
  svg {{ width:100%; height:auto; background:#0f172a; border-radius:10px; display:block; }}
  #tip {{ display:none; position:fixed; pointer-events:none; background:#020617; border:1px solid #38bdf8; border-radius:8px; padding:7px 10px; font-size:12px; z-index:99; }}
  #modal {{ display:none; position:fixed; inset:0; background:rgba(0,0,0,.65); align-items:center; justify-content:center; z-index:100; }}
  .modal-box {{ background:#111827; border:1px solid #334155; border-radius:12px; padding:18px; min-width:300px; max-width:440px; }}
  .meta {{ color:#94a3b8; font-size:12px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <div class="head">
      <div>
        <div class="title">1. 移動平均（MA3 / MA7）＋ 滯後自相關（ACF）動態面板</div>
        <div class="meta" id="acf-text"></div>
      </div>
      <div class="controls">
        <button id="btn-ma3" class="active" onclick="toggleLine('ma3')">MA3</button>
        <button id="btn-ma7" class="active" onclick="toggleLine('ma7')">MA7</button>
        <button id="btn-play" onclick="togglePlay()">播放</button>
        <label>Lag 上限：
          <select id="max-lag" onchange="renderMaAcf()">
            <option value="7" selected>1–7 天</option>
            <option value="14">1–14 天</option>
            <option value="21">1–21 天</option>
          </select>
        </label>
      </div>
    </div>
    <div id="ma-chart"></div>
    <div id="acf-chart" style="margin-top:10px;"></div>
  </div>

  <div class="card">
    <div class="head">
      <div>
        <div class="title">2. 動態散佈圖（點圓點開單日明細，顏色分天氣型態）</div>
        <div class="meta">橘＝無雨+低風（悶滯）｜藍＝無雨+一般/較強風｜綠＝有雨</div>
      </div>
      <div class="controls">
        <label>X 軸：
          <select id="x-key" onchange="renderScatter()">
            <option value="wind_lag1" selected>前一日均風速 (wind_lag1)</option>
            <option value="wind_mean">當日均風速 (wind_mean)</option>
            <option value="ma7_pm25">PM2.5 7日均線 (ma7_pm25)</option>
            <option value="temp_mean">日均氣溫 (temp_mean)</option>
            <option value="rh_mean">平均濕度 (rh_mean)</option>
          </select>
        </label>
        <label>型態：
          <select id="regime-filter" onchange="renderScatter()">
            <option value="all" selected>全部</option>
            <option value="stagnant">只看無雨+低風</option>
            <option value="windy">只看無雨+一般/強風</option>
            <option value="rain">只看有雨</option>
          </select>
        </label>
      </div>
    </div>
    <div id="scatter-chart"></div>
  </div>
</div>

<div id="tip"></div>
<div id="modal" onclick="if(event.target===this)closeModal()">
  <div class="modal-box" id="modal-content"></div>
</div>

<script>
const DATA = {json.dumps(records, ensure_ascii=False)};
const state = {{ showMa3: true, showMa7: true, cursor: DATA.length - 1, timer: null }};

function showTip(e, html) {{
  const t = document.getElementById("tip");
  t.innerHTML = html;
  t.style.display = "block";
  t.style.left = (e.clientX + 14) + "px";
  t.style.top = (e.clientY + 14) + "px";
}}
function hideTip() {{ document.getElementById("tip").style.display = "none"; }}

function openModal(idx) {{
  const d = DATA[idx];
  if (!d) return;
  document.getElementById("modal-content").innerHTML = `
    <div style="font-size:16px;font-weight:700;margin-bottom:8px;">${{d.date}} 明細</div>
    <div>PM2.5 日均：<b>${{d.pm25_mean ?? "-"}}</b> µg/m³（MA3: ${{d.ma3_pm25 ?? "-"}} / MA7: ${{d.ma7_pm25 ?? "-"}}）</div>
    <div>風速：<b>${{d.wind_mean ?? "-"}}</b> m/s（前一日：${{d.wind_lag1 ?? "-"}}）</div>
    <div>雨量：<b>${{d.rain_sum}}</b> mm｜氣溫：${{d.temp_mean ?? "-"}} °C｜濕度：${{d.rh_mean ?? "-"}}%</div>
    <div style="margin-top:12px;text-align:right;"><button onclick="closeModal()">關閉</button></div>
  `;
  document.getElementById("modal").style.display = "flex";
}}
function closeModal() {{ document.getElementById("modal").style.display = "none"; }}

function toggleLine(which) {{
  if (which === "ma3") {{ state.showMa3 = !state.showMa3; document.getElementById("btn-ma3").classList.toggle("active", state.showMa3); }}
  if (which === "ma7") {{ state.showMa7 = !state.showMa7; document.getElementById("btn-ma7").classList.toggle("active", state.showMa7); }}
  renderMaAcf();
}}

function togglePlay() {{
  const btn = document.getElementById("btn-play");
  if (state.timer) {{
    clearInterval(state.timer); state.timer = null; btn.textContent = "播放"; return;
  }}
  state.cursor = 0;
  btn.textContent = "暫停";
  state.timer = setInterval(() => {{
    state.cursor += 3;
    if (state.cursor >= DATA.length) {{ state.cursor = DATA.length - 1; togglePlay(); return; }}
    renderMaAcf();
  }}, 90);
}}

function autocorr(vals, lag) {{
  const pairs = [];
  for (let i = lag; i < vals.length; i++) {{
    if (vals[i] != null && vals[i - lag] != null) pairs.push([vals[i], vals[i - lag]]);
  }}
  if (pairs.length < 3) return null;
  const mA = pairs.reduce((s, p) => s + p[0], 0) / pairs.length;
  const mB = pairs.reduce((s, p) => s + p[1], 0) / pairs.length;
  let num = 0, dA = 0, dB = 0;
  for (const [a, b] of pairs) {{ num += (a - mA)*(b - mB); dA += (a - mA)**2; dB += (b - mB)**2; }}
  return (dA && dB) ? num / Math.sqrt(dA * dB) : null;
}}

function renderMaAcf() {{
  const slice = DATA.slice(0, state.cursor + 1);
  const W = 1040, H = 220, pL = 46, pR = 16, pT = 16, pB = 28;
  const maxY = Math.max(40, ...slice.map(d => d.pm25_mean || 0));
  const x = i => pL + (i / Math.max(1, DATA.length - 1)) * (W - pL - pR);
  const y = v => pT + (1 - v / maxY) * (H - pT - pB);

  const pathOf = (key) => slice.map((d, i) => d[key] == null ? null : `${{i===0||slice[i-1][key]==null?"M":"L"}} ${{x(i).toFixed(1)}} ${{y(d[key]).toFixed(1)}}`).filter(Boolean).join(" ");

  let svg = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  [15, 35].forEach(t => {{
    svg += `<line x1="${{pL}}" x2="${{W-pR}}" y1="${{y(t)}}" y2="${{y(t)}}" stroke="${{t===35?"#ef4444":"#eab308"}}" stroke-dasharray="4,4" opacity="0.5"/>`;
  }});
  svg += `<path d="${{pathOf("pm25_mean")}}" fill="none" stroke="#64748b" stroke-width="1.2"/>`;
  if (state.showMa3) svg += `<path d="${{pathOf("ma3_pm25")}}" fill="none" stroke="#38bdf8" stroke-width="1.8"/>`;
  if (state.showMa7) svg += `<path d="${{pathOf("ma7_pm25")}}" fill="none" stroke="#f59e0b" stroke-width="2.2"/>`;
  svg += `<line x1="${{x(state.cursor)}}" x2="${{x(state.cursor)}}" y1="${{pT}}" y2="${{H-pB}}" stroke="#e2e8f0" stroke-dasharray="2,2"/>`;
  svg += `<text x="${{pL}}" y="${{H-8}}" fill="#94a3b8" font-size="11">起點：${{DATA[0].date}}</text>`;
  svg += `<text x="${{W-pR}}" y="${{H-8}}" fill="#94a3b8" font-size="11" text-anchor="end">目前游標：${{slice[slice.length-1].date}}（MA7=${{slice[slice.length-1].ma7_pm25}}）</text>`;
  svg += `</svg>`;
  document.getElementById("ma-chart").innerHTML = svg;

  const maxLag = Number(document.getElementById("max-lag").value);
  const pmAll = slice.map(d => d.pm25_mean);
  const lags = Array.from({{length: maxLag}}, (_, k) => ({{ lag: k + 1, r: autocorr(pmAll, k + 1) }}));
  const bw = (W - pL - pR) / maxLag;
  const ah = 130;
  let asvg = `<svg viewBox="0 0 ${{W}} ${{ah}}">`;
  lags.forEach((item, i) => {{
    const val = item.r ?? 0;
    const bh = Math.max(2, Math.abs(val) * (ah - 36));
    const bx = pL + i * bw + bw * 0.2;
    const by = ah - 22 - bh;
    asvg += `<rect x="${{bx.toFixed(1)}}" y="${{by.toFixed(1)}}" width="${{(bw*0.6).toFixed(1)}}" height="${{bh.toFixed(1)}}" fill="#60a5fa" rx="3"`
         + ` onmousemove="showTip(event,'lag ${{item.lag}}: r=${{item.r==null?"-":item.r.toFixed(3)}}')" onmouseout="hideTip()"/>`;
    asvg += `<text x="${{(bx + bw*0.3).toFixed(1)}}" y="${{ah-6}}" fill="#94a3b8" font-size="10" text-anchor="middle">L${{item.lag}}</text>`;
  }});
  asvg += `</svg>`;
  document.getElementById("acf-chart").innerHTML = asvg;
  document.getElementById("acf-text").textContent =
    `截至 ${{slice[slice.length-1].date}}｜lag1=${{(lags[0]?.r??0).toFixed(3)}}、lag2=${{(lags[1]?.r??0).toFixed(3)}}、lag7=${{(lags[6]?.r??0).toFixed(3)}}`;
}}

function renderScatter() {{
  const xKey = document.getElementById("x-key").value;
  const reg = document.getElementById("regime-filter").value;
  const pts = DATA.map((d, idx) => ({{d, idx}})).filter(({{d}}) => d[xKey] != null && d.pm25_mean != null && (reg === "all" || d.regime === reg));
  const W = 1040, H = 300, pL = 52, pR = 20, pT = 18, pB = 38;
  const xs = pts.map(p => p.d[xKey]);
  const xMin = Math.min(...xs), xMax = Math.max(...xs);
  const yMax = Math.max(40, ...pts.map(p => p.d.pm25_mean));
  const sx = v => pL + ((v - xMin) / (xMax - xMin || 1)) * (W - pL - pR);
  const sy = v => pT + (1 - v / yMax) * (H - pT - pB);
  const colors = {{ stagnant: "#f59e0b", windy: "#38bdf8", rain: "#22c55e" }};

  let svg = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  [15, 35].forEach(t => {{
    svg += `<line x1="${{pL}}" x2="${{W-pR}}" y1="${{sy(t)}}" y2="${{sy(t)}}" stroke="${{t===35?"#ef4444":"#eab308"}}" stroke-dasharray="4,4" opacity="0.55"/>`;
  }});
  pts.forEach(({{d, idx}}) => {{
    const cx = sx(d[xKey]), cy = sy(d.pm25_mean);
    const tip = `${{d.date}}<br>PM2.5: ${{d.pm25_mean}} | ${{xKey}}: ${{d[xKey]}}`;
    svg += `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="4.5" fill="${{colors[d.regime]}}" fill-opacity="0.82" style="cursor:pointer"`
         + ` onmousemove="showTip(event,'${{tip}}')" onmouseout="hideTip()" onclick="openModal(${{idx}})"/>`;
  }});
  svg += `<text x="${{(pL+W-pR)/2}}" y="${{H-10}}" fill="#94a3b8" font-size="12" text-anchor="middle">${{xKey}}</text>`;
  svg += `</svg>`;
  document.getElementById("scatter-chart").innerHTML = svg;
}}

renderMaAcf();
renderScatter();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print("Generated:", OUT_HTML)
    webbrowser.open(OUT_HTML.as_uri())


if __name__ == "__main__":
    main()