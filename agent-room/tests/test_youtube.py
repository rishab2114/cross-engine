import io
import json
import threading
import unittest
import urllib.request
from urllib.parse import parse_qs, urlparse

from agentroom.youtube import YouTube
from tests.test_approvals import ApprovalTests as Base


class Reply(io.BytesIO):
    def __init__(self, body=b"", headers=None):
        super().__init__(body)
        self.headers = headers or {}


class Google:
    def __init__(self):
        self.calls = []

    def __call__(self, request, timeout):
        data = request.data
        if hasattr(data, "read"):
            data = data.read()
        self.calls.append((request.get_method(), request.full_url, data))
        if "token" in request.full_url:
            return Reply(json.dumps({"access_token": "a", "refresh_token": "r", "expires_in": 3600}).encode())
        if request.get_method() == "POST":
            return Reply(headers={"Location": "https://upload.example/session"})
        return Reply(json.dumps({"id": "vid", "status": {"privacyStatus": "private"}}).encode())


GOOD = {"file": "outputs/claude/v.mp4", "title": "Test", "description": "d", "privacy": "private",
        "made_for_kids": False, "altered_or_synthetic": True}


class YouTubeTests(Base):
    def setUp(self):
        super().setUp()
        self.google = Google()
        hub = YouTube("id", "secret", open_url=self.google)
        hub._tokens = {"access_token": "a", "until": 10**12}
        self.room.youtube = hub
        self.video = self.room.workspace / "outputs" / "claude" / "v.mp4"
        self.video.write_bytes(b"original")

    def request(self, data):
        out = {}

        def run():
            status, body = self.call("POST", "/api/youtube", data, {"X-Ask": "ask-secret"})
            out.update(status=status, **json.loads(body))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, out

    def test_uploads_what_was_approved(self):
        thread, out = self.request(GOOD)
        card = self.pending()
        for part in ("v.mp4", "Test", "private", "8 bytes"):
            self.assertIn(part, card["detail"])
        self.assertEqual(self.google.calls, [])
        self.video.write_bytes(b"swapped!")
        self.post("/api/answer", {"id": card["id"], "allow": True})
        thread.join(10)
        self.assertTrue(out["ok"], out)
        self.assertEqual(self.google.calls[-1][2], b"original")
        meta = json.loads(self.google.calls[0][2])
        self.assertEqual(meta["status"], {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                                          "containsSyntheticMedia": True})

    def test_deny_and_bad_requests_upload_nothing(self):
        thread, out = self.request(GOOD)
        self.post("/api/answer", {"id": self.pending()["id"], "allow": False})
        thread.join(10)
        self.assertFalse(out["ok"])
        for bad in ({**GOOD, "file": "../../etc/passwd"}, {**GOOD, "file": "nope.mp4"},
                    {**GOOD, "file": "chat-log.md"}, {**GOOD, "privacy": "friends"},
                    {**GOOD, "title": "<b>"}, {**GOOD, "made_for_kids": "no"}):
            thread, out = self.request(bad)
            thread.join(10)
            self.assertFalse(out["ok"], bad)
        self.assertEqual(self.google.calls, [])

    def test_sign_in_checks_state_and_uses_pkce(self):
        hub = YouTube("id", "secret", open_url=self.google)

        def browser(url):
            q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
            self.assertEqual(q["code_challenge_method"], "S256")

            def answer():
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                opener.open(f"{q['redirect_uri']}/?code=stolen&state=wrong").read()
                opener.open(f"{q['redirect_uri']}/?code=real&state={q['state']}").read()
            threading.Thread(target=answer, daemon=True).start()
        hub.sign_in(browser=browser, wait=10)
        sent = parse_qs(self.google.calls[0][2].decode())
        self.assertEqual(sent["code"], ["real"])
        self.assertIn("code_verifier", sent)


for name in [n for n in dir(Base) if n.startswith("test_")]:
    setattr(YouTubeTests, name, None)  # run elsewhere
del Base

if __name__ == "__main__":
    unittest.main()
