import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agentroom import board
from tests.test_server import ServerTests as Base


class BoardTests(Base):
    def setUp(self):
        super().setUp()
        self.room.board_token = "board-secret"
        self.link = self.room.workspace.parent / "board.json"
        board.write_link(f"http://127.0.0.1:{self.port}/api/board", "board-secret", self.link)
        self.room.data["tasks"] = [{"title": t, "owner": o, "detail": "", "status": "proposed"}
                                   for t, o in (("write", "claude"), ("check", "chatgpt"))]

    def use(self, name, **args):
        return board.call(name, args, self.link)

    def test_read_take_finish(self):
        self.assertEqual([t["number"] for t in self.use("room_read")["tasks"]], [1, 2])
        self.assertTrue(self.use("room_take_task", number=1)["ok"])
        self.assertEqual(self.room.data["tasks"][0]["status"], "app")
        self.assertTrue(self.use("room_finish_task", number=1, result="all written")["ok"])
        self.assertEqual(self.room.data["tasks"][0]["status"], "done")
        self.assertEqual(self.use("room_read_file", path="outputs/claude/app-task-1.md")["text"], "all written")
        last = self.room.snapshot()["messages"][-1]
        self.assertEqual(last["who"], "claudeapp")
        self.assertFalse(self.room.busy)  # posting never starts an agent

    def test_refusals(self):
        self.assertFalse(self.use("room_take_task", number=9)["ok"])
        self.assertFalse(self.use("room_finish_task", number=2, result="x")["ok"])  # not taken
        self.assertFalse(self.use("room_post", text="  ")["ok"])
        self.assertFalse(self.use("room_read_file", path="../board.json")["ok"])
        self.assertFalse(self.use("room_chat", text="go")["ok"])

    def test_board_token_opens_only_the_board(self):
        for path in ("/api/chat", "/api/approve", "/api/answer"):
            status, _ = self.call("POST", path, {}, {"X-Board": "board-secret", "X-Token": "board-secret"})
            self.assertEqual(status, 403, path)
        status, _ = self.call("POST", "/api/board", {"action": "read"}, {"X-Board": "wrong"})
        self.assertEqual(status, 403)

    def test_approve_runs_only_what_the_app_did_not_take(self):
        self.use("room_take_task", number=1)
        self.assertTrue(self.room.approve([{"title": "check", "owner": "chatgpt"}]))
        self.assertTrue(self.room.wait(10))
        self.assertEqual([t["status"] for t in self.room.data["tasks"]], ["app", "done"])

    def test_mcp_server_and_install(self):
        lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        done = subprocess.run([sys.executable, board.__file__], input="".join(json.dumps(x) + "\n" for x in lines),
                              capture_output=True, text=True, timeout=10)
        self.assertEqual(len(json.loads(done.stdout.splitlines()[1])["result"]["tools"]), 5)
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "claude_desktop_config.json"
            config.write_text('{"mcpServers": {"other": {"command": "x"}}, "keep": 1}')
            board.install(config)
            data = json.loads(config.read_text())
            self.assertEqual(sorted(data["mcpServers"]), ["agent-room", "other"])
            self.assertEqual(data["keep"], 1)
            self.assertIn("other", config.with_suffix(".json.backup").read_text())


for name in [n for n in dir(Base) if n.startswith("test_")]:
    setattr(BoardTests, name, None)  # run elsewhere
del Base

if __name__ == "__main__":
    unittest.main()
