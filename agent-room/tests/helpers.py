import json
import sys
from pathlib import Path

from agentroom.agents import ClaudeAgent, CodexAgent

FAKE = str(Path(__file__).with_name("fake_cli.py"))


def fake_agents():
    return {"claude": ClaudeAgent([sys.executable, FAKE, "claude"]),
            "chatgpt": CodexAgent([sys.executable, FAKE, "codex"])}


def calls(workspace):
    path = Path(workspace) / "fake_calls.jsonl"
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
