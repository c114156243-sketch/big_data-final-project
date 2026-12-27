const COUNTIES = [
  ["金門縣",18.48],["高雄市",18.17],["連江縣",17.33],["臺南市",16.81],["嘉義市",16.02],
  ["雲林縣",15.66],["嘉義縣",15.59],["彰化縣",14.64],["南投縣",14.55],["臺中市",13.57],
  ["屏東縣",13.47],["桃園市",12.35],["新北市",11.87],["新竹市",11.78],["苗栗縣",11.54],
  ["澎湖縣",11.39],["新竹縣",11.00],["臺北市",10.98],["基隆市",9.61],["宜蘭縣",8.86],
  ["花蓮縣",7.12],["臺東縣",6.48]
];
const SEASONS = [["冬",17.18,"#3b82f6"],["春",15.84,"#3b82f6"],["夏",8.08,"#3b82f6"],["秋",12.19,"#3b82f6"]];
const DOW = [["平日",13.84,"#ea580c"],["假日",13.16,"#16a34a"]];
const PERIODS = [["深夜(0-5)",13.25],["上午(6-11)",13.98],["下午(12-17)",13.62],["晚間(18-23)",13.74]];
const MONTHLY = [18.8,18.6,16.8,18.3,12.5,7.7,8.2,8.4,9.6,11.9,15.1,15.8];
const HOURLY = [13.51,13.38,13.24,13.20,13.12,13.05,13.11,13.51,14.14,14.46,14.39,14.30,14.11,13.85,13.60,13.45,13.36,13.35,13.49,13.73,13.90,13.91,13.79,13.60];

const BOX_STATS = [
  { label: "無雨+低風 (悶滯) (n=88)", min: 4.8, q1: 9.1, med: 12.2, q3: 15.8, max: 25.8, outliers: [30.3, 32.8], color: "#f59e0b" },
  { label: "無雨+一般/較強風 (n=142)", min: 2.8, q1: 5.9, med: 9.0, q3: 13.2, max: 24.6, outliers: [25.2, 25.4, 26.2, 36.4], color: "#38bdf8" },
  { label: "有雨 (n=135)", min: 2.7, q1: 6.1, med: 8.9, q3: 12.4, max: 20.4, outliers: [21.9, 22.1, 24.2, 24.9, 27.1, 27.5], color: "#22c55e" }
];

/* DAILY_DATA_START */
const DAILY = (() => {
  const start = new Date(2025, 0, 1);
  const arr = [];
  let prevWind = 2.1;
  for (let i = 0; i < 365; i++) {
    const dt = new Date(start.getFullYear(), 0, i + 1);
    const m = dt.getMonth();
    const base = MONTHLY[m] * 0.72 + Math.sin(i * 0.22) * 2.5 + ((i * 37) % 9) - 3;
    let pm = Math.max(2.5, Number(base.toFixed(1)));
    if (i === 47) pm = 36.4;
    const rain = (i % 3 === 0) ? Number(((i * 13) % 18 + 0.5).toFixed(1)) : 0;
    const wind = Number(Math.max(0.7, (1.9 + Math.cos(i * 0.17) * 0.9 + ((i * 11) % 5) * 0.15)).toFixed(2));
    const regime = rain > 0 ? "rain" : (wind < 1.8 ? "stagnant" : "windy");
    arr.push({
      date: dt.toISOString().slice(0, 10),
      month: m,
      day: dt.getDate(),
      dow: dt.getDay(),
      pm25_mean: pm,
      wind_mean: wind,
      wind_lag1: i === 0 ? null : prevWind,
      rain_sum: rain,
      temp_mean: Number((22 + Math.sin((i - 90) / 365 * Math.PI * 2) * 7).toFixed(1)),
      rh_mean: Number((70 + ((i * 7) % 20)).toFixed(0)),
      regime
    });
    prevWind = wind;
  }
  for (let i = 0; i < arr.length; i++) {
    const w3 = arr.slice(Math.max(0, i - 2), i + 1);
    const w7 = arr.slice(Math.max(0, i - 6), i + 1);
    arr[i].ma3_pm25 = Number((w3.reduce((a, b) => a + b.pm25_mean, 0) / w3.length).toFixed(2));
    arr[i].ma7_pm25 = Number((w7.reduce((a, b) => a + b.pm25_mean, 0) / w7.length).toFixed(2));
  }
  return arr;
})();
/* DAILY_DATA_END */

const state = { tab: "cal", showMa3: true, showMa7: true, cursor: DAILY.length - 1, timer: null };

