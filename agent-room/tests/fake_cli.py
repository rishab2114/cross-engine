"""Stand-in for `claude` and `codex`: emits their real JSON line shapes.

Behaviour is chosen by words in the prompt read from stdin. The arguments and
prompt of every call are appended to fake_calls.jsonl in the working directory.
"""
import json
import os
import sys
import time

kind, args = sys.argv[1], sys.argv[2:]
prompt = sys.stdin.read()
if kind == "agy":
    prompt = json.loads(prompt)["message"]["content"]
with open("fake_calls.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"kind": kind, "args": args, "prompt": prompt}) + "\n")


def out(event):
    print(json.dumps(event), flush=True)


if "FAIL_NOW" in prompt or f"FAIL_ONLY_{kind.upper()}" in prompt:
    print("Not logged in. Run `codex login`.", file=sys.stderr)
    sys.exit(1)

if os.path.exists("lose_session") and {"resume", "--resume", "--conversation"} & set(args):
    print({"claude": "No conversation found with session ID: x",
           "codex": "Error: thread/resume failed: no rollout found for thread id x",
           "agy": 'error: conversation "x" not found'}[kind], file=sys.stderr)
    sys.exit(1)

reply = f"{kind} says hello"
if "SHOW_KEYS" in prompt:
    reply = "keys:" + ",".join(sorted(k for k in os.environ if k.endswith(("_API_KEY", "_AUTH_TOKEN"))
                                      and k.split("_")[0] in ("ANTHROPIC", "OPENAI", "CODEX")))
marker = f"PLAN_FOR_{kind.upper()}:"
if marker in prompt:
    reply = prompt.split(marker, 1)[1].split("END_PLAN", 1)[0]

if kind == "claude":
    out({"type": "system", "subtype": "init", "session_id": "claude-session-1"})
    if "HANG" in prompt:
        time.sleep(60)
    out({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Write", "input": {"file_path": "outputs/claude/a.txt"}}]}})
    for i in range(0, len(reply), 5):
        out({"type": "stream_event", "event": {"type": "content_block_delta",
             "delta": {"type": "text_delta", "text": reply[i:i + 5]}}})
    out({"type": "result", "subtype": "success", "is_error": False, "result": reply})
elif kind == "agy":
    cid = "agy-conversation-1"
    out({"event": "init", "conversation_id": cid, "init": {"cwd": os.getcwd()}})
    step = {"conversation_id": cid, "step_type": "agent_response"}
    out({"event": "step_update", "step_update": {**step, "state": "ACTIVE", "text_delta": reply[:4]}})
    if "SHORT_DELTAS" not in prompt:
        out({"event": "step_update", "step_update": {**step, "state": "DONE", "text_delta": reply[4:]}})
    out({"event": "result", "result": {"conversation_id": cid, "status": "SUCCESS", "response": reply}})
else:
    out({"type": "thread.started", "thread_id": "codex-thread-1"})
    if "HANG" in prompt:
        time.sleep(60)
    out({"type": "item.started", "item": {"type": "command_execution", "command": "ls"}})
    out({"type": "item.completed", "item": {"type": "agent_message", "text": reply}})
    out({"type": "turn.completed", "usage": {}})
