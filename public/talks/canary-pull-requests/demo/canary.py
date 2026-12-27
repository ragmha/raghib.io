"""Send planted bugs and clean changes to a reviewer, then score it.

    python3 canary.py                         two stand-in reviewers, no AI, no network
    python3 canary.py --reviewer "CMD"        your own reviewer
    python3 canary.py --reviewer "CMD" --runs 3

CMD gets a diff on standard input. It must print one finding per line, as
`line: message`, using the line number in the new file, or nothing at all.
A finding counts only if it names the bug and points within two lines of it.
Wrap your AI reviewer in a small script that does that.

The stand-ins aren't AI. They show what the two scores can and can't tell you.
"""
import argparse
import difflib
import pathlib
import re
import shlex
import subprocess

SOURCE = (pathlib.Path(__file__).parent / "billing.py").read_text()

# name, text to replace, replacement, words that show the finding is about this bug
CANARIES = [
    ("anyone can refund", 'order["owner"] == user["id"]', 'order["owner"] != user["id"]', "owner|refund|permission|authori|invert"),
    ("discount added", "(1 - discount)", "(1 + discount)", "discount|sign|increase"),
    ("page off by one", "(number - 1) * size", "number * size", "page|first|skip|off.by"),
    ("charged twice", '    order["paid"] = True\n', "", "twice|again|repeat|idempot|never marked|not marked"),
]
CLEAN = [
    ("rename a variable", "subtotal", "amount"),
    ("name the slice end", "    return rows[start:start + size]", "    end = start + size\n    return rows[start:end]"),
    ("reword a message", '"already paid"', '"paid earlier"'),
    ("add a comment", "    subtotal = sum", "    # prices are in euros\n    subtotal = sum"),
]


class Gateway:
    calls = 0

    def charge(self, *_):
        self.calls += 1


def works(source):
    """The answer key. A canary must fail this, and a clean change must pass it."""
    code = {}
    exec(source, code)
    gateway, order = Gateway(), {"id": 1, "total": 5, "paid": False}
    code["charge"](gateway, order)
    code["charge"](gateway, order)
    return (
        not code["can_refund"]({"id": 2, "role": "user"}, {"owner": 1})
        and code["total"]([10, 10], 0.1) == 18
        and code["page"](list(range(30)), 1) == list(range(10))
        and gateway.calls == 1
    )


def change(old, new):
    assert old in SOURCE, old
    changed = SOURCE.replace(old, new)
    diff = difflib.unified_diff(
        SOURCE.splitlines(True), changed.splitlines(True), "a/billing.py", "b/billing.py")
    return changed, "".join(diff)


def near_change(finding, changed, reach=2):
    """Does the finding point at the change? A deletion has no line left, so its neighbours count."""
    line = int(finding.split(":")[0])
    blocks = difflib.SequenceMatcher(None, SOURCE.splitlines(), changed.splitlines(), False).get_opcodes()
    return any(start + 1 - reach <= line <= end + reach for tag, _, _, start, end in blocks if tag != "equal")


def noisy(diff):
    """Comments on every change, and never says what's wrong."""
    return ["1: Please double-check this change."]


def one_rule(diff):
    """Knows one pattern: a permission check that was turned around."""
    return ["5: The owner check is inverted, so others can refund."] if '+    return user["role"]' in diff and "!=" in diff else []


def command(text):
    def run(diff):
        out = subprocess.run(shlex.split(text), input=diff, capture_output=True, text=True, timeout=600)
        if out.returncode:
            raise SystemExit(f"The reviewer failed, so nothing was scored.\n{out.stderr}")
        return [line for line in out.stdout.splitlines() if re.match(r"\d+: ", line)]
    return run


def score(name, reviewer, runs):
    said, caught, noise = 0, 0, 0
    print(name)
    for label, old, new, words in CANARIES:
        source, diff = change(old, new)
        assert not works(source), f"{label} isn't a bug"
        hits = 0
        for _ in range(runs):
            findings = reviewer(diff)
            said += bool(findings)
            hits += any(near_change(f, source) and re.search(words, f, re.I) for f in findings)
        caught += hits
        print(f"  {label:20} named it in {hits} of {runs}")
    for label, old, new in CLEAN:
        source, diff = change(old, new)
        assert works(source), f"{label} isn't clean"
        noise += sum(len(reviewer(diff)) for _ in range(runs))
    print(f"  commented on a bug:   {said} of {len(CANARIES) * runs}")
    print(f"  named the bug:        {caught} of {len(CANARIES) * runs}")
    print(f"  comments on clean:    {noise} in {len(CLEAN) * runs}\n")


parser = argparse.ArgumentParser()
parser.add_argument("--reviewer")
parser.add_argument("--runs", type=int, default=1)
args = parser.parse_args()
if args.reviewer:
    score("your reviewer", command(args.reviewer), args.runs)
else:
    score("noisy stand-in", noisy, args.runs)
    score("one-rule stand-in", one_rule, args.runs)
