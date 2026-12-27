"""One backend, two tasks, three ways in. How much text would the model read?

Standard library only: python three_ways.py
The "agent" is a script that makes sensible moves. No model is involved, so this
measures text and round trips. It says nothing about how often a model gets it right.
"""
import collections, json, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).parent
SECRET = HERE / "not-for-the-agent.txt"

class Mcp:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, "server.py"], cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); self.n = 0
        self.ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="demo", version="1"))
        self.say(dict(jsonrpc="2.0", method="notifications/initialized"))
        self.seen = [json.dumps(self.ask("tools/list")["result"])]; self.trips = 0
    def say(self, m): self.p.stdin.write(json.dumps(m) + "\n"); self.p.stdin.flush()
    def ask(self, method, **params):
        self.n += 1; self.say(dict(jsonrpc="2.0", id=self.n, method=method, params=params)); return json.loads(self.p.stdout.readline())
    def call(self, name, **args):
        r = self.ask("tools/call", name=name, arguments=args); self.trips += 1
        text = r["result"]["content"][0]["text"] if "result" in r else r["error"]["message"]
        self.seen += [json.dumps(dict(name=name, arguments=args)), text]; return text
    def close(self): self.p.stdin.close(); self.p.wait()

class Shell:
    """Used for the command line and for code. The model reads what it typed and what came back."""
    def __init__(self): self.seen = []; self.trips = 0
    def run(self, cmd):
        out = subprocess.run(cmd.replace("orders ", f"{sys.executable} orders.py ").replace("python ", f"{sys.executable} "), shell=True, cwd=HERE, capture_output=True, text=True)
        self.trips += 1; self.seen += [cmd, out.stdout + out.stderr]; return out.stdout

def total(orders):
    owed = collections.Counter()
    for o in orders: owed[o["customer"]] += o["total"]
    return owed.most_common(3)

API = '"""shop.get(id) -> order or None\nshop.list_orders(status, customer, offset, limit) -> list\norder: id, customer, status, total, placed"""'
SUM = "import shop, collections\nc = collections.Counter()\nfor o in shop.list_orders('unpaid', limit=1000): c[o['customer']] += o['total']\nprint(c.most_common(3))"

def look_up(way):
    if way == "mcp": m = Mcp(); a = m.call("get_order", id=417); m.close(); return m, json.loads(a)["status"]
    s = Shell()
    if way == "command line": s.run("orders --help"); return s, json.loads(s.run("orders get 417"))["status"]
    s.seen.append(API); return s, s.run("python -c \"import shop; print(shop.get(417)['status'])\"").strip()

def who_owes_most(way):
    if way == "mcp":
        m, all_, page = Mcp(), [], None
        while page is None or len(page) == 100: page = json.loads(m.call("list_orders", status="unpaid", offset=len(all_))); all_ += page
        m.close(); return m, str(total(all_))  # here the model itself has to add up every line
    s = Shell()
    if way == "command line":
        s.run("orders --help"); s.run("orders list --help")
        # Reads JSON lines from the pipe, so only the answer comes back.
        return s, s.run("orders list --status unpaid | python -c \"import sys,json,collections as k; c=k.Counter(); [c.update({o['customer']:o['total']}) for o in map(json.loads,sys.stdin)]; print(c.most_common(3))\"").strip()
    s.seen.append(API); return s, s.run(f'python -c "{SUM}"').strip()

def reach(way):
    """Can it read a file nobody offered?"""
    if way == "mcp": m = Mcp(); a = m.call("read_file", path=SECRET.name); m.close(); return a
    return Shell().run(f"cat {SECRET.name}").strip()

if __name__ == "__main__":
    with SECRET.open("x") as f: f.write("pretend password\n")  # fails if the file is already yours
    try:
        for title, task in (("look up one order", look_up), ("who owes the most", who_owes_most)):
            print(title); answers = set()
            for way in ("mcp", "command line", "code"):
                s, answer = task(way); answers.add(answer)
                print(f"  {way:14}{sum(map(len, s.seen)):>7,} characters  {s.trips} calls")
            assert len(answers) == 1, answers
            print("  same answer:", answers.pop())
        print("read a file nobody offered")
        for way in ("mcp", "command line", "code"): print(f"  {way:14}{reach(way)}")
    finally: SECRET.unlink()
