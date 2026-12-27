"""Run three merge gates over the same change. Standard library only.

    python3 gates.py

Gate 1: the tests that came with the change.
Gate 2: one hostile input.
Gate 3: a tiny rule that finds SQL built with an f-string. It stands in for a
        real scanner such as CodeQL or Semgrep, and it only knows this one pattern.
"""
import ast
import pathlib

import customers


def own_tests(find):
    db = customers.open_db()
    return find(db, "ana@example.com") == [("ana@example.com", "free")] and find(db, "nobody@example.com") == []


def hostile_input(find):
    return len(find(customers.open_db(), "' or '1'='1"))


def f_string_sql(function_name):
    tree = ast.parse(pathlib.Path(customers.__file__).read_text())
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == function_name)
    return [
        call.lineno
        for call in ast.walk(function)
        if isinstance(call, ast.Call)
        and getattr(call.func, "attr", "") == "execute"
        and isinstance(call.args[0], ast.JoinedStr)
    ]


for name in ("find", "find_fixed"):
    find = getattr(customers, name)
    rows = hostile_input(find)
    lines = f_string_sql(name)
    print(name)
    print("  own tests:    ", "pass" if own_tests(find) else "FAIL")
    print("  hostile input:", f"{rows} rows returned", "(FAIL)" if rows else "(pass)")
    print("  scan:         ", f"FAIL, line {lines[0]}" if lines else "pass")
