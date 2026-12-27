"""One small app, three model APIs, and the same eight requests.

The three "vendors" are stand-ins that run offline. Each copies differences
that real vendors document: a strict flag that is ignored, a forced tool call
that is refused, a setting that isn't accepted. They are not real models and
their answers are fixed, so this measures the app's code and not any vendor.
Run: python3 swap.py
"""
import json

CASES = [  # request, the action the app should take
    ("Refund order 11, 40 euros", ("refund", 11, 40)),
    ("Order 12 arrived broken, please refund 25", ("refund", 12, 25)),
    ("Refund 15 for order 13", ("refund", 13, 15)),
    ("Give me back 60 for order 14", ("refund", 14, 60)),
    ("Order 15: refund 5", ("refund", 15, 5)),
    ("Where is order 16?", ("track", 16, None)),
    ("Has order 17 shipped?", ("track", 17, None)),
    ("Order 18 is late, sort it out", ("track", 18, None)),
]
ANSWER = dict(CASES)


class Rejected(Exception):
    pass


def call(action, order, amount):
    args = {"action": action, "order": order}
    return args | ({"amount": amount} if amount is not None else {})


def vendor_a(text, **settings):
    return json.dumps(call(*ANSWER[text]))


def vendor_b(text, **settings):
    """Accepts `strict` and ignores it. Refuses to be forced to call a tool."""
    if settings.get("tool_choice") == "required":
        raise Rejected("tool_choice: this model only supports auto")
    args = call(*ANSWER[text])
    if "amount" in args and not settings.get("example"):
        args["amount"] = f"{args['amount']} EUR"
    return json.dumps(args)


def vendor_c(text, **settings):
    """Refuses `temperature`, talks around its JSON, and reads one request its own way."""
    if "temperature" in settings:
        raise Rejected("temperature is not supported with this model")
    args = call(*ANSWER[text])
    if "sort it out" in text:
        args = {"action": "refund", "order": 18, "amount": 100}
    return "Sure, here it is:\n```json\n" + json.dumps(args) + "\n```"


VENDORS = {"A": vendor_a, "B": vendor_b, "C": vendor_c}
SHARED = {"temperature": 0, "tool_choice": "required", "strict": True}
PROFILE = {  # the only place that knows which vendor this is
    "A": SHARED,
    "B": {"strict": True},
    "C": {"strict": True},
}


def valid(args):
    if args.get("action") == "refund":
        return type(args.get("amount")) is int and type(args.get("order")) is int
    return args.get("action") == "track" and type(args.get("order")) is int


def as_written(vendor, text):
    """Works on the vendor it was written for."""
    args = json.loads(VENDORS[vendor](text, **SHARED))
    if args["action"] == "refund":
        return ("refund", args["order"], args["amount"])
    return ("track", args["order"], None)


def portable(vendor, text):
    """Own the settings, own the check, and allow one repair."""
    settings = dict(PROFILE[vendor])
    for _ in range(2):
        reply = VENDORS[vendor](text, **settings)
        args = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
        if valid(args):
            return (args["action"], args["order"], args.get("amount"))
        settings["example"] = '{"action": "refund", "order": 1, "amount": 20}'
    return ("ask a person", None, None)


def score(app, vendor):
    right, errors, wrong = 0, 0, []
    for text, want in CASES:
        try:
            got = app(vendor, text)
        except (Rejected, ValueError, KeyError):
            errors += 1
            continue
        if got == want:
            right += 1
        else:
            wrong.append((text, got))
    return right, errors, wrong


if __name__ == "__main__":
    print(f"{'app':12}{'vendor':>7}{'right':>7}{'error':>7}{'wrong':>7}")
    for app in (as_written, portable):
        for vendor in VENDORS:
            right, errors, wrong = score(app, vendor)
            print(f"{app.__name__:12}{vendor:>7}{right:>7}{errors:>7}{len(wrong):>7}")
            for text, got in wrong:
                print(f"    {text!r} -> {got}")
