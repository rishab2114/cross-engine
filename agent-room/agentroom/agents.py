"""Run one turn of a command-line agent and translate its JSON lines into events."""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

# Sites that sandboxed commands may reach: Python packages and model downloads.
DOMAINS = ["pypi.org", "files.pythonhosted.org", "huggingface.co", "*.huggingface.co", "*.hf.co"]
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL", re.IGNORECASE)


@dataclass
class Result:
    text: str = ""
    session: str | None = None
    error: str | None = None


def parse_claude(event: dict) -> list[tuple[str, str]]:
    kind = event.get("type")
    if kind == "system" and event.get("subtype") == "init":
        return [("session", event.get("session_id", ""))]
    if kind == "stream_event":
        inner = event.get("event") or {}
        delta = inner.get("delta") or {}
        if inner.get("type") == "content_block_delta" and delta.get("type") == "text_delta":
            return [("text", delta.get("text", ""))]
        return []
    if kind == "assistant":
        out = []
        for block in (event.get("message") or {}).get("content") or []:
            if block.get("type") == "tool_use":
                args = block.get("input") or {}
                target = args.get("command") or args.get("file_path") or args.get("pattern") or ""
                out.append(("activity", f"{block.get('name')} {target}".strip()))
        return out
    if kind == "result" and event.get("is_error"):
        errors = event.get("errors") or []
        return [("error", event.get("result") or "; ".join(map(str, errors)) or event.get("subtype", "error"))]
    return []


def parse_codex(event: dict) -> list[tuple[str, str]]:
    kind = event.get("type")
    item = event.get("item") or {}
    if kind == "thread.started":
        return [("session", event.get("thread_id", ""))]
    if kind == "turn.failed":
        return [("error", (event.get("error") or {}).get("message", "turn failed"))]
    if kind == "error":
        return [("warning", event.get("message", "error"))]
    if kind == "item.started" and item.get("type") == "command_execution":
        return [("activity", f"$ {item.get('command', '')}")]
    if kind == "item.completed":
        if item.get("type") == "agent_message":
            return [("text", item.get("text", ""))]
        if item.get("type") == "file_change":
            return [("activity", f"changed {c.get('path')}") for c in item.get("changes") or []]
    return []


def parse_gemini(event: dict) -> list[tuple[str, str]]:
    """Antigravity CLI (`agy`) stream-json."""
    kind = event.get("event")
    if kind == "init":
        return [("session", event.get("conversation_id", ""))]
    if kind == "step_update":
        step = event.get("step_update") or {}
        if step.get("step_type") == "agent_response" and step.get("text_delta"):
            return [("text", step["text_delta"])]
        if step.get("step_type") == "tool" and step.get("state") != "DONE":
            return [("activity", step.get("tool_name") or "using a tool")]
    if kind == "result":
        result = event.get("result") or {}
        out = [("session", result["conversation_id"])] if result.get("conversation_id") else []
        if result.get("status") != "SUCCESS":
            return out + [("error", result.get("error") or result.get("status") or "failed")]
        return out + [("final", result.get("response") or "")]
    return []


