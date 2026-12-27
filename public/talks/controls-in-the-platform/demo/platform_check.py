"""One policy file, used at two gates. Standard library only.

    python3 platform_check.py

This is a small stand-in for a real policy engine. It shows where a control
runs, not how to build one. Nothing here touches a cloud account.
"""
import json
import pathlib

POLICY = json.loads((pathlib.Path(__file__).parent / "policy.json").read_text())


def check(resource):
    """Return (blocked, notes) for one resource."""
    blocked, notes = [], []
    for rule in POLICY:
        if rule["type"] not in ("*", resource["type"]):
            continue
        value = resource.get(rule["field"])
        ok = value is not None if rule["allow"] == "any" else value in rule["allow"]
        if not ok:
            (blocked if rule["effect"] == "deny" else notes).append(rule["id"])
    return blocked, notes


def show(gate, resource):
    blocked, notes = check(resource)
    result = "BLOCKED " + ", ".join(blocked) if blocked else "allowed"
    print(f"{gate:<8} {resource['name']:<9} {result}" + (f"  (noted: {', '.join(notes)})" if notes else ""))
    return not blocked


# What an agent wrote in the pull request.
plan = [
    {"type": "storage", "name": "invoices", "region": "eu-north", "public_access": True, "owner": "billing"},
    {"type": "database", "name": "orders", "region": "eu-north", "owner": "shop"},
    {"type": "queue", "name": "events", "region": "eu-west"},
]
live = {}

print("1. The pull request gate checks the plan")
for resource in plan:
    if show("plan", resource):
        live[resource["name"]] = resource

print("\n2. Someone skips the pipeline and calls the cloud directly")
print("   No runtime gate:   storage 'exports' is created with public access")
print("   With runtime gate:")
exports = {"type": "storage", "name": "exports", "region": "eu-north", "public_access": True, "owner": "data"}
if show("runtime", exports):
    live["exports"] = exports

print("\n3. Live now:", ", ".join(live))
