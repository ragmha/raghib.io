"""The same task twice: a quick replace, then the rule the team wrote down.

    python3 demo.py

No model is called. It shows that the check catches the mistake, not that a
model will follow the skill. Writes only to a temporary folder.
"""
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE / "skill/jakarta-migration/scripts"))
import check  # noqa: E402

SOURCE = (HERE / "before/OrderService.java").read_text()


def quick_replace(text):
    return text.replace("javax.", "jakarta.")


def written_rule(text):
    for name in check.MOVED:
        text = text.replace(f"javax.{name}", f"jakarta.{name}")
    return text


for label, change in (("quick replace", quick_replace), ("written rule", written_rule)):
    with tempfile.TemporaryDirectory() as folder:
        (pathlib.Path(folder) / "OrderService.java").write_text(change(SOURCE))
        run = subprocess.run([sys.executable, check.__file__, folder], capture_output=True, text=True)
        print(f"{label}: exit {run.returncode}")
        print("  " + run.stdout.strip().replace("\n", "\n  "))
