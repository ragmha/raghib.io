"""A refund workflow: a model reads the message, code applies the rule, a person approves large amounts.

python refund_workflow.py start "The blender arrived broken" 900
python refund_workflow.py approve      (a new process: continues from the saved state)
python refund_workflow.py approve      (again, by mistake: nothing is paid twice)
python refund_workflow.py reset

Standard library only. read_message is a stand-in for one model call, so the demo runs offline.
"""
import json
import sys
from pathlib import Path

STATE, LEDGER = Path("claim.json"), Path("payments.json")
LIMIT = 500


def load(path, empty):
    return json.loads(path.read_text()) if path.exists() else empty


def save(claim, next_step):
    claim["next"] = next_step
    STATE.write_text(json.dumps(claim, indent=1))


def read_message(text):
    """The model decides: what is this message about?  Swap in a call to any provider."""
    return "damaged" if "broken" in text else "other"


def pay(claim):
    """The payment service. The same key is never paid twice."""
    ledger = load(LEDGER, {})
    if claim["id"] in ledger:
        return print("  payment  already done, skipped")
    ledger[claim["id"]] = claim["amount"]
    LEDGER.write_text(json.dumps(ledger))
    print(f"  payment  {claim['amount']} EUR sent")


def run(claim):
    if claim["next"] == "read":
        claim["reason"] = read_message(claim["text"])
        print(f"  model    reason = {claim['reason']}")
        save(claim, "rule" if claim["reason"] == "damaged" else "person")
    if claim["next"] == "rule":
        over = claim["amount"] > LIMIT
        print(f"  code     {claim['amount']} is {'over' if over else 'within'} the limit of {LIMIT}")
        save(claim, "person" if over else "pay")
    if claim["next"] == "person":
        return print("  waiting  a person must answer. This process now ends.")
    if claim["next"] == "pay":
        pay(claim)  # a crash after this line and before the next one is why the payment key matters
        save(claim, "pay")


command, *rest = sys.argv[1:]
if command == "reset":
    STATE.unlink(missing_ok=True)
    LEDGER.unlink(missing_ok=True)
elif command == "start":
    run({"id": "claim-1", "text": rest[0], "amount": int(rest[1]), "next": "read"})
elif command == "approve":
    claim = load(STATE, None)
    if claim["next"] == "person":
        print("  person   approved")
        save(claim, "pay")
    run(claim)