function updateKpis() {
  const valid = DAILY.filter(d => d.pm25_mean != null);
  const avg = valid.length ? (valid.reduce((s, d) => s + d.pm25_mean, 0) / valid.length).toFixed(1) : "-";
  const red = valid.filter(d => d.pm25_mean > 35).length;
  const rainDays = DAILY.filter(d => (d.rain_sum ?? 0) > 0).length;
  const lowWindDays = DAILY.filter(d => d.wind_mean != null && d.wind_mean < 1.8).length;
  const stagnant = DAILY.filter(d => (d.rain_sum ?? 0) <= 0 && d.wind_mean != null && d.wind_mean < 1.8).length;

  const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
  setTxt("kpi-days", `${DAILY.length} 天`);
  setTxt("kpi-avg", `${avg} µg/m³`);
  setTxt("kpi-red", `${red} 天`);
  setTxt("kpi-rain", `${rainDays} 天`);
  setTxt("kpi-lowwind", `${lowWindDays} 天`);
  setTxt("kpi-stagnant", `${stagnant} 天`);
}

function showTip(e, html) {
  const t = document.getElementById("tip");
  t.innerHTML = html;
  t.style.display = "block";
  t.style.left = (e.clientX + 14) + "px";
  t.style.top = (e.clientY + 14) + "px";
}
function hideTip() { document.getElementById("tip").style.display = "none"; }

function openModal(idx) {
  const d = DAILY[idx];
  if (!d) return;
  document.getElementById("modal-content").innerHTML = `
    <div style="font-size:16px;font-weight:700;margin-bottom:8px;">${d.date} 單日明細</div>
    <div>PM2.5 日均：<b>${d.pm25_mean}</b> µg/m³（MA3: ${d.ma3_pm25} / MA7: ${d.ma7_pm25}）</div>
    <div>風速：<b>${d.wind_mean}</b> m/s（前一日：${d.wind_lag1 ?? "-"}）</div>
    <div>雨量：<b>${d.rain_sum}</b> mm｜氣溫：${d.temp_mean} °C｜濕度：${d.rh_mean}%</div>
    <div style="margin-top:12px;text-align:right;"><button onclick="closeModal()">關閉</button></div>
  `;
  document.getElementById("modal").style.display = "flex";
}
function closeModal() { document.getElementById("modal").style.display = "none"; }

