"""Run one turn of a command-line agent and translate its JSON lines into events."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
import threading
from dataclasses import dataclass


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
                target = args.get("file_path") or args.get("pattern") or ""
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

    def run(self, prompt, session, write, cwd, emit, cancel: threading.Event) -> Result:
        result = Result(session=session)
        warning = ""
        errors_file = tempfile.TemporaryFile()  # a pipe could fill up and stall the agent
        env = dict(os.environ)
        if not self.use_api_key:
            for name in self.key_variables:
                env.pop(name, None)
        try:
            proc = subprocess.Popen(
                self.command(session, write, str(cwd)), cwd=cwd, env=env, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=errors_file, start_new_session=os.name != "nt")
        except OSError as exc:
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

    def command(self, session, write, cwd):
        tools = "Read,Glob,Grep,Write,Edit" if write else "Read,Glob,Grep"
        cmd = self.exe + [
            "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
            "--restricted", "--strict-mcp-config", "--disable-slash-commands",
            "--permission-mode", "acceptEdits" if write else "dontAsk", "--tools", tools]
        if self.model:
            cmd += ["--model", self.model]
        if session:
            cmd += ["--resume", session]
        return cmd


class CodexAgent(Agent):
    name, label, joiner = "chatgpt", "ChatGPT", "\n\n"
    key_variables = ("OPENAI_API_KEY", "CODEX_API_KEY")
    parse = staticmethod(parse_codex)

    def command(self, session, write, cwd):
        cmd = self.exe + [
            "exec", "--json", "--skip-git-repo-check", "--ignore-user-config",
            "--sandbox", "workspace-write" if write else "read-only", "-C", cwd,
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
