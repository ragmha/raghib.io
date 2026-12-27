#!/usr/bin/env python3
"""Find model names in a folder that have a published retirement date.

  python3 find_retired.py sample-app
  python3 find_retired.py ../my-service --today 2027-01-05

Standard library only. The dates are in retirements.json, copied by hand from
the providers' pages on the day it names. Check them again before you rely on them.
"""
import argparse, datetime, json, pathlib, re
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("folder", type=pathlib.Path)
p.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today())
a = p.parse_args()
dates = json.loads((pathlib.Path(__file__).parent / "retirements.json").read_text())["models"]
found = []
for f in sorted(x for x in a.folder.rglob("*") if x.is_file()):
    for n, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
        for model, day in dates.items():
            if re.search(rf"(?<![\w.-]){re.escape(model)}(?![\w.-])", line):
                found.append(((datetime.date.fromisoformat(day) - a.today).days, model, f"{f.name}:{n}"))
for days, model, where in sorted(found):
    print(f"{'GONE' if days <= 0 else f'{days} days':>8}  {model:27} {where}")
print(f"{len(found)} uses to move")
