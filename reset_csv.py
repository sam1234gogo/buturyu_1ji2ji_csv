import csv
import os

CSV_FILE = "buturyu_data.csv"
COLUMNS_TO_CLEAR = [
    "product_A_result", "product_B_result", "product_C_result",
    "BC連番A", "BC連番B", "BC連番C",
]


def main():
    if not os.path.exists(CSV_FILE):
        print(f"エラー: {CSV_FILE} が見つかりません。")
        return

    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames

    for row in rows:
        for col in COLUMNS_TO_CLEAR:
            if col in row:
                row[col] = ""

    with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"リセット完了: {len(rows)}行の {', '.join(COLUMNS_TO_CLEAR)} をクリアしました。")


if __name__ == "__main__":
    main()
