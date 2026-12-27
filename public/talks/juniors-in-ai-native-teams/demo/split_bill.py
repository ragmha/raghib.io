"""A five-minute exercise: predict, break, explain, fix. For one junior and one senior.

Run: python split_bill.py              shows the tests passing, then the question
     python split_bill.py 1000 3       tries your own bill: total in cents, number of people
     python split_bill.py --answer     shows the cases that break it, and a version that holds

The first function is written the way an assistant might write it. It is an example, not a recorded model output.
"""
import sys


def split_bill(total_cents, people):
    share = round(total_cents / people)
    return [share] * people


def split_bill_fixed(total_cents, people):
    share, left_over = divmod(total_cents, people)
    return [share + 1] * left_over + [share] * (people - left_over)


def report(split, total, people):
    shares = split(total, people)
    gap = sum(shares) - total
    print(f"  {total} cents, {people} people: {shares} sum {sum(shares)}  {'ok' if gap == 0 else f'WRONG by {gap:+}'}")


if sys.argv[1:] == ["--answer"]:
    for name, split in (("as written", split_bill), ("fixed", split_bill_fixed)):
        print(name)
        for case in ((1000, 4), (900, 3), (1000, 3), (1001, 2), (200, 3)):
            report(split, *case)
elif len(sys.argv) == 3:
    report(split_bill, int(sys.argv[1]), int(sys.argv[2]))
else:
    assert split_bill(1000, 4) == [250, 250, 250, 250]
    assert split_bill(900, 3) == [300, 300, 300]
    print("2 tests passed\nBefore you run anything else: which bill breaks this, and what will it print?")
