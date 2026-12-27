#!/usr/bin/env python3
"""When does your own GPU cost less than paying per token? Standard library only.

  python3 breakeven.py --gpu-hour 4 --price 0.60 --tokens-per-sec 2500 --team-hours 40 --team-rate 90

Every number is yours to supply. The values above are examples, not real prices.
  --gpu-hour        what one GPU node costs per hour
  --price           what the per-token service costs per million tokens, blended
  --tokens-per-sec  what you measured on that node at a latency you accept
  --nodes           nodes that stay on, for availability (default 2)
  --team-hours      hours a month your team spends running it
  --team-rate       what one of those hours costs
"""
import argparse
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name, default in (("gpu-hour", None), ("price", None), ("tokens-per-sec", None), ("nodes", 2), ("team-hours", 0), ("team-rate", 0)):
    p.add_argument("--" + name, type=float, default=default, required=default is None)
a = p.parse_args()
HOURS = 730
gpu = a.gpu_hour * a.nodes * HOURS
team = a.team_hours * a.team_rate
capacity = a.tokens_per_sec * 3600 * HOURS * a.nodes / 1e6
print(f"GPU nodes       {gpu:12,.0f} a month")
print(f"Team time       {team:12,.0f} a month")
print(f"Full capacity   {capacity:12,.0f} million tokens a month")
for label, cost in (("GPU only", gpu), ("GPU and team", gpu + team)):
    need = cost / a.price
    print(f"Break-even, {label:13} {need:9,.0f} million tokens, {need / capacity:4.0%} busy" + ("  (never)" if need > capacity else ""))
