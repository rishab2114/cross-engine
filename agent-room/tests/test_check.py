import tempfile
import unittest
from pathlib import Path

from agentroom.agents import Result
from agentroom.check import check


class FakeAgent:
    label, runs_commands = "Claude", True

    def __init__(self, error=None, writes=True):
        self.error, self.writes = error, writes

    def run(self, prompt, session, write, cwd, emit, cancel, commands=False):
        if commands and self.writes:
            (cwd / "proof.txt").write_text("ran")
        return Result(text="OK", error=self.error)


class CheckTests(unittest.TestCase):
    def run_check(self, agent, missing=()):
        lines = []
        with tempfile.TemporaryDirectory() as tmp:
            code = check({"claude": agent}, dict(missing), Path(tmp), out=lines.append)
        return code, "\n".join(lines)

    def test_all_good(self):
        code, text = self.run_check(FakeAgent())
        self.assertEqual(code, 0, text)

    def test_reports_login_sandbox_and_missing(self):
        code, text = self.run_check(FakeAgent(error="not signed in"))
        self.assertEqual(code, 1)
        self.assertIn("run `claude` once", text)
        limit = self.run_check(FakeAgent(error="You've hit your usage limit."))[1]
        self.assertIn("wait for your plan", limit)
        self.assertNotIn("sign in", limit)
        self.assertIn("runs commands", self.run_check(FakeAgent(writes=False))[1])
        self.assertEqual(self.run_check(FakeAgent(), [("gemini", "not installed")])[0], 1)
