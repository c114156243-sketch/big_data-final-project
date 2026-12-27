import json
import webbrowser
from pathlib import Path
import pandas as pd

BASE_DIR = Path(r"C:\Users\user\Desktop\big_data")
CSV_PATH = BASE_DIR / "taipei_7stations_daily_2025.csv"
JS_PATH = BASE_DIR / "full_view.js"
HTML_PATH = BASE_DIR / "full_view.html"
LOW_WIND = 1.8


def build_daily_records(csv_path: Path) -> list[dict]:
    df = pd.read_csv(csv_path)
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
        dt = r["date_dt"]
        if pd.isna(dt):
            continue
        rain_val = float(r["rain_sum"])
        wind_val = None if pd.isna(r["wind_mean"]) else float(r["wind_mean"])
        regime = (
            "rain"
            if rain_val > 0
            else ("stagnant" if (wind_val is not None and wind_val < LOW_WIND) else "windy")
        )
        records.append({
            "date": dt.strftime("%Y-%m-%d"),
            "month": int(dt.month) - 1,
            "day": int(dt.day),
            "dow": int((dt.weekday() + 1) % 7),  # Sun=0..Sat=6 for calendar grid
            "pm25_mean": None if pd.isna(r["pm25_mean"]) else round(float(r["pm25_mean"]), 2),
            "ma3_pm25": None if pd.isna(r["ma3_pm25"]) else round(float(r["ma3_pm25"]), 2),
            "ma7_pm25": None if pd.isna(r["ma7_pm25"]) else round(float(r["ma7_pm25"]), 2),
            "wind_mean": None if wind_val is None else round(wind_val, 2),
            "wind_lag1": None if pd.isna(r["wind_lag1"]) else round(float(r["wind_lag1"]), 2),
            "rain_sum": round(rain_val, 2),
            "temp_mean": None if pd.isna(r["temp_mean"]) else round(float(r["temp_mean"]), 2),
            "rh_mean": None if pd.isna(r["rh_mean"]) else round(float(r["rh_mean"]), 2),
            "regime": regime,
        })
    return records


def main(open_browser: bool = True) -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"找不到 CSV：{CSV_PATH}")
    if not JS_PATH.exists():
        raise FileNotFoundError(f"找不到 JS：{JS_PATH}")
    if not HTML_PATH.exists():
        raise FileNotFoundError(f"找不到 HTML：{HTML_PATH}")

    records = build_daily_records(CSV_PATH)
    js_text = JS_PATH.read_text(encoding="utf-8")

    start_marker = "/* DAILY_DATA_START */"
    end_marker = "/* DAILY_DATA_END */"
    s_idx = js_text.find(start_marker)
    e_idx = js_text.find(end_marker)
    if s_idx == -1 or e_idx == -1:
        raise RuntimeError("在 full_view.js 中找不到 DAILY_DATA 標記")

    replacement = f"{start_marker}\nconst DAILY = {json.dumps(records, ensure_ascii=False)};\n{end_marker}"
    new_js = js_text[:s_idx] + replacement + js_text[e_idx + len(end_marker):]
    JS_PATH.write_text(new_js, encoding="utf-8")
    print(f"已更新 {JS_PATH}（共 {len(records)} 筆）")

    if open_browser:
        webbrowser.open(HTML_PATH.as_uri())


if __name__ == "__main__":
    main(open_browser=True)