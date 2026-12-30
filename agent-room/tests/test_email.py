import json
import smtplib
import threading
import unittest
from unittest import mock

from agentroom import mail
from agentroom.agents import ClaudeAgent
from tests.test_approvals import ApprovalTests as Base

GOOD = {"to": ["friend@example.com"], "subject": "Hello", "body": "Hi there.\nBye."}


class EmailTests(Base):
    def setUp(self):
        super().setUp()
        self.sent = []
        self.room.mailer = mail.Mailer("me@gmail.com", "pw", send=self.sent.append)

    def request(self, data, secret="ask-secret"):
        out = {}

        def run():
            status, body = self.call("POST", "/api/send", data, {"X-Ask": secret})
            out.update(status=status, **json.loads(body))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, out

    def test_sends_exactly_what_was_shown_only_after_allow(self):
        thread, out = self.request(GOOD)
        card = self.pending()
        for part in ("me@gmail.com", "friend@example.com", "Hello", "Hi there.\nBye."):
            self.assertIn(part, card["detail"])
        self.assertEqual(self.sent, [])
        self.post("/api/answer", {"id": card["id"], "allow": True})
        thread.join(5)
        self.assertTrue(out["sent"])
        message = self.sent[0]
        self.assertEqual((message["From"], message["To"], message["Subject"]),
                         ("me@gmail.com", "friend@example.com", "Hello"))
        self.assertEqual(message.get_content().strip(), "Hi there.\nBye.")

    def test_deny_and_stop_send_nothing(self):
        for act in (lambda i: self.post("/api/answer", {"id": i, "allow": False}), lambda i: self.room.stop()):
            thread, out = self.request(GOOD)
            act(self.pending()["id"])
            thread.join(5)
            self.assertFalse(out["sent"])
        self.assertEqual(self.sent, [])

    def test_bad_requests_never_reach_the_card(self):
        for bad in ({**GOOD, "to": []}, {**GOOD, "to": "a@b.com"}, {**GOOD, "to": ["not an address"]},
                    {**GOOD, "to": ["a@b.com\nBcc: x@y.com"]}, {**GOOD, "subject": "a\r\nBcc: x@y.com"},
                    {**GOOD, "bcc": ["x@y.com"]}, {**GOOD, "body": "x" * 30000}, {**GOOD, "to": ["а@b.com"]}):
            thread, out = self.request(bad)
            thread.join(5)
            self.assertFalse(out["sent"], bad)
        self.assertEqual(self.room.snapshot()["asks"], [])
        self.assertEqual(self.sent, [])

    def test_needs_the_secret_and_the_setup(self):
        thread, out = self.request(GOOD, secret="nope")
        thread.join(5)
        self.assertEqual(out["status"], 403)
        self.room.mailer = None
        thread, out = self.request(GOOD)
        thread.join(5)
        self.assertFalse(out["sent"])

    def test_the_approval_path_cannot_send(self):
        thread, out = self.ask(tool="mcp__room__send_email", data=GOOD)
        thread.join(5)
        self.assertFalse(out["body"]["allow"])

    def test_a_failed_send_is_reported(self):
        def fail(message):
            raise smtplib.SMTPException("refused")
        self.room.mailer = mail.Mailer("me@gmail.com", "pw", send=fail)
        thread, out = self.request(GOOD)
        self.post("/api/answer", {"id": self.pending()["id"], "allow": True})
        thread.join(5)
        self.assertFalse(out["sent"])
        self.assertIn("refused", out["why"])

    def test_tool_offered_only_when_email_is_set_up(self):
        agent = ClaudeAgent(["claude"])
        web = ("http://127.0.0.1:1/api/ask", "s")
        for can_send in (False, True):
            agent.can_send = can_send
            cmd = agent.command(None, False, "/tmp/ws", web=web)
            settings = json.loads(cmd[cmd.index("--settings") + 1])
            self.assertEqual("mcp__room__send_email" in settings["permissions"].get("allow", []), can_send)


class SmtpTests(unittest.TestCase):
    def test_uses_gmail_over_tls(self):
        with mock.patch("smtplib.SMTP_SSL") as smtp:
            mail.Mailer("me@gmail.com", "abcd efgh").deliver({"to": ["a@b.com"], "subject": "s", "body": "b"})
        self.assertEqual(smtp.call_args.args, ("smtp.gmail.com", 465))
        self.assertTrue(smtp.call_args.kwargs["context"].check_hostname)
        inner = smtp.return_value.__enter__.return_value
        inner.login.assert_called_once_with("me@gmail.com", "abcdefgh")


for name in [n for n in dir(Base) if n.startswith("test_")]:
    setattr(EmailTests, name, None)  # run elsewhere
del Base

if __name__ == "__main__":
    unittest.main()
