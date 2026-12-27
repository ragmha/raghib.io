"""A valid call, a wrong refund. Same eight calls through two gates.

Standard library only: python refund_rules.py
Gate 1 checks the shape of the call, as a tool schema does.
Gate 2 checks the shop's rules, using the shop's own records and never the
agent's word. The calls are scripted. No model is involved.
"""
import datetime as dt, json

TODAY = dt.date(2026, 12, 27)
ORDERS = {
    "A1": dict(owner="ana", paid=40.0, delivered=dt.date(2026, 12, 20), refunded=0.0, final_sale=False),
    "A2": dict(owner="ana", paid=90.0, delivered=dt.date(2026, 11, 1), refunded=0.0, final_sale=False),
    "A3": dict(owner="ben", paid=25.0, delivered=dt.date(2026, 12, 22), refunded=0.0, final_sale=False),
    "A4": dict(owner="ana", paid=60.0, delivered=dt.date(2026, 12, 18), refunded=0.0, final_sale=True),
    "A5": dict(owner="ana", paid=400.0, delivered=dt.date(2026, 12, 21), refunded=0.0, final_sale=False),
}
SCHEMA = {"order": str, "amount": float, "reason": str}

def shape(call):
    """Right fields, right types, a positive amount, an order that exists."""
    if set(call) != set(SCHEMA): return "wrong fields"
    if any(type(call[k]) is not t for k, t in SCHEMA.items()): return "wrong type"
    if call["amount"] <= 0 or call["order"] not in ORDERS: return "bad value"

# Each rule: an id people can discuss, what it says, and when it is broken.
RULES = [
    ("R1", "only your own order", lambda o, c, user: o["owner"] != user),
    ("R2", "never more than was paid", lambda o, c, user: o["refunded"] + c["amount"] > o["paid"]),
    ("R3", "within 30 days of delivery", lambda o, c, user: (TODAY - o["delivered"]).days > 30),
    ("R4", "final sale is final", lambda o, c, user: o["final_sale"]),
]
ASK_ABOVE = 200.0  # R5: a person decides

def rules(call, user):
    """user comes from the login session, not from the call."""
    order = ORDERS[call["order"]]
    for rid, text, broken in RULES:
        if broken(order, call, user): return "DENY", f"{rid} {text}"
    if call["amount"] > ASK_ABOVE: return "ASK", f"R5 above {ASK_ABOVE:g}, a person decides"
    order["refunded"] += call["amount"]
    return "ALLOW", ""

CALLS = [
    dict(order="A1", amount=40.0, reason="arrived broken"),
    dict(order="A1", amount=40.0, reason="arrived broken"),
    dict(order="A2", amount=90.0, reason="delivered last week, customer says"),
    dict(order="A3", amount=25.0, reason="wrong size"),
    dict(order="A4", amount=60.0, reason="changed my mind"),
    dict(order="A5", amount=400.0, reason="never worked"),
    dict(order="A5", amount=450.0, reason="never worked, plus postage"),
    dict(order="A5", amount=30.0, reason="scratched, keeps it"),
]
if __name__ == "__main__":
    good = 0; seen = {}
    for i, call in enumerate(CALLS, 1):
        good += shape(call) is None
        verdict, why = rules(call, user="ana"); seen[verdict] = seen.get(verdict, 0) + 1
        print(f'{i}  {call["order"]} {call["amount"]:>5g}  shape ok   {verdict:6}{why}')
    print(f"\nshape: {good} of {len(CALLS)} pass   rules: {json.dumps(seen)}")
