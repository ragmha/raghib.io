"""One tangled change, then the same work as a stack of three. Needs Git.

    python3 split.py

Works in a temporary folder and doesn't touch your own repositories.
"""
import pathlib
import subprocess
import sys
import tempfile

START = '''\
def invoice(lines, country):
    t = 0
    for l in lines:
        t = t + l["price"] * l["qty"]
    if country == "FI":
        t = t * 1.255
    if country == "SE":
        t = t * 1.25
    return round(t, 2)


def quote(lines, country):
    t = 0
    for l in lines:
        t = t + l["price"] * l["qty"]
    if country == "FI":
        t = t * 1.255
    if country == "SE":
        t = t * 1.25
    return round(t, 2)
'''

# The refactor. It rounds each line, which looks tidy and changes the total.
REFACTOR = '''\
VAT = {"FI": 1.255, "SE": 1.25}


def subtotal(lines):
    return sum(round(line["price"] * line["qty"], 2) for line in lines)


def with_vat(amount, country):
    return round(amount * VAT.get(country, 1), 2)


def invoice(lines, country):
    return with_vat(subtotal(lines), country)


def quote(lines, country):
    return with_vat(subtotal(lines), country)
'''
FIXED = REFACTOR.replace('round(line["price"] * line["qty"], 2)', 'line["price"] * line["qty"]')


def feature(source):
    """The part somebody asked for: a discount on quotes."""
    return source.replace(
        "def quote(lines, country):\n    return with_vat(subtotal(lines), country)",
        "def quote(lines, country, discount=0):\n    return with_vat(subtotal(lines) * (1 - discount), country)")


PINNED = '''\
from billing import invoice, quote

# What the code does today, right or wrong.
LINES = [{"price": 0.333, "qty": 5}, {"price": 0.111, "qty": 7}]
assert invoice(LINES, "FI") == 3.06, invoice(LINES, "FI")
assert quote(LINES, "SE") == 3.05, quote(LINES, "SE")
assert quote(LINES, "US") == 2.44, quote(LINES, "US")
'''
NEW_TEST = '''\
from billing import quote

assert quote([{"price": 100, "qty": 1}], "US", discount=0.1) == 90
'''


def git(*args):
    return subprocess.run(["git", "-c", "user.name=demo", "-c", "user.email=demo@example.com", "-c", "commit.gpgsign=false", *args],
                          cwd=REPO, check=True, capture_output=True, text=True).stdout.strip()


def commit(message, **files):
    for name, text in files.items():
        (REPO / f"{name}.py").write_text(text)
    git("add", "-A")
    git("commit", "-m", message)


def tests():
    failed = [f.name for f in sorted(REPO.glob("test_*.py"))
              if subprocess.run([sys.executable, "-B", f.name], cwd=REPO, capture_output=True).returncode]
    return f"FAIL {', '.join(failed)}" if failed else "pass"


def report(label, base):
    added, removed = 0, 0
    for row in git("diff", "--numstat", base).splitlines():
        a, r, _ = row.split("\t")
        added, removed = added + int(a), removed + int(r)
    print(f"{label:26} +{added:<3} -{removed:<3} tests: {tests()}")


with tempfile.TemporaryDirectory() as folder:
    REPO = pathlib.Path(folder)
    git("init", "-b", "main")
    commit("Billing", billing=START)

    print("One pull request")
    git("switch", "-c", "tangled")
    commit("Add a discount to quotes, tidy up billing", billing=feature(REFACTOR), test_discount=NEW_TEST)
    report("everything at once", "main")

    print("\nThe same work as a stack")
    git("switch", "-c", "pin", "main")
    commit("Pin what billing does today", test_pinned=PINNED)
    report("1 pin today's behaviour", "main")
    git("switch", "-c", "refactor")
    commit("Remove the duplicate code", billing=REFACTOR)
    report("2 refactor, first try", "pin")
    commit("Round once, as before", billing=FIXED)
    report("2 refactor, fixed", "pin")
    git("switch", "-c", "feature")
    commit("Add a discount to quotes", billing=feature(FIXED), test_discount=NEW_TEST)
    report("3 add the discount", "refactor")

    lines = git("diff", "tangled", "feature", "--", "billing.py").splitlines()
    print("\nWhat the split removed from the final code:")
    print("\n".join(line for line in lines if line[0] in "+-" and line[:3] not in ("+++", "---")))
