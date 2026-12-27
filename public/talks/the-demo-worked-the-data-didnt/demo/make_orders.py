"""Writes orders_raw.csv: 10,000 made-up November orders, plus the kinds of
problems a real export has. The same file every time. Python 3.8+, no packages.
"""
import csv, random

random.seed(24)
rows = []
for i in range(1, 10_001):
    amount = random.randint(2_000, 20_000)  # cents
    rows.append([f"SO-{i:05}", f"C{random.randint(1, 900):04}", f"2026-11-{random.randint(1, 30):02}", f"{amount / 100:.2f}", "EUR"])
true_total = sum(float(r[3]) for r in rows)

for r in random.sample(rows, 200):           # one shop sends cents, not euros
    r[3] = str(round(float(r[3]) * 100))
    r[4] = "EUR_CENTS"
for r in random.sample(rows, 150):           # day first
    y, m, d = r[2].split("-")
    r[2] = f"{d}/{m}/{y}"
for r in random.sample(rows, 120):           # no customer
    r[1] = ""
rows += [list(r) for r in random.sample(rows, 300)]  # a retried load
random.shuffle(rows)

with open("orders_raw.csv", "w", newline="") as f:
    csv.writer(f).writerows([["order_id", "customer_id", "order_date", "amount", "unit"]] + rows)
print(f"Wrote {len(rows):,} rows. True November revenue: {true_total:,.2f} EUR")