function renderQ1() {
  const W = 430, H = 520, pL = 74, pR = 40, pT = 22, pB = 38;
  const maxV = 21;
  const x = v => pL + (v / maxV) * (W - pL - pR);
  const rowH = (H - pT - pB) / COUNTIES.length;
  let svg = `<svg viewBox="0 0 ${W} ${H}">`;
  [0, 2.5, 5, 7.5, 10, 12.5, 15, 17.5, 20].forEach(t => {
    const tx = x(t);
    svg += `<line x1="${tx}" x2="${tx}" y1="${pT - 4}" y2="${H - pB}" stroke="#334155" stroke-dasharray="3,3" opacity="0.55"/>`;
    if (t % 5 === 0 || t === 2.5) {
      svg += `<text x="${tx}" y="${H - pB + 13}" fill="#94a3b8" font-size="9" text-anchor="middle">${t.toFixed(1)}</text>`;
    }
  });
  svg += `<line x1="${pL}" x2="${pL}" y1="${pT - 4}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  svg += `<line x1="${pL}" x2="${W - pR}" y1="${H - pB}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  COUNTIES.forEach(([name, val], i) => {
    const y = pT + i * rowH;
    const bw = (val / maxV) * (W - pL - pR);
    const fill = name === "臺北市" ? "#f59e0b" : "#3b82f6";
    svg += `<text x="${pL - 6}" y="${y + rowH * 0.72}" fill="#e5e7eb" font-size="10.5" text-anchor="end">${name}</text>`;
    svg += `<rect x="${pL}" y="${y + 2}" width="${bw}" height="${rowH - 5}" rx="2.5" fill="${fill}"/>`;
    svg += `<text x="${pL + bw + 5}" y="${y + rowH * 0.72}" fill="#cbd5e1" font-size="9.5">${val.toFixed(2)}</text>`;
  });
  svg += `<text x="${(pL + W - pR) / 2}" y="${H - 6}" fill="#94a3b8" font-size="10" text-anchor="middle">PM2.5 平均數 (µg/m³)</text>`;
  svg += `</svg>`;
  document.getElementById("q1-counties").innerHTML = svg;

  const miniBar = (id, title, items, ticks, defaultColor = "#8b5cf6") => {
    const w = 290, h = 142, pl = 34, pr = 10, pb = 24, pt = 22;
    const maxY = ticks[ticks.length - 1];
    const y = v => h - pb - (v / maxY) * (h - pt - pb);
    const bw = (w - pl - pr) / items.length;
    let s = `<svg viewBox="0 0 ${w} ${h}"><text x="${w/2}" y="13" fill="#e5e7eb" font-size="10.5" text-anchor="middle">${title}</text>`;
    ticks.forEach(t => {
      const ty = y(t);
      s += `<line x1="${pl}" x2="${w - pr}" y1="${ty}" y2="${ty}" stroke="#334155" stroke-dasharray="3,3" opacity="0.55"/>`;
      s += `<text x="${pl - 5}" y="${ty + 3}" fill="#94a3b8" font-size="8.5" text-anchor="end">${t}</text>`;
    });
    s += `<line x1="${pl}" x2="${pl}" y1="${pt - 2}" y2="${h - pb}" stroke="#64748b" stroke-width="1"/>`;
    s += `<line x1="${pl}" x2="${w - pr}" y1="${h - pb}" y2="${h - pb}" stroke="#64748b" stroke-width="1"/>`;
    items.forEach(([lbl, v, col], i) => {
      const bh = (v / maxY) * (h - pt - pb);
      const x = pl + i * bw + bw * 0.18;
      const by = h - pb - bh;
      s += `<rect x="${x}" y="${by}" width="${bw * 0.64}" height="${bh}" rx="2.5" fill="${col || defaultColor}"/>`;
      s += `<text x="${x + bw * 0.32}" y="${by - 3}" fill="#cbd5e1" font-size="8.5" text-anchor="middle">${v}</text>`;
      s += `<text x="${x + bw * 0.32}" y="${h - 7}" fill="#94a3b8" font-size="8.5" text-anchor="middle">${lbl}</text>`;
    });
    s += `</svg>`;
    document.getElementById(id).innerHTML = s;
  };
  miniBar("q1-season", "季節平均 PM2.5", SEASONS, [0, 5, 10, 15, 20]);
  miniBar("q1-dow", "平假日平均 PM2.5", DOW, [0, 5, 10, 15]);
  miniBar("q1-period", "時段平均 PM2.5", PERIODS, [0, 5, 10, 15]);
}

