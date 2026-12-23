import os
import tempfile
import threading
import time
import unittest
from unittest import mock

from agentroom.agents import parse_claude, parse_codex
from tests.helpers import calls, fake_agents


class ParserTests(unittest.TestCase):
    def test_claude_events(self):
        self.assertEqual(parse_claude({"type": "system", "subtype": "init", "session_id": "s"}), [("session", "s")])
        delta = {"type": "stream_event", "event": {"type": "content_block_delta",
                 "delta": {"type": "text_delta", "text": "hi"}}}
        self.assertEqual(parse_claude(delta), [("text", "hi")])
        tool = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Write", "input": {"file_path": "a.txt"}}]}}
        self.assertEqual(parse_claude(tool), [("activity", "Write a.txt")])
        bad = {"type": "result", "is_error": True, "result": "limit reached"}
        self.assertEqual(parse_claude(bad), [("error", "limit reached")])

    def test_codex_events(self):
        self.assertEqual(parse_codex({"type": "thread.started", "thread_id": "t"}), [("session", "t")])
        msg = {"type": "item.completed", "item": {"type": "agent_message", "text": "yo"}}
        self.assertEqual(parse_codex(msg), [("text", "yo")])
        files = {"type": "item.completed", "item": {"type": "file_change", "changes": [{"path": "b.md"}]}}
        self.assertEqual(parse_codex(files), [("activity", "changed b.md")])
        self.assertEqual(parse_codex({"type": "turn.failed", "error": {"message": "boom"}}), [("error", "boom")])
        # Codex also reports retries as "error"; only turn.failed or a bad exit is fatal.
        self.assertEqual(parse_codex({"type": "error", "message": "retrying"}), [("warning", "retrying")])


class CommandTests(unittest.TestCase):
    def test_claude_is_restricted_to_file_tools(self):
        agent = fake_agents()["claude"]
        talk = agent.command(None, False, "/ws")
        self.assertIn("--restricted", talk)
        self.assertIn("--strict-mcp-config", talk)
        self.assertEqual(talk[talk.index("--tools") + 1], "Read,Glob,Grep")
        work = agent.command("abc", True, "/ws")
        self.assertEqual(work[work.index("--tools") + 1], "Read,Glob,Grep,Write,Edit")
        self.assertEqual(work[work.index("--resume") + 1], "abc")

    def test_codex_sandbox_and_resume(self):
        agent = fake_agents()["chatgpt"]
        talk = agent.command(None, False, "/ws")
        self.assertEqual(talk[talk.index("--sandbox") + 1], "read-only")
        self.assertIn("--ignore-user-config", talk)
        work = agent.command("abc", True, "/ws")
        self.assertEqual(work[work.index("--sandbox") + 1], "workspace-write")
        self.assertEqual(work[-3:], ["resume", "abc", "-"])
        self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", work)
        # Codex leaves the temp folders writable unless told otherwise.
        self.assertIn("sandbox_workspace_write.exclude_slash_tmp=true", work)
        self.assertIn("sandbox_workspace_write.exclude_tmpdir_env_var=true", work)


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_agent(self, name, prompt, cancel=None):
        seen = []
        result = fake_agents()[name].run(prompt, None, False, self.tmp.name,
                                         lambda k, v: seen.append((k, v)), cancel or threading.Event())
        return result, seen

    def test_streams_text_and_returns_session(self):
        result, seen = self.run_agent("claude", "hello ünïcode")
        self.assertEqual((result.text, result.session, result.error), ("claude says hello", "claude-session-1", None))
        self.assertGreater(len([k for k, _ in seen if k == "text"]), 1)
        self.assertEqual(calls(self.tmp.name)[0]["prompt"], "hello ünïcode")

    def test_api_keys_are_hidden_so_the_subscription_is_used(self):
        keys = {"ANTHROPIC_API_KEY": "a", "ANTHROPIC_AUTH_TOKEN": "b", "OPENAI_API_KEY": "c", "CODEX_API_KEY": "d"}
        with mock.patch.dict(os.environ, keys):
            self.assertEqual(self.run_agent("claude", "SHOW_KEYS")[0].text, "keys:CODEX_API_KEY,OPENAI_API_KEY")
            self.assertEqual(self.run_agent("chatgpt", "SHOW_KEYS")[0].text,
                             "keys:ANTHROPIC_API_KEY,ANTHROPIC_AUTH_TOKEN")
            agent = fake_agents()["claude"]
            agent.use_api_key = True
            result = agent.run("SHOW_KEYS", None, False, self.tmp.name, lambda *a: None, threading.Event())
            self.assertIn("ANTHROPIC_API_KEY", result.text)
            self.assertEqual(os.environ["ANTHROPIC_API_KEY"], "a")  # our own environment is untouched

    def test_non_zero_exit_reports_stderr(self):
        result, _ = self.run_agent("chatgpt", "FAIL_NOW")
        self.assertIn("Not logged in", result.error)

    def test_missing_program(self):
        from agentroom.agents import CodexAgent
        result = CodexAgent(["no-such-program-xyz"]).run("x", None, False, self.tmp.name,
                                                         lambda *a: None, threading.Event())
        self.assertIn("could not start", result.error)

    def test_cancel_kills_the_process(self):
        cancel = threading.Event()
        threading.Timer(0.5, cancel.set).start()
        start = time.time()
        result, _ = self.run_agent("claude", "HANG", cancel)
        self.assertLess(time.time() - start, 10)
        self.assertEqual(result.error, "stopped")


if __name__ == "__main__":
    unittest.main()
