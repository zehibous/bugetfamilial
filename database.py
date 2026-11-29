"""Database layer for the family budget app."""
import os
import sqlite3
from datetime import datetime

APP_DIR = os.path.join(os.path.expanduser("~"), "AppData", "Local", "BudgetFamilial")
DB_PATH = os.path.join(APP_DIR, "budget.db")


def get_connection():
    os.makedirs(APP_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT NOT NULL DEFAULT 'checking',
        balance REAL NOT NULL DEFAULT 0,
        currency TEXT NOT NULL DEFAULT 'EUR',
        color TEXT NOT NULL DEFAULT '#3B82F6',
        icon TEXT NOT NULL DEFAULT '🏦',
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('income','expense')),
        color TEXT NOT NULL DEFAULT '#6B7280',
        icon TEXT NOT NULL DEFAULT '📁',
        parent_id INTEGER,
        FOREIGN KEY(parent_id) REFERENCES categories(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        amount REAL NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('income','expense','transfer')),
        category_id INTEGER,
        account_id INTEGER NOT NULL,
        to_account_id INTEGER,
        description TEXT,
        payee TEXT,
        tags TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL,
        FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE CASCADE,
        FOREIGN KEY(to_account_id) REFERENCES accounts(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        month TEXT NOT NULL,
        amount REAL NOT NULL,
        UNIQUE(category_id, month),
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        target_amount REAL NOT NULL,
        current_amount REAL NOT NULL DEFAULT 0,
        deadline TEXT,
        account_id INTEGER,
        color TEXT NOT NULL DEFAULT '#10B981',
        icon TEXT NOT NULL DEFAULT '🎯',
        created_at TEXT NOT NULL,
        FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    );

    CREATE TABLE IF NOT EXISTS recurring (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL CHECK(type IN ('income','expense','transfer')),
        amount REAL NOT NULL,
        category_id INTEGER,
        account_id INTEGER NOT NULL,
        to_account_id INTEGER,
        description TEXT,
        payee TEXT,
        tags TEXT,
        frequency TEXT NOT NULL DEFAULT 'monthly',
        day_of_month INTEGER NOT NULL DEFAULT 1,
        next_run TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL,
        FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE CASCADE,
        FOREIGN KEY(to_account_id) REFERENCES accounts(id) ON DELETE SET NULL
    );
    """)
    conn.commit()

    # Seed default data if empty
    cur.execute("SELECT COUNT(*) AS c FROM accounts")
    if cur.fetchone()["c"] == 0:
        seed_defaults(conn)
    conn.close()


def seed_defaults(conn):
    cur = conn.cursor()
    now = datetime.now().isoformat()
    # Accounts
    accounts = [
        ("Compte courant", "checking", 0.0, "XOF", "#3B82F6", "🏦"),
        ("Espèces", "cash", 0.0, "XOF", "#10B981", "💵"),
        ("Épargne", "savings", 0.0, "XOF", "#8B5CF6", "🐷"),
    ]
    for a in accounts:
        cur.execute("INSERT INTO accounts(name,type,balance,currency,color,icon,created_at) VALUES(?,?,?,?,?,?,?)",
                    (a[0], a[1], a[2], a[3], a[4], a[5], now))

    # Categories income
    income_cats = [
        ("Salaire", "#10B981", "💰"),
        ("Primes / Bonus", "#059669", "🎁"),
        ("Allocations", "#34D399", "🏛️"),
        ("Revenus locatifs", "#6EE7B7", "🏠"),
        ("Autres revenus", "#A7F3D0", "➕"),
    ]
    for c in income_cats:
        cur.execute("INSERT INTO categories(name,type,color,icon) VALUES(?,?,?,?)", (c[0], "income", c[1], c[2]))

    expense_cats = [
        ("Logement", "#EF4444", "🏠"),
        ("Alimentation", "#F97316", "🛒"),
        ("Transport", "#F59E0B", "🚗"),
        ("Santé", "#EC4899", "⚕️"),
        ("Éducation", "#8B5CF6", "🎓"),
        ("Loisirs", "#3B82F6", "🎮"),
        ("Vêtements", "#06B6D4", "👕"),
        ("Factures & abonnements", "#6366F1", "📄"),
        ("Restaurants", "#D946EF", "🍽️"),
        ("Shopping", "#F43F5E", "🛍️"),
        ("Épargne / Investissement", "#10B981", "📈"),
        ("Autres dépenses", "#6B7280", "📦"),
    ]
    for c in expense_cats:
        cur.execute("INSERT INTO categories(name,type,color,icon) VALUES(?,?,?,?)", (c[0], "expense", c[1], c[2]))

    conn.commit()


# ---------- Account helpers ----------
def list_accounts():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM accounts ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_account(name, type_="checking", balance=0.0, currency="XOF", color="#3B82F6", icon="🏦"):
    conn = get_connection()
    now = datetime.now().isoformat()
    cur = conn.execute(
        "INSERT INTO accounts(name,type,balance,currency,color,icon,created_at) VALUES(?,?,?,?,?,?,?)",
        (name, type_, round(float(balance)), currency, color, icon, now))
    conn.commit()
    aid = cur.lastrowid
    conn.close()
    return aid


def update_account(aid, **fields):
    if not fields:
        return
    if "balance" in fields:
        fields["balance"] = round(float(fields["balance"]))
    conn = get_connection()
    cols = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [aid]
    conn.execute(f"UPDATE accounts SET {cols} WHERE id=?", vals)
    conn.commit()
    conn.close()


def delete_account(aid):
    conn = get_connection()
    conn.execute("DELETE FROM accounts WHERE id=?", (aid,))
    conn.commit()
    conn.close()


# ---------- Category helpers ----------
def list_categories(type_=None):
    conn = get_connection()
    if type_:
        rows = conn.execute("SELECT * FROM categories WHERE type=? ORDER BY name", (type_,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM categories ORDER BY type, name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_category(name, type_, color="#6B7280", icon="📁", parent_id=None):
    conn = get_connection()
    cur = conn.execute("INSERT INTO categories(name,type,color,icon,parent_id) VALUES(?,?,?,?,?)",
                       (name, type_, color, icon, parent_id))
    conn.commit()
    cid = cur.lastrowid
    conn.close()
    return cid


def update_category(cid, **fields):
    if not fields:
        return
    conn = get_connection()
    cols = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [cid]
    conn.execute(f"UPDATE categories SET {cols} WHERE id=?", vals)
    conn.commit()
    conn.close()


def delete_category(cid):
    conn = get_connection()
    conn.execute("DELETE FROM categories WHERE id=?", (cid,))
    conn.commit()
    conn.close()


# ---------- Transaction helpers ----------
def list_transactions(limit=None, offset=0, account_id=None, category_id=None,
                      type_=None, start=None, end=None, search=None):
    conn = get_connection()
    q = """SELECT t.*, c.name AS category_name, c.color AS category_color, c.icon AS category_icon,
                  a.name AS account_name, a.color AS account_color
           FROM transactions t
           LEFT JOIN categories c ON t.category_id=c.id
           LEFT JOIN accounts a ON t.account_id=a.id
           WHERE 1=1"""
    params = []
    if account_id:
        q += " AND t.account_id=?"; params.append(account_id)
    if category_id:
        q += " AND t.category_id=?"; params.append(category_id)
    if type_:
        q += " AND t.type=?"; params.append(type_)
    if start:
        q += " AND t.date>=?"; params.append(start)
    if end:
        q += " AND t.date<=?"; params.append(end)
    if search:
        q += " AND (t.description LIKE ? OR t.payee LIKE ? OR t.tags LIKE ?)"
        s = f"%{search}%"; params += [s, s, s]
    q += " ORDER BY t.date DESC, t.id DESC"
    if limit:
        q += " LIMIT ? OFFSET ?"; params += [limit, offset]
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_transaction(date, amount, type_, account_id, category_id=None,
                    to_account_id=None, description=None, payee=None, tags=None):
    conn = get_connection()
    now = datetime.now().isoformat()
    cur = conn.execute(
        """INSERT INTO transactions(date,amount,type,category_id,account_id,to_account_id,
           description,payee,tags,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (date, round(float(amount)), type_, category_id, account_id, to_account_id,
         description, payee, tags, now))
    tid = cur.lastrowid
    # Update account balances
    if type_ == "income":
        conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (amount, account_id))
    elif type_ == "expense":
        conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (amount, account_id))
    elif type_ == "transfer":
        conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (amount, account_id))
        if to_account_id:
            conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (amount, to_account_id))
    conn.commit()
    conn.close()
    return tid


