"""List imports that are wrong after a javax to jakarta move.

    python3 check.py <folder>
"""
import pathlib
import re
import sys

MOVED = ("servlet", "validation", "persistence", "annotation.PostConstruct", "annotation.PreDestroy", "annotation.*")
STAYED = ("sql", "crypto", "net", "naming")


def within(name, packages):
    return any(name == p or name.startswith(p + ".") for p in packages)


def problems(folder):
    for path in sorted(pathlib.Path(folder).rglob("*.java")):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            found = re.match(r"\s*import\s+(?:static\s+)?(javax|jakarta)\.([\w.]+(?:\.\*)?)\s*;", line)
            if not found:
                continue
            root, name = found.groups()
            if root == "javax" and within(name, MOVED):
                yield f"{path.name}:{number} should be jakarta.{name}"
            if root == "jakarta" and within(name, STAYED):
                yield f"{path.name}:{number} should stay javax.{name}"


if __name__ == "__main__":
    found = list(problems(sys.argv[1]))
    print("\n".join(found) or "ok")
    sys.exit(bool(found))
