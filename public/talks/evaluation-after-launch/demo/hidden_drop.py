"""Synthetic data: the average hardly moves while one kind of request falls apart.
Standard library only. Run: python3 hidden_drop.py"""
import math, random

random.seed(7)
MIX = {"order status": 0.60, "returns": 0.30, "refund disputes": 0.10}
BEFORE = {"order status": 0.92, "returns": 0.90, "refund disputes": 0.90}
AFTER = {**BEFORE, "refund disputes": 0.60}  # only one kind of request gets worse

def week(rates, n=4000):
    kinds = random.choices(list(MIX), MIX.values(), k=n)
    return [(k, random.random() < rates[k]) for k in kinds]

def rate(rows):
    return sum(ok for _, ok in rows) / len(rows)

def margin(p, n):
    """Half the width of a 95% interval, in points."""
    return 196 * math.sqrt(p * (1 - p) / n)

if __name__ == "__main__":
    a, b = week(BEFORE), week(AFTER)
    print(f"{'':16} week 1  week 2")
    print(f"{'everything':16} {rate(a):5.0%}  {rate(b):6.0%}")
    for kind in MIX:
        x, y = [r for r in a if r[0] == kind], [r for r in b if r[0] == kind]
        print(f"{kind:16} {rate(x):5.0%}  {rate(y):6.0%}")
    print("\nscored replies   margin at a 90% pass rate")
    for n in (50, 100, 400, 1000):
        print(f"{n:14}   +/- {margin(0.9, n):.1f} points")
