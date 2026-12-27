"""Where does the time in a process go? Python 3.9+, no packages.

    python3 measure.py events.csv

events.csv has one row per step of each case: batch, case, step, start_hour, end_hour,
counted from the moment the question arrived. The sample file is made up.
A case is "right first time" if nobody had to redo it.
"""
import csv
import sys
from collections import defaultdict
from statistics import median

cases = defaultdict(list)
with open(sys.argv[1], newline="") as handle:
    for row in csv.DictReader(handle):
        cases[row["batch"], row["case"]].append((row["step"], float(row["start_hour"]), float(row["end_hour"])))

batches = defaultdict(list)
for (batch, _), steps in cases.items():
    batches[batch].append(steps)

print(f"{'batch':10}{'cases':>6}{'work h':>8}{'total h':>9}{'waiting':>9}{'right first time':>18}")
for batch, group in batches.items():
    work = [sum(end - start for _, start, end in steps) for steps in group]
    total = [max(end for *_, end in steps) for steps in group]
    first = sum(all(name != "redo" for name, *_ in steps) for steps in group) / len(group)
    waiting = 1 - sum(work) / sum(total)
    print(f"{batch:10}{len(group):>6}{median(work):>8.2f}{median(total):>9.1f}{waiting:>9.0%}{first:>18.0%}")