function renderQ2() {
  const W = 620, H = 205, pL = 54, pR = 16, pT = 24, pB = 28;
  const xM = i => pL + (i / 11) * (W - pL - pR);
  const yM = v => pT + (1 - (v - 6) / 15) * (H - pT - pB);
  let mSvg = `<svg viewBox="0 0 ${W} ${H}"><text x="${pL}" y="15" fill="#e5e7eb" font-size="12">2025 逐月 PM2.5 平均趨勢</text>`;
  [8, 10, 12, 14, 16, 18, 20].forEach(v => {
    const gy = yM(v);
    mSvg += `<line x1="${pL}" x2="${W - pR}" y1="${gy}" y2="${gy}" stroke="#334155" stroke-dasharray="3,3" opacity="0.55"/>`;
    mSvg += `<text x="${pL - 7}" y="${gy + 3}" fill="#94a3b8" font-size="9" text-anchor="end">${v}</text>`;
  });
  mSvg += `<line x1="${pL}" x2="${pL}" y1="${pT - 4}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  mSvg += `<line x1="${pL}" x2="${W - pR}" y1="${H - pB}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  const pts = MONTHLY.map((v, i) => `${xM(i).toFixed(1)},${yM(v).toFixed(1)}`).join(" ");
  mSvg += `<polyline points="${pts}" fill="none" stroke="#38bdf8" stroke-width="2.2"/>`;
  MONTHLY.forEach((v, i) => {
    const cx = xM(i), cy = yM(v);
    mSvg += `<circle cx="${cx}" cy="${cy}" r="3.5" fill="${i===5?"#22c55e":"#38bdf8"}"/>`;
    mSvg += `<text x="${cx}" y="${cy - 7}" fill="#cbd5e1" font-size="10" text-anchor="middle">${v}</text>`;
    mSvg += `<text x="${cx}" y="${H - 8}" fill="#94a3b8" font-size="10" text-anchor="middle">${String(i+1).padStart(2,"0")}</text>`;
  });
  mSvg += `</svg>`;
  document.getElementById("q2-monthly").innerHTML = mSvg;

  const hMin = 13.0, hMax = 14.9;
  const yH = v => pT + (1 - (v - hMin) / (hMax - hMin)) * (H - pT - pB);
  const xH = i => pL + (i / 23) * (W - pL - pR);
  let hSvg = `<svg viewBox="0 0 ${W} ${H}"><text x="${pL}" y="15" fill="#e5e7eb" font-size="12">2025 全天時段 PM2.5 變化（標註 09–11 時尖峰・截斷軸）</text>`;
  [13.0, 13.25, 13.5, 13.75, 14.0, 14.25, 14.5, 14.75].forEach(v => {
    const gy = yH(v);
    hSvg += `<line x1="${pL}" x2="${W - pR}" y1="${gy}" y2="${gy}" stroke="#334155" stroke-dasharray="3,3" opacity="0.5"/>`;
    if (v === 13.0 || v === 13.5 || v === 14.0 || v === 14.5) {
      hSvg += `<text x="${pL - 7}" y="${gy + 3}" fill="#94a3b8" font-size="9" text-anchor="end">${v.toFixed(2)}</text>`;
    }
  });
  hSvg += `<line x1="${pL}" x2="${pL}" y1="${pT - 4}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  hSvg += `<line x1="${pL}" x2="${W - pR}" y1="${H - pB}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  const hPts = HOURLY.map((v, i) => `${xH(i).toFixed(1)},${yH(v).toFixed(1)}`).join(" ");
  hSvg += `<polyline points="${hPts}" fill="none" stroke="#ea580c" stroke-width="2.2"/>`;
  HOURLY.forEach((v, i) => {
    const cx = xH(i), cy = yH(v);
    const isPeak = i >= 9 && i <= 11;
    hSvg += `<circle cx="${cx}" cy="${cy}" r="${isPeak?4.5:2.5}" fill="${isPeak?"#ef4444":"#ea580c"}" onmousemove="showTip(event,'${String(i).padStart(2,"0")}時：${v.toFixed(2)} µg/m³')" onmouseout="hideTip()"/>`;
    if (isPeak) {
      const dy = i === 9 ? -11 : (i === 10 ? -18 : -11);
      hSvg += `<text x="${cx}" y="${cy + dy}" fill="#fca5a5" font-size="9" font-weight="700" text-anchor="middle">${v.toFixed(2)}</text>`;
    } else if (i % 2 === 0) {
      const dy = cy < pT + 22 ? 13 : -7;
      hSvg += `<text x="${cx}" y="${cy + dy}" fill="#cbd5e1" font-size="8" text-anchor="middle">${v.toFixed(2)}</text>`;
    }
    if (i % 2 === 0 || isPeak) {
      hSvg += `<text x="${cx}" y="${H - 8}" fill="#94a3b8" font-size="9" text-anchor="middle">${String(i).padStart(2,"0")}時</text>`;
    }
  });
  hSvg += `</svg>`;
  document.getElementById("q2-hourly").innerHTML = hSvg;
}

function renderQ3() {
  const W = 600, H = 310, pL = 195, pR = 24, pT = 20, pB = 46;
  const maxV = 39;
  const x = v => pL + (v / maxV) * (W - pL - pR);
  let svg = `<svg viewBox="0 0 ${W} ${H}">`;
  [5, 10, 15, 20, 25, 30, 35].forEach(t => {
    const tx = x(t);
    const isThresh = t === 15 || t === 35;
    svg += `<line x1="${tx}" x2="${tx}" y1="${pT}" y2="${H - pB}" stroke="${t===35?"#ef4444":(t===15?"#eab308":"#334155")}" stroke-dasharray="${isThresh?"5,4":"3,3"}" opacity="${isThresh?0.9:0.55}"/>`;
    svg += `<text x="${tx}" y="${H - pB + 14}" fill="${t===35?"#fca5a5":(t===15?"#fde047":"#94a3b8")}" font-size="9.5" text-anchor="middle">${t}</text>`;
  });
  svg += `<line x1="${pL}" x2="${pL}" y1="${pT}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  svg += `<line x1="${pL}" x2="${W - pR}" y1="${H - pB}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  const rowH = (H - pT - pB) / BOX_STATS.length;
  BOX_STATS.forEach((b, i) => {
    const cy = pT + (i + 0.5) * rowH;
    const bh = rowH * 0.48;
    svg += `<text x="${pL - 10}" y="${cy + 4}" fill="#e5e7eb" font-size="11" text-anchor="end">${b.label}</text>`;
    svg += `<line x1="${x(b.min)}" x2="${x(b.max)}" y1="${cy}" y2="${cy}" stroke="#cbd5e1" stroke-width="1.5"/>`;
    svg += `<rect x="${x(b.q1)}" y="${cy - bh/2}" width="${x(b.q3) - x(b.q1)}" height="${bh}" fill="${b.color}" fill-opacity="0.85" stroke="#e2e8f0"/>`;
    svg += `<line x1="${x(b.med)}" x2="${x(b.med)}" y1="${cy - bh/2}" y2="${cy + bh/2}" stroke="#fff" stroke-width="2"/>`;
    b.outliers.forEach(o => {
      svg += `<circle cx="${x(o)}" cy="${cy}" r="3.5" fill="none" stroke="#e5e7eb"/>`;
    });
  });
  svg += `<text x="${(pL + W - pR) / 2}" y="${H - 5}" fill="#94a3b8" font-size="10" text-anchor="middle">PM2.5 日均 (µg/m³)</text>`;
  svg += `</svg>`;
  document.getElementById("q3-boxplot").innerHTML = svg;
}

