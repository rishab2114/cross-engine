import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from agentroom.room import Room
from agentroom.server import make_server
from tests.helpers import fake_agents


class ServerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.room = Room(Path(tmp.name) / "ws", Path(tmp.name) / "s.json", fake_agents())
        self.server = make_server(self.room, "tok", 0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        self.addCleanup(conn.close)
        conn.request(method, path, body if isinstance(body, (str, type(None))) else json.dumps(body),
                     headers or {})
        res = conn.getresponse()
        return res.status, res.read().decode()

    def post(self, path, body, token="tok", **headers):
        return self.call("POST", path, body, {"X-Token": token, "Content-Type": "application/json", **headers})

    def test_listens_on_loopback_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_page_loads_without_secrets(self):
        status, page = self.call("GET", "/")
        self.assertEqual(status, 200)
        self.assertNotIn("tok\"", page)

    def test_token_required(self):
        self.assertEqual(self.call("GET", "/api/state")[0], 403)
        self.assertEqual(self.call("GET", "/api/state?t=wrong")[0], 403)
        self.assertEqual(self.post("/api/chat", {"text": "x"}, token="wrong")[0], 403)
        self.assertEqual(self.call("POST", "/api/chat?t=tok", {"text": "x"})[0], 403)  # header only
        self.assertEqual(self.room.snapshot()["messages"], [])

    def test_foreign_host_and_origin_refused(self):
        self.assertEqual(self.call("GET", "/api/state?t=tok", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.post("/api/chat", {"text": "x"}, Origin="http://evil.example")[0], 403)

    def test_chat_round_trip_and_files(self):
        self.assertEqual(self.post("/api/chat", {"text": "hi", "to": "claude"})[0], 200)
        self.assertTrue(self.room.wait(10))
        state = json.loads(self.call("GET", "/api/state?t=tok")[1])
        self.assertIn("claude says hello", [m["text"] for m in state["messages"]])
        files = json.loads(self.call("GET", "/api/files?t=tok")[1])
        self.assertIn("chat-log.md", files)
        status, body = self.call("GET", "/api/file?t=tok&p=chat-log.md")
        self.assertIn("claude says hello", json.loads(body)["text"])
        self.assertEqual(self.call("GET", "/api/file?t=tok&p=../s.json")[0], 404)

    def test_bad_requests(self):
        self.assertEqual(self.post("/api/chat", "not json")[0], 400)
        self.assertEqual(self.post("/api/chat", "[1]")[0], 400)
        self.assertEqual(self.post("/api/chat", {"text": "x", "rounds": "many"})[0], 400)
        self.assertEqual(self.post("/api/chat", {"text": ""})[0], 409)
        self.assertEqual(self.post("/api/nope", {})[0], 404)

    def test_event_stream_starts_with_snapshot(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        self.addCleanup(conn.close)
        conn.request("GET", "/api/events?t=tok")
        res = conn.getresponse()
        line = res.readline().decode()
        self.assertTrue(line.startswith("data: "))
        self.assertEqual(json.loads(line[6:])["type"], "snapshot")


if __name__ == "__main__":
    unittest.main()
