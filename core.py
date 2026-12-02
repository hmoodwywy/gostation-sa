"""طبقة البيانات والمنطق: SQLite + قواعد الفواتير + رموز الدخول. لا تعتمد على Streamlit."""
import hashlib
import hmac
import io
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "gostation.db"
RECEIPTS_DIR = DATA_DIR / "receipts"

# المحطات: (القيمة المخزنة بالعربي، الاسم بالإنجليزي). عدّلها هنا فقط.
STATIONS = [
    ("أدنوك", "ADNOC"),
    ("الحرس", "Al-Haras"),
    ("العمادية", "Al-Emadiyah"),
    ("سواعد", "Sawaed"),
    ("سدير", "Sudair"),
]
STATION_NAMES = [a for a, _ in STATIONS]
ADMIN = "admin"

DEFAULT_PRICE = 1.79
KSA_TZ = timezone(timedelta(hours=3))  # السعودية بدون توقيت صيفي
MAX_RECEIPT_BYTES = 15 * 1024 * 1024

PIN_RE = re.compile(r"^\d{4,8}$")
LOCK_TRIES = 5          # محاولات خاطئة مسموحة
LOCK_WINDOW = 300       # ثانية، مدة القفل المؤقت
SESSION_TTL = 12 * 3600  # الجلسة تبقى 12 ساعة

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    station TEXT,
    created_by TEXT,
    created_ts INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK(type IN ('open','add','fill')),
    liters REAL NOT NULL,
    amount REAL,
    inv_no INTEGER,
    station TEXT,
    user TEXT,
    receipt TEXT,
    receipt_type TEXT,
    ts INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tx_customer ON transactions(customer_id, ts, id);