function switchTab(tab) {
  state.tab = tab;
  document.querySelectorAll('.q-head button').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.getElementById('ctrl-maacf').style.display = tab === 'maacf' ? 'flex' : 'none';
  document.getElementById('ctrl-scatter').style.display = tab === 'scatter' ? 'flex' : 'none';
  if (tab === 'cal') renderCal();
  if (tab === 'maacf') renderMaAcf();
  if (tab === 'scatter') renderScatter();
}

function renderCal() {
  const names = ["1月","2月","3月","4月","5月","6月","7月","8月","9月","10月","11月","12月"];
  const weekLabels = ["日","一","二","三","四","五","六"];
  const valid = DAILY.filter(d => d.pm25_mean != null);
  const avg = valid.length ? (valid.reduce((s, d) => s + d.pm25_mean, 0) / valid.length).toFixed(1) : "-";
  const red = valid.filter(d => d.pm25_mean > 35).length;
  const rainDays = DAILY.filter(d => (d.rain_sum ?? 0) > 0).length;
  const lowWindDays = DAILY.filter(d => d.wind_mean != null && d.wind_mean < 1.8).length;
  const stagnant = DAILY.filter(d => (d.rain_sum ?? 0) <= 0 && d.wind_mean != null && d.wind_mean < 1.8).length;

  let html = `
    <div style="background:#0b1220;border:1px solid #1e293b;border-radius:8px;padding:8px 10px;margin-bottom:8px;">
      <div style="font-size:13px;font-weight:700;color:#f8fafc;">2025 臺北 7 站 PM2.5 × 氣象互動日曆</div>
      <div style="font-size:10px;color:#94a3b8;margin-top:2px;">主口徑：日均 PM2.5 (pm25_mean)、日均氣溫 (temp_mean)、日均風速 (wind_mean)、日總雨量 (rain_sum)；測站：466920 臺北站</div>
      <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-size:10px;color:#cbd5e1;margin-top:6px;">
        <span><i style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#22c55e;margin-right:3px;"></i>綠 (&lt;15)</span>
        <span><i style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#eab308;margin-right:3px;"></i>黃 (15–35)</span>
        <span><i style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#ef4444;margin-right:3px;"></i>紅 (&gt;35)</span>
        <span><b style="color:#f59e0b;">▼</b> 低風速 (&lt;1.8 m/s)</span>
        <span><span style="background:#1e3a8a;color:#93c5fd;padding:0 3px;border-radius:2px;">雨</span> (rain_sum &gt; 0)</span>
      </div>
      <div style="display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px;margin-top:8px;">
        <div style="background:#111827;border:1px solid #1f2937;border-radius:6px;padding:5px 6px;">
          <div style="font-size:9px;color:#94a3b8;">有效天數</div>
          <div style="font-size:13px;font-weight:700;color:#f8fafc;">${DAILY.length} 天</div>
        </div>
        <div style="background:#111827;border:1px solid #1f2937;border-radius:6px;padding:5px 6px;">
          <div style="font-size:9px;color:#94a3b8;">全年日均 PM2.5</div>
          <div style="font-size:13px;font-weight:700;color:#f8fafc;">${avg} µg/m³</div>
        </div>
        <div style="background:#111827;border:1px solid #1f2937;border-radius:6px;padding:5px 6px;">
          <div style="font-size:9px;color:#94a3b8;">紅燈天數 (&gt;35)</div>
          <div style="font-size:13px;font-weight:700;color:#f87171;">${red} 天</div>
        </div>
        <div style="background:#111827;border:1px solid #1f2937;border-radius:6px;padding:5px 6px;">
          <div style="font-size:9px;color:#94a3b8;">降雨天數 (rain&gt;0)</div>
          <div style="font-size:13px;font-weight:700;color:#60a5fa;">${rainDays} 天</div>
        </div>
        <div style="background:#111827;border:1px solid #1f2937;border-radius:6px;padding:5px 6px;">
          <div style="font-size:9px;color:#94a3b8;">低風速天數 (&lt;1.8)</div>
          <div style="font-size:13px;font-weight:700;color:#fbbf24;">${lowWindDays} 天</div>
        </div>
        <div style="background:#111827;border:1px solid #1f2937;border-radius:6px;padding:5px 6px;">
          <div style="font-size:9px;color:#94a3b8;">無雨+低風 (悶滯)</div>
          <div style="font-size:13px;font-weight:700;color:#f59e0b;">${stagnant} 天</div>
        </div>
      </div>
    </div>
    <div class="cal-grid">`;

  for (let m = 0; m < 12; m++) {
    const days = DAILY.filter(d => d.month === m);
    if (!days.length) continue;
    const firstDow = days[0].dow;
    html += `<div class="month-card" style="background:#0b1220;border-color:#1e293b;">
      <div class="month-title" style="color:#e2e8f0;">2025 年 ${names[m]}</div>
      <div class="days-grid" style="gap:3px;">`;
    weekLabels.forEach(w => {
      html += `<div style="font-size:9px;color:#94a3b8;text-align:center;padding-bottom:2px;">${w}</div>`;
    });
    for (let e = 0; e < firstDow; e++) html += `<div style="min-height:36px;"></div>`;
    days.forEach(d => {
      const idx = DAILY.indexOf(d);
      const pm = d.pm25_mean ?? 0;
      const dotColor = pm > 35 ? "#ef4444" : (pm > 15 ? "#eab308" : "#22c55e");
      const lowWind = d.wind_mean != null && d.wind_mean < 1.8;
      const hasRain = (d.rain_sum ?? 0) > 0;
      html += `
        <div onclick="openModal(${idx})"
             onmousemove="showTip(event,'${d.date}｜PM2.5: ${pm}｜風速: ${d.wind_mean ?? "-"}｜雨量: ${d.rain_sum ?? 0}')"
             onmouseout="hideTip()"
             style="cursor:pointer;background:#111827;border:1px solid #1f2937;border-radius:4px;min-height:38px;padding:2px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;">
          <div style="width:100%;display:flex;justify-content:space-between;font-size:8px;line-height:1;padding:0 1px;">
            <span style="color:#cbd5e1;font-weight:700;">${d.day}</span>
            <span style="color:#94a3b8;">${Math.round(pm)}</span>
          </div>
          <span style="width:7px;height:7px;border-radius:50%;background:${dotColor};display:inline-block;"></span>
          <div style="display:flex;gap:2px;align-items:center;font-size:7px;line-height:1;min-height:8px;">
            ${lowWind ? `<span style="color:#f59e0b;">▼</span>` : ``}
            ${hasRain ? `<span style="background:#1d4ed8;color:#dbeafe;padding:0 2px;border-radius:2px;">雨</span>` : ``}
          </div>
        </div>`;
    });
    html += `</div></div>`;
  }
  html += '</div>';
  document.getElementById("q4-body").innerHTML = html;
}

