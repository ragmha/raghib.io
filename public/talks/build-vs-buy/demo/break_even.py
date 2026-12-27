"""What building costs once writing the code is cheap.

Run: python break_even.py        Standard library only.

Every number under ASSUMPTIONS is made up for the talk. Replace them with your own quote, salary cost and hours.
"""
# ASSUMPTIONS
YEARS = 3
RATE = 100                 # cost of one engineer hour
SEATS, SEAT_PRICE = 60, 30  # people, and price per person per month
BUY_SETUP_HOURS = 40       # choosing, connecting and moving data
BUY_CARE_HOURS = 2         # a month: access, renewals, support tickets
CARE_HOURS = 14            # a month, if you build: fixes, updates, questions, being on call
HOSTING = 100              # a month
REVIEW = 5000              # a year: security review and restore test

MONTHS = YEARS * 12


def buy():
    return BUY_SETUP_HOURS * RATE + MONTHS * (SEATS * SEAT_PRICE + BUY_CARE_HOURS * RATE)


def build(first_version, care_hours=CARE_HOURS):
    return first_version + MONTHS * (care_hours * RATE + HOSTING) + YEARS * REVIEW


def break_even_hours(first_version):
    """Care hours a month at which building costs the same as buying."""
    return (buy() - build(first_version, 0)) / (MONTHS * RATE)


by_hand, with_agents = 400 * RATE, 40 * RATE + 1000  # 400 hours, or 40 hours and 1,000 in tokens

print(f"{YEARS} years, {SEATS} people")
print(f"buy                        {buy():>8,}")
print(f"build by hand              {build(by_hand):>8,}   first version {by_hand:,}")
print(f"build with agents          {build(with_agents):>8,}   first version {with_agents:,}")
print(f"build, first version free  {build(0):>8,}")
print(f"\nbuilding wins below {break_even_hours(with_agents):.1f} care hours a month (now {CARE_HOURS})")

print("\ncare hours a month   build with agents   cheaper")
for hours in (4, 8, 12, 16, 24):
    cost = build(with_agents, hours)
    print(f"{hours:>18}   {cost:>17,}   {'build' if cost < buy() else 'buy'}")
