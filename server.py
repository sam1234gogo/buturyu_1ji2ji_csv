import csv
import os
import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler

BASE_DIR            = os.path.dirname(os.path.abspath(__file__))
CSV_FILE            = os.path.join(BASE_DIR, "buturyu_data.csv")
HTML_FILE           = os.path.join(BASE_DIR, "index.html")
ANN_FILE            = os.path.join(BASE_DIR, "announce.html")
BC_MASTER_FILE      = os.path.join(BASE_DIR, "bc_master.csv")   # BC連番を日付単位で管理するCSV
STARTUP_CONFIG_FILE = os.path.join(BASE_DIR, "startup_config.json")
BC_COLS = ["BC連番A", "BC連番B", "BC連番C"]
PORT = 8765


# ── CSV ──────────────────────────────────────────────────────
def read_csv():
    if not os.path.exists(CSV_FILE):
        return [], []
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = list(reader.fieldnames) if reader.fieldnames else []
    return rows, fieldnames


def get_dates():
    rows, _ = read_csv()
    seen = []
    for r in rows:
        d = r.get("日付", "")
        if d and d not in seen:
            seen.append(d)
    return seen


def write_bc(bc_values: dict, date: str = None):
    rows, fieldnames = read_csv()
    if not rows:
        return False
    targets = [i for i, r in enumerate(rows) if r.get("日付") == date] if date \
              else list(range(len(rows)))
    for col, start in bc_values.items():
        if start is None:
            continue
        for seq, gidx in enumerate(targets):
            rows[gidx][col] = str(start + seq)
    with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return True


