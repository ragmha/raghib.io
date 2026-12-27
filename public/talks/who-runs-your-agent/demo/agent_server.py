"""A tiny agent server to test any host against.  Run: python agent_server.py        Standard library only.

It keeps notes in two places, in memory and in a file, so a restart shows what the host has to keep for you.
"""
import json
import os
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

STORE = Path(os.environ.get("NOTES_DIR", "notes"))
STORE.mkdir(exist_ok=True)
in_memory = defaultdict(list)


class Agent(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, body):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_GET(self):
        self.answer({"ready": True})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        session = body["session"]
        if not session.isalnum():  # it becomes a file name
            return self.send_error(400)
        saved = STORE / f"{session}.txt"
        with saved.open("a") as f:
            f.write("note\n")
        in_memory[session].append("note")
        self.answer({"in memory": len(in_memory[session]), "on disk": len(saved.read_text().splitlines())})


HTTPServer(("127.0.0.1", 8088), Agent).serve_forever()
