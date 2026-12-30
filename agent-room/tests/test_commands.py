import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agentroom.agents import ClaudeAgent, CodexAgent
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


class CodexSandboxTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = str(Path(tmp.name).resolve())
        self.agent = CodexAgent(["codex"])

    def test_off_by_default(self):
        cmd = self.agent.command(None, True, self.ws)
        self.assertIn("workspace-write", cmd)
        self.assertNotIn("network", " ".join(cmd))

    def test_profile_closes_home_and_limits_sites(self):
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "el", "GH_TOKEN": "x"}):
            text = " ".join(self.agent.command("sid", True, self.ws, commands=True))
            env = self.agent.environment(self.ws, commands=True)
        self.assertNotIn("--sandbox", text)  # it would replace the profile
        self.assertIn('default_permissions="room"', text)
        self.assertIn("features.network_proxy=true", text)
        self.assertIn(f'"{Path.home()}"="deny"', text)
        self.assertIn('"pypi.org"="allow"', text)
        self.assertIn('"api.elevenlabs.io"="allow"', text)
        self.assertNotIn('"*"', text)
        self.assertEqual(env["ELEVENLABS_API_KEY"], "el")
        self.assertNotIn("GH_TOKEN", env)
        self.assertTrue(env["TMPDIR"].startswith(self.ws))
        self.assertTrue(Path(env["TMPDIR"]).is_dir())

    def test_refuses_the_home_folder(self):
        with self.assertRaises(ValueError):
            self.agent.command(None, True, str(Path.home()), commands=True)


class CommandRoomTests(RoomCase):
    def test_claude_and_chatgpt_get_commands_and_are_told(self):
        self.go(self.room.chat("go", "all", commands=True))
        claude, codex = calls(self.ws)
        self.assertIn("--settings", claude["args"])
        self.assertIn("sandbox", claude["prompt"])
        self.assertIn('default_permissions="room"', codex["args"])
        self.assertIn("sandbox", codex["prompt"])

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
