"""Three ways to fill the same context window, and what ends up inside.

Run: python pack_context.py        Standard library only. No model is called.

It checks what the model would be shown: the facts the task needs, and out-of-date text that contradicts them.
It says nothing about how good the answer would be. Tokens are estimated as characters divided by four.
"""
import os.path

BUDGET = 2500
QUESTION = "Add a refund endpoint. Follow our conventions."
NEEDED = {"error format": "problem+json", "money type": "integer cents", "refund limit": "limit is 30 days"}
STALE = {"old limit": "limit is 90 days", "old money type": "amounts are floats"}

FILLER = "The team talked about naming, lunch and the release date. "
RULES = "RULES: return errors as problem+json. Store money as integer cents."
POLICY = "POLICY 2026: the refund limit is 30 days."
HISTORY = [
    ("chat 1", "Early idea: amounts are floats. " + FILLER * 20),
    ("chat 2", POLICY + " " + FILLER * 20),
    ("chat 3", FILLER * 60),
    ("chat 4", FILLER * 60),
]
FILES = {
    "rules.md": RULES,
    "docs/refund-policy-2023.md": "POLICY 2023: the refund limit is 90 days. " + FILLER * 25,
    "docs/refund-policy-2026.md": POLICY,
    "docs/holiday-calendar.md": FILLER * 40,
    "src/orders.py": "def get_order(order_id): ...\n" + "# more code\n" * 120,
}


def tokens(text):
    return len(text) // 4


def everything():
    return "\n".join([QUESTION, *FILES.values(), *(text for _, text in HISTORY)])


def most_recent():
    """Keep the newest chat until the budget is full, which is what a simple cut-off does."""
    kept = QUESTION
    for _, text in reversed(HISTORY):
        if tokens(kept + text) > BUDGET:
            break
        kept += "\n" + text
    return kept


def picked():
    """Rules always, the current policy, a list of the other files, and a short note from earlier work."""
    listing = "Other files, open if needed: " + ", ".join(FILES)
    note = "NOTE: endpoints live in src/orders.py. Nothing written yet."
    return "\n".join([RULES, listing, note, FILES["docs/refund-policy-2026.md"], QUESTION])


def shared_start(first, second):
    return tokens(os.path.commonprefix([first, second]))


print(f"budget: {BUDGET} tokens\n")
print(f"{'':<12} {'tokens':>6}  {'fits':<5} {'needed':<7} contradictions")
for build in (everything, most_recent, picked):
    text = build()
    found = sum(fact in text for fact in NEEDED.values())
    stale = sum(fact in text for fact in STALE.values())
    print(f"{build.__name__:<12} {tokens(text):>6}  {'yes' if tokens(text) <= BUDGET else 'no':<5} {found} of {len(NEEDED)}  {stale}")

# The same context on two turns. Providers reuse work only for an identical start.
stable = RULES + "\n" + FILES["src/orders.py"]
clock_first = [f"Time: 10:0{n}\n{stable}\nTurn {n}" for n in (1, 2)]
clock_last = [f"{stable}\nTime: 10:0{n}\nTurn {n}" for n in (1, 2)]
print(f"\nidentical start, clock first: {shared_start(*clock_first):>4} of {tokens(clock_first[1])} tokens")
print(f"identical start, clock last:  {shared_start(*clock_last):>4} of {tokens(clock_last[1])} tokens")
