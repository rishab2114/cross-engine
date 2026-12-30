import json
import sys
import threading
import unittest

from agentroom.agents import GeminiAgent, parse_gemini
from agentroom.room import Room, parse_plan
from tests.helpers import FAKE, calls, fake_agents
from tests.test_room import RoomCase


def three():
    return {**fake_agents(), "gemini": GeminiAgent([sys.executable, FAKE, "agy"])}


class ParserTests(unittest.TestCase):
    def test_events(self):
        self.assertEqual(parse_gemini({"event": "init", "conversation_id": "c", "init": {}}), [("session", "c")])
        delta = {"event": "step_update", "step_update": {"step_type": "agent_response", "text_delta": "hi"}}
        self.assertEqual(parse_gemini(delta), [("text", "hi")])
        typed = {"event": "step_update", "step_update": {"step_type": "user_input", "text_delta": "mine"}}
        self.assertEqual(parse_gemini(typed), [])
        tool = {"event": "step_update", "step_update": {"step_type": "tool", "state": "ACTIVE",
                "tool_name": "write_file", "tool_info": {"name": "write_file"}}}
        self.assertEqual(parse_gemini(tool), [("activity", "write_file")])
        bad = {"event": "result", "result": {"status": "ERROR", "error": "no quota"}}
        self.assertEqual(parse_gemini(bad), [("error", "no quota")])


class CommandTests(unittest.TestCase):
    def test_no_commands_or_connectors_and_writes_only_when_allowed(self):
        agent = three()["gemini"]
        for write, mode in ((False, "plan"), (True, "accept-edits")):
            cmd = agent.command(None, write, "/ws")
            self.assertEqual(cmd[cmd.index("--mode") + 1], mode)
            self.assertNotIn("--dangerously-skip-permissions", cmd)
            settings = json.loads(cmd[cmd.index("--settings") + 1])
            deny = settings["permissions"]["deny"]
            for rule in ("command(*)", "unsandboxed(*)", "mcp(*)", "read_url(*)", "execute_url(*)"):
                self.assertIn(rule, deny)
            self.assertEqual("write_file(*)" in deny, not write)
            self.assertEqual(settings["toolPermission"], "request-review")
        cmd = agent.command("abc", False, "/ws")
        self.assertEqual(cmd[cmd.index("--conversation") + 1], "abc")
        self.assertEqual(json.loads(agent.stdin("h\u00e9 \n there"))["message"]["content"], "h\u00e9 \n there")


class ThreeAgentRoomTests(RoomCase):
    def make(self):
        return Room(self.ws, self.state, three())

    def test_all_three_take_turns(self):
        self.go(self.room.chat("hi", "all"))
        self.assertEqual([c["kind"] for c in calls(self.ws)], ["claude", "codex", "agy"])
        last = calls(self.ws)[-1]["prompt"]
        self.assertIn("claude says hello", last)
        self.assertIn("codex says hello", last)
        self.assertIn("Claude and ChatGPT", last)
        self.assertEqual(self.texts("gemini"), ["agy says hello"])
        self.assertTrue((self.ws / "outputs" / "gemini").is_dir())

    def test_two_of_three(self):
        self.go(self.room.chat("psst", "chatgpt,gemini"))
        self.assertEqual([c["kind"] for c in calls(self.ws)], ["codex", "agy"])
        self.assertIn("@ChatGPT @Gemini psst", self.texts("user"))
        self.assertFalse(self.room.chat("x", "nobody"))

    def test_final_answer_wins_if_streaming_missed_some(self):
        self.go(self.room.chat("SHORT_DELTAS", "gemini"))
        self.assertEqual(self.texts("gemini"), ["agy says hello"])

    def test_lost_conversation_starts_a_new_one(self):
        self.go(self.room.chat("one", "gemini"))
        (self.ws / "lose_session").touch()
        self.go(self.room.chat("two", "gemini"))
        self.go(self.room.chat("three", "gemini"))
        self.assertNotIn("--conversation", calls(self.ws)[-1]["args"])

    def test_gemini_can_own_a_task(self):
        plan = json.dumps({"tasks": [{"title": "Look it up", "owner": "gemini"}]})
        self.assertEqual(parse_plan(plan)[0]["owner"], "gemini")
        self.go(self.room.plan(f"PLAN_FOR_CLAUDE:```json\n{plan}\n```END_PLAN"))
        self.assertEqual(len(calls(self.ws)), 3)
        self.go(self.room.approve(self.room.snapshot()["tasks"]))
        self.assertEqual(calls(self.ws)[-1]["kind"], "agy")
        self.assertEqual(self.room.snapshot()["tasks"][0]["status"], "done")


if __name__ == "__main__":
    unittest.main()
