"""A tiny MCP server: Claude Code asks it for permission, and it asks the person in the room.

It can only *ask*. The answer comes from the page, which holds a different secret.
"""
import json
import os
import sys
import urllib.request

TOOL = {"name": "approve", "description": "Ask the user to allow an action.",
        "inputSchema": {"type": "object", "properties": {
            "tool_name": {"type": "string"}, "input": {"type": "object"}, "tool_use_id": {"type": "string"}},
            "required": ["tool_name", "input"]}}


def ask(arguments: dict) -> dict:
    body = json.dumps({"tool": arguments.get("tool_name"), "input": arguments.get("input")}).encode()
    request = urllib.request.Request(os.environ["ROOM_ASK_URL"], data=body, headers={
        "Content-Type": "application/json", "X-Ask": os.environ["ROOM_ASK_SECRET"]})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # this computer only
    try:
        with opener.open(request) as response:  # waits for the click
            answer = json.load(response)
    except (OSError, ValueError):
        answer = {"allow": False, "why": "the room could not be asked"}
    if answer.get("allow") is True:
        return {"behavior": "allow", "updatedInput": arguments.get("input") or {}}
    return {"behavior": "deny", "message": answer.get("why") or "The user did not allow this."}


def main() -> None:
    for line in sys.stdin:
        try:
            message = json.loads(line)
            method, ident = message.get("method"), message.get("id")
        except (ValueError, AttributeError):
            continue
        if ident is None:
            continue  # a notification
        params = message.get("params") or {}
        if method == "initialize":
            result = {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                      "capabilities": {"tools": {}}, "serverInfo": {"name": "room", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": [TOOL]}
        elif method == "tools/call":
            decision = ask(params.get("arguments") or {})
            result = {"content": [{"type": "text", "text": json.dumps(decision)}]}
        else:
            result = {}
        print(json.dumps({"jsonrpc": "2.0", "id": ident, "result": result}), flush=True)


if __name__ == "__main__":
    main()
