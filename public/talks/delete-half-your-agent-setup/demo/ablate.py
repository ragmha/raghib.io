"""Take one rule out at a time, and see what changes.

Run: python ablate.py             Standard library only.

THE AGENT IS SIMULATED. Its behaviour is the TRUE_EFFECT table below, so these numbers
say nothing about any real model. The point is the test: can it find what we planted,
and how many runs does it need? Replace run_once() with a call to your own agent.
"""
import math
import random

# rule: (change in pass rate when the rule is present, extra tokens, share of tasks where it matters)
TRUE_EFFECT = {
    "use uv, not pip":              (+0.25, 0.0, 0.6),
    "never edit generated files":   (+0.20, 0.0, 0.5),
    "read every file first":        (-0.10, 9.0, 1.0),
    "think step by step":           (0.00, 1.5, 1.0),
    "overview of the folders":      (0.00, 1.0, 1.0),
    "ask before a data migration":  (+0.90, 0.0, 0.0),  # vital, but no task here has a migration
}
BASE = 0.60


def run_once(rules, rng):
    """One task, one run. Returns passed, thousands of tokens, and which rules came into play."""
    p, tokens, met = BASE, 20.0, []
    for rule, (gain, cost, share) in TRUE_EFFECT.items():
        if rng.random() < share:
            met.append(rule)
            if rule in rules:
                p += gain
        if rule in rules:
            tokens += cost
    return rng.random() < min(p, 1), tokens * rng.uniform(0.8, 1.2), met


def measure(rules, runs, seed):
    rng = random.Random(seed)
    results = [run_once(rules, rng) for _ in range(runs)]
    met = {r: sum(r in m for _, _, m in results) for r in TRUE_EFFECT}
    return sum(p for p, _, _ in results) / runs, sum(t for _, t, _ in results) / runs, met


def verdict(change, half, met):
    """`change` is what happens to the pass rate when the rule is taken out."""
    if met == 0:
        return "NOT TESTED"
    if change + half < 0:
        return "keep"
    if change - half > -0.05:
        return "delete"
    return "can't tell"


def table(runs, seed):
    everything = set(TRUE_EFFECT)
    p0, t0, met = measure(everything, runs, seed)
    print(f"\n{runs} runs for each setup. All rules: {p0:.0%} pass, {t0:.1f}k tokens")
    print(f"{'take out':<30}{'pass':>6}{'change':>9}{'+/-':>5}{'tokens':>9}   verdict")
    for i, rule in enumerate(TRUE_EFFECT):
        p, t, _ = measure(everything - {rule}, runs, seed + i + 1)
        half = 1.96 * math.sqrt(max(p * (1 - p), .01) / runs + max(p0 * (1 - p0), .01) / runs)
        print(f"{rule:<30}{p:>6.0%}{100 * (p - p0):>+8.0f} {100 * half:>4.0f}{t - t0:>+8.1f}k   {verdict(p - p0, half, met[rule])}")


table(5, 7)
table(1000, 7)
