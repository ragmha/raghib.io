"""Predict first, then run. A two-minute check that you still understand a change.

Run: python predict.py            shows the questions, then asks for your numbers
     python predict.py 1 1 1      gives your three predictions on the command line
Standard library only. The bank is a stand-in and no money moves.
"""
import sys

from shop import Bank, pay_v1, pay_v2


def times_charged(pay, slow):
    bank = Bank(slow)
    pay(bank, "A17", 40)
    return len(bank.charges)


def tests(pay):
    """The tests that came with the change: the bank answers, and we charge 40."""
    bank = Bank()
    pay(bank, "A17", 40)
    return list(bank.charges.values()) == [40]


QUESTIONS = [
    ("old code, bank slow twice", lambda: times_charged(pay_v1, 2)),
    ("new code, bank answers", lambda: times_charged(pay_v2, 0)),
    ("new code, bank slow twice", lambda: times_charged(pay_v2, 2)),
]

print("tests, old code:", "pass" if tests(pay_v1) else "FAIL")
print("tests, new code:", "pass" if tests(pay_v2) else "FAIL")
print("\nHow many times is the customer charged?")
given = sys.argv[1:4]
if len(given) < 3:
    given = [input(f"  {q}: ") for q, _ in QUESTIONS]
print(f"\n{'':<28}{'you':>5}{'real':>6}")
for (q, run), guess in zip(QUESTIONS, given):
    real = run()
    print(f"{q:<28}{guess:>5}{real:>6}{'' if int(guess) == real else '   <- look here'}")
