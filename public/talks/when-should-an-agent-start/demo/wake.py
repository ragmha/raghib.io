"""Should the agent start, ask first, or stay quiet? Standard library only.

No model is called. In a real agent, `sure` comes from a model or from your own
history of accepted offers. Here I set it by hand, and `wanted` is my own label.
"""
from collections import namedtuple

Event = namedtuple("Event", "time kind key sure undo by wanted")
DAY = [
    Event("02:10", "disk filling",   "db1",   .95, True,  "monitor", True),
    Event("02:14", "disk filling",   "db1",   .95, True,  "monitor", False),
    Event("08:30", "build failed",   "main",  .90, True,  "ci",      True),
    Event("08:41", "comment added",  "pr7",   .90, True,  "agent",   False),
    Event("09:05", "typo in a chat", "ana",   .30, True,  "chat",    False),
    Event("09:20", "invoice late",   "acme",  .60, False, "billing", True),
    Event("10:00", "calendar full",  "ben",   .35, True,  "calendar", True),
    Event("11:15", "refund request", "o17",   .95, False, "support", True),
    Event("13:00", "build failed",   "main",  .90, True,  "ci",      True),
    Event("14:30", "long thread",    "chan",  .40, True,  "chat",    False),
    Event("15:10", "test is flaky",  "login", .55, True,  "ci",      True),
    Event("16:45", "new sign-up",    "bo",    .20, True,  "app",     False),
]
ASK, ACT = .50, .85          # below ASK: quiet. ACT and above: do it.
COOLDOWN = 60                # minutes before the same thing may wake it again


def minutes(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def decide(e, seen):
    if e.by == "agent":
        return "quiet", "I caused this"
    last = seen.get((e.kind, e.key))
    if last is not None and minutes(e.time) - last < COOLDOWN:
        return "quiet", "already on it"
    if e.sure < ASK:
        return "quiet", "not sure enough"
    seen[(e.kind, e.key)] = minutes(e.time)
    if not e.undo:
        return "ask", "can't be undone"
    if e.sure < ACT:
        return "ask", "could be wrong"
    return "act", "sure, and can be undone"


if __name__ == "__main__":
    seen, spoke = {}, []
    for e in DAY:
        what, why = decide(e, seen)
        if what != "quiet":
            spoke.append(e)
        print(f"{e.time} {e.kind:<15}{what:<6}{why}")
    wanted = sum(e.wanted for e in DAY)
    good = sum(e.wanted for e in spoke)
    print(f"\n{'':<22}starts  wanted  missed")
    print(f"{'wakes on everything':<22}{len(DAY):>6}{wanted:>8}{0:>8}")
    print(f"{'with the rules':<22}{len(spoke):>6}{good:>8}{wanted - good:>8}")
    # The loop: every action leaves a comment, and a comment is an event too.
    for name, by in (("rule on", "agent"), ("rule off", "someone")):
        seen, comments = {}, 1
        while comments < 50:            # 50 is my safety stop
            heard = Event("08:41", "comment added", f"c{comments}", .90, True, by, False)
            if decide(heard, seen)[0] == "quiet":
                break
            comments += 1
        print(f"own comments, {name:<9}{comments:>3}")
