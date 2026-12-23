import json
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

from agentroom.agents import ClaudeAgent
from tests.helpers import calls
from tests.test_server import ServerTests

APPROVE = Path(__file__).resolve().parents[1] / "agentroom" / "approve.py"


class CommandTests(unittest.TestCase):
    def test_off_by_default_and_asks_when_on(self):
        agent = ClaudeAgent(["claude"])
        plain = agent.command(None, False, "/tmp/ws")
        self.assertIn("--strict-mcp-config", plain)
        self.assertNotIn("--permission-prompt-tool", plain)
        self.assertNotIn("WebFetch", " ".join(plain))
        cmd = agent.command(None, False, "/tmp/ws", web=("http://127.0.0.1:1/api/ask", "s"))
        self.assertIn("--strict-mcp-config", cmd)  # connectors are opt-in: they overflow the prompt
        agent.connectors = True
        self.assertNotIn("--strict-mcp-config", agent.command(None, False, "/tmp/ws", web=("u", "s")))
        self.assertIn("ToolSearch", cmd[cmd.index("--tools") + 1])  # or every connector fills the prompt
        self.assertEqual(cmd[cmd.index("--permission-prompt-tool") + 1], "mcp__room__approve")
        self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "manual")
        settings = json.loads(cmd[cmd.index("--settings") + 1])
        self.assertEqual(settings["permissions"], {"ask": ["WebFetch", "WebSearch"]})
        server = json.loads(cmd[cmd.index("--mcp-config") + 1])["mcpServers"]["room"]
        self.assertEqual(server["env"]["ROOM_ASK_SECRET"], "s")


class ApprovalTests(ServerTests):
    def ask(self, tool="WebFetch", secret=None, data=None):
        out = {}

        def run():
            status, body = self.call("POST", "/api/ask", {"tool": tool, "input": data or {"url": "http://x"}},
                                     {"X-Ask": secret if secret is not None else self.room.ask_secret})
            out.update(status=status, body=json.loads(body))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, out

    def pending(self):
        for _ in range(100):
            if self.room.snapshot()["asks"]:
                return self.room.snapshot()["asks"][0]
            time.sleep(0.02)
        self.fail("nothing was asked")

    def setUp(self):
        super().setUp()
        self.room.ask_secret = "ask-secret"

    def test_allow_and_deny(self):
        for allow in (True, False):
            thread, out = self.ask()
            waiting = self.pending()
            self.assertIn("http://x", waiting["detail"])
            self.assertEqual(self.post("/api/answer", {"id": waiting["id"], "allow": allow})[0], 200)
            thread.join(5)
            self.assertEqual(out["body"]["allow"], allow)

    def test_the_asking_secret_cannot_answer(self):
        thread, out = self.ask()
        ident = self.pending()["id"]
        self.assertEqual(self.post("/api/answer", {"id": ident, "allow": True}, token="ask-secret")[0], 403)
        self.assertEqual(self.post("/api/answer", {"id": ident, "allow": "yes"})[0], 200)
        thread.join(5)
        self.assertFalse(out["body"]["allow"])  # only a real true allows

    def test_wrong_secret_and_other_connectors_refused(self):
        thread, out = self.ask(secret="nope")
        thread.join(5)
        self.assertEqual(out["status"], 403)
        thread, out = self.ask(tool="mcp__claude_ai_Google_Drive__share_file")
        thread.join(5)
        self.assertFalse(out["body"]["allow"])
        self.assertEqual(self.room.snapshot()["asks"], [])
        self.assertIn("share_file", self.room.snapshot()["messages"][-1]["text"])

    def test_stop_denies_and_too_long_to_show_is_denied(self):
        thread, out = self.ask(data={"body": "x" * 30000})
        thread.join(5)
        self.assertFalse(out["body"]["allow"])
        thread, out = self.ask()
        self.pending()
        self.room.stop()
        thread.join(5)
        self.assertFalse(out["body"]["allow"])

    def test_web_turn_gets_a_fresh_secret_only_for_claude(self):
        self.post("/api/chat", {"text": "hi", "to": "all", "web": True})
        self.assertTrue(self.room.wait(10))
        claude, codex = calls(self.room.workspace)
        self.assertIn("--permission-prompt-tool", claude["args"])
        self.assertNotIn("--permission-prompt-tool", codex["args"])
        self.assertIsNone(self.room.ask_secret)

    def test_approve_server_speaks_to_the_room(self):
        env = {"ROOM_ASK_URL": f"http://127.0.0.1:{self.port}/api/ask", "ROOM_ASK_SECRET": "ask-secret"}
        lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                 {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                     "name": "approve", "arguments": {"tool_name": "WebSearch", "input": {"query": "q"}}}}]
        proc = subprocess.Popen([sys.executable, str(APPROVE)], env=env, text=True,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.addCleanup(proc.stdout.close)
        proc.stdin.write("".join(json.dumps(x) + "\n" for x in lines))
        proc.stdin.close()
        self.post("/api/answer", {"id": self.pending()["id"], "allow": True})
        replies = [json.loads(x) for x in proc.stdout]
        proc.wait(5)
        decision = json.loads(replies[-1]["result"]["content"][0]["text"])
        self.assertEqual(decision, {"behavior": "allow", "updatedInput": {"query": "q"}})


for name in [n for n in vars(ServerTests) if n.startswith("test_")]:
    setattr(ApprovalTests, name, None)  # already run by test_server
del ServerTests

if __name__ == "__main__":
    unittest.main()
