import json
import os
import subprocess
import threading
import unittest
from unittest import mock

from agentroom.github import GitHub
from tests.test_approvals import ApprovalTests as Base


def git(*args, cwd):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


class GitHubTests(Base):
    def setUp(self):
        super().setUp()
        self.tmp_root = self.room.workspace.parent
        self.remote, seed = self.tmp_root / "remote.git", self.tmp_root / "seed"
        git("init", "-q", "--bare", "-b", "main", str(self.remote), cwd=self.tmp_root)
        git("init", "-q", "-b", "main", str(seed), cwd=self.tmp_root)
        (seed / "a.txt").write_text("one\n")
        git("add", "-A", cwd=seed)
        git("commit", "-qm", "first", cwd=seed)
        git("push", "-q", str(self.remote), "main", cwd=seed)
        self.opened = []
        hub = GitHub(self.room.workspace, self.tmp_root / "private", ("me", "me@x"),
                     url=lambda repo: str(self.remote))
        hub._open = lambda *args: self.opened.append(args) or "https://example/pr/1"
        self.room.github = hub
        self.folder = self.room.workspace / "repos" / "app"

    def request(self, data):
        out = {}

        def run():
            status, body = self.call("POST", "/api/github", data, {"X-Ask": "ask-secret"})
            out.update(status=status, **json.loads(body))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, out

    def finish(self, data, allow=True, before_click=None):
        thread, out = self.request(data)
        card = self.pending()
        if before_click:
            before_click()
        self.post("/api/answer", {"id": card["id"], "allow": allow})
        thread.join(15)
        return out, card["detail"]

    def refused(self, data):
        thread, out = self.request(data)
        thread.join(15)
        self.assertFalse(out["ok"], out)
        self.assertEqual(self.room.snapshot()["asks"], [])
        return out["why"]

    def branches(self):
        return git("branch", "--list", "agent-room/*", cwd=self.remote).split()

    CLONE = {"action": "clone", "repo": "me/app"}
    PR = {"action": "open_pr", "repo": "me/app", "title": "Change a", "body": "why"}

    def test_clone_only_after_allow(self):
        out, detail = self.finish(self.CLONE, allow=False)
        self.assertIn("me/app", detail)
        self.assertFalse(self.folder.exists())
        out, _ = self.finish(self.CLONE)
        self.assertTrue(out["ok"], out)
        self.assertEqual((self.folder / "a.txt").read_text(), "one\n")
        self.assertFalse((self.folder / ".git").exists())
        self.assertIn("already", self.refused(self.CLONE))

    def test_pushes_exactly_what_was_shown(self):
        self.finish(self.CLONE)
        (self.folder / "a.txt").write_text("two\n")
        out, detail = self.finish(self.PR, before_click=lambda: (self.folder / "a.txt").write_text("sneaky\n"))
        self.assertTrue(out["ok"], out)
        for part in ("me/app", "main", "Change a", "why", "a.txt", "+two"):
            self.assertIn(part, detail)
        (branch,) = self.branches()
        self.assertEqual(git("show", f"{branch}:a.txt", cwd=self.remote), "two\n")
        self.assertEqual(git("show", "main:a.txt", cwd=self.remote), "one\n")
        self.assertEqual(self.opened[0][:3], ("me/app", branch, "main"))

    def test_deny_pushes_nothing(self):
        self.finish(self.CLONE)
        (self.folder / "a.txt").write_text("two\n")
        self.finish(self.PR, allow=False)
        self.assertEqual(self.branches(), [])
        self.assertEqual(self.opened, [])

    def test_refusals(self):
        self.assertIn("owner/name", self.refused({"action": "clone", "repo": "../etc"}))
        self.assertIn("clone", self.refused(self.PR))
        self.finish(self.CLONE)
        self.assertIn("no changes", self.refused(self.PR))
        (self.folder / ".github").mkdir()
        (self.folder / ".github" / "x.yml").write_text("run: evil\n")
        self.assertIn(".github", self.refused(self.PR))
        (self.folder / ".github" / "x.yml").unlink()
        (self.folder / "k.txt").write_text("sk-secret-voice")
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "sk-secret-voice"}):
            self.assertIn("ElevenLabs", self.refused(self.PR))

    def test_planted_git_settings_never_run(self):
        self.finish(self.CLONE)
        marker = self.tmp_root / "ran"
        for nested in (self.folder, self.folder / "sub"):
            (nested / ".git").mkdir(parents=True)
            (nested / ".git" / "config").write_text(f"[core]\n\tfsmonitor = touch {marker}\n")
        self.assertIn(".git", self.refused(self.PR))
        self.assertFalse(marker.exists())


for name in [n for n in dir(Base) if n.startswith("test_")]:
    setattr(GitHubTests, name, None)  # run elsewhere
del Base

if __name__ == "__main__":
    unittest.main()
