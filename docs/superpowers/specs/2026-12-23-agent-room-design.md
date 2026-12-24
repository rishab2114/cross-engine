# Agent room: design

Approved in chat on 23 December 2026 ("Build with Codex CLI").

## Intent
One local browser page where the owner, ChatGPT (through Codex CLI) and Claude (through Claude
Code) talk live, split a goal into tasks, do them, and leave the results in one shared folder.
Purpose (assumed): stop copying messages between the two by hand.

## Goals
- Group chat; address one agent or both; live updates; a stop button.
- "Plan": Claude proposes a split, ChatGPT may revise it, **nothing runs until the owner approves**.
- `workspace/shared/`, `workspace/outputs/claude/`, `workspace/outputs/chatgpt/`,
  `workspace/chat-log.md`, `workspace/tasks.md`.
- Each agent keeps its own session between turns.
- Agents take turns, never run at the same time. Discussion rounds are capped.

## Non-goals
Driving the ChatGPT website; attaching an already-running cloud session; remote or multi-user
access; parallel agents.

## Approaches
1. **Local Python server that runs the two command-line tools (chosen).** No dependencies, uses
   existing logins. Depends on each tool's JSON output format.
2. Call the two model APIs directly. Finer control, but separate billing and no agent tools.
3. Agents poll shared files with no server. Very simple, but no live chat or stop control.

## Constraints and calls
- Python 3.10+ standard library only. Lives in `agent-room/`, apart from the research code.
- Binds to 127.0.0.1. Every API call needs a per-start random token; Host header is checked.
- Claude runs `--restricted`: file tools only, inside the workspace, no commands, no connectors.
- ChatGPT runs in Codex's sandbox: read-only when talking, workspace-write when doing a task,
  user config ignored (so no MCP servers).
- "Own output folder" is an instruction to the agents, not an enforced boundary.
- Claude text streams as it is typed. Codex JSON output only gives whole messages.
- Codex cannot be signed in from the build container, so its side is tested with a stand-in.
