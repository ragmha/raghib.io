"""One gate, two businesses. Python 3.9+, no packages.

    python3 blast.py

The model proposes an action. The code below decides, from two facts about the
action: can it be undone, and what does the worst case cost? Only the policy
changes between the factory and the shop. The numbers are made up.
"""
POLICIES = {
    "factory": {"never": {"change_setpoint"}, "alone_up_to": 0},
    "shop": {"never": {"change_price"}, "alone_up_to": 50},
}
ACTIONS = [
    # name, can it be undone, worst case in dollars
    ("show_manual_page", True, 0),
    ("draft_work_order", True, 20),
    ("refund_40", False, 40),
    ("refund_400", False, 400),
    ("change_setpoint", True, 100000),
    ("change_price", True, 5000),
]


def decide(policy, name, undoable, worst):
    if name in policy["never"]:
        return "NEVER"
    if worst <= policy["alone_up_to"]:
        return "ALONE"
    return "ASK, THEN LOG" if undoable else "ASK TWICE"


print(f"{'proposed action':20}" + "".join(f"{name:16}" for name in POLICIES))
for action in ACTIONS:
    print(f"{action[0]:20}" + "".join(f"{decide(policy, *action):16}" for policy in POLICIES.values()))
