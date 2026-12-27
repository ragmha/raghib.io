#!/usr/bin/env python3
"""What do users see when the model endpoint fails? Standard library only.

  python3 degrade.py

Starts a fake model endpoint on this machine, then sends the same 200 support
tickets through two versions of an app while the endpoint is healthy, flaky,
and down. No cloud account, no real model. Tickets must always be saved:
that is the core workflow. The AI summary is the extra.
"""
import http.server, threading, time, urllib.request, urllib.error

MODE, CALLS = "healthy", 0

class Model(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global CALLS
        CALLS += 1
        bad = MODE == "down" or (MODE == "flaky" and CALLS % 3 != 0)
        self.send_response(503 if bad else 200)
        self.end_headers()
        self.wfile.write(b"" if bad else b"summary")
    def log_message(self, *a): pass

def call_model(url):
    with urllib.request.urlopen(url, timeout=1) as r:
        return r.read().decode()

def naive(url):
    """Summary first, save second, three quick retries."""
    for _ in range(4):
        try:
            call_model(url); return "full"
        except urllib.error.URLError:
            pass
    return "error"            # the ticket was never saved

class Breaker:
    """Opens after 5 failures in a row. Lets one trial call through every 50 tickets."""
    def __init__(self): self.fails, self.skipped = 0, 0
    def allow(self):
        if self.fails < 5: return True
        self.skipped += 1
        return self.skipped % 50 == 0
    def record(self, ok): self.fails = 0 if ok else self.fails + 1

def degraded(url, breaker):
    """Save first, then try the summary once if the breaker allows it."""
    saved = True              # the core workflow does not touch the model
    if breaker.allow():
        try:
            call_model(url); breaker.record(True); return "full"
        except urllib.error.URLError:
            breaker.record(False)
    return "no summary" if saved else "error"

server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"

print(f"{'endpoint':9}{'app':10}{'full':>6}{'no summary':>12}{'error':>7}{'model calls':>13}")
for MODE in ("healthy", "flaky", "down"):
    for name in ("before", "after"):
        CALLS, breaker = 0, Breaker()
        seen = [naive(url) if name == "before" else degraded(url, breaker) for _ in range(200)]
        print(f"{MODE:9}{name:10}{seen.count('full'):6}{seen.count('no summary'):12}{seen.count('error'):7}{CALLS:13}")
