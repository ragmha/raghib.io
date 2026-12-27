"""Asks a host three questions. Run it, restart the server, and run it again.

python probe.py            or, for another host, python probe.py https://your-host
"""
import json
import sys
import urllib.request

HOST = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8088"


def note(session):
    request = urllib.request.Request(HOST, json.dumps({"session": session}).encode())
    return json.load(urllib.request.urlopen(request))


print("ready:       ", json.load(urllib.request.urlopen(HOST))["ready"])
print("anna, note 1:", note("anna"))
print("anna, note 2:", note("anna"))
print("ben, note 1: ", note("ben"))