# ── BC連番マスターCSV ─────────────────────────────────────────
def load_bc_store() -> dict:
    """bc_master.csv を読み込み {date: {col: value}} を返す"""
    if not os.path.exists(BC_MASTER_FILE):
        return {}
    store = {}
    with open(BC_MASTER_FILE, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            d = row.get("日付", "")
            if d:
                store[d] = {col: row.get(col, "") for col in BC_COLS}
    return store


def save_bc_store(store: dict):
    """bc_master.csv に書き込む（日付昇順）"""
    with open(BC_MASTER_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["日付"] + BC_COLS)
        writer.writeheader()
        for date in sorted(store.keys()):
            row = {"日付": date}
            row.update({col: store[date].get(col, "") for col in BC_COLS})
            writer.writerow(row)


def get_bc_for_date(date: str) -> dict:
    default = {col: "" for col in BC_COLS}
    if not date:
        return default
    return {**default, **load_bc_store().get(date, {})}


# ── 起動設定ファイル ──────────────────────────────────────────
def load_startup_config() -> dict:
    if not os.path.exists(STARTUP_CONFIG_FILE):
        return {"default_date": "", "bc": {"BC連番A": "", "BC連番B": "", "BC連番C": ""}}
    with open(STARTUP_CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_startup_config(config: dict):
    with open(STARTUP_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


# ── 起動時プロンプト ──────────────────────────────────────────
def prompt_int_or_empty(label: str, existing: str) -> str:
    hint = f"[{existing}]" if existing else "[未設定]"
    while True:
        val = input(f"  {label} {hint}: ").strip()
        if val == "":
            return existing          # Enter → 既存値を維持
        try:
            return str(int(val))
        except ValueError:
            print("    ※ 整数を入力してください")


def run_startup_prompt():
    dates   = get_dates()
    prev    = load_startup_config()
    prev_bc = prev.get("bc", {})

    print()
    print("=" * 44)
    print("    物流モニター 起動設定")
    print("=" * 44)
    if dates:
        print(f"  利用可能な日付: {', '.join(dates)}")
    else:
        print("  ※ CSVが見つかりません。generate_csv.py を先に実行してください。")

    # 日付入力
    prev_date  = prev.get("default_date", dates[0] if dates else "")
    hint_date  = f"[{prev_date}]" if prev_date else ""
    date_input = input(f"\n  表示する日付 {hint_date}: ").strip()
    default_date = date_input if date_input else prev_date

    if dates and default_date not in dates:
        print(f"  ⚠ '{default_date}' はCSVにありません（設定は保存されますが表示に注意）")

    # その日付の既存BC値を取得（前回保存済みがあれば継承）
    existing_bc = get_bc_for_date(default_date)
    # 前回の起動設定の bc も参照（既存bc_storeより優先度低）
    for col in ["BC連番A", "BC連番B", "BC連番C"]:
        if not existing_bc[col] and prev_bc.get(col):
            existing_bc[col] = prev_bc[col]

    print(f"\n  BC連番 開始値（{default_date}）")
    bc = {}
    for col in ["BC連番A", "BC連番B", "BC連番C"]:
        bc[col] = prompt_int_or_empty(col, existing_bc.get(col, ""))

    # bc_master.csv に保存
    store = load_bc_store()
    if default_date not in store:
        store[default_date] = {}
    store[default_date].update(bc)
    save_bc_store(store)

    # CSV書き込み
    csv_bc = {col: int(v) for col, v in bc.items() if v}
    if csv_bc:
        write_bc(csv_bc, default_date)

    # startup_config.json に保存
    config = {"default_date": default_date, "bc": bc}
    save_startup_config(config)

    # 結果表示
    print()
    print("-" * 44)
    print(f"  日付    : {default_date}")
    for col in ["BC連番A", "BC連番B", "BC連番C"]:
        v = bc[col] if bc[col] else "(未設定)"
        print(f"  {col} : {v}")
    print("-" * 44)
    print()

    return config


# ── HTTPハンドラ ──────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path   = parsed.path
        query  = urllib.parse.parse_qs(parsed.query)

        if path == "/":
            self._serve_file(HTML_FILE, "text/html; charset=utf-8")

        elif path == "/announce":
            self._serve_file(ANN_FILE, "text/html; charset=utf-8")

        elif path == "/api/config":
            self._json(load_startup_config())

        elif path == "/api/dates":
            self._json({"dates": get_dates()})

        elif path == "/api/bc":
            date = query.get("date", [None])[0]
            self._json(get_bc_for_date(date))

        elif path == "/api/csv":
            date = query.get("date", [None])[0]
            rows, fieldnames = read_csv()
            if date:
                rows = [r for r in rows if r.get("日付") == date]
            done = sum(1 for r in rows if r.get("product_A_result") == "⚪︎")
            self._json({
                "fieldnames": fieldnames,
                "rows":       rows,
                "total":      len(rows),
                "done":       done,
            })

        else:
            self._respond(404, "text/plain", b"Not Found")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path

        if path == "/api/bc":
            length = int(self.headers.get("Content-Length", 0))
            body   = self.rfile.read(length)
            try:
                data = json.loads(body.decode("utf-8"))
                date = data.get("date") or None

                # ── 1) bc_master.csv に保存（全ユーザー共有）──
                store = load_bc_store()
                if date:
                    if date not in store:
                        store[date] = {}
                    for col in BC_COLS:
                        if col in data:
                            v = data[col]
                            store[date][col] = str(v) if v not in (None, "") else ""
                    save_bc_store(store)
                    saved = {col: store[date].get(col, "") for col in BC_COLS}
                    print(f"[bc_master.csv] {date} → {saved}")

                # ── 2) buturyu_data.csv に連番を書き込み ──
                bc_values = {col: int(data[col]) for col in BC_COLS
                             if data.get(col) not in (None, "")}
                ok = write_bc(bc_values, date)
                self._json({"ok": ok})

            except Exception as e:
                self._respond(400, "text/plain", str(e).encode("utf-8"))

        else:
            self._respond(404, "text/plain", b"Not Found")

    def _json(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._respond(200, "application/json; charset=utf-8", body)

    def _serve_file(self, filepath, content_type):
        if not os.path.exists(filepath):
            self._respond(404, "text/plain", b"File not found")
            return
        with open(filepath, "rb") as f:
            data = f.read()
        self._respond(200, content_type, data)

    def _respond(self, status, content_type, body: bytes):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


# ── エントリーポイント ────────────────────────────────────────
if __name__ == "__main__":
    run_startup_prompt()
    server = HTTPServer(("localhost", PORT), Handler)
    print(f"サーバー起動: http://localhost:{PORT}")
    print("Ctrl+C で停止\n")
    server.serve_forever()
