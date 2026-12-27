"""What does a finished task cost? Standard library only, no model is called.

Part 1 uses the numbers in Table 20 of Bai et al., arXiv 2604.22750 (SWE-bench
Verified, OpenHands). Dollars per solved task = dollars per task / share solved.
Part 2 is arithmetic with made-up prices. Change the four numbers and run it again.
"""
STUDY = [  # model, million tokens per task, dollars per task, share solved
    ("GPT-6 Astra", 0.707, 1.67, .854), ("Sonnet 5", 1.98, 0.74, .867),
    ("Kimi K3", 1.45, 0.84, .933), ("Opus 5", 2.28, 2.84, .954),
    ("Kimi K2", 3.25, 1.04, .546), ("Qwen3-Coder", 2.35, 0.37, .661)]

print("1. From the study")
print(f"{'model':<13}{'tokens':>7}{'$/task':>8}{'$/solved':>10}")
for m, t, d, s in sorted(STUDY, key=lambda r: r[2] / r[3]):
    print(f"{m:<13}{t:>6.2f}M{d:>8.2f}{d / s:>10.2f}")

SMALL, LARGE = 0.20, 1.00   # dollars for one attempt
LARGE_PASS = .95            # the large model solves this share
HUMAN = 5.00                # your time to notice and hand over one failed attempt


def finished(first, passes, then=0, person=0):
    """Average cost when every failed first attempt goes to a stronger one."""
    return first + (1 - passes) * (person + then)


# The large model fails too. A failure costs a person's time and one more attempt.
def large(person):
    return finished(LARGE, LARGE_PASS, LARGE, person)


print("\n2. Small model first, large model when it fails")
print(f"{'small passes':<14}{'no person':>10}{'person, $5':>12}")
for p in (.5, .7, .8, .9, .95):
    print(f"{p:<14.0%}{finished(SMALL, p, large(0)):>10.2f}{finished(SMALL, p, large(HUMAN), HUMAN):>12.2f}")
print(f"{'large only':<14}{large(0):>10.2f}{large(HUMAN):>12.2f}")


def break_even(person):
    # SMALL + (1 - p) * (person + large) = large
    return 1 - (large(person) - SMALL) / (person + large(person))


print(f"\nThe small model wins above {break_even(0):.0%} with an automatic check,")
print(f"and above {break_even(HUMAN):.0%} when a person handles each failure.")
