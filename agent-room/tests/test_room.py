import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from agentroom.room import Room, parse_plan
from tests.helpers import calls, fake_agents

PLAN = json.dumps({"tasks": [{"title": "Write intro", "owner": "claude", "detail": "short"},
                             {"title": "Test it", "owner": "chatgpt", "detail": ""}]})


class ParsePlanTests(unittest.TestCase):
    def test_takes_last_valid_block(self):
        other = json.dumps({"tasks": [{"title": "old", "owner": "claude"}]})
        text = f"```json\n{other}\n```\nbetter:\n```json\n{PLAN}\n```"
        self.assertEqual([t["owner"] for t in parse_plan(text)], ["claude", "chatgpt"])

    def test_rejects_bad_plans(self):
        for text in ("no json here", "```json\n{broken\n```", '{"tasks": []}', '{"tasks": "x"}',
                     '{"tasks": [{"title": "t", "owner": "gemini"}]}',
                     '{"tasks": [{"title": "", "owner": "claude"}]}', "[1, 2]"):
            self.assertIsNone(parse_plan(text), text)


class RoomCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Path(self.tmp.name) / "workspace"
        self.state = Path(self.tmp.name) / "state.json"
        self.room = self.make()

    def make(self):
        return Room(self.ws, self.state, fake_agents())

    def go(self, started):
        self.assertTrue(started)
        self.assertTrue(self.room.wait(20))

    def texts(self, who=None):
        return [m["text"] for m in self.room.snapshot()["messages"] if who in (None, m["who"])]


class RoomTests(RoomCase):
    def test_creates_folders(self):
        for rel in ("shared", "outputs/claude", "outputs/chatgpt"):
            self.assertTrue((self.ws / rel).is_dir(), rel)

    def test_everyone_takes_turns_and_sees_each_other(self):
        self.go(self.room.chat("hi both", "all", rounds=1, write=False))
        first, second = calls(self.ws)
        self.assertEqual((first["kind"], second["kind"]), ("claude", "codex"))
        self.assertIn("claude says hello", second["prompt"])
        self.assertIn("read-only", second["args"])
        log = (self.ws / "chat-log.md").read_text()
        self.assertIn("hi both", log)
        self.assertIn("codex says hello", log)

    def test_resumes_session_and_sends_only_new_messages(self):
        self.go(self.room.chat("first-message", "claude"))
        self.go(self.room.chat("second-message", "claude"))
        later = calls(self.ws)[1]
        self.assertIn("claude-session-1", later["args"])
        self.assertIn("second-message", later["prompt"])
        self.assertNotIn("first-message", later["prompt"])
        self.room = self.make()  # restart
        self.assertIn("@Claude first-message", self.texts("user"))
        self.go(self.room.chat("third", "claude"))
        self.assertIn("claude-session-1", calls(self.ws)[2]["args"])

    def test_lost_session_starts_a_new_one(self):
        for who in ("claude", "chatgpt"):
            self.go(self.room.chat("remember-me", who))
            (self.ws / "lose_session").touch()
            self.go(self.room.chat("two", who))
            self.go(self.room.chat("three", who))
            (self.ws / "lose_session").unlink()
            last = calls(self.ws)[-1]
            self.assertFalse({"resume", "--resume"} & set(last["args"]), who)
            self.assertIn("remember-me", last["prompt"])  # history is sent again
            self.assertTrue(self.texts(who))

    def test_rounds_are_capped(self):
        self.go(self.room.chat("debate", "all", rounds=99))
        self.assertEqual(len(calls(self.ws)), 8)

    def test_failure_is_shown_and_room_stays_usable(self):
        self.go(self.room.chat("FAIL_ONLY_CLAUDE", "claude"))
        self.assertIn("Not logged in", self.texts("system")[-1])
        self.go(self.room.chat("again", "chatgpt"))
        self.assertIn("codex says hello", self.texts("chatgpt"))

    def test_busy_room_refuses_and_stop_works(self):
        self.assertTrue(self.room.chat("HANG", "all"))
        time.sleep(0.5)
        self.assertFalse(self.room.chat("more", "all"))
        self.room.stop()
        self.assertTrue(self.room.wait(10))
        self.assertEqual(len(calls(self.ws)), 1)  # ChatGPT's turn never started
        self.assertFalse(self.room.snapshot()["busy"])

    def plan(self, plan_text):
        self.go(self.room.plan(f"goal PLAN_FOR_CLAUDE:{plan_text}END_PLAN"))

    def test_plan_waits_for_approval(self):
        self.plan(f"```json\n{PLAN}\n```")
        snap = self.room.snapshot()
        self.assertEqual([t["status"] for t in snap["tasks"]], ["proposed", "proposed"])
        self.assertEqual(len(calls(self.ws)), 2)
        self.assertTrue(all("workspace-write" not in c["args"] and "acceptEdits" not in c["args"]
                            for c in calls(self.ws)))
        self.go(self.room.approve(snap["tasks"]))
        work = calls(self.ws)[2:]
        self.assertIn("acceptEdits", work[0]["args"])
        self.assertIn("workspace-write", work[1]["args"])
        self.assertEqual([t["status"] for t in self.room.snapshot()["tasks"]], ["done", "done"])
        self.assertIn("Write intro", (self.ws / "tasks.md").read_text())

    def test_invalid_plan_runs_nothing(self):
        self.plan("I would rather just chat")
        self.assertEqual(self.room.snapshot()["tasks"], [])
        self.assertFalse(self.room.approve([]))
        self.assertFalse(self.room.approve([{"title": "x", "owner": "gemini"}]))

    def test_approve_needs_a_proposed_plan(self):
        self.assertFalse(self.room.approve([{"title": "x", "owner": "claude"}]))

    def test_failed_task_stops_the_rest(self):
        self.plan(f"```json\n{PLAN}\n```")
        tasks = self.room.snapshot()["tasks"]
        tasks[0]["detail"] = "FAIL_NOW"
        self.go(self.room.approve(tasks))
        self.assertEqual([t["status"] for t in self.room.snapshot()["tasks"]], ["failed", "skipped"])

    def test_files_stay_inside_workspace(self):
        secret = Path(self.tmp.name) / "secret.txt"
        secret.write_text("TOP")
        (self.ws / "shared" / "ok.txt").write_text("fine")
        os.symlink(secret, self.ws / "shared" / "link.txt")
        self.assertEqual(self.room.read_file("shared/ok.txt"), "fine")
        for rel in ("../secret.txt", str(secret), "shared/link.txt", "shared"):
            self.assertIsNone(self.room.read_file(rel), rel)
        self.assertNotIn("shared/link.txt", self.room.list_files())

    def test_log_does_not_write_through_a_symlink(self):
        victim = Path(self.tmp.name) / "victim.txt"
        victim.write_text("keep")
        (self.ws / "chat-log.md").unlink(missing_ok=True)
        os.symlink(victim, self.ws / "chat-log.md")
        self.go(self.room.chat("hi", "claude"))
        self.assertEqual(victim.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
