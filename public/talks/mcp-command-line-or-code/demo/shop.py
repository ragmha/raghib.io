"""The one backend behind all three ways in. 600 made-up orders."""
import random
_r = random.Random(7)
ORDERS = [dict(id=i, customer=f"c{_r.randint(1, 40):02}", status=_r.choice(["paid", "unpaid", "shipped"]),
               total=_r.randint(5, 300), placed=f"2026-{_r.randint(1, 12):02}-{_r.randint(1, 28):02}") for i in range(1, 601)]
def get(id): return next((o for o in ORDERS if o["id"] == int(id)), None)
def list_orders(status=None, customer=None, offset=0, limit=100):
    hit = [o for o in ORDERS if status in (None, o["status"]) and customer in (None, o["customer"])]
    return hit[int(offset):int(offset) + int(limit)]