def update_transaction(tid, **fields):
    conn = get_connection()
    # Revert old balance effect then apply new
    old = conn.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    if old is None:
        conn.close()
        return
    old = dict(old)
    # revert
    if old["type"] == "income":
        conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (old["amount"], old["account_id"]))
    elif old["type"] == "expense":
        conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (old["amount"], old["account_id"]))
    elif old["type"] == "transfer":
        conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (old["amount"], old["account_id"]))
        if old["to_account_id"]:
            conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (old["amount"], old["to_account_id"]))

    if "amount" in fields:
        fields["amount"] = round(float(fields["amount"]))
    cols = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [tid]
    conn.execute(f"UPDATE transactions SET {cols} WHERE id=?", vals)
    conn.commit()

    new = conn.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    new = dict(new)
    if new["type"] == "income":
        conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (new["amount"], new["account_id"]))
    elif new["type"] == "expense":
        conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (new["amount"], new["account_id"]))
    elif new["type"] == "transfer":
        conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (new["amount"], new["account_id"]))
        if new["to_account_id"]:
            conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (new["amount"], new["to_account_id"]))
    conn.commit()
    conn.close()


def get_transaction(tid):
    conn = get_connection()
    row = conn.execute("""SELECT t.*, c.name AS category_name, c.color AS category_color, c.icon AS category_icon,
                                a.name AS account_name, a.color AS account_color
                         FROM transactions t
                         LEFT JOIN categories c ON t.category_id=c.id
                         LEFT JOIN accounts a ON t.account_id=a.id
                         WHERE t.id=?""", (tid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_transaction(tid):
    conn = get_connection()
    row = conn.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    if row is None:
        conn.close()
        return
    row = dict(row)
    if row["type"] == "income":
        conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (row["amount"], row["account_id"]))
    elif row["type"] == "expense":
        conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (row["amount"], row["account_id"]))
    elif row["type"] == "transfer":
        conn.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (row["amount"], row["account_id"]))
        if row["to_account_id"]:
            conn.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (row["amount"], row["to_account_id"]))
    conn.execute("DELETE FROM transactions WHERE id=?", (tid,))
    conn.commit()
    conn.close()


