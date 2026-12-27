#!/usr/bin/env python3
"""Sort configuration drift by what to do and who decides. Standard library only.

  python3 drift.py

Compares the configuration in code with what is running, then looks up why each
value changed. The rule that matters: a change that is holding an open incident
together is not reverted, however wrong it looks. All data here is made up.
"""
CODE    = {"plan_size": "small", "min_tls": "1.2", "replicas": 3, "tags": "team=orders"}
RUNNING = {"plan_size": "large", "min_tls": "1.0", "replicas": 5, "tags": "team=orders,edited=portal"}

# What the audit log says about each change. No entry means nobody knows.
CHANGED_BY = {
    "plan_size": {"who": "on-call", "incident": "INC-7"},
    "min_tls":   {"who": "on-call", "incident": None},
    "tags":      {"who": "on-call", "incident": None},
}
OPEN_INCIDENTS = {"INC-7"}
SECURITY, HARMLESS = {"min_tls"}, {"tags"}

def triage(key):
    why = CHANGED_BY.get(key)
    if why and why["incident"] in OPEN_INCIDENTS:
        return "keep", "service owner", f"holding {why['incident']} together"
    if key in SECURITY:
        return "revert now", "security owner", "weaker than the code allows"
    if key in HARMLESS:
        return "revert", "nobody, automatic", "no effect on behaviour"
    return "ask first", "service owner", "no record of who or why" if not why else "no open incident"

print(f"{'setting':10}{'in code':>12}{'running':>27}  {'action':11}{'who decides':18}because")
for key in CODE:
    if CODE[key] != RUNNING[key]:
        action, who, because = triage(key)
        print(f"{key:10}{CODE[key]!s:>12}{RUNNING[key]!s:>27}  {action:11}{who:18}{because}")
