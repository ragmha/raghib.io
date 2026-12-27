"""One product, two front doors, one visitor without a browser. Standard library only.

It starts a small web server on this computer and sends it real HTTP requests.
Door 1 is a sign-up page for people. Door 2 follows the general shape of auth.md:
a 401 that says where to look, an anonymous start with few rights, and a person
who claims the account later. It is a teaching version: codes are short, nothing
is encrypted, the field names are simplified, and the token has no expiry. Don't put it on the internet.
"""
import json, secrets, threading, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PAGE = """<h1>Welcome</h1><div id="app"></div><script src="app.js"></script>
<div class="captcha">Pick every square with a bus</div>"""
TOKENS, CLAIMS = {}, {}     # token -> rights, claim code -> token
BASE = ""


class Shop(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def reply(self, code, body, kind="application/json", **headers):
        data = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        for k, v in headers.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(data)

    def rights(self):
        return TOKENS.get(self.headers.get("Authorization", "").removeprefix("Bearer "))

    def do_GET(self):
        if self.path == "/signup":
            return self.reply(200, PAGE, "text/html")
        if self.path == "/.well-known/oauth-protected-resource":
            return self.reply(200, {"register": BASE + "/agent/identity",
                                    "before_claim": ["read"], "after_claim": ["read", "write"]})
        if self.path == "/api/notes":
            if not self.rights():
                where = f'Bearer resource_metadata="{BASE}/.well-known/oauth-protected-resource"'
                return self.reply(401, {"error": "sign in first"}, WWW_Authenticate=where)
            return self.reply(200, {"notes": []})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        if self.path == "/agent/identity":
            token, code = secrets.token_hex(8), secrets.token_hex(3)
            TOKENS[token], CLAIMS[code] = {"read"}, token
            return self.reply(201, {"token": token, "rights": ["read"], "claim_code": code})
        if self.path == "/claim":       # a signed-in person does this, not the agent
            if self.headers.get("Cookie") != "person=signed-in":
                return self.reply(403, {"error": "a person has to do this"})
            TOKENS[CLAIMS.pop(body["code"])].add("write")
            return self.reply(200, {"ok": True})
        if self.path == "/api/notes":
            if "write" not in (self.rights() or ()):
                return self.reply(403, {"error": "ask your person to claim this account"})
            return self.reply(201, {"saved": True})
        self.reply(404, {"error": "not found"})


def call(path, body=None, **headers):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path if path[0] == "/" else path, data,
                                 {k.replace("_", "-"): v for k, v in headers.items()})
    try:
        r = urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        r = e
    return r.status, r.headers, r.read().decode()


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 0), Shop)
    BASE = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()

    print("Door 1: the page for people")
    code, _, page = call("/signup")
    print(f"  GET /signup           {code}")
    print(f"  form fields it finds  {page.count('<input')}")
    print(f"  next step             {'none, needs a browser' if '<input' not in page else 'fill in'}")

    print("Door 2: the door for agents")
    code, head, _ = call("/api/notes")
    print(f"  GET /api/notes        {code}, says where to look")
    link = head["WWW-Authenticate"].split('"')[1]
    _, _, doc = call(link)
    code, _, made = call(json.loads(doc)["register"], {})
    made = json.loads(made)
    me = {"Authorization": "Bearer " + made["token"]}
    print(f"  POST /agent/identity  {code}, may {', '.join(made['rights'])}")
    print(f"  read a note           {call('/api/notes', **me)[0]}")
    print(f"  write a note          {call('/api/notes', {}, **me)[0]}, not yet")
    print(f"  agent claims itself   {call('/claim', {'code': made['claim_code']})[0]}")
    print(f"  person claims it      {call('/claim', {'code': made['claim_code']}, Cookie='person=signed-in')[0]}")
    print(f"  write a note          {call('/api/notes', {}, **me)[0]}")
    server.shutdown()
