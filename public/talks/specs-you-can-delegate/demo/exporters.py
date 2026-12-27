"""Two answers to "export customers to CSV".

Both were written by hand for this talk, to show what a one-line request leaves
open. They are not the output of a particular model.
"""
import csv
import io


def from_one_line(customers):
    lines = ["name,email,plan,password_hash"]
    for c in customers:
        lines.append(f"{c['name']},{c['email']},{c['plan']},{c['password_hash']}")
    return "\n".join(lines) + "\n"


def from_spec(customers):
    def safe(value):
        return "'" + value if value[:1] in ("=", "+", "-", "@") else value

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["name", "email", "plan"])
    for c in sorted(customers, key=lambda c: c["email"]):
        writer.writerow([safe(c["name"]), safe(c["email"]), safe(c["plan"])])
    return out.getvalue()
