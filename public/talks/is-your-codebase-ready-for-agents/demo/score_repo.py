"""Score a repository twice: do the files exist, and do they work?

Standard library only: python score_repo.py before after
Works on any folder with an AGENTS.md that has "Setup:" and "Test:" lines with
a command in backticks. It RUNS those commands in a temporary copy, so only
point it at code you trust.
"""
import pathlib, re, shutil, subprocess, sys, tempfile, time

FAST = 1.0  # seconds. Pick your own limit.

def command(repo, name):
    f = repo / "AGENTS.md"
    m = re.search(rf"^{name}: `(.+)`", f.read_text(), re.M) if f.exists() else None
    return m and re.sub(r"^python\b", sys.executable, m[1])

def run(cmd, cwd):
    t = time.time(); p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=600)
    ran = re.search(r"Ran (\d+) test|(\d+) passed", p.stderr + p.stdout)
    return p.returncode == 0, time.time() - t, bool(ran) and (ran[1] or ran[2]) != "0"

def fresh(repo, tmp):
    d = pathlib.Path(tempfile.mkdtemp(dir=tmp)) / "copy"; shutil.copytree(repo, d); return d

def notices_a_break(repo, tmp, setup, test):
    """Break the code in one place at a time. Do the tests go red? None if setup fails, because then red proves nothing."""
    caught = tried = 0
    for f in sorted(repo.rglob("*.py")):
        if "test" in f.name: continue
        for a, b in ((" * ", " + "), (" - ", " + "), (" > ", " < ")):
            if a not in f.read_text(): continue
            d = fresh(repo, tmp); g = d / f.relative_to(repo)
            if setup and not run(setup, d)[0]: return None
            g.write_text(g.read_text().replace(a, b, 1))
            tried += 1; caught += not run(test, d)[0]
    return caught, tried

def score(repo):
    setup, test = command(repo, "Setup"), command(repo, "Test")
    exists = {"instructions file": (repo / "AGENTS.md").exists(), "setup command": bool(setup), "test command": bool(test),
              "tests": bool(list(repo.rglob("test_*.py"))), "decisions": (repo / "docs/decisions.md").exists()}
    with tempfile.TemporaryDirectory() as tmp:
        d = fresh(repo, tmp); works = {"setup runs": bool(setup) and run(setup, d)[0]}
        ok, took, some = run(test, d) if test else (False, 0, False)
        green = ok and some
        works["tests run"] = green
        works[f"fast ({took:.1f} s)" if green else "fast (nothing to time)"] = green and took < FAST
        found = notices_a_break(repo, tmp, setup, test) if green else (0, 0)
        c, t = found or (0, 0)
        works[f"tests notice a break ({f'{c} of {t}' if found else 'unknown, setup failed'})"] = t > 0 and c == t
        text = (repo / "docs/decisions.md").read_text() if exists["decisions"] else ""
        works["decisions have a date"] = bool(re.search(r"\d{4}-\d\d-\d\d", text))
    return exists, works

if __name__ == "__main__":
    for name in sys.argv[1:]:
        for title, checks in zip(("files exist", "files work"), score(pathlib.Path(name))):
            print(f"{name:8}{title:13}{sum(checks.values())} of {len(checks)}")
            for k, v in checks.items(): print(f"          {'yes' if v else 'NO '}  {k}")
