# Agent room

A local page where you, ChatGPT (through Codex CLI) and Claude (through Claude Code) chat, split up
a goal, do the tasks, and keep the results in one folder.

## Set up (once)

You need Python 3.9+ and Node.js.

```bash
npm install -g @openai/codex @anthropic-ai/claude-code
```

```bash
codex login
```

Choose "Sign in with ChatGPT". For Claude, run `claude` once and sign in.

## Run

From this `agent-room/` folder:

```bash
python -m agentroom
```

It opens your browser. If it doesn't, use the link it prints (the link holds a one-time key).
On macOS or Linux the command may be `python3`. Ctrl+C quits.

**Billing:** the room uses your signed-in Claude and ChatGPT plans. It hides `ANTHROPIC_API_KEY`,
`ANTHROPIC_AUTH_TOKEN`, `OPENAI_API_KEY` and `CODEX_API_KEY` from the agents; `--use-api-keys`
keeps them. If Claude says "Credit balance is too low", it is signed in with API billing: run
`claude`, type `/logout`, then sign in again with your Claude subscription account.

Options: `--workspace PATH`, `--port N`, `--claude-model NAME`, `--codex-model NAME`, `--no-browser`.

## Use

- **Enter** sends, **Shift+Enter** adds a line. Type `@` to pick who gets a message.
- Pick a look bottom left: **Guardian** (cyan), **Rogue** (red) or **Light**.
- **Send**: talk to both agents or one. They reply in turn and see each other's messages.
  Set Rounds (up to 4) to let them discuss. Tick "allow file changes" to let them edit files.
- **Plan**: type a goal and press Plan. Claude proposes tasks, ChatGPT reviews them. Edit the
  list, then **Approve and start**. Nothing runs before you approve. Tasks run one at a time.
- **Stop**: ends the current turn and any remaining tasks.

## Voice

- **Mic button**: speak, then pause. The message sends itself, unless "Allow file changes" is
  ticked; then it waits for you to check it and press Enter.
- **Read replies aloud**: each agent gets its own voice, from your computer.
- Voice typing uses your browser's speech service, which **may send the audio to the browser
  maker** (Google for Chrome, Apple for Safari). Some browsers, such as Brave, do not offer it.

## The shared folder

`workspace/` (not committed to git):

| Path | Contents |
|---|---|
| `shared/` | files for everyone |
| `outputs/claude/`, `outputs/chatgpt/` | each agent's work |
| `chat-log.md`, `tasks.md` | written by the room |

To start a fresh conversation, delete `agent-room/.state/`. Files in the workspace stay.

## What the agents can do

- **Claude** reads and writes files in the workspace only. It cannot run commands and has none of
  your connectors.
- **ChatGPT** runs inside Codex's sandbox. It can run commands, without network access, and writes
  only in the workspace when file changes are allowed. **It can read files elsewhere on your
  computer**, and what it reads goes to OpenAI.
- Both ignore your personal settings for these tools.
- Keeping to their own output folder is an instruction to them, not something enforced.
- Every turn uses your Claude and ChatGPT plan limits.

## Not yet tested

Real ChatGPT replies (no sign-in was available where this was built; the real Codex program was run
against a fake model server), macOS and Windows.

## Tests

```bash
python -m unittest
```
