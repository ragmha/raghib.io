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
ALLOWED = {t["name"]: t["inputSchema"]["properties"] for t in TOOLS}
RUN = {"get_order": shop.get, "list_orders": shop.list_orders}
def call(params):
    """Returns a result, or the error text for a bad call."""
    name, args = params.get("name"), params.get("arguments", {})
    if not isinstance(name, str) or name not in RUN: return None, f"Unknown tool: {name}"
    if not isinstance(args, dict): return None, "Invalid arguments: not an object"
    if extra := set(args) - set(ALLOWED[name]): return None, f"Invalid arguments: {sorted(extra)}"
    try: return dict(content=[dict(type="text", text=json.dumps(RUN[name](**args)))]), None
    except (TypeError, ValueError) as e: return None, f"Invalid arguments: {e}"
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m: continue
    method, params, result, code, error = m.get("method"), m.get("params"), None, -32602, None
    if not isinstance(params, dict): params = {}
    if method == "initialize": result = dict(protocolVersion=params.get("protocolVersion", "2025-06-18"), capabilities={"tools": {}}, serverInfo=dict(name="shop", version="1"))
    elif method == "ping": result = {}
    elif method == "tools/list": result = dict(tools=TOOLS)
    elif method == "tools/call": result, error = call(params)
    else: code, error = -32601, f"Method not found: {method}"
    reply = dict(jsonrpc="2.0", id=m["id"])
    reply.update(dict(error=dict(code=code, message=error)) if error else dict(result=result))
    print(json.dumps(reply), flush=True)
