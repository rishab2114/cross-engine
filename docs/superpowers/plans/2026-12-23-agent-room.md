# Agent room implementation plan

**Goal:** a local page where the owner, ChatGPT (Codex CLI) and Claude (Claude Code) chat, plan and do tasks in one folder.
**Spec:** `docs/superpowers/specs/2026-12-23-agent-room-design.md`
**Architecture:** `agents.py` (run one CLI turn) -> `room.py` (turn order, plan, tasks, files) -> `server.py` (HTTP + SSE) -> `static/index.html`.
**Constraints:** Python 3.10+ standard library only; everything under `agent-room/`; tests use `unittest`.
**Execution:** native, inline.

## Review focus (each has a test)
1. A CLI is missing, not signed in, or exits non-zero: shown in chat, room stays usable.
2. Stop pressed mid-turn: process tree dies, remaining tasks do not start.
3. The plan reply has no valid JSON or names an unknown owner: nothing to approve, nothing runs.
4. Another website or host calls the local server: refused.
5. A path or symlink points outside the workspace: not read, not written through.

## Task 1: `agents.py`
- [ ] `parse_claude(dict) -> list[tuple[str,str]]`, `parse_codex(dict)`; kinds `session|text|activity|error|warning`. Fixtures copy the real formats.
- [ ] `Agent(name, exe)` with `command(session, write, cwd) -> list[str]` and `run(prompt, session, write, cwd, emit, cancel: threading.Event) -> Result(text, session, error)`.
- [ ] Tests against `tests/fake_cli.py`; verify fail, implement, verify pass, commit.

## Task 2: `room.py`
- [ ] `Room(workspace, state_path, agents)`: `chat(text, to, rounds, write)`, `plan(goal)`, `approve(tasks)`, `stop()`, `snapshot()`, `subscribe()`, `read_file(rel)`, `list_files()`, `wait()`.
- [ ] `parse_plan(text, owners) -> list[dict] | None`.
- [ ] Tests, fail, implement, pass, commit.

## Task 3: server, page, launcher, README
- [ ] `make_server(room, token, port) -> ThreadingHTTPServer`; `python -m agentroom [--workspace] [--port]`.
- [ ] Tests for token, Host check, round trip; fail, implement, pass, commit.

## Task 4: end-to-end verification
- [ ] Real Claude Code turn through the app; real Codex binary against a local mock model server (no sign-in here); browser screenshot.
