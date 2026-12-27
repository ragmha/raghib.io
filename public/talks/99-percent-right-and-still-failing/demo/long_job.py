"""How often does a 100-step job finish? Standard library only, no model.

A step goes wrong with a fixed chance. `spots` is the share of wrong steps that a
check notices. A noticed step is tried again. An unnoticed one spoils the job.
`stuck` is the share of wrong steps where trying again fails the same way.
"""
import random

RUNS = 20_000


def job(rng, steps, right, spots=0.0, retries=0, stuck=0.0):
    """Returns (finished, wrong but nobody noticed)."""
    for _ in range(steps):
        if rng.random() < right:
            continue
        hopeless = rng.random() < stuck
        tries = 0
        while True:
            if rng.random() >= spots:
                return False, True          # wrong, and the job carries on
            if tries == retries:
                return False, False         # noticed, and it stops
            tries += 1
            if not hopeless and rng.random() < right:
                break                       # fixed
    return True, False


def show(name, **kw):
    rng = random.Random(7)
    done = [job(rng, **kw) for _ in range(RUNS)]
    ok = sum(d[0] for d in done) / RUNS
    silent = sum(d[1] for d in done) / RUNS
    print(f"{name:<24}{ok:>7.0%}{silent:>8.0%}")


if __name__ == "__main__":
    print(f"{'':<24}{'done':>7}{'silent':>8}")
    show("100 steps", steps=100, right=.99)
    show("100 steps, better model", steps=100, right=.995)
    show("20 steps", steps=20, right=.99)
    show("100, check + 1 retry", steps=100, right=.99, spots=.9, retries=1)
    show("20, check + 1 retry", steps=20, right=.99, spots=.9, retries=1)
    show("100, half get stuck", steps=100, right=.99, spots=.9, retries=1, stuck=.5)
    print(f"\nBy hand: 0.99 ** 100 = {.99 ** 100:.3f}")
    print(f"For 95% done in 100 steps, each step needs {.95 ** (1 / 100):.4f}")
