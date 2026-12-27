"""Disable an agent and time how long two services keep accepting it.
Toy code, standard library only. Run: python3 off_switch.py"""
import base64, hashlib, hmac, json, time

KEY = b"demo-only-signing-key"
TTL = 3  # seconds a token stays valid
registry = {
    "refund-agent": {"owner": "dana", "enabled": True},
    "old-agent": {"owner": None, "enabled": True},
}

def issue(agent):
    entry = registry[agent]
    if not entry["enabled"] or not entry["owner"]:
        return None
    body = base64.urlsafe_b64encode(json.dumps({"sub": agent, "exp": time.time() + TTL}).encode())
    return body + b"." + hmac.new(KEY, body, hashlib.sha256).hexdigest().encode()

def signature_only(token):
    """Checks the signature and expiry, and never asks the registry."""
    body, sig = token.rsplit(b".", 1)
    good = hmac.compare_digest(sig, hmac.new(KEY, body, hashlib.sha256).hexdigest().encode())
    claims = json.loads(base64.urlsafe_b64decode(body))
    return claims if good and claims["exp"] > time.time() else None

def asks_registry(token):
    """Same check, plus one lookup: is this agent still enabled?"""
    claims = signature_only(token)
    return claims if claims and registry[claims["sub"]]["enabled"] else None

def refused_after(check, token, start):
    while check(token):
        time.sleep(0.01)
    return time.time() - start

if __name__ == "__main__":
    print("no owner, no token:   ", "refused" if issue("old-agent") is None else "issued")
    token = issue("refund-agent")
    print("before the switch:    ", "accepted" if asks_registry(token) and signature_only(token) else "refused")
    start = time.time()
    registry["refund-agent"]["enabled"] = False
    print(f"asks the registry:     refused after {refused_after(asks_registry, token, start):.1f} s")
    print(f"checks signature only: refused after {refused_after(signature_only, token, start):.1f} s")
    print("asks for a new token: ", "refused" if issue("refund-agent") is None else "issued")
