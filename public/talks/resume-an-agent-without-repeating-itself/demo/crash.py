#!/usr/bin/env python3
"""Kill an agent halfway through a refund, then resume it. Standard library only.

  python3 crash.py             refund with no idempotency key
  python3 crash.py --key       refund with an idempotency key

A small model of durable execution, not a product: a journal of finished steps
in SQLite, and a worker process that is really killed between the refund and
the journal write. The payment service is a second SQLite file.
"""
import os, pathlib, signal, sqlite3, subprocess, sys, tempfile

STEPS = ["read_order", "decide", "refund", "send_email"]

def worker(folder, use_key, crash):
    journal = sqlite3.connect(folder / "journal.db", isolation_level=None)
    bank = sqlite3.connect(folder / "bank.db", isolation_level=None)
    journal.execute("create table if not exists done(step text primary key)")
    bank.execute("create table if not exists refunds(id integer primary key, idem text unique)")
    for step in STEPS:
        if journal.execute("select 1 from done where step=?", (step,)).fetchone():
            print(f"  {step:11} skipped, already in the journal", flush=True)
            continue
        if step == "refund":
            key = "order-1042/refund" if use_key else None
            new = bank.execute("insert or ignore into refunds(idem) values(?)", (key,)).rowcount
            print(f"  {step:11} {'money sent' if new else 'same key, bank ignored it'}", flush=True)
            if crash:
                print("  -- killed before the journal write --", flush=True)
                os.kill(os.getpid(), signal.SIGKILL)
        else:
            print(f"  {step:11} ran", flush=True)
        journal.execute("insert into done values(?)", (step,))

if __name__ == "__main__":
    use_key = "--key" in sys.argv
    if "--worker" in sys.argv:
        worker(pathlib.Path(sys.argv[2]), use_key, "--crash" in sys.argv)
        sys.exit()
    with tempfile.TemporaryDirectory() as d:
        me = [sys.executable, __file__, "--worker", d] + (["--key"] if use_key else [])
        print("first run");  subprocess.run(me + ["--crash"])
        print("second run"); subprocess.run(me)
        n = sqlite3.connect(pathlib.Path(d) / "bank.db").execute("select count(*) from refunds").fetchone()[0]
        print(f"refunds paid: {n}")
