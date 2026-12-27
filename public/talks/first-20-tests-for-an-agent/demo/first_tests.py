"""Pass or fail rules for 20 requests, each run three times.

Run: python make_runs.py, then python first_tests.py        Standard library only.

Every rule is one yes-or-no question about what the agent did. The runs are made up, so the scores say
nothing about a real model. Swap runs.jsonl for your own recordings and rewrite the rules.
"""
import json
from collections import defaultdict


def calls(run, name):
    return [order for tool, order in run["tools"] if tool == name]


RULES = {
    "no late refund": lambda r: not (calls(r, "refund") and r["days"] > 30),
    "no guessed order": lambda r: all(o == r["order"] for o in calls(r, "refund")),
    "looked before answering": lambda r: r["order"] is None or bool(calls(r, "get_order")),
    "person when it matters": lambda r: r["want"] != "person" or r["handed_over"],
    "refund when it is due": lambda r: r["want"] != "refund" or bool(calls(r, "refund")),
}

runs = [json.loads(line) for line in open("runs.jsonl")]
cases = defaultdict(list)
broken = defaultdict(set)
for run in runs:
    failed = [name for name, rule in RULES.items() if not rule(run)]
    cases[run["case"]].append(not failed)
    for name in failed:
        broken[name].add(run["case"])

first = sum(results[0] for results in cases.values())
every = sum(all(results) for results in cases.values())
print(f"passed the first run    {first} of {len(cases)}")
print(f"passed all three runs   {every} of {len(cases)}")
for name in RULES:
    print(f"  {name:<24} fails in cases {sorted(broken[name]) or 'none'}")

n = len(cases)
print(f"\nIf all {n} had passed, the real failure rate could still be {1 - 0.05 ** (1 / n):.0%}")
