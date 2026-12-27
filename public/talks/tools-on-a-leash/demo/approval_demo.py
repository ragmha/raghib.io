"""What an agent does alone, and what waits for a person.

Run: python approval_demo.py        Standard library only. The model's requests are written in the script.
"""
import hashlib
import json

RULES = {"read_order": "alone", "refund": "ask", "delete_customer": "never"}
ALONE_UP_TO = {"refund": 50}
SPEND_LIMIT = 100  # small refunds add up, so there is a total as well
paid, pending = [], {}


def key(tool, args):
    return hashlib.sha256(json.dumps([tool, args], sort_keys=True).encode()).hexdigest()[:8]


def execute(tool, args):
    if tool == "refund":
        paid.append(args["amount"])
    return "done"


def request(tool, args):
    """Every call the model asks for comes through here."""
    rule = RULES.get(tool, "never")  # a tool nobody classified is refused
    amount = args.get("amount", 0)
    if rule == "ask" and amount <= ALONE_UP_TO.get(tool, 0) and sum(paid) + amount <= SPEND_LIMIT:
        rule = "alone"
    if rule == "never":
        return "refused"
    if rule == "ask":
        pending[key(tool, args)] = (tool, args)
        return f"waiting for a person, request {key(tool, args)}"
    return execute(tool, args)


def approve(tool, args):
    """The answer counts only for the exact call the person saw, and only once."""
    if pending.pop(key(tool, args), None) is None:
        return "ignored: nobody was asked about this call"
    return execute(tool, args)


def show(label, result):
    print(f"{label:<34}{result}   paid: {paid}")


show("read_order A17", request("read_order", {"order": "A17"}))
show("refund 40", request("refund", {"order": "A17", "amount": 40}))
show("refund 40, a second time", request("refund", {"order": "B42", "amount": 40}))
show("refund 40, a third time", request("refund", {"order": "C03", "amount": 40}))
show("refund 900", request("refund", {"order": "D11", "amount": 900}))
show("yes, but the amount says 9000", approve("refund", {"order": "D11", "amount": 9000}))
show("yes to exactly 900", approve("refund", {"order": "D11", "amount": 900}))
show("the same yes again", approve("refund", {"order": "D11", "amount": 900}))
show("delete_customer", request("delete_customer", {"id": 7}))
show("a tool added last night", request("export_all", {}))
