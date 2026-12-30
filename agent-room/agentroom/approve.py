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


SEND = {"name": "send_email",
        "description": "Send a plain-text email from the user's Gmail. They see it and must allow it first.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "to": {"type": "array", "items": {"type": "string"}},
            "cc": {"type": "array", "items": {"type": "string"}},
            "subject": {"type": "string"}, "body": {"type": "string"}},
            "required": ["to", "subject", "body"]}}


def _github(name: str, description: str, extra: dict) -> dict:
    properties = {"repo": {"type": "string", "description": "owner/name"}, **extra}
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(properties)}}


GITHUB = [_github("github_clone", "Copy a GitHub repository into repos/ in the shared folder. "
                  "The user must allow it.", {}),
          _github("github_open_pr", "Push your edits under repos/ to a new branch and open a draft pull "
                  "request. The user sees the changes and must allow it.",
                  {"title": {"type": "string"}, "body": {"type": "string"}})]


YOUTUBE = {"name": "youtube_upload", "description": "Upload a video from the shared folder to the user's "
           "YouTube channel. They see the details and must allow it.",
           "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
               "file": {"type": "string"}, "title": {"type": "string"}, "description": {"type": "string"},
               "privacy": {"type": "string", "enum": ["private", "unlisted", "public"]},
               "made_for_kids": {"type": "boolean"}, "altered_or_synthetic": {"type": "boolean"}},
               "required": ["file", "title", "privacy", "made_for_kids", "altered_or_synthetic"]}}


def room(path: str, body: dict) -> dict:
    """Ask the room something and wait for the answer."""
    url = os.environ["ROOM_ASK_URL"].rsplit("/", 1)[0] + "/" + path
    request = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "X-Ask": os.environ["ROOM_ASK_SECRET"]})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # this computer only
    try:
        with opener.open(request) as response:  # waits for the click
            return json.load(response)
    except (OSError, ValueError):
        return {"why": "the room could not be asked"}


def ask(arguments: dict) -> dict:
    answer = room("ask", {"tool": arguments.get("tool_name"), "input": arguments.get("input")})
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
            tools = [TOOL, *([SEND] if os.environ.get("ROOM_CAN_SEND") else []),
                     *(GITHUB if os.environ.get("ROOM_CAN_GITHUB") else []),
                     *([YOUTUBE] if os.environ.get("ROOM_CAN_YOUTUBE") else [])]
            result = {"tools": tools}
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments") or {}
            if name == "send_email":
                decision = room("send", args)
            elif name == "youtube_upload":
                decision = room("youtube", args)
            elif str(name).startswith("github_"):
                decision = room("github", {**args, "action": name[len("github_"):]})
            else:
                decision = ask(args)
            result = {"content": [{"type": "text", "text": json.dumps(decision)}]}
        else:
            result = {}
        print(json.dumps({"jsonrpc": "2.0", "id": ident, "result": result}), flush=True)


if __name__ == "__main__":
    main()
