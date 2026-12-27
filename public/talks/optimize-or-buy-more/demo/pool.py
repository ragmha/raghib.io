"""One overloaded pool, four fixes, two ways of charging for work.
Python 3.8+, no packages. The workload is made up. Use it to see the shape.

  python3 pool.py

"As it runs"        work uses the pool while it runs, as on a warehouse or a GPU.
"Spread over 24 h"  scheduled work is averaged over the next day, as some shared
                    platforms do. Interactive work is charged as it runs in both.

Whatever doesn't fit waits. The table shows the longest wait on a normal day.
"""
POOL = 100          # units available at any moment
DAYS = 3            # run long enough to settle, then read the last day

# Scheduled jobs: start hour, hours long, units while running
REFRESH = (8, 8, 75)
OTHER = (17, 7, 100)
# Interactive use: from hour, to hour, units
PEOPLE = [(8, 17, 35), (9, 12, 20)]


def longest_wait(pool, jobs, spread):
    backlog = worst = 0.0
    for minute in range(DAYS * 1440):
        hour = minute % 1440 / 60
        load = sum(u for a, b, u in PEOPLE if a <= hour < b)
        for start, length, units in jobs:
            if spread:
                load += length * units / 24
            elif start <= hour < start + length:
                load += units
        backlog = max(0.0, backlog + (load - pool) / 60)      # unit-hours waiting
        if minute >= (DAYS - 1) * 1440:
            worst = max(worst, backlog / pool * 60)           # minutes to clear it
    return worst


CASES = {
    "Today": (POOL, [REFRESH, OTHER]),
    "Move the refresh to midnight": (POOL, [(0, 8, 75), OTHER]),
    "Halve the refresh": (POOL, [(8, 4, 75), OTHER]),
    "Buy double": (2 * POOL, [REFRESH, OTHER]),
}

if __name__ == "__main__":
    print(f"{'Longest wait':<30}{'As it runs':>12}{'Spread over 24 h':>18}")
    for name, (pool, jobs) in CASES.items():
        print(f"{name:<30}{longest_wait(pool, jobs, False):>8.0f} min{longest_wait(pool, jobs, True):>14.0f} min")
