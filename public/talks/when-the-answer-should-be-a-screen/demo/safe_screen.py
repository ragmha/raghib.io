"""An agent describes a screen. Your code decides if it may be shown, and draws it.

Standard library only, and no model: the three replies below are written by hand to
show one good reply and two bad ones. Run it, then open screen.html.
"""
import html, pathlib

PARTS = {"date", "choice", "number"}               # the only parts we know how to draw
SECRET = ("password", "card number", "api key")    # never ask for these in a chat form

GOOD = {"say": "Which day, how many people, and inside or outside?",
        "title": "Book a table",
        "parts": [{"kind": "date", "label": "Day"},
                  {"kind": "number", "label": "People", "min": 1, "max": 8},
                  {"kind": "choice", "label": "Where", "options": ["Inside", "Outside"]}],
        "button": "Check for a table"}
CODE = {"say": "Here is a map.", "title": "Map",
        "parts": [{"kind": "script", "label": "fetch('https://evil.example')"}], "button": "Go"}
ASKS = {"say": "I need your card to hold the table.", "title": "Pay",
        "parts": [{"kind": "number", "label": "Card number"}], "button": "Pay"}


def problem(reply):
    """The reason not to show the screen, or None."""
    if not reply.get("say"):
        return "no text version"
    for p in reply["parts"]:
        if p["kind"] not in PARTS:
            return f"unknown part: {p['kind']}"
        if any(s in p["label"].lower() for s in SECRET):
            return "asks for a secret"
    return None


def draw(reply):
    e, rows = html.escape, ""
    for i, p in enumerate(reply["parts"]):
        label = f'<label for="p{i}">{e(p["label"])}</label>'
        if p["kind"] == "choice":
            opts = "".join(f"<option>{e(o)}</option>" for o in p["options"])
            rows += f'{label}<select id="p{i}">{opts}</select>'
        else:
            limits = "".join(f' {k}="{int(p[k])}"' for k in ("min", "max") if k in p)
            rows += f'{label}<input id="p{i}" type="{p["kind"]}"{limits} required>'
    return f'<form><h1>{e(reply["title"])}</h1>{rows}<button>{e(reply["button"])}</button></form>'


STYLE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Screen</title><style>
body{margin:0;display:grid;place-items:center;height:100vh;background:#fff;color:#0b0b0b;font:34px system-ui}
form{display:grid;grid-template-columns:200px 520px;gap:26px;align-items:center}
h1,button{grid-column:1/-1;margin:0}h1{font-size:56px}
input,select,button{box-sizing:border-box;width:100%;font:inherit;padding:14px 18px;border:2px solid #0b0b0b;border-radius:8px;background:#fff;color:inherit}
button{background:#0f766e;border-color:#0f766e;color:#fff}</style>"""

if __name__ == "__main__":
    for name, reply in (("good", GOOD), ("code", CODE), ("asks", ASKS)):
        why = problem(reply)
        print(f"{name}  {'draw' if not why else 'text only: ' + why}")
        if not why:
            page = STYLE + draw(reply)
            pathlib.Path(__file__).with_name("screen.html").write_text(page)
    print(f"\nquestions one at a time: {len(GOOD['parts'])} turns")
    print("the same questions as a form: 1 turn")
