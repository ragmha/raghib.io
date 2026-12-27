"""Rent a fixed capacity, or pay for what you scan? Python 3.9+, no packages.

    python3 cost.py                              the example
    python3 cost.py --queries 50000 --gb 4       your own month

List prices in USD, read in December 2026: BigQuery on demand is $6.25 per TiB scanned
after the first free TiB. The Microsoft Fabric prices are US pay-as-you-go estimates
for a full month, taken from a third party (Zebra BI, checked August 2026). Storage,
licences, and people's time are not included. The query numbers are yours to supply.
"""
import argparse

PER_TIB, FREE_TIB = 6.25, 1
CAPACITY = {"F2": 263, "F8": 1051, "F64": 8410}

parser = argparse.ArgumentParser()
parser.add_argument("--queries", type=int, default=20000, help="queries a month")
parser.add_argument("--gb", type=float, default=1, help="average GiB scanned by one query")
options = parser.parse_args()

tib = options.queries * options.gb / 1024
print(f"{options.queries:,} queries x {options.gb:g} GiB = {tib:,.1f} TiB a month")
print(f"pay per scan: ${max(0, tib - FREE_TIB) * PER_TIB:,.0f}\n")
print(f"{'fixed size':12}{'a month':>9}{'costs less above':>20}{'queries like yours':>21}")
for name, price in CAPACITY.items():
    even = price / PER_TIB + FREE_TIB
    print(f"{name:12}{'$' + format(price, ','):>9}{even:>16,.0f} TiB{even * 1024 / options.gb:>21,.0f}")
print("\nThis compares price only. It doesn't check that the fixed size could do the work.")
