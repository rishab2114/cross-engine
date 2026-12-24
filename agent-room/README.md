# Agent room

A local page where you, ChatGPT (through Codex CLI), Claude (through Claude Code) and, if you
want, Gemini (through Antigravity CLI) chat, split up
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

### Gemini (optional)

Google's older `gemini` command no longer accepts personal sign-ins, so the room uses its
replacement, `agy`. On macOS or Linux:

```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
```

```bash
~/.local/bin/agy
```

Sign in with your Google account, then quit. Restart the room.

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

## Adding your files

Drag files or folders anywhere onto the page, or press **Add files** / **Add folder** on the right.
They are **copied** into `uploads/` in the shared folder; your originals are not touched.
Hidden files (such as `.env` and `.git`), `node_modules`, `venv` and `__pycache__` are left out.
Limits per drop: 500 files, 25 MB each, 200 MB in total.

## Letting Claude do the work

Tick **Run commands (Claude, ChatGPT)**. Both can then run programs, install Python packages in the
shared folder and render files, without asking each time. Gemini runs none. (Without the box,
"Allow file changes" still lets ChatGPT run commands, with no internet.)

Their commands run in each tool's own sandbox (macOS; on Linux, Claude needs `bubblewrap` and `socat`):

- They write only inside the shared folder. Your home folder is otherwise closed to them.
- They reach only PyPI and Hugging Face. Add more with `--allow-domain example.com`.
- They cannot install system software. Install tools such as `ffmpeg` yourself.
- **ElevenLabs:** run `export ELEVENLABS_API_KEY="..."` in Terminal before starting the room. They
  can then use it, which spends your credits. Use a key with a credit limit.

**Risk:** a hidden instruction in a file or download could make an agent run something you did not ask
for. The sandbox limits the damage; it does not remove the risk. Check new scripts before you run
them yourself outside the room.

## Check your setup

```bash
python3 -m agentroom --check
```

It asks each agent a one-word question and has Claude and ChatGPT run a harmless command in their
sandboxes, then says what works, what does not and how to fix it. It uses a little of your plans.

Gemini's tool has no switch for its web search, so **Gemini can search the web without asking**.

## Web and Gmail

Tick **Web, email, GitHub, YouTube (asks first)**. Claude can then search the web, open pages and use your Gmail
connector. Before **each** use, a card shows exactly what it wants to do; press **Allow** or **Deny**.
Read the card: an email or web page can contain instructions meant to trick an agent.

- Gmail reading and drafts need `--connectors` when you start the room. It loads **every** claude.ai
  connector, which can fail with "Prompt is too long" if you have many.
- Your Gmail must be connected on claude.ai, and Claude Code signed in with your claude.ai account.
  **Not yet tried with a real Gmail account.** Expect drafts rather than sending.
- Using another connector is refused.
- Anything Claude repeats from an email goes into the chat, which the other agents' companies receive.

### Sending email

Claude can send plain-text email from your Gmail, after you press **Allow** on a card showing the
recipients and the whole message. No attachments or bcc.

1. Turn on 2-Step Verification on your Google account, then create an **app password** at
   <https://myaccount.google.com/apppasswords>.
2. Start the room with your address and paste the app password when asked:
   `python3 -m agentroom --email you@gmail.com`
3. Tick **Web, email, GitHub, YouTube (asks first)**.

The password is kept in memory only. To stop for good, delete the app password in your Google account.
**Sending through Gmail has not been tried with a real account.**

### GitHub

1. Install the GitHub CLI and sign in once: `brew install gh`, then `gh auth login`.
2. Start the room with `python3 -m agentroom --github` and tick **Web, email, GitHub, YouTube (asks first)**.
3. Ask, for example: `@claude clone yourname/yourrepo and fix the typo in the README`.

Claude asks to copy the repository into `repos/` in the shared folder; the agents edit it there; Claude
then asks to open a **draft pull request**, showing the full change. Exactly what you see is pushed, to a
new branch. Nothing is merged. Changes under `.github/` are refused. Your login stays with the room.
**Not yet tried against the real GitHub.**

