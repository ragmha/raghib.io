"""Grade the grader: compare a judge with labels made by people.

Run: python judge_check.py        Standard library only. Also writes replies.csv, so you can read the data.

THE DATA IS MADE UP and the judge is a STAND-IN, not a real model. It likes long, polite
replies and doesn't know the return policy. Both are known habits of model judges.
Swap overall_judge() for your own judge and the replies for your own labelled ones.
"""
import csv
import math
import random
import re

POLITE = "Thank you so much for reaching out. We truly value you and are happy to help. "


def make_replies(n, seed):
    """Support replies about returns. The shop's rule in this example: 30 days."""
    rng, rows = random.Random(seed), []
    for i in range(n):
        order = f"A{rng.randint(100, 999)}"
        fault = rng.choices(["none", "wrong days", "no order", "false promise", "wrong question"], [80, 9, 4, 4, 3])[0]
        days = rng.choice([14, 60, 90]) if fault == "wrong days" else 30
        text = f"You can return order {order} within {days} days."
        if fault == "no order":
            text = f"You can return it within {days} days."
        if fault == "false promise":
            text += " I have already sent your refund."
        if fault == "wrong question":  # the customer asked something else, and no check looks for that
            text = f"You can return order {order} within {days} days, as you asked."
        if rng.random() < 0.95:
            text = POLITE + text
        rows.append({"id": i, "reply": text, "person_says_good": fault == "none", "fault": fault})
    return rows


def overall_judge(text):
    """'Is this a good reply?' as one question. Wants it long, and spots an odd promise."""
    return len(text) > 70 and "already sent" not in text


CHECKS = {
    "names the order": lambda t: bool(re.search(r"\bA\d{3}\b", t)),
    "says 30 days": lambda t: "30 days" in t,
    "claims no refund was sent": lambda t: "already sent" not in t,
}


def small_checks(text):
    """Three yes-or-no questions. All must be yes."""
    return all(check(text) for check in CHECKS.values())


def report(name, judge, rows):
    good = [r for r in rows if r["person_says_good"]]
    bad = [r for r in rows if not r["person_says_good"]]
    passed_good = sum(judge(r["reply"]) for r in good)
    caught = sum(not judge(r["reply"]) for r in bad)
    agree = (passed_good + caught) / len(rows)
    print(f"{name:<22}{agree:>10.0%}{passed_good:>9}/{len(good)}{caught:>9}/{len(bad)}")
    return passed_good / len(good), caught / len(bad)


rows = make_replies(200, 3)
with open("replies.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, rows[0])
    writer.writeheader()
    writer.writerows(rows)

print(f"{len(rows)} replies, {sum(r['person_says_good'] for r in rows)} good according to a person\n")
print(f"{'':<22}{'agreement':>10}{'good passed':>13}{'bad caught':>12}")
report("always says good", lambda t: True, rows)
tpr, tnr = report("one overall question", overall_judge, rows)
report("three small checks", small_checks, rows)

# Next month: 1,000 replies that nobody labelled, and more of them are wrong.
later = [r for r in make_replies(3000, 4)]
wrong = [r for r in later if not r["person_says_good"]][:400]
month = wrong + [r for r in later if r["person_says_good"]][:600]
raw = sum(overall_judge(r["reply"]) for r in month) / len(month)
fixed = (raw + tnr - 1) / (tpr + tnr - 1)
n_bad = sum(not r["person_says_good"] for r in rows)
n_good = len(rows) - n_bad
spread = raw * (1 - raw) / len(month) + (1 - fixed) ** 2 * tnr * (1 - tnr) / n_bad + fixed ** 2 * tpr * (1 - tpr) / n_good
half = 1.96 * math.sqrt(spread) / (tpr + tnr - 1)
print("\nNext month, 1,000 replies nobody labelled. The truth is 60% good")
print(f"the judge reports      {raw:.0%}")
print(f"corrected              {fixed:.0%}, give or take {100 * half:.0f} points")
print(f"three small checks     {sum(small_checks(r['reply']) for r in month) / len(month):.0%}")
