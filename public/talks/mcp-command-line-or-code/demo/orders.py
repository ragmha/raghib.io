"""The same backend as a command line tool."""
import argparse, json, shop
p = argparse.ArgumentParser(prog="orders"); s = p.add_subparsers(dest="do", required=True)
g = s.add_parser("get", help="one order by its number"); g.add_argument("id", type=int)
l = s.add_parser("list", help="many orders, one per line"); l.add_argument("--status", choices=["paid", "unpaid", "shipped"]); l.add_argument("--customer")
a = p.parse_args()
if a.do == "get": print(json.dumps(shop.get(a.id)))
else:
    for o in shop.list_orders(a.status, a.customer, limit=10**6): print(json.dumps(o))
