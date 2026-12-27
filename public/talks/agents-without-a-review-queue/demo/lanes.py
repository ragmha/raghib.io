"""Sort agents into lanes from facts, not from a meeting.
Standard library only. Run: python3 lanes.py"""
AGENTS = [
    {"name": "my-notes", "runs_as": "user", "audience": "me", "writes": False, "owner": "ana", "monthly_cap": 20},
    {"name": "team-faq", "runs_as": "user", "audience": "team", "writes": False, "owner": "ben", "monthly_cap": 200},
    {"name": "hr-helper", "runs_as": "maker", "audience": "company", "writes": False, "owner": "cho", "monthly_cap": 200},
    {"name": "refunds", "runs_as": "service", "audience": "public", "writes": True, "owner": "dev", "monthly_cap": 5000},
    {"name": "summaries", "runs_as": "user", "audience": "team", "writes": False, "owner": None, "monthly_cap": None},
]

def lane(a):
    fix = []
    if not a["owner"]:
        fix.append("name an owner")
    if not a["monthly_cap"]:
        fix.append("set a spending cap")
    if a["runs_as"] == "maker" and a["audience"] != "me":
        fix.append("run as the user, not the maker")
    if fix:
        return "fix first", "; ".join(fix)
    if a["audience"] == "public" or a["writes"]:
        return "review", "public or changes data"
    return "go", "inside the limits"

if __name__ == "__main__":
    for a in AGENTS:
        where, why = lane(a)
        print(f"{a['name']:10} {where:10} {why}")