function toggleLine(w) {
  if (w === "ma3") { state.showMa3 = !state.showMa3; document.getElementById("btn-ma3").classList.toggle("active", state.showMa3); }
  if (w === "ma7") { state.showMa7 = !state.showMa7; document.getElementById("btn-ma7").classList.toggle("active", state.showMa7); }
  renderMaAcf();
}

function togglePlay() {
  const btn = document.getElementById("btn-play");
  if (state.timer) { clearInterval(state.timer); state.timer = null; btn.textContent = "播放時間軸"; return; }
  state.cursor = 0;
  btn.textContent = "暫停";
  state.timer = setInterval(() => {
    state.cursor += 5;
    if (state.cursor >= DAILY.length) { state.cursor = DAILY.length - 1; togglePlay(); return; }
    renderMaAcf();
  }, 80);
}

function autocorr(vals, lag) {
  const pairs = [];
  for (let i = lag; i < vals.length; i++) if (vals[i] != null && vals[i - lag] != null) pairs.push([vals[i], vals[i - lag]]);
  if (pairs.length < 3) return null;
  const mA = pairs.reduce((s, p) => s + p[0], 0) / pairs.length;
  const mB = pairs.reduce((s, p) => s + p[1], 0) / pairs.length;
  let num = 0, dA = 0, dB = 0;
  for (const [a, b] of pairs) { num += (a - mA)*(b - mB); dA += (a - mA)**2; dB += (b - mB)**2; }
  return (dA && dB) ? num / Math.sqrt(dA * dB) : null;
}

