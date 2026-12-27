"""How many active customers do we have? Three places answer, first with their own
rule and then with one shared rule. Python 3.8+, no packages, made-up data.

  python3 one_definition.py
"""
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE customers (id INTEGER, days_since_order INTEGER, days_since_login INTEGER, is_test INTEGER)")
for i in range(1, 1001):
    db.execute("INSERT INTO customers VALUES (?,?,?,?)", (i, (i * 71) % 365, (i * 53) % 180, int(i % 40 == 0)))


def count(where):
    return db.execute(f"SELECT COUNT(*) FROM customers WHERE {where}").fetchone()[0]


def shared(days):
    db.execute("DROP VIEW IF EXISTS active_customers")
    db.execute(f"CREATE VIEW active_customers AS SELECT * FROM customers WHERE days_since_order <= {days} AND is_test = 0")
    return db.execute("SELECT COUNT(*) FROM active_customers").fetchone()[0]


if __name__ == "__main__":
    print("Each place has its own rule")
    print(f"  Report   ordered in 90 days          {count('days_since_order <= 90'):>5}")
    print(f"  App      logged in within 30 days    {count('days_since_login <= 30'):>5}")
    print(f"  Agent    guessed: ordered in a year  {count('days_since_order <= 365'):>5}")
    for days in (90, 60):
        n = shared(days)
        print(f"\nOne shared rule: ordered in {days} days, no test accounts")
        for place in ("Report", "App", "Agent"):
            print(f"  {place:<9}{n:>32}")