CREATE INDEX IF NOT EXISTS idx_cust_station ON customers(station);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS sessions(
    token_hash TEXT PRIMARY KEY,
    target TEXT NOT NULL,
    expires_ts INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_attempts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target TEXT NOT NULL,
    ts INTEGER NOT NULL
);
"""


class DuplicateName(Exception):
    pass


class BadReceipt(Exception):
    pass


class PinError(Exception):
    """args[0] = 'format' | 'dup'"""


def r2(x) -> float:
    return round(float(x) + 0.0, 2)


def now_ts() -> int:
    return int(time.time())


@contextmanager
def conn():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=15000")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def init_db() -> None:
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    with conn() as c:
        c.executescript(SCHEMA)


# ---------------------------------------------------------------- الأسعار (لكل محطة)
def get_price(station=None) -> float:
    with conn() as c:
        for key in ([f"price:{station}"] if station else []) + ["price"]:
            row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            if row:
                return float(row["value"])
    return DEFAULT_PRICE


def set_price(price: float, station: str) -> None:
    price = r2(price)
    if not price > 0 or station not in STATION_NAMES:
        raise ValueError("price")
    with conn() as c:
        c.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (f"price:{station}", str(price)),
        )


# ---------------------------------------------------------------- الرموز السرية
def _hash_pin(pin: str, salt: str = None) -> str:
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${h}"


def _check_pin(pin: str, stored: str) -> bool:
    try:
        salt, h = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 100_000).hex(), h)


def pin_targets():
    return [ADMIN] + STATION_NAMES


def _stored_pins(c) -> dict:
    return {r["key"][4:]: r["value"] for r in c.execute("SELECT key,value FROM settings WHERE key LIKE 'pin:%'")}


def is_setup_done() -> bool:
    with conn() as c:
        return ADMIN in _stored_pins(c)


def pins_status() -> dict:
    with conn() as c:
        have = _stored_pins(c)
    return {t: t in have for t in pin_targets()}


def set_pins(mapping: dict) -> None:
    """mapping: {target: pin}. القيم الفارغة تُتجاهل. لكل جهة رمز مختلف (4 إلى 8 أرقام)."""
    new = {t: (p or "").strip() for t, p in mapping.items() if (p or "").strip()}
    if not new:
        return
    for t, p in new.items():
        if t not in pin_targets() or not PIN_RE.match(p):
            raise PinError("format")
    if len(set(new.values())) != len(new):
        raise PinError("dup")
    with conn() as c:
        existing = _stored_pins(c)
        for t, stored in existing.items():
            if t in new:
                continue
            if any(_check_pin(p, stored) for p in new.values()):
                raise PinError("dup")
        for t, p in new.items():
            c.execute(
                "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (f"pin:{t}", _hash_pin(p)),
            )
        # أي جلسة مفتوحة لجهة تغيّر رمزها تنتهي
        for t in new:
            c.execute("DELETE FROM sessions WHERE target=?", (t,))


def reset_all_pins() -> None:
    with conn() as c:
        c.execute("DELETE FROM settings WHERE key LIKE 'pin:%'")
        c.execute("DELETE FROM sessions")
        c.execute("DELETE FROM login_attempts")


def verify_pin(target: str, pin: str):
    """يرجع (نجح؟, ثواني الانتظار إن كان مقفلاً)."""
    pin = (pin or "").strip()
    now = now_ts()
    with conn() as c:
        rows = c.execute(
            "SELECT ts FROM login_attempts WHERE target=? AND ts>? ORDER BY ts DESC LIMIT ?",
            (target, now - LOCK_WINDOW, LOCK_TRIES),
        ).fetchall()
        if len(rows) >= LOCK_TRIES:
            return False, max(1, rows[-1]["ts"] + LOCK_WINDOW - now)
        stored = c.execute("SELECT value FROM settings WHERE key=?", (f"pin:{target}",)).fetchone()
        if stored and PIN_RE.match(pin) and _check_pin(pin, stored["value"]):
            c.execute("DELETE FROM login_attempts WHERE target=?", (target,))
            return True, 0
        c.execute("INSERT INTO login_attempts(target,ts) VALUES(?,?)", (target, now))
        c.execute("DELETE FROM login_attempts WHERE ts<?", (now - 86400,))
    return False, 0


# ---------------------------------------------------------------- الجلسات (تبقى بعد تحديث الصفحة)
def _th(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(target: str) -> str:
    token = secrets.token_urlsafe(24)
    now = now_ts()
    with conn() as c:
        c.execute("DELETE FROM sessions WHERE expires_ts<?", (now,))
        c.execute("INSERT INTO sessions(token_hash,target,expires_ts) VALUES(?,?,?)", (_th(token), target, now + SESSION_TTL))
    return token


def get_session(token):
    """يرجع {'role': 'admin'|'station', 'station': ...} أو None."""
    if not token:
        return None
    with conn() as c:
        row = c.execute("SELECT target FROM sessions WHERE token_hash=? AND expires_ts>?", (_th(token), now_ts())).fetchone()
    if not row:
        return None
    t = row["target"]
    return {"role": "admin", "station": None} if t == ADMIN else {"role": "station", "station": t}


def delete_session(token) -> None:
    if token:
        with conn() as c:
            c.execute("DELETE FROM sessions WHERE token_hash=?", (_th(token),))


# ---------------------------------------------------------------- العملاء (لكل محطة)
def list_customers(station):
    with conn() as c:
        rows = c.execute(
            """SELECT c.id, c.name, c.station, c.created_by,
                      ROUND(COALESCE(SUM(CASE WHEN t.type='fill' THEN -t.liters ELSE t.liters END),0),2) AS balance
               FROM customers c LEFT JOIN transactions t ON t.customer_id=c.id
               WHERE c.station=?
               GROUP BY c.id""",
            (station,),
        ).fetchall()
    out = [dict(r) for r in rows]
    for r in out:
        r["balance"] = r2(r["balance"])
    out.sort(key=lambda r: r["name"].casefold())
    return out


def get_customer(cid):
    with conn() as c:
        row = c.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
    return dict(row) if row else None


def _name_taken(c, name, station, exclude_id=None):
    for r in c.execute("SELECT id,name FROM customers WHERE station=?", (station,)):
        if r["id"] != exclude_id and r["name"].strip().casefold() == name.strip().casefold():
            return True
    return False


def add_customer(name, opening_liters, station, user="") -> int:
    name = (name or "").strip()
    if not name:
        raise ValueError("name")
    if station not in STATION_NAMES:
        raise ValueError("station")
    opening = r2(opening_liters or 0)
    if opening < 0:
        raise ValueError("opening")
    ts = now_ts()
    with conn() as c:
        if _name_taken(c, name, station):
            raise DuplicateName(name)
        cur = c.execute("INSERT INTO customers(name,station,created_by,created_ts) VALUES(?,?,?,?)", (name, station, user, ts))
        cid = cur.lastrowid
        if opening > 0:
            c.execute(
                "INSERT INTO transactions(customer_id,type,liters,inv_no,station,user,ts) VALUES(?,?,?,?,?,?,?)",
                (cid, "open", opening, 1, station, user, ts),
            )
    return cid


def rename_customer(cid, new_name):
    new_name = (new_name or "").strip()
    if not new_name:
        raise ValueError("name")
    with conn() as c:
        cust = c.execute("SELECT station FROM customers WHERE id=?", (cid,)).fetchone()
        if not cust:
            return
        if _name_taken(c, new_name, cust["station"], exclude_id=cid):
            raise DuplicateName(new_name)
        c.execute("UPDATE customers SET name=? WHERE id=?", (new_name, cid))


def delete_customer(cid):
    with conn() as c:
        cust = c.execute("SELECT name FROM customers WHERE id=?", (cid,)).fetchone()
        if not cust:
            return
        files = [r["receipt"] for r in c.execute("SELECT receipt FROM transactions WHERE customer_id=? AND receipt IS NOT NULL", (cid,))]
        c.execute("DELETE FROM transactions WHERE customer_id=?", (cid,))
        c.execute("DELETE FROM customers WHERE id=?", (cid,))
    for f in files:
        _remove_receipt(f)


def unassigned_count() -> int:
    marks = ",".join("?" * len(STATION_NAMES))
    with conn() as c:
        return c.execute(f"SELECT COUNT(*) n FROM customers WHERE station IS NULL OR station NOT IN ({marks})", STATION_NAMES).fetchone()["n"]


def assign_unassigned(station) -> int:
    """ينقل العملاء القدامى (بدون محطة معروفة) إلى محطة. يرجع عددهم."""
    if station not in STATION_NAMES:
        raise ValueError("station")
    marks = ",".join("?" * len(STATION_NAMES))
    with conn() as c:
        ids = [r["id"] for r in c.execute(f"SELECT id FROM customers WHERE station IS NULL OR station NOT IN ({marks})", STATION_NAMES)]
        for i in ids:
            c.execute("UPDATE customers SET station=? WHERE id=?", (station, i))
            c.execute(f"UPDATE transactions SET station=? WHERE customer_id=? AND (station IS NULL OR station NOT IN ({marks}))", (station, i, *STATION_NAMES))
    return len(ids)


# ---------------------------------------------------------------- العمليات
def transactions(cid, newest_first=False):
    order = "DESC" if newest_first else "ASC"
    with conn() as c:
        rows = c.execute(f"SELECT * FROM transactions WHERE customer_id=? ORDER BY ts {order}, id {order}", (cid,)).fetchall()
    return [dict(r) for r in rows]


def balance_of(txs) -> float:
    return r2(sum(-t["liters"] if t["type"] == "fill" else t["liters"] for t in txs))


def allocate(txs):
    """توزيع التعبئات على الفواتير بالترتيب (الأقدم أولاً)، نفس منطق النسخة الأصلية."""
    used = r2(sum(t["liters"] for t in txs if t["type"] == "fill"))
    out = []
    for t in txs:
        if t["type"] == "fill":
            continue
        u = min(t["liters"], max(used, 0))
        used = r2(used - u)
        left = r2(t["liters"] - u)
        out.append({**t, "used": r2(u), "left": left, "done": left <= 0.005})
    return out


def add_fill(cid, liters, station="", user=""):
    liters = r2(liters)
    if not (0 < liters < 10_000_000):
        raise ValueError("liters")
    before = {i["id"] for i in allocate(transactions(cid)) if i["done"]}
    with conn() as c:
        c.execute(
            "INSERT INTO transactions(customer_id,type,liters,station,user,ts) VALUES(?,?,?,?,?,?)",
            (cid, "fill", liters, station, user, now_ts()),
        )
    txs = transactions(cid)
    finished = [i for i in allocate(txs) if i["done"] and i["id"] not in before]
    return {"balance": balance_of(txs), "finished": finished}


def add_invoice(cid, amount, price, station="", user="", receipt=None):
    amount = r2(amount)
    if not (0 < amount < 1_000_000_000):
        raise ValueError("amount")
    liters = r2(amount / price)
    rec_name, rec_type = receipt if receipt else (None, None)
    with conn() as c:
        n = c.execute("SELECT COALESCE(MAX(inv_no),0)+1 n FROM transactions WHERE customer_id=? AND type IN ('open','add')", (cid,)).fetchone()["n"]
        c.execute(
            "INSERT INTO transactions(customer_id,type,liters,amount,inv_no,station,user,receipt,receipt_type,ts) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (cid, "add", liters, amount, n, station, user, rec_name, rec_type, now_ts()),
        )
    return liters


def delete_transaction(tx_id):
    with conn() as c:
        t = c.execute("SELECT * FROM transactions WHERE id=?", (tx_id,)).fetchone()
        if not t:
            return None
        c.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
    if t["receipt"]:
        _remove_receipt(t["receipt"])
    return dict(t)


def undo_last(cid):
    with conn() as c:
        t = c.execute("SELECT id FROM transactions WHERE customer_id=? ORDER BY ts DESC, id DESC LIMIT 1", (cid,)).fetchone()
    return delete_transaction(t["id"]) if t else None


def tx_customer(tx_id):
    """العميل صاحب العملية (للتحقق من الصلاحية قبل الحذف)."""
    with conn() as c:
        row = c.execute("SELECT c.* FROM transactions t JOIN customers c ON c.id=t.customer_id WHERE t.id=?", (tx_id,)).fetchone()
    return dict(row) if row else None


# ---------------------------------------------------------------- الإيصالات
def save_receipt(data: bytes, filename: str):
    """يحفظ صورة الإيصال (يصغّرها) أو PDF، ويرجع (اسم الملف, النوع)."""
    if len(data) > MAX_RECEIPT_BYTES:
        raise BadReceipt("size")
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    if data[:4] == b"%PDF":
        name = uuid.uuid4().hex + ".pdf"
        (RECEIPTS_DIR / name).write_bytes(data)
        return name, "application/pdf"
    try:
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        img = img.convert("RGB")
    except Exception as e:  # noqa: BLE001
        raise BadReceipt("type") from e
    s = min(1.0, 1600 / max(img.size))
    if s < 1:
        img = img.resize((round(img.width * s), round(img.height * s)))
    name = uuid.uuid4().hex + ".jpg"
    img.save(RECEIPTS_DIR / name, "JPEG", quality=82, optimize=True)
    return name, "image/jpeg"


def receipt_path(name):
    p = (RECEIPTS_DIR / Path(name).name)
    return p if p.exists() else None


def _remove_receipt(name):
    try:
        p = RECEIPTS_DIR / Path(name).name
        if p.exists():
            p.unlink()
    except OSError:
        pass


# ---------------------------------------------------------------- نظرة الآدمن والتصدير
def day_start_ts(now=None) -> int:
    now = now or datetime.now(KSA_TZ)
    return int(now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())


def overview():
    """إحصاءات كل محطة للآدمن: عملاء، رصيد باللتر، لترات اليوم، عمليات اليوم."""
    start = day_start_ts()
    out = []
    with conn() as c:
        for name in STATION_NAMES:
            n = c.execute("SELECT COUNT(*) n FROM customers WHERE station=?", (name,)).fetchone()["n"]
            bal = c.execute(
                """SELECT COALESCE(SUM(CASE WHEN t.type='fill' THEN -t.liters ELSE t.liters END),0) v
                   FROM transactions t JOIN customers cu ON cu.id=t.customer_id WHERE cu.station=?""",
                (name,),
            ).fetchone()["v"]
            today = c.execute(
                """SELECT COALESCE(SUM(CASE WHEN t.type='fill' THEN t.liters ELSE 0 END),0) l, COUNT(*) n
                   FROM transactions t JOIN customers cu ON cu.id=t.customer_id WHERE cu.station=? AND t.ts>=?""",
                (name, start),
            ).fetchone()
            out.append({"station": name, "clients": n, "liters": r2(bal), "today_liters": r2(today["l"]), "ops_today": today["n"]})
    return out


def export_csv(station=None) -> bytes:
    import csv
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "station", "client", "type", "invoice_no", "liters", "amount_sar", "employee", "datetime_ksa", "has_receipt"])
    q = "SELECT t.*, c.name cname, c.station cstation FROM transactions t JOIN customers c ON c.id=t.customer_id"
    args = ()
    if station:
        q += " WHERE c.station=?"
        args = (station,)
    with conn() as c:
        rows = c.execute(q + " ORDER BY c.station, t.ts, t.id", args).fetchall()
    for r in rows:
        dt = datetime.fromtimestamp(r["ts"], KSA_TZ).strftime("%Y-%m-%d %H:%M:%S")
        w.writerow([r["id"], r["cstation"] or "", r["cname"], r["type"], r["inv_no"] or "", r["liters"], r["amount"] or "", r["user"] or "", dt, "1" if r["receipt"] else ""])
    return buf.getvalue().encode("utf-8-sig")


def backup_bytes() -> bytes:
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        dst_path = Path(d) / "backup.db"
        src = sqlite3.connect(DB_PATH)
        dst = sqlite3.connect(dst_path)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        return dst_path.read_bytes()


def seed_demo(station, price=DEFAULT_PRICE, user=""):
    """بيانات تجريبية لمحطة واحدة."""
    a = add_customer("ابو سريع", 25000, station, user)
    add_invoice(a, 53163, price, station, user)
    add_fill(a, 29700, station, user)
    add_fill(a, 5000, station, user)
    b = add_customer("ابو مدين", 41173.18, station, user)
    add_fill(b, 1366, station, user)
    c = add_customer("Salem", 0, station, user)
    add_invoice(c, 29000, price, station, user)
    return a
