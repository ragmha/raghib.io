"""Copy facts from the catalog to repositories, then work out each one's policy.

    python3 sync.py

A dry run: it prints what it would send and calls nothing. The catalog is the
only place a person edits. The names are made up.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
POLICIES = json.loads((HERE / "policies.json").read_text())
FACTS = ("owner", "criticality", "lifecycle")


def matches(policy, facts):
    return all(facts[key] == value for key, value in policy["when"].items())


def requirements(facts):
    """Add up every policy that matches. The strictest value wins."""
    result, names = {}, []
    for policy in POLICIES:
        if matches(policy, facts):
            names.append(policy["name"])
            for key, value in policy["require"].items():
                result[key] = max(result.get(key, value), value)
    return names, result


def report(title, catalog, before):
    print(title)
    for entry in catalog:
        facts = {key: entry[key] for key in FACTS}
        if before.get(entry["repo"]) == facts:
            continue
        names, need = requirements(facts)
        scan = "yes" if need.get("code_scanning") else "no"
        print(f"  {entry['repo']:<13} {'+'.join(names):<18} approvals {need['approvals']}, scan {scan}")
        before[entry["repo"]] = facts


catalog = json.loads((HERE / "catalog.json").read_text())
copied = {}
report("First sync", catalog, copied)

next(e for e in catalog if e["repo"] == "price-lab")["criticality"] = "high"
report("price-lab becomes critical in the catalog", catalog, copied)
report("Nothing changed", catalog, copied)
