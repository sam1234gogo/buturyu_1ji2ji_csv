# 物流ピッキング モニタリングシステム（CSVバージョン）

CSVファイルをデータストアとして使用する物流ピッキング作業のリアルタイム監視システムです。
ブラウザから進捗確認・BC連番入力・ロット切り替えアナウンスが行えます。

---

## 機能一覧

| 機能 | 説明 |
|---|---|
| リアルタイム進捗表示 | product_A/B/C_result の⚪︎付け状況を1秒ポーリングで表示 |
| 日付フィルター | CSV内の複数日付を切り替えて表示 |
| BC連番自動入力 | 1行目の開始値を入力すると後続行に+1ずつ自動反映・CSV保存 |
| BC連番共有 | `bc_master.csv` を介して複数ユーザー間で値を共有 |
| アナウンス画面 | ロット残数が閾値を下回ったら「準備開始」「発車」の2段階でアナウンス |
| 複数日・複数列の並行更新 | 日付×productカラムごとに独立スレッドで同時処理 |
| リセット | product列・BC連番を全行クリアして再検証可能 |

---

## ファイル構成

```
buturyu_csv/
├── generate_csv.py          # CSVとbc_master.csvの初期生成
├── server.py                # HTTPサーバー（ポート 8765）
├── update_product_result.py # ⚪︎書き込みプログラム（並行処理）
├── reset_csv.py             # product列・BC連番をリセット
├── index.html               # CSVモニター画面
├── announce.html            # アナウンス画面
├── buturyu_data.csv         # メインデータ（generate_csv.py で生成）
└── bc_master.csv            # BC連番マスター（日付単位で管理）
```

---

## 必要環境

- Python 3.8 以上
- 追加ライブラリ不要（標準ライブラリのみ）

---

## セットアップ

### 1. CSV生成

```bash
cd buturyu_csv
python3 generate_csv.py
```

`generate_csv.py` の上部で日付・行数・ロットサイズ範囲を設定できます。

```python
DATES = [
    {"date": "20260607", "rows": 250},
    {"date": "20260608", "rows": 250},
    {"date": "20260609", "rows": 250},
]
ROT_CYCLE_MIN = 24   # ロット最小行数
ROT_CYCLE_MAX = 27   # ロット最大行数
```

### 2. サーバー起動

```bash
python3 server.py
```

起動時に以下の設定を対話入力します（Enter で前回値を継承）。

```
表示する日付 [20260607]:
BC連番A 開始値 [未設定]: 100
BC連番B 開始値 [未設定]: 200
BC連番C 開始値 [未設定]:
```

ブラウザで `http://localhost:8765` を開きます。

### 3. ⚪︎書き込み（別ターミナル）

```bash
python3 update_product_result.py
```

`update_product_result.py` の上部でカラムごとの更新間隔を設定できます。

```python
PRODUCT_SETTINGS = {
    "product_A_result": {"interval_sec":  5, "rows_per_tick": 1},
    "product_B_result": {"interval_sec":  8, "rows_per_tick": 1},
    "product_C_result": {"interval_sec": 10, "rows_per_tick": 1},
}
```

### 4. リセット

```bash
python3 reset_csv.py
```

---

## 画面説明

### CSVモニター（`http://localhost:8765`）

- 日付選択バーで表示日付を切り替え
- ヘッダーに product_A/B/C それぞれの完了数・進捗バーを表示
- BC連番入力欄に開始値を入力 → テーブルにプレビュー表示 → 「DBに保存」で確定
- 複数ユーザーが同じページを開いても BC値は3秒ポーリングで同期される

### アナウンス画面（`http://localhost:8765/announce`）

- 日付・監視カラム・2つの閾値を設定
- ロット別の「完了数 / 合計数」を一覧表示
- 残数が**準備開始閾値**以下になると黄色で「準備開始してください」を表示
- 残数が**発車閾値**以下になると赤点滅で「発車してください」を表示

---

## 運用フロー

```
1. python3 generate_csv.py     # CSVを生成（初回 or 再作成時）
2. python3 server.py           # サーバー起動・ブラウザで確認
3. python3 update_product_result.py  # ⚪︎を自動書き込み開始
4. python3 reset_csv.py        # 検証終了後にリセット → 2に戻る
```

---

## ロットサイズについて

ロットの行数は `ROT_CYCLE_MIN` ～ `ROT_CYCLE_MAX` の範囲でサイクルします。

| ロット | 行数 |
|---|---|
| 1 | 24 |
| 2 | 25 |
| 3 | 26 |
| 4 | 27 |
| 5 | 24（繰り返し）|
| 最終ロット | 端数（合計行数による）|
