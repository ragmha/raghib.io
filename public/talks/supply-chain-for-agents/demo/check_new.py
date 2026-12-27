"""Ask four questions about a package before an agent may add it.

    python3 check_new.py             uses the answers saved in registry.json
    python3 check_new.py --live      asks the npm registry now
    python3 check_new.py --live name@version ...

Exits with 1 if any package is refused. Standard library only.
A pass means "no obvious reason to refuse", not "safe".
"""
import datetime as dt
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

MIN_AGE_DAYS = 7
SAVED = pathlib.Path(__file__).parent / "registry.json"


def ask(name):
    """The few fields we need, or None if there's no such package."""
    url = "https://registry.npmjs.org/" + urllib.parse.quote(name, safe="@")
    try:
        with urllib.request.urlopen(url, timeout=30) as reply:
            data = json.load(reply)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    return {
        "time": data.get("time", {}),
        "scripts": {
            version: [s for s in ("preinstall", "install", "postinstall") if s in info.get("scripts", {})]
            for version, info in data.get("versions", {}).items()
        },
    }


def problems(package, version, now):
    if package is None:
        return ["no such package"]
    if version not in package["scripts"]:
        return ["version was removed" if version in package["time"] else "no such version"]
    found = []
    age = (now - dt.datetime.fromisoformat(package["time"][version])).days
    if age < MIN_AGE_DAYS:
        found.append(f"{age} days old")
    if package["scripts"][version]:
        found.append("runs " + ", ".join(package["scripts"][version]))
    return found


args = sys.argv[1:]
live = "--live" in args
wanted = [a for a in args if a != "--live"]
saved = json.loads(SAVED.read_text()) if SAVED.exists() else {}
wanted = wanted or saved["wanted"]
now = dt.datetime.now(dt.timezone.utc) if live else dt.datetime.fromisoformat(saved["asked"])
refused = 0
for item in wanted:
    name, _, version = item.rpartition("@")
    if not live and name not in saved["packages"]:
        raise SystemExit(f"{name} isn't in registry.json. Add --live to ask the registry.")
    found = problems(ask(name) if live else saved["packages"][name], version, now)
    refused += bool(found)
    print(f"{item:32} {'refuse: ' + '; '.join(found) if found else 'ok'}")
raise SystemExit(1 if refused else 0)