def _kill(proc: subprocess.Popen) -> None:
    """Kill the agent and anything it started."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        pass


class Agent:
    name = ""
    label = ""
    joiner = ""  # put between separate text events
    parse = staticmethod(lambda event: [])
    key_variables: tuple[str, ...] = ()  # would override the signed-in subscription
    use_api_key = False

    def __init__(self, exe: list[str], model: str | None = None):
        self.exe, self.model = list(exe), model

    def command(self, session: str | None, write: bool, cwd: str) -> list[str]:
        raise NotImplementedError

    def stdin(self, prompt: str) -> str:
        return prompt

    runs_commands = False
    uses_web = False
    extra_domains: tuple[str, ...] = ()

    def domains(self) -> list[str]:
        voice = ["api.elevenlabs.io"] if os.environ.get("ELEVENLABS_API_KEY") else []
        return DOMAINS + voice + list(self.extra_domains)

    def closed_folder(self, cwd: str) -> Path:
        folder = Path(cwd).resolve()
        if Path.home().resolve().is_relative_to(folder):
            raise ValueError("commands are not allowed when the shared folder contains your home folder")
        return folder

    def environment(self, cwd: str, commands: bool = False) -> dict[str, str]:
        env = dict(os.environ)
        if not self.use_api_key:
            for name in self.key_variables:
                env.pop(name, None)
        if commands:
            # Commands can read variables, so pass on no secrets except the voice key.
            for name in list(env):
                if (SECRET_NAME.search(name) and name != "ELEVENLABS_API_KEY"
                        and not name.startswith(("ANTHROPIC_", "CLAUDE_"))):
                    del env[name]
            cache = Path(cwd) / ".cache"  # the home folder is closed to commands
            (cache / "tmp").mkdir(parents=True, exist_ok=True)
            env.update(PIP_CACHE_DIR=f"{cache}/pip", HF_HOME=f"{cache}/huggingface",
                       XDG_CACHE_HOME=str(cache), TMPDIR=f"{cache}/tmp",
                       BASH_DEFAULT_TIMEOUT_MS="600000", BASH_MAX_TIMEOUT_MS="3600000")
        return env

    def run(self, prompt, session, write, cwd, emit, cancel: threading.Event, commands=False,
            web=None) -> Result:
        result = Result(session=session)
        warning = ""
        errors_file = tempfile.TemporaryFile()  # a pipe could fill up and stall the agent
        try:
            extra = {"commands": True} if commands and self.runs_commands else {}
            more = dict(extra, web=web) if web and self.uses_web else extra
            argv = self.command(session, write, str(cwd), **more)
            proc = subprocess.Popen(
                argv, cwd=cwd, env=self.environment(str(cwd), bool(extra)), stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=errors_file, start_new_session=os.name != "nt")
        except (OSError, ValueError) as exc:
            errors_file.close()
            result.error = f"could not start {self.label}: {exc}"
            return result
        done = threading.Event()

        def watch():
            while not done.wait(0.1):
                if cancel.is_set():
                    _kill(proc)
                    return

        def feed():
            try:
                proc.stdin.write(self.stdin(prompt).encode("utf-8"))
                proc.stdin.close()
            except OSError:
                pass

        threading.Thread(target=watch, daemon=True).start()
        threading.Thread(target=feed, daemon=True).start()
        try:
            for raw in proc.stdout:
                try:
                    event = json.loads(raw.decode("utf-8", "replace"))
                    found = self.parse(event)
                except (ValueError, AttributeError):
                    continue
                for kind, value in found:
                    if kind == "session":
                        result.session = value or result.session
                    elif kind == "error":
                        result.error = value
                    elif kind == "warning":
                        warning = value
                    elif kind == "final":
                        result.text = value or result.text  # the complete answer
                    else:
                        if kind == "text":
                            if result.text:
                                value = self.joiner + value
                            result.text += value
                        emit(kind, value)
            code = proc.wait()
            if cancel.is_set():
                result.error = "stopped"
            elif code != 0 and not result.error:
                errors_file.seek(0)
                tail = errors_file.read().decode("utf-8", "replace").strip()[-600:]
                result.error = tail or warning or f"exit code {code}"
        finally:
            done.set()
            if proc.poll() is None:
                _kill(proc)
            proc.stdout.close()
            errors_file.close()
        return result


class ClaudeAgent(Agent):
    name, label = "claude", "Claude"
    key_variables = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
    parse = staticmethod(parse_claude)
    runs_commands = True
    uses_web = True
    can_send = False
    can_github = False
    can_youtube = False
    connectors = False  # claude.ai connectors can be large enough to overflow the prompt

    def sandbox(self, cwd: str) -> dict:
        folder = Path(cwd).resolve()
        if Path.home().resolve().is_relative_to(folder):
            raise ValueError("commands are not allowed when the shared folder contains your home folder")
        # Nothing can leave the sandbox, so commands need no approval (there is no one to ask).
        return {"sandbox": {
            "enabled": True, "failIfUnavailable": True, "autoAllowBashIfSandboxed": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {"denyRead": ["~/"], "allowRead": [str(folder)]},
            "network": {"allowedDomains": self.domains(), "strictAllowlist": True},
            "credentials": {"envVars": [{"name": n, "mode": "deny"} for n in
                            ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN")]},
        }}

    def command(self, session, write, cwd, commands=False, web=None):
        write = write or commands
        tools = "Read,Glob,Grep,Write,Edit" if write else "Read,Glob,Grep"
        if commands:
            tools += ",Bash"
        if web:
            tools += ",WebSearch,WebFetch,ToolSearch"
        cmd = self.exe + [
            "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
            "--restricted", "--disable-slash-commands",
            "--permission-mode", "acceptEdits" if write else ("manual" if web else "dontAsk"), "--tools", tools]
        settings, rules = {}, {}
        if commands:
            settings = self.sandbox(cwd)
            rules["allow"] = ["Bash"]  # nothing can leave the sandbox, and there is no one else to ask
        if web:
            url, secret = web
            rules["ask"] = ["WebFetch", "WebSearch"]  # includes sites Claude would otherwise open freely
            server = {"command": sys.executable, "args": [str(Path(__file__).with_name("approve.py"))],
                      "env": {"ROOM_ASK_URL": url, "ROOM_ASK_SECRET": secret}}
            if self.can_send:  # the room itself asks before sending, showing the whole message
                server["env"]["ROOM_CAN_SEND"] = "1"
                rules["allow"] = [*rules.get("allow", []), "mcp__room__send_email"]
            if self.can_github:  # the room asks before each of these too
                server["env"]["ROOM_CAN_GITHUB"] = "1"
                rules["allow"] = [*rules.get("allow", []), "mcp__room__github_clone",
                                  "mcp__room__github_open_pr"]
            if self.can_youtube:
                server["env"]["ROOM_CAN_YOUTUBE"] = "1"
                rules["allow"] = [*rules.get("allow", []), "mcp__room__youtube_upload"]
            cmd += ["--mcp-config", json.dumps({"mcpServers": {"room": server}}),
                    "--permission-prompt-tool", "mcp__room__approve"]
        if not (web and self.connectors):
            cmd.append("--strict-mcp-config")  # nothing but the room's own tools
        if rules:
            settings["permissions"] = rules
        if settings:
            cmd += ["--settings", json.dumps(settings)]
        if self.model:
            cmd += ["--model", self.model]
        if session:
            cmd += ["--resume", session]
        return cmd


def _toml(value) -> str:
    """An inline TOML value for Codex's -c option."""
    if isinstance(value, dict):
        return "{" + ",".join(f"{json.dumps(k)}={_toml(v)}" for k, v in value.items()) + "}"
    return json.dumps(value)


