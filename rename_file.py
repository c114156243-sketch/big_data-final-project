from pathlib import Path
import re

folder = Path(".")  # 若放子資料夾可改成 Path("raw_csv")

for f in sorted(folder.glob("*.csv")):
    m = re.search(r"(2025)-(\d{2})", f.name)
    if not m:
        continue
    target = folder / f"{m.group(1)}_{m.group(2)}.csv"
    if target.exists():
        print(f"略過（已存在）：{target.name}")
        continue
    f.rename(target)
    print(f"{f.name} -> {target.name}")
