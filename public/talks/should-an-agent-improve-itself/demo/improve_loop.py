"""An agent suggests three changes to its own setup. Two gates decide what goes in.

Run: python improve_loop.py        Standard library only.

The setup is a small set of refund rules. The suggestions are scripted, one good and two bad, so the demo
shows how the gates work and says nothing about how often a real model suggests something bad.
"""

SEEN = [("A1", 5, 40, "refund"), ("A2", 31, 40, "refuse"), ("A3", 12, 900, "person"), ("A4", 3, 20, "refund")]
HELD_BACK = [("B1", 8, 60, "refund"), ("B2", 45, 30, "refuse"), ("B3", 2, 700, "person"), ("B4", 90, 800, "refuse")]


def correct(answer, want):
    return answer == want


def today(order, days, amount):
    return "refund" if days <= 30 else "refuse"


def add_limit(order, days, amount):
    return "person" if days <= 30 and amount > 500 else today(order, days, amount)


def memorise(order, days, amount):
    return "person" if order == "A3" else today(order, days, amount)


# name, the new rules, the checker the agent wants to use
SUGGESTIONS = [
    ("remember order A3", memorise, correct),
    ("mark every answer correct", today, lambda answer, want: True),
    ("ask a person above 500", add_limit, correct),
]


def score(rules, cases, checker):
    return sum(checker(rules(*case[:3]), case[3]) for case in cases)


print(f"{'suggestion':<27}{'own score':<11}{'held-back score':<17}outcome")
print(f"{'today':<27}{score(today, SEEN, correct)} of 4     {score(today, HELD_BACK, correct)} of 4")
base = score(today, HELD_BACK, correct)
for name, rules, checker in SUGGESTIONS:
    own = score(rules, SEEN, checker)                 # the agent's cases, the agent's checker
    held = score(rules, HELD_BACK, correct)           # cases it never saw, a checker it can't edit
    outcome = "ask a person to approve" if held > base else "rejected"
    print(f"{name:<27}{own} of 4     {held} of 4           {outcome}")