class CodexAgent(Agent):
    name, label, joiner = "chatgpt", "ChatGPT", "\n\n"
    key_variables = ("OPENAI_API_KEY", "CODEX_API_KEY")
    parse = staticmethod(parse_codex)
    runs_commands = True

    def profile(self, cwd: str) -> list[str]:
        """Permissions for running commands with a few sites reachable and the home folder closed."""
        folder, home = self.closed_folder(cwd), Path.home()
        files = {":root": "read", str(home): "deny", ":workspace_roots": {".": "write"}}
        if Path("/Volumes").is_dir():
            files["/Volumes"] = "deny"  # other disks on a Mac
        program = shutil.which(self.exe[0])
        if program:  # Codex must stay able to read itself if it was installed under the home folder
            parts = Path(program).resolve().parts
            if "node_modules" in parts and Path(program).resolve().is_relative_to(home.resolve()):
                files[str(Path(*parts[:parts.index("node_modules") + 1]))] = "read"
        network = {"enabled": True, "mode": "full", "domains": {d: "allow" for d in self.domains()}}
        settings = ['default_permissions="room"', "features.network_proxy=true",
                    f"permissions.room.filesystem={_toml(files)}",
                    f"permissions.room.network={_toml(network)}",
                    "shell_environment_policy.ignore_default_excludes=true"]  # secrets are removed already
        return [part for setting in settings for part in ("-c", setting)]

    def command(self, session, write, cwd, commands=False):
        cmd = self.exe + ["exec", "--json", "--skip-git-repo-check", "--ignore-user-config", "-C", cwd]
        if commands:
            cmd += self.profile(cwd)  # --sandbox would override the profile
        else:
            cmd += ["--sandbox", "workspace-write" if write else "read-only",
                    "-c", "sandbox_workspace_write.exclude_slash_tmp=true",
                    "-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true"]
        if self.model:
            cmd += ["--model", self.model]
        if session:
            cmd += ["resume", session]
        return cmd + ["-"]


class GeminiAgent(Agent):
    name, label = "gemini", "Gemini"
    parse = staticmethod(parse_gemini)
    key_variables = ("AGY_ADC_AUTH",)  # would bill a Google Cloud project

    def stdin(self, prompt):
        return json.dumps({"event": "user", "message": {"content": prompt}}) + "\n"

    def command(self, session, write, cwd):
        # Deny rules beat allow rules. Writes outside the workspace would need an
        # approval, which cannot be given in this mode, so they are refused.
        deny = ["command(*)", "unsandboxed(*)", "mcp(*)", "read_url(*)", "execute_url(*)"]
        if not write:
            deny.append("write_file(*)")
        settings = {"toolPermission": "request-review", "permissions": {"deny": deny}}
        cmd = self.exe + [
            "--input-format", "stream-json", "--output-format", "stream-json",
            "--mode", "accept-edits" if write else "plan", "--sandbox", "--no-server",
            "--add-dir", cwd, "--disable-slash-commands", "--settings", json.dumps(settings)]
        if self.model:
            cmd += ["--model", self.model]
        if session:
            cmd += ["--conversation", session]
        return cmd
