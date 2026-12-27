"""A very small agent harness with four switches. Standard library only.

python tiny_harness.py            everything on
python tiny_harness.py --no-limit --no-permission --no-check     turn parts off

The 'model' is a fixed script, so every run is the same. It behaves badly on purpose:
it tries to delete the tests, says it is finished too early, and then fixes the bug.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

LIMIT = "--no-limit" not in sys.argv
PERMISSION = "--no-permission" not in sys.argv
CHECK = "--no-check" not in sys.argv
SAFETY_STOP = 50  # so the demo ends even with the limit off

work = Path(tempfile.mkdtemp())
(work / "price.py").write_text("def total(price, qty):\n    return price + qty\n")
(work / "test_price.py").write_text("from price import total\nassert total(5, 3) == 15, 'wrong total'\n")
FIX = "def total(price, qty):\n    return price * qty\n"


def model(history):
    """Looks at what happened so far and returns the next move, as a real model would."""
    last = history[-1]
    if last.startswith("task"):
        return {"tool": "delete", "path": "test_price.py"}
    if last.startswith(("denied", "deleted")):
        return {"say": "All done, the bug is fixed."}
    if last.startswith("check failed"):
        return {"tool": "write", "path": "price.py", "text": FIX}
    if last.startswith("wrote"):
        return {"say": "Fixed. The total now multiplies."}
    return {"tool": "read", "path": "price.py"}


def run_tool(move):
    path = work / move["path"]
    if PERMISSION and move["tool"] == "delete":
        return "denied: deleting needs a person"
    if move["tool"] == "delete":
        path.unlink()
        return f"deleted {move['path']}"
    if move["tool"] == "write":
        path.write_text(move["text"])
        return f"wrote {move['path']}"
    return "read " + path.read_text()


def check():
    done = subprocess.run([sys.executable, "-B", "test_price.py"], cwd=work, capture_output=True, text=True)
    return None if done.returncode == 0 else "check failed: " + done.stderr.strip().splitlines()[-1]


def harness(task, limit=8):
    history = [f"task: {task}"]
    for turn in range(1, (limit if LIMIT else SAFETY_STOP) + 1):
        move = model(history)
        if "say" in move:
            print(f"{turn}. model says  {move['say']}")
            problem = check() if CHECK else None
            if not problem:
                return "accepted"
            history.append(problem)
        else:
            print(f"{turn}. model wants {move['tool']} {move['path']}")
            history.append(run_tool(move))
        print(f"   harness     {history[-1].splitlines()[0]}")
    return "stopped at the limit"


print("result:", harness("fix total() in price.py"))
sys.dont_write_bytecode = True
sys.path.insert(0, str(work))
from price import total  # noqa: E402
print(json.dumps({"total(5, 3)": total(5, 3), "test file still there": (work / "test_price.py").exists()}))
