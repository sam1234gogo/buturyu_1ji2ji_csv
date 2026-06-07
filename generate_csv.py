import csv
import os

OUTPUT_FILE   = "buturyu_data.csv"
BC_MASTER     = "bc_master.csv"
BC_COLS       = ["BC連番A", "BC連番B", "BC連番C"]

# ── ロットサイズ範囲（24〜27 の間でサイクル）──────────────────
ROT_CYCLE_MIN = 24   # ロット最小行数
ROT_CYCLE_MAX = 27   # ロット最大行数
# 例: ロット1=24行, ロット2=25行, ロット3=26行, ロット4=27行, ロット5=24行 …

# ── 生成する日付と行数を指定 ──────────────────────────────────
DATES = [
    {"date": "20260607", "rows": 250},
    {"date": "20260608", "rows": 250},
    {"date": "20260609", "rows": 250},
]

# ── メインCSV生成 ─────────────────────────────────────────────
header = [
    "No", "日付", "rot_No",
    "product_A_result", "product_B_result", "product_C_result",
    "BC連番A", "BC連番B", "BC連番C",
]

rows = []
no = 1
cycle_len = ROT_CYCLE_MAX - ROT_CYCLE_MIN + 1   # = 4 (24,25,26,27)

for entry in DATES:
    date      = entry["date"]
    row_count = entry["rows"]
    rot_no      = 1
    rows_in_lot = 0
    lot_size    = ROT_CYCLE_MIN   # ロット1は最小値から開始

    for _ in range(row_count):
        rows.append([no, date, rot_no, "", "", "", "", "", ""])
        no += 1
        rows_in_lot += 1
        if rows_in_lot >= lot_size:
            rot_no += 1
            rows_in_lot = 0
            lot_size = ROT_CYCLE_MIN + ((rot_no - 1) % cycle_len)

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(header)
    writer.writerows(rows)

date_summary = ", ".join(f"{e['date']}({e['rows']}行)" for e in DATES)
print(f"{OUTPUT_FILE} を作成しました — 合計 {len(rows)} 行 [{date_summary}]")

# ── bc_master.csv 生成（既存値を保持しつつ不足日付を追加）────
existing_bc = {}
if os.path.exists(BC_MASTER):
    with open(BC_MASTER, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            d = row.get("日付", "")
            if d:
                existing_bc[d] = {col: row.get(col, "") for col in BC_COLS}

with open(BC_MASTER, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=["日付"] + BC_COLS)
    writer.writeheader()
    for entry in DATES:
        d  = entry["date"]
        bc = existing_bc.get(d, {col: "" for col in BC_COLS})
        writer.writerow({"日付": d, **bc})

print(f"{BC_MASTER} を更新しました（既存値保持）")