### YouTube

1. In [Google Cloud Console](https://console.cloud.google.com/): make a project, enable **YouTube Data API v3**,
   set up the consent screen with yourself as a test user, and create an OAuth client of type **Desktop app**.
   Download its JSON file.
2. Start with `python3 -m agentroom --youtube ~/Downloads/client_secret_XXXX.json` and sign in in the browser.
3. Tick **Web, email, GitHub, YouTube** and ask, for example: `@claude upload outputs/claude/short.mp4 as private`.

The card shows the file, title, visibility and the made-for-kids and synthetic-media answers. Nothing is
saved to disk, so you sign in again after each restart. Google may keep uploads from unverified projects
private. **Not yet tried with a real channel.**

## Your Claude app as a team member

The room can act as a shared task board for the Claude desktop app, so that Claude works in its own
chat, with its own memory and tools.

1. Once: `python3 -m agentroom.board --install`, then quit the Claude app (Cmd+Q) and open it again.
2. Start the room, discuss, and press **Plan**. Do not press Approve for the tasks the app should do.
3. In the Claude app, type: `Read the Agent Room and do the Claude tasks.`
4. Results appear in the room and in `outputs/claude/`. Press **Approve** to run the remaining tasks.

For Claude Code instead: `claude mcp add --scope user agent-room -- python3 "$PWD/agentroom/board.py"`.

**Care:** your Claude app has more power than the room's agents, and it reads what they wrote. Read its
permission requests, and do not allow sending, sharing or deleting "always". What it posts is seen by the
other agents' companies. **Not yet tried with the real desktop app.**

## Send to cloud

Open **Send to cloud** above the message box, pick an agent, give the GitHub repository, type the task in
the message box and press the button. The cloud agent gets the task plus `about-me.md`, the plan and the
recent discussion. A card shows **all of it** before anything is sent.

- **Claude Code cloud:** needs `gh` signed in and Claude Code signed in with your claude.ai account.
- **Jules:** once, `npm install -g @google/jules` then `jules login`, and connect the repository at jules.google.
- **ChatGPT:** the room cannot start it. It saves the brief in `shared/` for you to paste.

This does not copy the memory inside your chat apps. To bring that over, ask each app to "write down what
you know about me and how I like to work" and paste the answers into `about-me.md`.
On a Mac a Terminal window opens to start the task, because `claude --cloud` needs one; elsewhere the
room shows the command to run. **Neither cloud launch has been tried for real.**

## Telling them how you work

Write it in `agent-room/about-me.md`. Every agent reads it with each message. It stays on your Mac
(git ignores it), but its text goes to the companies whose agents you use.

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
| `outputs/claude/`, `outputs/chatgpt/`, `outputs/gemini/` | each agent's work |
| `chat-log.md`, `tasks.md` | written by the room |

To start a fresh conversation, delete `agent-room/.state/`. Files in the workspace stay.

## What the agents can do

- **Claude** reads and writes files in the workspace only. It cannot run commands and has none of
  your connectors.
- **ChatGPT** runs inside Codex's sandbox. It can run commands, without network access, and writes
  only in the workspace when file changes are allowed. **It can read files elsewhere on your
  computer**, and what it reads goes to OpenAI.
- Claude and ChatGPT ignore your personal settings for these tools.
- **Gemini** is told to run no commands, use no connectors or web, and write only in the workspace
  when allowed. These are permission rules in `agy`, not a hard sandbox, and they are **untested
  with a signed-in account**. Your own `agy` allow rules can widen what it reads or writes.
- Keeping to their own output folder is an instruction to them, not something enforced.
- Every turn uses your Claude and ChatGPT plan limits.

## Not yet tested

Real ChatGPT replies from this build environment (the real Codex program was run against a fake
model server), any real Gemini reply (`agy` 1.6.3 accepted the options, but was not signed in),
macOS and Windows.

## Tests

```bash
python -m unittest
```
