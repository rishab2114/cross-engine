import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agentroom.agents import ClaudeAgent
from tests.helpers import calls
from tests.test_room import RoomCase


def settings(cmd):
    return json.loads(cmd[cmd.index("--settings") + 1])


class CommandSettingsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = str(Path(tmp.name).resolve())
        self.agent = ClaudeAgent(["claude"])

    def test_off_by_default(self):
        for write in (False, True):
            cmd = self.agent.command(None, write, self.ws)
            self.assertNotIn("--settings", cmd)
            self.assertNotIn("Bash", cmd[cmd.index("--tools") + 1])

    def test_sandbox_is_strict(self):
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": ""}):
            cmd = self.agent.command(None, True, self.ws, commands=True)
        self.assertIn("Bash", cmd[cmd.index("--tools") + 1].split(","))
        self.assertIn("--restricted", cmd)
        box = settings(cmd)["sandbox"]
        self.assertEqual(settings(cmd)["permissions"], {"allow": ["Bash"]})
        self.assertTrue(box["enabled"] and box["failIfUnavailable"] and box["autoAllowBashIfSandboxed"])
        self.assertFalse(box["allowUnsandboxedCommands"])
        self.assertEqual(box["filesystem"]["denyRead"], ["~/"])
        self.assertIn(self.ws, box["filesystem"]["allowRead"])
        self.assertTrue(box["network"]["strictAllowlist"])
        self.assertIn("pypi.org", box["network"]["allowedDomains"])
        self.assertNotIn("api.elevenlabs.io", box["network"]["allowedDomains"])

    def test_elevenlabs_only_with_its_key_and_other_secrets_removed(self):
        fake = {"ELEVENLABS_API_KEY": "el", "GH_TOKEN": "x", "AWS_SECRET_ACCESS_KEY": "y", "DB_PASSWORD": "z"}
        with mock.patch.dict(os.environ, fake):
            box = settings(self.agent.command(None, True, self.ws, commands=True))["sandbox"]
            env = self.agent.environment(self.ws, commands=True)
        self.assertIn("api.elevenlabs.io", box["network"]["allowedDomains"])
        self.assertEqual(env["ELEVENLABS_API_KEY"], "el")
        self.assertFalse({"GH_TOKEN", "AWS_SECRET_ACCESS_KEY", "DB_PASSWORD"} & set(env))
        self.assertTrue(env["PIP_CACHE_DIR"].startswith(self.ws))

    def test_refuses_a_shared_folder_that_is_the_home_folder(self):
        for folder in (Path.home(), Path.home().parent):
            with self.assertRaises(ValueError):
                self.agent.command(None, True, str(folder), commands=True)


class CommandRoomTests(RoomCase):
    def test_only_claude_gets_commands_and_it_is_told(self):
        self.go(self.room.chat("go", "all", commands=True))
        claude, codex = calls(self.ws)
        self.assertIn("--settings", claude["args"])
        self.assertIn("sandbox", claude["prompt"])
        self.assertNotIn("--settings", codex["args"])
        self.assertIn("workspace-write", codex["args"])  # commands imply file changes

    def test_tasks_can_run_commands(self):
        task = {"title": "render", "owner": "claude", "detail": "", "status": "proposed"}
        self.room.data["tasks"] = [task]
        self.go(self.room.approve([dict(task)], commands=True))
        self.assertIn("--settings", calls(self.ws)[-1]["args"])


if __name__ == "__main__":
    unittest.main()


class AboutMeTests(RoomCase):
    def test_every_agent_gets_it_and_it_is_outside_the_shared_folder(self):
        self.room.about.write_text("I like short answers.", encoding="utf-8")
        self.assertFalse(self.room.about.resolve().is_relative_to(self.room.workspace))
        self.go(self.room.chat("hi", "all"))
        for call in calls(self.ws):
            self.assertIn("I like short answers.", call["prompt"])
