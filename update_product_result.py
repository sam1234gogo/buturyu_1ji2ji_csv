import csv
import time
import os
import threading

CSV_FILE = "buturyu_data.csv"
MARK = "⚪︎"

# ─────────────────────────────────────────────────────────────
# 各 product カラムの設定
#   interval_sec : 何秒おきに⚪︎をつけるか
#   rows_per_tick: 1回で何行につけるか
# ─────────────────────────────────────────────────────────────
PRODUCT_SETTINGS = {
    "product_A_result": {
        "interval_sec":  5,
        "rows_per_tick": 1,
    },
    "product_B_result": {
        "interval_sec":  8,
        "rows_per_tick": 1,
    },
    "product_C_result": {
        "interval_sec": 10,
        "rows_per_tick": 1,
    },
}

csv_lock = threading.Lock()


def read_csv():
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = list(reader.fieldnames)
    return rows, fieldnames


def write_csv(rows, fieldnames):
    with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def get_dates():
    """CSV中の日付をユニークかつ順序保持で返す"""
    rows, _ = read_csv()
    seen = []
    for r in rows:
        d = r.get("日付", "")
        if d and d not in seen:
            seen.append(d)
    return seen


def worker(date: str, col: str, interval_sec: int, rows_per_tick: int):
    """(日付, カラム) の組み合わせごとに独立して⚪︎を追記するスレッド"""
    print(f"  [{date}][{col}] 開始 ({interval_sec}秒/{rows_per_tick}行)")

    while True:
        with csv_lock:
            rows, fieldnames = read_csv()

            if col not in fieldnames:
                print(f"  [{date}][{col}] カラムが見つかりません — スキップ")
                return

            # 対象日付かつ未処理の行を先頭から取得
            unmarked = [
                i for i, r in enumerate(rows)
                if r.get("日付") == date and r.get(col, "") != MARK
            ]

            if not unmarked:
                total = sum(1 for r in rows if r.get("日付") == date)
                print(f"  [{date}][{col}] 全{total}行 完了")
                return

            targets = unmarked[:rows_per_tick]
            for i in targets:
                rows[i][col] = MARK

            write_csv(rows, fieldnames)

            done  = sum(1 for r in rows if r.get("日付") == date and r.get(col) == MARK)
            total = sum(1 for r in rows if r.get("日付") == date)
            no_from = rows[targets[0]]["No"]
            no_to   = rows[targets[-1]]["No"]
            print(f"  [{date}][{col}] No {no_from}〜{no_to} → {MARK}  ({done}/{total})")

        time.sleep(interval_sec)


def main():
    if not os.path.exists(CSV_FILE):
        print(f"エラー: {CSV_FILE} が見つかりません。generate_csv.py を先に実行してください。")
        return

    dates = get_dates()
    if not dates:
        print("エラー: CSVに日付が見つかりません。")
        return

    print(f"\n対象日付 ({len(dates)}件): {', '.join(dates)}")
    print(f"対象カラム: {', '.join(PRODUCT_SETTINGS.keys())}")
    print(f"スレッド数: {len(dates) * len(PRODUCT_SETTINGS)}\n")

    threads = []
    for date in dates:
        for col, cfg in PRODUCT_SETTINGS.items():
            t = threading.Thread(
                target=worker,
                args=(date, col, cfg["interval_sec"], cfg["rows_per_tick"]),
                daemon=True,
            )
            threads.append(t)
            t.start()

    try:
        while any(t.is_alive() for t in threads):
            time.sleep(0.3)
    except KeyboardInterrupt:
        print("\n停止しました")
        return

    print("\n全日付・全カラムの処理が完了しました。")


if __name__ == "__main__":
    main()
