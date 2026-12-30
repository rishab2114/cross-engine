"""`python3 -m agentroom --check`: try the real tools on this computer and say what works."""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

LOGIN = {"claude": "run `claude` once and sign in", "chatgpt": "run `codex login`",
         "gemini": "run `agy` once and sign in"}


def check(agents: dict, missing: dict, state: Path, out=print) -> int:
    """Return 0 if every installed agent answers and every sandbox runs a command."""
    failures = 0

    def report(ok: bool, what: str, help_text: str = "") -> None:
        nonlocal failures
        failures += not ok
        out(f"  {'OK    ' if ok else 'FAILED'} {what}" + ("" if ok or not help_text else f"\n         {help_text}"))

    state.mkdir(parents=True, exist_ok=True)
    for name, why in missing.items():
        report(False, f"{name} installed", why)
    for name, agent in agents.items():
        with tempfile.TemporaryDirectory(dir=state, prefix="check-") as folder:
            out(f"{agent.label} (this can take a minute)")

            def run(prompt, **extra):
                stop = threading.Event()
                timer = threading.Timer(240, stop.set)
                timer.start()
                try:
                    return agent.run(prompt, None, bool(extra), Path(folder), lambda *a: None, stop, **extra)
                finally:
                    timer.cancel()

            reply = run("Reply with the single word OK.")
            # A used-up plan is not a broken login: the tool's own message says when it resets.
            advice = ("Nothing to fix: wait for your plan to reset." if re.search(
                r"usage limit|rate limit|quota", reply.error or "", re.I) else f"Try: {LOGIN.get(name, '')}")
            report(not reply.error, "answers", f"{(reply.error or '')[:300]}\n         {advice}")
            if reply.error or not agent.runs_commands:
                continue
            reply = run("Run this exact command in your sandbox, then reply DONE: "
                        "python3 -c \"open('proof.txt','w').write('ran')\"", commands=True)
            report((Path(folder) / "proof.txt").is_file(), "runs commands in its sandbox",
                   (reply.error or reply.text or "")[:300])
    out("Extras")
    for tool, args, help_text in (
            ("gh", ["auth", "status"], "for GitHub and cloud tasks: brew install gh, then gh auth login"),
            ("jules", ["version"], "only for Jules: npm install -g @google/jules, then jules login")):
        found = shutil.which(tool)
        ok = bool(found) and subprocess.run([found, *args], capture_output=True, timeout=60).returncode == 0
        out(f"  {'OK    ' if ok else 'not set up'} {tool}" + ("" if ok else f" ({help_text})"))
    out("Everything needed works." if not failures else f"{failures} thing(s) need attention, listed above.")
    return 1 if failures else 0
