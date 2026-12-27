"""What a session costs, and who makes the bill. Python 3.9+, no packages.

    python3 tokens.py            the example
    python3 tokens.py --cap 60   the same team with a monthly cap per person, in dollars

Prices are list prices in USD per million tokens, read on 26 December 2026 from
the OpenAI and Anthropic pricing pages. Check them before you quote them. The
sessions and the team are made up. Replace them with your own usage export.
"""
import argparse

#            input  cached  cache write  output
PRICES = {
    "gpt-6-luna": (0.10, 0.01, 0.125, 0.50),
    "claude-haiku-5.5": (0.10, 0.01, 0.125, 0.50),
    "gpt-6.2-sol": (2.00, 0.10, 2.50, 10.00),
    "claude-sonnet-5.6": (2.00, 0.10, 2.50, 10.00),
    "claude-opus-5.6": (4.00, 0.20, 5.00, 20.00),
    "gpt-6.3-astra": (8.00, 0.40, 10.00, 40.00),
}


def cost(model, tokens_in, tokens_out, cached):
    """cached is the share of input read from cache. The rest is written to it. Assumes short context."""
    _, read, write, out = PRICES[model]
    return (tokens_in * cached * read + tokens_in * (1 - cached) * write + tokens_out * out) / 1e6


parser = argparse.ArgumentParser()
parser.add_argument("--cap", type=float)
cap = parser.parse_args().cap

print("One agent session: 2M tokens read over many turns, 40k written")
print(f"{'model':20}{'90% cached':>12}{'no cache hits':>15}")
for name in PRICES:
    print(f"{name:20}{cost(name, 2e6, 4e4, .9):>12.2f}{cost(name, 2e6, 4e4, 0):>15.2f}")

# people, sessions a month each, model
TEAM = [("light", 70, 10, "gpt-6-luna"), ("regular", 25, 20, "gpt-6.2-sol"), ("heavy", 5, 120, "gpt-6.3-astra")]
rows = []
for label, people, sessions, model in TEAM:
    each = sessions * cost(model, 2e6, 4e4, .9)
    rows.append((label, people, min(each, cap) if cap is not None else each))
total = sum(people * each for _, people, each in rows)
print(f"\nA team of 100 in one month{f', capped at ${cap:g} each' if cap is not None else ''}")
for label, people, each in rows:
    print(f"{label:9}{people:>3} people  ${each:>8.2f} each  {people * each / total:>5.0%} of the bill")
print(f"total ${total:,.2f}")
