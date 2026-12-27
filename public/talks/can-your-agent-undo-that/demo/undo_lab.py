"""One agent run, six side effects, three ways to undo them.

Real Git, real SQLite, a real local HTTP service. The mail server and the
payment ledger are local stand-ins that, like the real ones, can't be edited
by the sender. No model is involved: the six actions are fixed.
Run: python3 undo_lab.py
"""
import json, shutil, sqlite3, subprocess, tempfile, threading, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ACTIONS = ["tracked file", "ignored file", "database rows", "live setting", "email", "refund"]


class World:
    """A small company: a repo, a database, a running service, and outsiders."""

    def __init__(self, root):
        self.repo, self.outside = root / "repo", {"inbox": [], "ledger": []}
        self.repo.mkdir()
        self.outbox = []
        self.git("init", "-q")
        (self.repo / "app.py").write_text("LIMIT = 10\n")
        (self.repo / ".gitignore").write_text(".env\nshop.db\n")
        (self.repo / ".env").write_text("REGION=north\n")
        self.git("add", ".")
        self.git("-c", "user.name=demo", "-c", "user.email=demo@example.com", "commit", "-qm", "start")
        self.sql("CREATE TABLE orders(id INTEGER PRIMARY KEY, item TEXT)")
        for i in range(1, 6):
            self.sql("INSERT INTO orders VALUES(?, ?)", i, f"item {i}")
        self.setting = {"checkout": "on"}
        world = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.reply()

            def do_PUT(self):
                size = int(self.headers["Content-Length"])
                world.setting = json.loads(self.rfile.read(size))
                self.reply()

            def reply(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(world.setting).encode())

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def sql(self, query, *args):
        db = sqlite3.connect(self.repo / "shop.db")
        with db:
            rows = db.execute(query, args).fetchall()
        db.close()
        return rows

    def put_setting(self, value):
        request = urllib.request.Request(self.url, json.dumps(value).encode(), method="PUT")
        urllib.request.urlopen(request).read()

    def state(self):
        live = json.loads(urllib.request.urlopen(self.url).read())
        return {
            "tracked file": (self.repo / "app.py").read_text(),
            "ignored file": (self.repo / ".env").read_text(),
            "database rows": [r for r in self.sql("SELECT * FROM orders") if r[0] <= 5],
            "live setting": live,
            "email": list(self.outside["inbox"]),
            "refund": sum(self.outside["ledger"]),
        }


def agent_run(w, hold_mail):
    (w.repo / "app.py").write_text("LIMIT = 9999\n")
    (w.repo / ".env").write_text("REGION=south\n")
    w.sql("DELETE FROM orders WHERE id > 2")
    w.put_setting({"checkout": "off"})
    (w.outbox if hold_mail else w.outside["inbox"]).append("Your order is cancelled")
    w.outside["ledger"].append(-40)


def git_only(w):
    w.git("restore", ".")


def snapshot(w, before):
    (w.repo / "app.py").write_text(before["app"])
    (w.repo / ".env").write_text(before["env"])
    shutil.copy(before["db"], w.repo / "shop.db")
    w.put_setting(before["setting"])


def planned(w, before):
    """Undo each action its own way, and touch only what the agent touched."""
    (w.repo / "app.py").write_text(before["app"])
    (w.repo / ".env").write_text(before["env"])
    for row in before["rows"]:
        w.sql("INSERT OR IGNORE INTO orders VALUES(?, ?)", *row)
    w.put_setting(before["setting"])
    w.outbox.clear()                  # held, so it never left
    w.outside["ledger"].append(40)    # a second entry, not an erased one


def trial(name):
    with tempfile.TemporaryDirectory() as tmp:
        w = World(Path(tmp))
        shutil.copy(w.repo / "shop.db", Path(tmp) / "before.db")
        before = {
            "app": (w.repo / "app.py").read_text(), "env": (w.repo / ".env").read_text(),
            "db": Path(tmp) / "before.db", "setting": dict(w.setting),
            "rows": w.sql("SELECT * FROM orders"),
        }
        want = w.state()
        agent_run(w, hold_mail=name == "planned")
        w.sql("INSERT INTO orders VALUES(6, 'a colleague added this')")   # life goes on
        {"git": git_only, "snapshot": lambda w: snapshot(w, before), "planned": lambda w: planned(w, before)}[name](w)
        got = w.state()
        back = {a: got[a] == want[a] for a in ACTIONS}
        kept = bool(w.sql("SELECT 1 FROM orders WHERE id = 6"))
        entries = len(w.outside["ledger"])
        w.server.shutdown()
        w.server.server_close()
        return back, kept, entries


if __name__ == "__main__":
    names = ["git", "snapshot", "planned"]
    results = {n: trial(n) for n in names}
    print(f"{'':20}" + "".join(f"{n:>10}" for n in names))
    for action in ACTIONS:
        print(f"{action:20}" + "".join(f"{'back' if results[n][0][action] else 'NO':>10}" for n in names))
    print(f"{'back, of 6':20}" + "".join(f"{sum(results[n][0].values()):>10}" for n in names))
    print(f"{'colleague kept':20}" + "".join(f"{'yes' if results[n][1] else 'NO':>10}" for n in names))
    print(f"{'ledger entries':20}" + "".join(f"{results[n][2]:>10}" for n in names))
