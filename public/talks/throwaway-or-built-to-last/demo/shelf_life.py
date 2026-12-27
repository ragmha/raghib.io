"""Fail the build when throwaway code outstays its welcome.

Every Python file says how long it should live, on its first line:
    # shelf-life: durable owner=payments
    # shelf-life: 2027-01-15 owner=ana
Run: python3 shelf_life.py repo --today 2027-02-01
"""
import argparse, ast, datetime, re, sys
from pathlib import Path

LABEL = re.compile(r"# shelf-life: (durable|\d{4}-\d\d-\d\d) owner=(\w+)")


def imports(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            yield from (name.name for name in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


def check(root, today):
    files, problems = {p.stem: p for p in sorted(root.glob("*.py"))}, []
    label = {}
    for name, path in files.items():
        lines = path.read_text().splitlines()
        found = LABEL.match(lines[0]) if lines else None
        label[name] = found and found.groups()
    for name, path in files.items():
        if not label[name]:
            problems.append((name, "has no shelf life"))
            continue
        life, owner = label[name]
        if life != "durable":
            if datetime.date.fromisoformat(life) < today:
                problems.append((name, f"expired {life}, ask {owner}"))
            continue
        for used in imports(path):
            if used in files and label[used] and label[used][0] != "durable":
                problems.append((name, f"depends on throwaway {used}"))
    return len(files), problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today())
    args = parser.parse_args()
    count, problems = check(args.folder, args.today)
    for name, why in problems:
        print(f"{name}.py: {why}")
    print(f"{count} files, {len(problems)} problems")
    sys.exit(bool(problems))
