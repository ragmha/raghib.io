"""Three queries answer "What was revenue in Q3?". All run. Only one matches finance.

  python3 three_answers.py

Python 3.8+, no packages. The data is made up and the same on every run.
"""
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE orders (id INTEGER PRIMARY KEY, day TEXT, amount INTEGER, status TEXT);
CREATE TABLE payments (order_id INTEGER, paid INTEGER);
""")
for i in range(1, 1201):  # 100 orders a month in 2026
    month = (i - 1) // 100 + 1
    amount = 80 + (i * 37) % 90 + (20 if month >= 7 else 0)
    status = "returned" if i % 12 == 0 else "complete"
    db.execute("INSERT INTO orders VALUES (?,?,?,?)", (i, f"2026-{month:02}-{i % 28 + 1:02}", amount, status))
    parts = 2 if i % 5 == 0 else 1  # one order in five is paid in two parts
    for _ in range(parts):
        db.execute("INSERT INTO payments VALUES (?,?)", (i, amount // parts))

# Finance closed Q3 as: calendar July to September, returns excluded.
CLOSED_BY_FINANCE = 39_890

QUERIES = {
    "A  forgot returns": """
        SELECT SUM(amount) FROM orders
        WHERE day BETWEEN '2026-07-01' AND '2026-09-30'""",
    "B  joined payments": """
        SELECT SUM(o.amount) FROM orders o
        JOIN payments p ON p.order_id = o.id
        WHERE o.day BETWEEN '2026-07-01' AND '2026-09-30'
        AND o.status = 'complete'""",
    "C  as finance does": """
        SELECT SUM(amount) FROM orders
        WHERE day BETWEEN '2026-07-01' AND '2026-09-30'
        AND status = 'complete'""",
}

if __name__ == "__main__":
    print(f"{'Query':<22}{'Answer':>9}{'Off by':>9}")
    for name, sql in QUERIES.items():
        total = db.execute(sql).fetchone()[0]
        print(f"{name:<22}{total:>9,}{total / CLOSED_BY_FINANCE - 1:>9.1%}")
    print(f"{'Finance closed at':<22}{CLOSED_BY_FINANCE:>9,}")