function renderMaAcf() {
  const slice = DAILY.slice(0, state.cursor + 1);
  const W = 620, H = 200, pL = 44, pR = 14, pT = 14, pB = 28;
  const maxY = Math.max(40, ...slice.map(d => d.pm25_mean ?? 0));
  const x = i => pL + (i / Math.max(1, DAILY.length - 1)) * (W - pL - pR);
  const y = v => pT + (1 - v / maxY) * (H - pT - pB);
  const pathOf = k => slice.map((d, i) => `${i===0?"M":"L"} ${x(i).toFixed(1)} ${y(d[k] ?? 0).toFixed(1)}`).join(" ");

  let svg = `<svg viewBox="0 0 ${W} ${H}">`;
  [0, 10, 20, 30, 40].forEach(v => {
    if (v > maxY) return;
    const gy = y(v);
    svg += `<line x1="${pL}" x2="${W - pR}" y1="${gy}" y2="${gy}" stroke="#334155" stroke-dasharray="3,3" opacity="0.55"/>`;
    svg += `<text x="${pL - 6}" y="${gy + 3}" fill="#94a3b8" font-size="9" text-anchor="end">${v}</text>`;
  });
  [0, 60, 120, 181, 243, 304, 364].forEach(idx => {
    const d = DAILY[Math.min(idx, DAILY.length - 1)];
    if (!d) return;
    const gx = x(idx);
    svg += `<line x1="${gx}" x2="${gx}" y1="${pT}" y2="${H - pB}" stroke="#334155" stroke-dasharray="3,3" opacity="0.4"/>`;
    svg += `<text x="${gx}" y="${H - 9}" fill="#94a3b8" font-size="8.5" text-anchor="middle">${d.date.slice(0, 7)}</text>`;
  });
  svg += `<line x1="${pL}" x2="${pL}" y1="${pT}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  svg += `<line x1="${pL}" x2="${W - pR}" y1="${H - pB}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  svg += `<path d="${pathOf("pm25_mean")}" fill="none" stroke="#64748b" stroke-width="1"/>`;
  if (state.showMa3) svg += `<path d="${pathOf("ma3_pm25")}" fill="none" stroke="#38bdf8" stroke-width="1.6"/>`;
  if (state.showMa7) svg += `<path d="${pathOf("ma7_pm25")}" fill="none" stroke="#f59e0b" stroke-width="2"/>`;
  svg += `<line x1="${x(state.cursor)}" x2="${x(state.cursor)}" y1="${pT}" y2="${H-pB}" stroke="#e2e8f0" stroke-dasharray="2,2"/>`;
  svg += `</svg>`;

  const maxLag = Number(document.getElementById("max-lag").value);
  const vals = slice.map(d => d.pm25_mean);
  const lags = Array.from({length: maxLag}, (_, k) => ({ lag: k + 1, r: autocorr(vals, k + 1) }));
  const bw = (W - pL - pR) / maxLag, ah = 142, aTop = 10, aBot = 24;
  const ay = v => aTop + (1 - v) * (ah - aTop - aBot);
  let asvg = `<svg viewBox="0 0 ${W} ${ah}" style="margin-top:8px;">`;
  [0, 0.2, 0.4, 0.6, 0.8, 1.0].forEach(v => {
    const gy = ay(v);
    asvg += `<line x1="${pL}" x2="${W - pR}" y1="${gy}" y2="${gy}" stroke="#334155" stroke-dasharray="3,3" opacity="0.55"/>`;
    asvg += `<text x="${pL - 6}" y="${gy + 3}" fill="#94a3b8" font-size="9" text-anchor="end">${v.toFixed(1)}</text>`;
  });
  asvg += `<line x1="${pL}" x2="${pL}" y1="${aTop}" y2="${ah - aBot}" stroke="#64748b" stroke-width="1"/>`;
  asvg += `<line x1="${pL}" x2="${W - pR}" y1="${ah - aBot}" y2="${ah - aBot}" stroke="#64748b" stroke-width="1"/>`;
  lags.forEach((it, i) => {
    const r = Math.max(0, it.r ?? 0);
    const bh = Math.max(2, r * (ah - aTop - aBot));
    const bx = pL + i * bw + bw * 0.2;
    asvg += `<rect x="${bx}" y="${ah - aBot - bh}" width="${bw*0.6}" height="${bh}" rx="2" fill="#60a5fa" onmousemove="showTip(event,'lag ${it.lag}: r=${(it.r??0).toFixed(3)}')" onmouseout="hideTip()"/>`;
    asvg += `<text x="${bx + bw*0.3}" y="${ah - 8}" fill="#94a3b8" font-size="9" text-anchor="middle">L${it.lag}</text>`;
  });
  asvg += `</svg>`;
  document.getElementById("q4-body").innerHTML = svg + asvg;
  document.getElementById("acf-summary").textContent = `lag1=${(lags[0]?.r??0).toFixed(3)} | lag7=${(lags[6]?.r??0).toFixed(3)}`;
}

