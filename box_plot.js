function quantiles(arr) {
  const s = [...arr].filter(v => v !== null && v !== undefined && !Number.isNaN(v)).sort((a, b) => a - b);
  if (!s.length) return null;
  const q = p => {
    const idx = (s.length - 1) * p;
    const lo = Math.floor(idx), hi = Math.ceil(idx);
    return lo === hi ? s[lo] : s[lo] + (s[hi] - s[lo]) * (idx - lo);
  };
  return { n: s.length, min: s[0], q1: q(0.25), med: q(0.5), q3: q(0.75), max: s[s.length - 1] };
}

function renderBoxplot() {
  const groups = [
    { name: "無雨+低風", vals: DATA.filter(d => (d.rain_sum ?? 0) === 0 && d.wind_mean !== null && d.wind_mean < LOW_WIND).map(d => d.pm25_mean) },
    { name: "無雨+一般/強風", vals: DATA.filter(d => (d.rain_sum ?? 0) === 0 && d.wind_mean !== null && d.wind_mean >= LOW_WIND).map(d => d.pm25_mean) },
    { name: "有雨 (>0)", vals: DATA.filter(d => (d.rain_sum ?? 0) > 0).map(d => d.pm25_mean) },
  ].map(g => ({ ...g, stats: quantiles(g.vals) })).filter(g => g.stats);

  const maxVal = Math.max(...groups.map(g => g.stats.max), 40);
  const W = 560, H = 210, padL = 42, padR = 16, padT = 16, padB = 34;
  const y = v => padT + (H - padT - padB) * (1 - v / maxVal);
  const step = (W - padL - padR) / groups.length;

  let svg = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">`;
  [0, 15, 35].forEach(t => {
    if (t <= maxVal) {
      const yy = y(t);
      svg += `<line x1="${padL}" x2="${W - padR}" y1="${yy}" y2="${yy}" stroke="#334155" stroke-dasharray="3,3"/>`;
      svg += `<text x="${padL - 6}" y="${yy + 4}" fill="#94a3b8" font-size="10" text-anchor="end">${t}</text>`;
    }
  });

  groups.forEach((g, i) => {
    const cx = padL + step * (i + 0.5);
    const bw = Math.min(54, step * 0.45);
    const { min, q1, med, q3, max, n } = g.stats;
    svg += `<line x1="${cx}" x2="${cx}" y1="${y(max)}" y2="${y(min)}" stroke="#cbd5e1" stroke-width="1.5"/>`;
    svg += `<rect x="${cx - bw/2}" y="${y(q3)}" width="${bw}" height="${Math.max(2, y(q1) - y(q3))}" fill="#38bdf8" fill-opacity="0.35" stroke="#38bdf8" stroke-width="1.5"/>`;
    svg += `<line x1="${cx - bw/2}" x2="${cx + bw/2}" y1="${y(med)}" y2="${y(med)}" stroke="#fde047" stroke-width="2.5"/>`;
    svg += `<text x="${cx}" y="${H - 14}" fill="#e5e7eb" font-size="11" text-anchor="middle">${g.name}</text>`;
    svg += `<text x="${cx}" y="${H - 2}" fill="#94a3b8" font-size="10" text-anchor="middle">n=${n} / 中位 ${med.toFixed(1)}</text>`;
  });
  svg += `</svg>`;
  document.getElementById("boxplot").innerHTML = svg;
}