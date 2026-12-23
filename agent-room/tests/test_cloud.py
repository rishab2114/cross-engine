import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agentroom import cloud
from tests.test_approvals import ApprovalTests as Base


class CloudUnitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.calls = []

    def launch(self, target, platform="darwin", code=0, brief="Task: x"):
        def fake(argv, **kwargs):
            self.calls.append(argv)
            return subprocess.CompletedProcess(argv, code, "", "no access")
        out = cloud.launch(target, "me/app", brief, self.folder, run=fake, platform=platform)
        return out, next(self.folder.glob("*/start.command"))

    def test_claude_opens_a_terminal_with_an_empty_clone(self):
        out, script = self.launch("claude")
        self.assertIn("Terminal", out)
        self.assertIn("--no-checkout", self.calls[0])
        self.assertEqual(self.calls[-1], ["open", str(script)])
        self.assertIn('claude --cloud "$(cat ', script.read_text())
        self.assertIn("unset ANTHROPIC_API_KEY", script.read_text())

    def test_the_brief_is_data_not_shell(self):
        brief = "Task: $(touch pwned) `touch pwned2` \"; rm -rf x"
        _, script = self.launch("jules", platform="linux", brief=brief)
        fake = self.folder / "jules"
        fake.write_text('#!/bin/sh\nprintf %s "$6" > got.txt\n')
        fake.chmod(0o700)
        subprocess.run(["sh", str(script)], cwd=self.folder, check=True,
                       env={"PATH": f"{self.folder}:/usr/bin:/bin"})
        self.assertEqual((self.folder / "got.txt").read_text(), brief)
        self.assertEqual(list(self.folder.glob("pwned*")), [])

    def test_failures(self):
        with self.assertRaises(RuntimeError):
            self.launch("claude", code=1)
        with self.assertRaises(ValueError):
            cloud.launch("claude", "--upload-pack=x", "t", self.folder)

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
