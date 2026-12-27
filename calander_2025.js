// 1. 建立日期索引表，讓月曆渲染時可用 YYYY-MM-DD O(1) 查出當日資料
const byDate = Object.fromEntries(DATA.map(d => [d.date, d]));

// 2. 四個按鈕的色階、門檻、格式化與副標註設定
const METRICS = {
  temp: {
    label: '溫度', unit: '℃', key: 'temp',
    min: 10, max: 33, // 色階參考上下限（10~33 ℃）
    gradient: 'linear-gradient(90deg, #3b82f6, #22c55e, #eab308, #ef4444)',
    color: (v) => {
      // 將數值正規化到 0~1，再映射到 HSL 色相（藍 -> 綠 -> 黃 -> 紅）
      const t = Math.max(0, Math.min(1, (v - 10) / 23));
      const h = (1 - t) * 220;
      return `hsla(${h}, 75%, 36%, 0.92)`;
    },
    fmt: (v) => v == null ? '缺測' : `${v.toFixed(1)}°`,
    extra: (d) => d.temp_min != null && d.temp_max != null ? `${d.temp_min}~${d.temp_max}°` : ''
  },
  rain: {
    label: '降雨', unit: 'mm', key: 'rain',
    min: 0, max: 60,
    gradient: 'linear-gradient(90deg, #1e293b, #0284c7, #38bdf8, #e0f2fe)',
    color: (v) => {
      if (v == null || v <= 0) return 'rgba(30, 41, 59, 0.75)'; // 0 mm 視為無雨底色
      // 使用 log1p 壓縮極端大雨，避免少數豪雨天吃掉整個月的顏色對比
      const t = Math.max(0.2, Math.min(1, Math.log1p(v) / Math.log1p(60)));
      return `hsla(202, 92%, ${24 + t * 34}%, 0.95)`;
    },
    fmt: (v) => v == null ? '缺測' : `${v.toFixed(1)}`,
    extra: (d) => d.rain > 0 ? '有雨' : '無雨'
  },
  wind: {
    label: '風速', unit: 'm/s', key: 'wind',
    min: 0.8, max: 5.0,
    gradient: 'linear-gradient(90deg, #134e4a, #14b8a6, #f59e0b, #dc2626)',
    color: (v) => {
      const t = Math.max(0, Math.min(1, (v - 0.8) / 4.2));
      return `hsla(${175 - t * 170}, 72%, 34%, 0.92)`;
    },
    fmt: (v) => v == null ? '缺測' : `${v.toFixed(2)}`,
    extra: (d) => d.gust != null ? `陣風 ${d.gust}` : ''
  },
  humidity: {
    label: '濕度', unit: '%', key: 'humidity',
    min: 45, max: 96,
    gradient: 'linear-gradient(90deg, #d97706, #06b6d4, #2563eb, #1e1b4b)',
    color: (v) => {
      const t = Math.max(0, Math.min(1, (v - 45) / 51));
      return `hsla(${215 - t * 25}, 80%, ${44 - t * 16}%, 0.92)`;
    },
    fmt: (v) => v == null ? '缺測' : `${v.toFixed(0)}%`,
    extra: () => ''
  }
};

// 3. 切換指標或月份時重新計算統計卡、圖例與 7 欄月曆格
function render() {
  // 計算當月平均/最高/最低與降雨天數（降雨按鈕顯示 >0mm 天數，其餘顯示有效天數）
  // 補齊每月 1 號前的空白格（startDow），再依序產生 1~daysInMonth 的日期格與 tooltip
}