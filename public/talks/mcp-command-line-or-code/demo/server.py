"""A tiny MCP server over standard input and output. Two tools."""
import json, sys, shop
def tool(name, text, **props):
    need = [k for k, v in props.items() if v.pop("required", False)]
    return dict(name=name, description=text, inputSchema=dict(type="object", properties=props, required=need))
TOOLS = [
    tool("get_order", "Get one order by its number.", id=dict(type="integer", description="Order number", required=True)),
    tool("list_orders", "List orders, 100 at most in one call. Use offset for the next page.",
         status=dict(type="string", enum=["paid", "unpaid", "shipped"]), customer=dict(type="string", description="For example c07"),
         offset=dict(type="integer", default=0)),
]
RUN = {"get_order": shop.get, "list_orders": shop.list_orders}
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m: continue
    reply = dict(jsonrpc="2.0", id=m["id"])
    if m["method"] == "initialize": reply["result"] = dict(protocolVersion=m["params"]["protocolVersion"], capabilities={"tools": {}}, serverInfo=dict(name="shop", version="1"))
    elif m["method"] == "tools/list": reply["result"] = dict(tools=TOOLS)
    elif m["params"]["name"] in RUN: reply["result"] = dict(content=[dict(type="text", text=json.dumps(RUN[m["params"]["name"]](**m["params"]["arguments"])))])
    else: reply["error"] = dict(code=-32602, message="Unknown tool: " + m["params"]["name"])
    print(json.dumps(reply), flush=True)
