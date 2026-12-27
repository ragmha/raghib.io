"""One question, two people, one cited answer each. Python 3.8+, no packages, made-up data.

  python3 two_users.py            filter first, then answer
  python3 two_users.py --late     answer first, then hide the sources (the mistake)
  python3 two_users.py --stale    Ben left the Nordics group, but the copied list is old

There is no language model here. The "model" copies whatever it is given into the
answer, which makes it easy to see what reached it.
"""
import sys

QUESTION = "Why did Nordic returns rise in Q3?"
PEOPLE = {"Aino": {"staff", "nordics"}, "Ben": {"staff"}}
SOURCES = [  # name, who may read it, what it says
    ("Returns report, Nordics Q3", {"nordics"}, "Returns rose from 4.1% to 6.8%."),
    ("Supplier notice, page 2", {"nordics"}, "Batch K7 zips fail after ten washes."),
    ("Returns policy, section 3", {"staff"}, "Faulty items are refunded within 60 days."),
]


def readable(sources, groups):
    return [s for s in sources if s[1] & groups]


def model(sources):
    return " ".join(f"{text} [{n}]" for n, (_, _, text) in enumerate(sources, 1))


def main(mode):
    print(f"Q: {QUESTION}\n")
    for name, groups in PEOPLE.items():
        copied = groups | {"nordics"} if mode == "--stale" and name == "Ben" else groups
        allowed = readable(SOURCES, copied)
        given = SOURCES if mode == "--late" else allowed
        print(f"{name} (groups now: {', '.join(sorted(groups))})")
        print(f"  Model was given {len(given)} of {len(SOURCES)} sources")
        print(f"  {model(given)}")
        for n, source in enumerate(given, 1):
            if source in allowed:
                print(f"  [{n}] {source[0]}")
        leaked = [s[0] for s in given if not s[1] & groups]
        print(f"  Leaked: {', '.join(leaked) if leaked else 'nothing'}\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