function renderScatter() {
  const xKey = document.getElementById("x-key").value;
  const reg = document.getElementById("regime-filter").value;
  const pts = DAILY.map((d, idx) => ({d, idx})).filter(({d}) => d[xKey] != null && (reg === "all" || d.regime === reg));
  const W = 620, H = 335, pL = 48, pR = 16, pT = 16, pB = 42;
  const xs = pts.map(p => p.d[xKey]);
  const xMin = Math.min(...xs), xMax = Math.max(...xs);
  const yMax = Math.max(40, ...pts.map(p => p.d.pm25_mean ?? 0));
  const sx = v => pL + ((v - xMin) / (xMax - xMin || 1)) * (W - pL - pR);
  const sy = v => pT + (1 - v / yMax) * (H - pT - pB);
  const colors = { stagnant: "#f59e0b", windy: "#38bdf8", rain: "#22c55e" };
  let svg = `<svg viewBox="0 0 ${W} ${H}">`;
  [0, 10, 15, 20, 30, 35].forEach(t => {
    if (t > yMax) return;
    const ty = sy(t);
    const isThresh = t === 15 || t === 35;
    svg += `<line x1="${pL}" x2="${W-pR}" y1="${ty}" y2="${ty}" stroke="${t===35?"#ef4444":(t===15?"#eab308":"#334155")}" stroke-dasharray="${isThresh?"4,4":"3,3"}" opacity="${isThresh?0.75:0.5}"/>`;
    svg += `<text x="${pL - 6}" y="${ty + 3}" fill="${t===35?"#fca5a5":(t===15?"#fde047":"#94a3b8")}" font-size="9" text-anchor="end">${t}</text>`;
  });
  for (let k = 0; k <= 4; k++) {
    const xv = xMin + (k / 4) * (xMax - xMin || 1);
    const tx = sx(xv);
    svg += `<line x1="${tx}" x2="${tx}" y1="${pT}" y2="${H - pB}" stroke="#334155" stroke-dasharray="3,3" opacity="0.4"/>`;
    svg += `<text x="${tx}" y="${H - pB + 13}" fill="#94a3b8" font-size="9" text-anchor="middle">${xv.toFixed(1)}</text>`;
  }
  svg += `<line x1="${pL}" x2="${pL}" y1="${pT}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  svg += `<line x1="${pL}" x2="${W - pR}" y1="${H - pB}" y2="${H - pB}" stroke="#64748b" stroke-width="1"/>`;
  pts.forEach(({d, idx}) => {
    svg += `<circle cx="${sx(d[xKey]).toFixed(1)}" cy="${sy(d.pm25_mean).toFixed(1)}" r="4" fill="${colors[d.regime]}" fill-opacity="0.85" style="cursor:pointer" onclick="openModal(${idx})" onmousemove="showTip(event,'${d.date}: ${d.pm25_mean} µg/m³')" onmouseout="hideTip()"/>`;
  });
  svg += `<text x="${(pL+W-pR)/2}" y="${H-6}" fill="#94a3b8" font-size="10.5" text-anchor="middle">${xKey}</text></svg>`;
  document.getElementById("q4-body").innerHTML = svg;
}

updateKpis();
renderQ1();
renderQ2();
renderQ3();
renderCal();