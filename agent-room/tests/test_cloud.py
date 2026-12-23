import os
import subprocess
import unittest
from unittest import mock

from agentroom import cloud
from tests.test_approvals import ApprovalTests as Base


class CloudUnitTests(unittest.TestCase):
    def run_launch(self, target, code=0):
        calls = []

        def fake(argv, **kwargs):
            calls.append((argv, kwargs))
            return subprocess.CompletedProcess(argv, code, "https://example/session", "")
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k"}):
            out = cloud.launch(target, "me/app", "Task: x", run=fake)
        return out, calls

    def test_claude_gets_an_unchecked_out_clone_and_no_api_key(self):
        out, calls = self.run_launch("claude")
        self.assertIn("example/session", out)
        self.assertIn("--no-checkout", calls[0][0])
        self.assertEqual(calls[1][0], ["claude", "--cloud", "Task: x"])
        self.assertNotIn("ANTHROPIC_API_KEY", calls[1][1]["env"])

    def test_jules_and_failures(self):
        _, calls = self.run_launch("jules")
        self.assertEqual(calls[0][0][:5], ["jules", "remote", "new", "--repo", "me/app"])
        with self.assertRaises(RuntimeError):
            self.run_launch("jules", code=1)
        with self.assertRaises(ValueError):
            cloud.launch("claude", "--upload-pack=x", "t")

    def test_brief_keeps_the_task_and_newest_talk(self):
        messages = [{"who": "user", "text": f"m{i} " + "x" * 1400} for i in range(30)]
        brief = cloud.build_brief("fix it", "I like Hindi", [], messages, {"user": "User"})
        self.assertTrue(brief.startswith("Task: fix it"))
        self.assertIn("I like Hindi", brief)
        self.assertIn("m29 ", brief)
        self.assertNotIn("m0 ", brief)
        self.assertLessEqual(len(brief), cloud.MAX_BRIEF + 200)


class CloudRoomTests(Base):
    def send(self, allow, **body):
        body = {"target": "claude", "repo": "me/app", "task": "fix it", **body}
        with mock.patch.object(cloud, "launch", return_value="started") as launch:
            status, _ = self.post("/api/handoff", body)
            if status == 200 and allow is not None:
                card = self.pending()
                self.assertIn("Task: fix it", card["detail"])
                self.post("/api/answer", {"id": card["id"], "allow": allow})
            self.assertTrue(self.room.wait(10))
        return status, launch

    def test_only_after_allow(self):
        _, launch = self.send(False)
        launch.assert_not_called()
        _, launch = self.send(True)
        self.assertEqual(launch.call_args.args[:2], ("claude", "me/app"))
        self.assertIn("started", self.room.snapshot()["messages"][-1]["text"])

    def test_chatgpt_is_only_a_file_and_bad_input_is_refused(self):
        status, launch = self.send(None, target="chatgpt", repo="")
        self.assertEqual(status, 200)
        launch.assert_not_called()
        files = [f for f in self.room.list_files() if f.startswith("shared/handoff-")]
        self.assertIn("Task: fix it", self.room.read_file(files[0]))
        for bad in ({"task": " "}, {"repo": "nope"}, {"target": "x"}):
            self.assertEqual(self.send(None, **bad)[0], 409, bad)


for name in [n for n in dir(Base) if n.startswith("test_")]:
    setattr(CloudRoomTests, name, None)  # run elsewhere
del Base

if __name__ == "__main__":
    unittest.main()
