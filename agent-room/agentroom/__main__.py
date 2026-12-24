"""python -m agentroom"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import os
import secrets
import shutil
import smtplib
import subprocess
import subprocess
import webbrowser
from pathlib import Path

from .github import GitHubError, connect as connect_github
from .board import write_link
from .check import check
from .youtube import YouTubeError, connect as connect_youtube
from .mail import Mailer
from .agents import ClaudeAgent, CodexAgent, GeminiAgent
from .room import Room
from .server import make_server

ROOT = Path(__file__).resolve().parent.parent


def _output(cmd) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                              encoding="utf-8", errors="replace").stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def connect_email(address):
    """Ask for the app password here, so it is never in a file, a variable or a command line."""
    mailer = Mailer(address, getpass.getpass(f"Google app password for {address} (stays hidden): "))
    try:
        mailer.check()
    except (OSError, smtplib.SMTPException) as exc:
        print(f"warning: email sending is off, Gmail did not accept the sign-in: {exc}")
        return None
    print(f"Email sending is on for {address}. Each email needs your Allow.")
    return mailer


def find_agents(claude_model=None, codex_model=None, gemini_model=None):
    agents, missing = {}, {}
    claude = shutil.which("claude")
    if not claude:
        missing["claude"] = "`claude` is not installed: npm install -g @anthropic-ai/claude-code"
    elif "--restricted" not in _output([claude, "--help"]):
        missing["claude"] = "this `claude` is too old (no --restricted flag): run `claude update`"
    else:
        agents["claude"] = ClaudeAgent([claude], claude_model)
    codex = shutil.which("codex")
    if not codex:
        missing["chatgpt"] = "`codex` is not installed: npm install -g @openai/codex, then `codex login`"
    else:
        agents["chatgpt"] = CodexAgent([codex], codex_model)
    # Google's installer puts agy here without always adding it to PATH.
    agy = shutil.which("agy") or shutil.which("agy", path=str(Path.home() / ".local" / "bin"))
    if not agy:
        missing["gemini"] = "`agy` (Antigravity CLI) is not installed: see the README"
    else:
        agents["gemini"] = GeminiAgent([agy], gemini_model)
    return agents, missing


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="agentroom", description="Chat and work with Claude, ChatGPT and Gemini locally.")
    parser.add_argument("--workspace", type=Path, default=ROOT / "workspace", help="shared folder")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--claude-model")
    parser.add_argument("--codex-model")
    parser.add_argument("--gemini-model")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--use-api-keys", action="store_true",
                        help="bill API keys from your environment instead of your subscriptions")
    parser.add_argument("--allow-domain", action="append", default=[], metavar="HOST",
                        help="another website Claude's sandboxed commands may reach")
    parser.add_argument("--email", metavar="ADDRESS",
                        help="let Claude send from this Gmail address (asks for an app password)")
    parser.add_argument("--github", action="store_true",
                        help="let Claude clone repositories and open pull requests (uses your `gh` login)")
    parser.add_argument("--connectors", action="store_true",
                        help="also load your claude.ai connectors (Gmail); many connectors overflow Claude")
    parser.add_argument("--youtube", type=Path, metavar="CLIENT.json",
                        help="let Claude upload videos (your Google 'Desktop app' client file)")
    parser.add_argument("--check", action="store_true",
                        help="test each agent and sandbox on this computer, then stop")
    args = parser.parse_args(argv)

    agents, missing = find_agents(args.claude_model, args.codex_model, args.gemini_model)
    for name, why in missing.items():
        print(f"warning: {name} unavailable: {why}")
    if not agents:
        raise SystemExit("No agent is available.")
    for agent in agents.values():
        agent.use_api_key = args.use_api_keys
        if agent.uses_web:
            agent.connectors = args.connectors
        if agent.runs_commands:
            agent.extra_domains = tuple(args.allow_domain)
        found = [name for name in agent.key_variables if os.environ.get(name)]
        if found:
            verb = "Using" if args.use_api_keys else "Ignoring"
            print(f"{verb} {', '.join(found)} for {agent.label}.")
    if args.check:
        raise SystemExit(check(agents, missing, ROOT / ".state"))
    workspace = args.workspace.resolve()
    # Kept outside the workspace so that agents cannot edit it.
    state = ROOT / ".state" / f"{hashlib.sha1(str(workspace).encode()).hexdigest()[:12]}.json"
    room = Room(workspace, state, agents, missing, about=ROOT / "about-me.md")
    if args.github:
        try:
            room.github = connect_github(room.workspace, room.state_path.parent / "github")
            print("GitHub is on. Each clone and pull request needs your Allow.")
        except (GitHubError, OSError, subprocess.SubprocessError) as exc:
            print(f"warning: GitHub is off: {exc}")
        for agent in agents.values():
            agent.can_github = bool(room.github) and agent.uses_web
    if args.youtube:
        try:
            room.youtube = connect_youtube(args.youtube)
            print("YouTube is on. Each upload needs your Allow.")
        except YouTubeError as exc:
            print(f"warning: YouTube is off: {exc}")
        for agent in agents.values():
            agent.can_youtube = bool(room.youtube) and agent.uses_web
    if args.email:
        room.mailer = connect_email(args.email)
        for agent in agents.values():
            agent.can_send = bool(room.mailer) and agent.uses_web
    token = secrets.token_urlsafe(24)
    server = make_server(room, token, args.port)
    room.board_token = secrets.token_urlsafe(24)
    write_link(f"http://127.0.0.1:{server.server_address[1]}/api/board", room.board_token)
    url = f"http://127.0.0.1:{server.server_address[1]}/?t={token}"
    print(f"Shared folder: {workspace}\nOpen: {url}\nCtrl+C to quit.", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        room.stop()
        room.wait(10)
        server.server_close()


if __name__ == "__main__":
    main()
