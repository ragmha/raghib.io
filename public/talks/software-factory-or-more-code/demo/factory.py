"""Where does the work pile up? A toy model of agents, checks and reviewers.

Every number under ASSUMPTIONS is made up. Change them to your own.
This shows how a queue behaves. It doesn't predict your team.
Run: python3 factory.py
"""
import random

# ASSUMPTIONS
DAYS = 60
BAD = 0.15            # share of changes with a real fault
CHECKS_CATCH = 0.60   # faults that ordinary automated checks stop
REVIEW_CATCH = 0.70   # of the rest, what a careful reviewer stops
REVIEWS = 6           # careful reviews a day, for the whole team
LANE_SHARE = 0.50     # share of work with a strong, independent check
LANE_CATCH = 0.95     # faults that strong check stops


def run(made_per_day, reviewed=True, lane=False):
    rng = random.Random(7)
    queue, shipped, faults = [], 0, 0
    for _ in range(DAYS):
        for _ in range(made_per_day):
            bad = rng.random() < BAD
            in_lane = lane and rng.random() < LANE_SHARE
            if bad and rng.random() < (LANE_CATCH if in_lane else CHECKS_CATCH):
                continue                      # sent back, never shipped
            if reviewed and not in_lane:
                queue.append(bad)
            else:
                shipped, faults = shipped + 1, faults + bad
        for _ in range(min(REVIEWS, len(queue))):
            bad = queue.pop(0)
            if bad and rng.random() < REVIEW_CATCH:
                continue
            shipped, faults = shipped + 1, faults + bad
    return shipped, len(queue), faults


if __name__ == "__main__":
    setups = {
        "5 a day, all reviewed": run(5),
        "20 a day, all reviewed": run(20),
        "20 a day, no review": run(20, reviewed=False),
        "20 a day, one lane": run(20, lane=True),
        "12 a day, one lane": run(12, lane=True),
    }
    print(f"{'':24}{'shipped':>8}{'waiting':>8}{'faults':>8}{'per 100':>8}")
    for name, (shipped, waiting, faults) in setups.items():
        print(f"{name:24}{shipped:>8}{waiting:>8}{faults:>8}{100 * faults / shipped:>8.1f}")
