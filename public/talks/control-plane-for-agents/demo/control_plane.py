"""A very small control plane. Two agents, one tool, one policy, one log. Standard library only.

Run: python control_plane.py
"""
import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

POLICY = {"invoice-agent": {"enabled": True, "tools": ["read"]},
          "travel-agent": {"enabled": True, "tools": ["read", "write"]}}
LOG = []
GATEWAY_KEY = "demo-key-held-by-the-gateway"
tool_accepts_anyone = True


def decide(agent, action):
    """The decision point: the only place that knows the rules."""
    rule = POLICY.get(agent)
    if not rule:
        return "deny: unknown agent"
    if not rule["enabled"]:
        return "deny: agent is switched off"
    return "allow" if action in rule["tools"] else f"deny: may not {action}"


class Quiet(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, code, text):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(text.encode())


class Tool(Quiet):
    """The finance system."""
    def do_POST(self):
        if not tool_accepts_anyone and self.headers.get("X-Key") != GATEWAY_KEY:
            return self.answer(401, "finance system: gateway only")
        self.answer(200, "done")


class Gateway(Quiet):
    """The enforcement point: asks, writes the log, and passes the call on."""
    def do_POST(self):
        agent, action = self.headers["X-Agent"], self.path.strip("/")
        verdict = decide(agent, action)
        LOG.append({"agent": agent, "action": action, "verdict": verdict})
        if verdict != "allow":
            return self.answer(403, verdict)
        self.answer(200, post(tool_url, action, {"X-Key": GATEWAY_KEY}))


def post(url, action, headers):
    try:
        return urllib.request.urlopen(urllib.request.Request(f"{url}/{action}", b"", headers)).read().decode()
    except urllib.error.HTTPError as error:
        return f"{error.code} {error.read().decode()}"


def serve(handler):
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


tool_url, gateway_url = serve(Tool), serve(Gateway)


def through(agent, action):
    print(f"  {agent} {action}: {post(gateway_url, action, {'X-Agent': agent})}")


print("1. One policy, two agents")
through("invoice-agent", "read")
through("invoice-agent", "write")
through("travel-agent", "write")

print("2. Switch one agent off. No agent code changes")
POLICY["travel-agent"]["enabled"] = False
through("travel-agent", "write")
through("invoice-agent", "read")

print("3. The switched-off agent goes around the gateway")
print(f"  travel-agent write: {post(tool_url, 'write', {'X-Agent': 'travel-agent'})}")

print("4. The finance system now accepts only the gateway")
tool_accepts_anyone = False
print(f"  travel-agent write: {post(tool_url, 'write', {'X-Agent': 'travel-agent'})}")
through("invoice-agent", "read")

print("The log has", len(LOG), "entries. The call in step 3 is", "missing" if len(LOG) == 6 else "there")
print(json.dumps(LOG[-1]))
