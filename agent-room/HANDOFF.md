# Handoff: Agent Room

Background for the agents in the room. Written 23 December 2026 by the Claude session that built it.
It describes that date; check the code if something seems off.

## What this is

A local web page where the user chats with Claude, ChatGPT and Gemini and has them split up work
in a shared folder. It lives in `agent-room/` inside the `cross-engine` repository. The user runs
it on a Mac, in Safari. See `agent-room/README.md` for how to run it.

The rest of the repository is a separate research project. This file does not summarise it: read
its `README.md`, `PROPOSAL.md` and `AGENT_DISCUSSION.md`.

## What the user asked for, in order

1. A local chat where ChatGPT and agents talk, divide work and save outputs in a common folder.
2. A striking, animated "Jarvis / Ultron" look, with Enter to send.
3. Voice.
4. Gemini.
5. Drag and drop for files and folders.

## Decisions

- **Command-line tools, not API keys:** `claude`, `codex` and `agy` (Antigravity CLI). The user
  has a Claude Pro plan. API key variables are hidden from the tools unless `--use-api-keys`.
- **Python standard library only.** One page, no outside fonts, scripts or images.
- **Local only:** listens on 127.0.0.1, with a new secret token in the link at each start.
- **Agents are restricted:** no connectors, except that Claude can use web and Gmail when the user
  ticks that box, approving each use (Gmail never yet tried). With
  `--email ADDRESS` Claude can also send mail through Gmail SMTP after an Allow (never tried for real);
  `--github` adds approved clone and draft pull request through `gh` (never tried against GitHub);
  "Send to cloud" hands a task plus context to `claude --cloud` or Jules (never launched for real);
  `--youtube CLIENT.json` uploads after Allow (never tried with a real channel); `--check` tests a setup;
  on the user's Mac it passed for Claude (with its sandbox), Gemini and `gh`; ChatGPT was over its usage limit; file changes only when the user ticks the box.
  Claude and ChatGPT run commands with limited network access when the user ticks "Run commands",
  inside their sandboxes (never yet tried on a Mac). Gemini runs none.
- **Looks** are named Guardian, Rogue and Light. The art is original, not Marvel's.

## Code

| File | Job |
|---|---|
| `agentroom/agents.py` | runs each tool and reads its output |
| `agentroom/room.py` | turns, plans, tasks, shared folder, uploads |
| `agentroom/server.py` | local web server |
| `agentroom/static/index.html` | the whole page |
| `tests/` | run with `python3 -m unittest` from `agent-room/` |

Work is on branch `claude/eloquent-mccarthy-yo2lm8`
(draft pull request: https://github.com/rishab2114/cross-engine/pull/2).

## Open or unproven

- **Mic button on the user's Mac:** failed with "Cannot use the microphone". Safari already allows
  the page; turning on macOS Dictation was suggested. No result reported yet.
- **Gemini:** never replied for real in testing, and it is not confirmed that the user's Google
  plan works with `agy`. Its limits are permission rules, not a sandbox.
- **ChatGPT:** real replies were not checked by the builder.
- **Drag and drop:** tested in Chromium, not Safari.
- **Not built:** joining existing sessions, a usage-limit display, a fast/careful switch, a list
  of past chats, a model picker.
