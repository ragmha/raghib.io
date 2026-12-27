"""An old system, a thin wrapper, and an agent's calls. Python 3.9+, no packages, nothing leaves this computer.

    python3 wrap.py

The "old system" is a small web server that trusts everyone. The wrapper decides
which operations exist, who may call them, and which ones wait for a person.
"""
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

ORDERS = {"2": {"id": "2", "total": 80, "status": "shipped", "card": "4111-XXXX", "internal_note": "VIP"}}


class OldSystem(BaseHTTPRequestHandler):
    """No login, no log, and an admin route that anyone can reach."""

    def do_GET(self):
        self.reply(ORDERS.get(self.path.rsplit("/", 1)[-1], {}))

    def do_POST(self):
        self.reply({"done": self.path})

    def reply(self, body):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


# The whole contract with the agent. An operation that isn't here doesn't exist.
TOOLS = {
    "get_order": {"method": "GET", "path": "/orders/{id}", "roles": {"support"}, "fields": ["id", "total", "status"]},
    "refund_order": {"method": "POST", "path": "/refunds/{id}", "roles": {"support"}, "needs_person": True},
}


def call(base, who, role, tool, args, approved_by=None):
    spec = TOOLS.get(tool)
    if not spec:
        return "BLOCKED", "no such tool"
    if role not in spec["roles"]:
        return "BLOCKED", f"role {role} may not call it"
    if not str(args.get("id", "")).isdigit():
        return "BLOCKED", "id must be a number"
    if spec.get("needs_person") and not approved_by:
        return "WAITING", "needs a person"
    request = urllib.request.Request(base + spec["path"].format(**args), method=spec["method"])
    with urllib.request.urlopen(request) as response:
        body = json.load(response)
    if "fields" in spec:
        body = {key: body[key] for key in spec["fields"] if key in body}
    return "ALLOWED", json.dumps(body)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 0), OldSystem)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    calls = [
        ("ana", "support", "get_order", {"id": "2"}, None),
        ("ana", "support", "purge_all", {}, None),
        ("ana", "support", "get_order", {"id": "2/../admin"}, None),
        ("raj", "guest", "get_order", {"id": "2"}, None),
        ("ana", "support", "refund_order", {"id": "2"}, None),
        ("ana", "support", "refund_order", {"id": "2"}, "lee"),
    ]
    for who, role, tool, args, approver in calls:
        outcome, detail = call(base, who, role, tool, args, approver)
        print(f"{outcome:8} {who}/{role:8} {tool:13} {detail}" + (f"  (approved by {approver})" if approver else ""))
    server.shutdown()