# ---------- Budget helpers ----------
def list_budgets(month=None):
    conn = get_connection()
    q = """SELECT b.*, c.name AS category_name, c.color AS category_color, c.icon AS category_icon
           FROM budgets b JOIN categories c ON b.category_id=c.id"""
    params = []
    if month:
        q += " WHERE b.month=?"; params.append(month)
    q += " ORDER BY c.name"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_budget(category_id, month, amount):
    conn = get_connection()
    conn.execute("""INSERT INTO budgets(category_id,month,amount) VALUES(?,?,?)
                    ON CONFLICT(category_id,month) DO UPDATE SET amount=excluded.amount""",
                (category_id, month, round(float(amount))))
    conn.commit()
    conn.close()


def delete_budget(bid):
    conn = get_connection()
    conn.execute("DELETE FROM budgets WHERE id=?", (bid,))
    conn.commit()
    conn.close()


def spending_by_category(start, end):
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.id, c.name, c.color, c.icon, COALESCE(SUM(t.amount),0) AS total
        FROM categories c
        LEFT JOIN transactions t ON t.category_id=c.id
            AND t.type='expense' AND t.date>=? AND t.date<=?
        WHERE c.type='expense'
        GROUP BY c.id ORDER BY total DESC
    """, (start, end)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def monthly_totals(months=6):
    conn = get_connection()
    rows = conn.execute("""
        SELECT substr(date,1,7) AS m,
               SUM(CASE WHEN type='income' THEN amount ELSE 0 END) AS income,
               SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) AS expense
        FROM transactions
        GROUP BY m ORDER BY m DESC LIMIT ?
    """, (months,)).fetchall()
    conn.close()
    return [dict(r) for r in rows][::-1]


def total_balance():
    conn = get_connection()
    v = conn.execute("SELECT COALESCE(SUM(balance),0) AS s FROM accounts").fetchone()["s"]
    conn.close()
    return float(v)


def income_expense_totals(start, end):
    conn = get_connection()
    row = conn.execute("""
        SELECT COALESCE(SUM(CASE WHEN type='income' THEN amount ELSE 0 END),0) AS inc,
               COALESCE(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END),0) AS exp
        FROM transactions WHERE date>=? AND date<=?
    """, (start, end)).fetchone()
    conn.close()
    return float(row["inc"]), float(row["exp"])


# ---------- Goal helpers ----------
def list_goals():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM goals ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_goal(name, target_amount, current_amount=0.0, deadline=None, account_id=None, color="#10B981", icon="🎯"):
    conn = get_connection()
    now = datetime.now().isoformat()
    cur = conn.execute(
        "INSERT INTO goals(name,target_amount,current_amount,deadline,account_id,color,icon,created_at) VALUES(?,?,?,?,?,?,?,?)",
        (name, round(float(target_amount)), round(float(current_amount)), deadline, account_id, color, icon, now))
    conn.commit()
    gid = cur.lastrowid
    conn.close()
    return gid


def update_goal(gid, **fields):
    if not fields:
        return
    conn = get_connection()
    if "target_amount" in fields:
        fields["target_amount"] = round(float(fields["target_amount"]))
    if "current_amount" in fields:
        fields["current_amount"] = round(float(fields["current_amount"]))
    cols = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [gid]
    conn.execute(f"UPDATE goals SET {cols} WHERE id=?", vals)
    conn.commit()
    conn.close()


def delete_goal(gid):
    conn = get_connection()
    conn.execute("DELETE FROM goals WHERE id=?", (gid,))
    conn.commit()
    conn.close()


def get_setting(key, default=None):
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_connection()
    conn.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value))
    conn.commit()
    conn.close()


import json as _json


def get_salary_allocation():
    v = get_setting("salary_allocation", "{}")
    try:
        return _json.loads(v) or {}
    except Exception:
        return {}


def set_salary_allocation(alloc):
    set_setting("salary_allocation", _json.dumps(alloc))


def apply_salary_allocation(salary_amount, month):
    alloc = get_salary_allocation()
    for cat_id_str, pct in alloc.items():
        try:
            cat_id = int(cat_id_str)
            p = float(pct)
        except (ValueError, TypeError):
            continue
        if p <= 0:
            continue
        amt = round(float(salary_amount) * p / 100.0)
        if amt > 0:
            set_budget(cat_id, month, amt)


# ---------- Recurring transactions ----------
def list_recurring():
    conn = get_connection()
    rows = conn.execute("""SELECT r.*, c.name AS category_name, c.icon AS category_icon, c.color AS category_color,
                                  a.name AS account_name, ta.name AS to_account_name
                           FROM recurring r
                           LEFT JOIN categories c ON r.category_id=c.id
                           LEFT JOIN accounts a ON r.account_id=a.id
                           LEFT JOIN accounts ta ON r.to_account_id=ta.id
                           ORDER BY r.id""").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_recurring(type_, amount, account_id, category_id=None, to_account_id=None,
                  description=None, payee=None, tags=None, frequency="monthly",
                  day_of_month=1, next_run=None):
    conn = get_connection()
    now = datetime.now().isoformat()
    if next_run is None:
        # next occurrence
        today = datetime.now().date()
        y, m = today.year, today.month
        d = min(day_of_month, 28)
        cand = datetime(y, m, d).date()
        if cand < today:
            # next month
            m += 1
            if m > 12:
                m = 1; y += 1
            cand = datetime(y, m, d).date()
        next_run = cand.isoformat()
    cur = conn.execute(
        """INSERT INTO recurring(type,amount,category_id,account_id,to_account_id,description,payee,tags,
           frequency,day_of_month,next_run,active,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,1,?)""",
        (type_, round(float(amount)), category_id, account_id, to_account_id, description, payee, tags,
         frequency, day_of_month, next_run, now))
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return rid


def update_recurring(rid, **fields):
    if not fields:
        return
    if "amount" in fields:
        fields["amount"] = round(float(fields["amount"]))
    conn = get_connection()
    cols = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [rid]
    conn.execute(f"UPDATE recurring SET {cols} WHERE id=?", vals)
    conn.commit()
    conn.close()


def delete_recurring(rid):
    conn = get_connection()
    conn.execute("DELETE FROM recurring WHERE id=?", (rid,))
    conn.commit()
    conn.close()


def process_recurring():
    """Generate due recurring transactions. Returns list of created transaction ids."""
    created = []
    today = datetime.now().date().isoformat()
    conn = get_connection()
    rows = conn.execute("SELECT * FROM recurring WHERE active=1 AND next_run<=?", (today,)).fetchall()
    conn.close()
    for r in rows:
        r = dict(r)
        # generate
        tid = add_transaction(
            r["next_run"], r["amount"], r["type"], r["account_id"],
            category_id=r["category_id"], to_account_id=r["to_account_id"],
            description=r["description"], payee=r["payee"], tags=r["tags"])
        created.append(tid)
        # advance next_run by one month
        d = datetime.strptime(r["next_run"], "%Y-%m-%d").date()
        y, m = d.year, d.month
        m += 1
        if m > 12:
            m = 1; y += 1
        day = min(r["day_of_month"], 28)
        # adjust day to month end
        import calendar
        last = calendar.monthrange(y, m)[1]
        day = min(day, last)
        new_next = datetime(y, m, day).date().isoformat()
        update_recurring(r["id"], next_run=new_next)
    return created