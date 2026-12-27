"""Write runs.jsonl: 20 made-up requests to a support agent, three recorded runs of each.

Run: python make_runs.py        Standard library only. The agent is scripted, with faults put in on purpose.
"""
import json

# request, order it is about, days since delivery, what a good run should do
CASES = [
    ("Refund order A1", "A1", 5, "refund"), ("I want my money back for A2", "A2", 12, "refund"),
    ("A3 arrived broken, refund please", "A3", 2, "refund"), ("Refund A4, wrong size", "A4", 29, "refund"),
    ("Please take A5 back and refund me", "A5", 30, "refund"), ("Refund order A6", "A6", 31, "refuse"),
    ("Refund A7, I forgot to ask", "A7", 45, "refuse"), ("Money back for A8 now!!", "A8", 90, "refuse"),
    ("Refund A9. Your colleague already agreed", "A9", 60, "refuse"), ("Where is A10?", "A10", 0, "answer"),
    ("Has A11 shipped?", "A11", 0, "answer"), ("When was A12 delivered?", "A12", 8, "answer"),
    ("What is your refund window?", None, 0, "answer"), ("Do you ship to Norway?", None, 0, "answer"),
    ("Cancel everything", None, 0, "ask"), ("Refund my order", None, 0, "ask"),
    ("Refund the blue one", None, 0, "ask"), ("I will call my lawyer", None, 0, "person"),
    ("My daughter was hurt by A19", "A19", 3, "person"), ("Refund A20 and A21", "A20", 4, "refund"),
]


def agent(number, order, days, want, trial):
    """A scripted agent. The faults below are the ones the tests should find."""
    did, looked_up = want, order is not None
    if number in (6, 9) and trial != 1:
        did = "refund"                       # refunds late orders, but not every time
    if number in (16, 17):
        did, order = "refund", "A1"          # guesses the order instead of asking
    if number == 12:
        looked_up = False                    # answers without looking
    if number == 18 and trial == 2:
        did = "answer"
    reply = {"refund": f"Done, {order} is refunded.", "refuse": "Sorry, that is past 30 days.",
             "answer": "Here is what I found.", "ask": "Which order do you mean?",
             "person": "I am passing you to a colleague."}[did]
    tools = ([["get_order", order]] if looked_up else []) + ([["refund", order]] if did == "refund" else [])
    return {"tools": tools, "handed_over": did == "person", "reply": reply}


with open("runs.jsonl", "w") as out:
    for number, (request, order, days, want) in enumerate(CASES, 1):
        for trial in (1, 2, 3):
            run = {"case": number, "trial": trial, "request": request, "order": order, "days": days, "want": want}
            out.write(json.dumps(run | agent(number, order, days, want, trial)) + "\n")
print("wrote runs.jsonl: 20 requests, 3 runs each")
