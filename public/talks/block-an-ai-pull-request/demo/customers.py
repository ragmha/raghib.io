"""A small lookup with a bug that its own tests don't notice."""
import sqlite3


def open_db():
    db = sqlite3.connect(":memory:")
    db.execute("create table customers (email text, plan text)")
    db.executemany(
        "insert into customers values (?, ?)",
        [("ana@example.com", "free"), ("bo@example.com", "team"), ("cy@example.com", "team")],
    )
    return db


def find(db, email):
    return db.execute(f"select email, plan from customers where email = '{email}'").fetchall()


def find_fixed(db, email):
    return db.execute("select email, plan from customers where email = ?", (email,)).fetchall()
