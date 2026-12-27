"""The five acceptance lines from spec.md, as checks.

    python3 acceptance.py
"""
import csv
import io

import exporters


def customer(name, email, plan="free"):
    return {"name": name, "email": email, "plan": plan, "password_hash": "x"}


def rows(text):
    return list(csv.reader(io.StringIO(text)))


ANA = customer("Ana", "ana@example.com")
CHECKS = {
    "1 empty list, header only": lambda f: len(rows(f([]))) == 1,
    "2 comma stays in one cell": lambda f: rows(f([customer("Diaz, Bo", "bo@example.com")]))[1][0] == "Diaz, Bo",
    "3 sorted by email": lambda f: [r[1] for r in rows(f([customer("Bo", "bo@example.com"), ANA]))[1:]]
    == ["ana@example.com", "bo@example.com"],
    "4 formula is made inert": lambda f: rows(f([customer("=1+1", "eve@example.com")]))[1][0] == "'=1+1",
    "5 only the named columns": lambda f: rows(f([ANA])) == [["name", "email", "plan"], ["Ana", "ana@example.com", "free"]],
}

for name in ("from_one_line", "from_spec"):
    export = getattr(exporters, name)
    results = {label: check(export) for label, check in CHECKS.items()}
    print(f"{name}: {sum(results.values())} of {len(results)}")
    for label, ok in results.items():
        print("  ", "pass" if ok else "FAIL", label)
