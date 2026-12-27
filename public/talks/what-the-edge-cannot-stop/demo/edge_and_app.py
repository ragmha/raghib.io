"""What an edge filter stops, and what only the app can stop.
A toy filter with two patterns, not a real web application firewall.
Run: python3 edge_and_app.py"""
import re

INVOICES = {101: "red", 102: "blue"}
PATTERNS = [r"\b1=1\b", r"<script"]
BUDGET = 10_000  # tokens per user per day
spent = {}

def edge(request):
    return not any(re.search(p, str(request.get("text", ""))) for p in PATTERNS)

def app(request, checks):
    if "invoice" in request:
        if checks and INVOICES[request["invoice"]] != request["user"]:
            return "404 not found"
        return f"200 invoice for {INVOICES[request['invoice']]}"
    if "tokens" in request:
        used = spent.get(request["user"], 0) + request["tokens"]
        if checks and used > BUDGET:
            return "429 budget used"
        spent[request["user"]] = used
        return "200 answer"
    return "200 saved"

CASES = [
    ("attack string", {"user": "red", "text": "x' OR 1=1 --"}),
    ("honest comment", {"user": "red", "text": "In our maths, 1=1 is true"}),
    ("someone else's invoice", {"user": "red", "invoice": 102}),
    ("one very costly prompt", {"user": "red", "tokens": 90_000}),
]

if __name__ == "__main__":
    print(f"{'':24}{'edge only':24}edge and app checks")
    for name, request in CASES:
        row = []
        for checks in (False, True):
            spent.clear()
            row.append(app(request, checks) if edge(request) else "403 at the edge")
        print(f"{name:24}{row[0]:24}{row[1]}")
