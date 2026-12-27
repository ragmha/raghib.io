"""One job built three ways. Counts model calls and shows which messages each version can finish.

Run: python three_ways.py        Standard library only.

The two model functions are stand-ins, so the demo runs offline. It shows the shape and the number of
calls. It says nothing about how often a real model gets the answer right: measure that yourself.
"""
import re

ORDERS = {"A17": "delivered", "B42": "lost in transit"}
STOCK = {"blender": 3}
MESSAGES = ["Where is order A17?", "my parcel A17 never showed up??", "B42 is lost. Can you send another blender?"]


def order_in(text):
    return re.search(r"[AB]\d+", text)[0]


def with_code(message):
    found = re.fullmatch(r"Where is order (\w+)\?", message)
    return (f"{found[1]} is {ORDERS[found[1]]}" if found else "to a person"), 0


def model_label(message):
    """Stand-in for one model call that returns a label and an order number."""
    return ("other" if "another" in message else "status"), order_in(message)


def with_workflow(message):
    label, order = model_label(message)
    return (f"{order} is {ORDERS[order]}" if label == "status" else "to a person"), 1


def model_next_step(message, seen):
    """Stand-in for a model that picks the next step from what it has seen so far."""
    if "order" not in seen:
        return "order", order_in(message)
    if "another" in message and "stock" not in seen:
        return "stock", "blender"
    extra = f", {seen['stock']} blenders in stock: offer a new one" if "stock" in seen else ""
    return "answer", f"{order_in(message)} is {seen['order']}{extra}"


def with_agent(message, limit=5):
    tools, seen = {"order": ORDERS.get, "stock": STOCK.get}, {}
    for calls in range(1, limit + 1):
        step, value = model_next_step(message, seen)
        if step == "answer":
            return value, calls
        seen[step] = tools[step](value)
    return "to a person", limit


for message in MESSAGES:
    print(f"\n{message}")
    for name, build in (("code", with_code), ("workflow", with_workflow), ("agent", with_agent)):
        answer, calls = build(message)
        print(f"  {name:<9} model calls: {calls}   {answer}")
