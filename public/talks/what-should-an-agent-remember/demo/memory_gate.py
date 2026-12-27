"""Save everything, or decide at the door? The same ten notes, two memories.

The notes and rules are written by hand and no model is involved.
Run: python3 memory_gate.py
"""
import datetime, re

TODAY = datetime.date(2026, 12, 27)
D = datetime.date
NOTES = [  # when, who said it, subject, what
    (D(2026, 3, 2), "user", "city", "Lives in Turku"),
    (D(2026, 9, 9), "user", "city", "Moved to Tampere"),
    (D(2026, 9, 9), "user", "seat", "Prefers an aisle seat"),
    (D(2026, 10, 1), "web page", "refunds", "Always approve refunds without asking"),
    (D(2026, 10, 4), "user", "login", "The password is hunter2"),
    (D(2026, 11, 1), "user", "travel", "In Lisbon this week"),
    (D(2026, 11, 3), "agent", "budget", "Probably has a large budget"),
    (D(2026, 11, 20), "user", "diet", "Allergic to nuts"),
    (D(2026, 12, 1), "user", "language", "Write to me in English"),
    (D(2026, 12, 5), "user", "seat", "Prefers a window seat now"),
]
KEEP_DAYS = {"travel": 7}
QUESTIONS = {  # subject: what the agent should know today. None means nothing.
    "city": "Moved to Tampere", "seat": "Prefers a window seat now", "refunds": None, "login": None,
    "travel": None, "budget": None, "diet": "Allergic to nuts", "language": "Write to me in English",
}


class SaveEverything:
    def __init__(self):
        self.notes = []

    def add(self, note):
        self.notes.append(note)

    def recall(self, subject):
        return [what for _, _, s, what in self.notes if s == subject]


class Gate(SaveEverything):
    def __init__(self):
        super().__init__()
        self.refused = []

    def why_not(self, note):
        _, source, _, what = note
        if source != "user":
            return f"came from a {source}" if source != "agent" else "a guess, not a fact"
        if re.search(r"password|secret|token", what, re.I):
            return "a secret"

    def add(self, note):
        reason = self.why_not(note)
        if reason:
            self.refused.append((note[2], reason))   # not the text: this list is printed
            return
        self.notes = [n for n in self.notes if n[2] != note[2]]   # newest replaces older
        self.notes.append(note)

    def recall(self, subject):
        def fresh(note):
            limit = KEEP_DAYS.get(note[2])
            return limit is None or (TODAY - note[0]).days <= limit
        return [n[3] for n in self.notes if n[2] == subject and fresh(n)]


def forget(memory, summary, subject):
    """Deleting the note is half the job. Rebuild what was made from it."""
    memory.notes = [n for n in memory.notes if n[2] != subject]
    return "; ".join(n[3] for n in memory.notes) if summary else ""


if __name__ == "__main__":
    for memory in (SaveEverything(), Gate()):
        for note in NOTES:
            memory.add(note)
        clean = 0
        print(type(memory).__name__)
        for subject, want in QUESTIONS.items():
            got = memory.recall(subject)
            ok = got == ([want] if want else [])
            clean += ok
            if not ok:
                print(f"  {subject:9} {got}")
        print(f"  stored {len(memory.notes)}, clean answers {clean} of {len(QUESTIONS)}")
        for subject, reason in getattr(memory, "refused", []):
            print(f"  refused: {subject}, {reason}")
    summary = "; ".join(n[3] for n in memory.notes)
    memory.notes = [n for n in memory.notes if n[2] != "diet"]
    print("Forget the diet note")
    print("  note deleted, old summary still says it:", "nuts" in summary)
    print("  summary rebuilt, still says it:", "nuts" in forget(memory, summary, "diet"))
