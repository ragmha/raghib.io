"""One shared key, compared with one short-lived pass for each call.

Run: python agent_pass.py        Standard library only. Names and secrets are made up.
The clock is a variable, so "61 seconds later" needs no waiting.
A real system would use an identity provider and signed tokens (RFC 8693), not this file.
"""
import base64
import hashlib
import hmac
import json

SIGNING_KEY = b"demo-only"          # known to the pass office and the services
USER_KEYS = {"key-of-alice": "alice"}  # the old way: whoever holds it is alice
OWNER = {"A17": "alice", "B42": "bob"}
AGENTS_ON = {"helper"}
GRANTS = {("alice", "helper"): {"orders:read"}, ("bob", "helper"): {"orders:read"}}
now = 0


def sign(body):
    return hmac.new(SIGNING_KEY, body, hashlib.sha256).hexdigest()


def get_pass(agent, user, service, scope):
    """The pass office: who is asking, for whom, for which service, to do what?"""
    if agent not in AGENTS_ON:
        return None, "agent is switched off"
    if scope not in GRANTS.get((user, agent), set()):
        return None, f"{user} never allowed that"
    claims = {"sub": user, "act": agent, "aud": service, "scope": scope, "exp": now + 60}
    body = base64.urlsafe_b64encode(json.dumps(claims).encode())
    return body + b"." + sign(body).encode(), "issued"


def check(token, service, scope):
    """Every service checks the pass itself."""
    body, _, mac = token.partition(b".")
    if not hmac.compare_digest(sign(body), mac.decode()):
        return None, "refused: bad signature"
    c = json.loads(base64.urlsafe_b64decode(body))
    if c["aud"] != service:
        return None, "refused: made for " + c["aud"]
    if now >= c["exp"]:
        return None, "refused: expired"
    if c["scope"] != scope:
        return None, "refused: wrong scope"
    return c, ""


def read_order_with_key(key, order):
    user = USER_KEYS.get(key)
    if not user or OWNER[order] != user:
        return "refused"
    return f"ok       log: {user}"


def read_order(token, order):
    c, why = check(token, "orders", "orders:read")
    if why:
        return why
    if OWNER[order] != c["sub"]:
        return f"refused: not {c['sub']}'s order"
    return f"ok       log: {c['sub']} via {c['act']}"


def refund(token, order):
    c, why = check(token, "refunds", "refunds:write")
    return why or "ok"


def show(label, result):
    print(f"{label:<36}{result}")


print("ONE SHARED KEY")
show("alice reads A17", read_order_with_key("key-of-alice", "A17"))
show("the agent reads A17", read_order_with_key("key-of-alice", "A17"))
show("a thief reads A17", read_order_with_key("key-of-alice", "A17"))

print("\nONE PASS FOR EACH CALL")
p, _ = get_pass("helper", "alice", "orders", "orders:read")
show("the agent reads A17 for alice", read_order(p, "A17"))
show("same pass at the refund service", refund(p, "A17"))
b, _ = get_pass("helper", "bob", "orders", "orders:read")
show("bob asks for alice's order", read_order(b, "A17"))
show("ask for a refund pass", get_pass("helper", "alice", "refunds", "refunds:write")[1])
body, _, mac = p.partition(b".")
forged = base64.urlsafe_b64encode(base64.urlsafe_b64decode(body).replace(b"alice", b"bobby"))
show("edit the name in the pass", read_order(forged + b"." + mac, "A17"))
now = 61
show("the first pass, 61 seconds later", read_order(p, "A17"))
AGENTS_ON.discard("helper")
show("switch the agent off, ask again", get_pass("helper", "alice", "orders", "orders:read")[1])
show("alice's own login still works", read_order_with_key("key-of-alice", "A17"))
