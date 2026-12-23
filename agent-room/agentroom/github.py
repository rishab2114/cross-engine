"""Clone repositories and open pull requests with the user's GitHub login.

Agents can write inside the shared folder, so git must never trust anything there: the
repository's git data lives outside it, and no hooks or personal git settings are used.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9._-]*")


class GitHubError(Exception):
    pass


class GitHub:
    def __init__(self, workspace: Path, private: Path, author: tuple[str, str],
                 url="https://github.com/{}.git".format, gh=("gh",)):
        self.workspace = Path(workspace).resolve()
        self.private = Path(private).resolve()  # git data: agents must not be able to write here
        if self.private.is_relative_to(self.workspace):
            raise GitHubError("GitHub data cannot be kept inside the shared folder")
        self.private.mkdir(parents=True, exist_ok=True)
        self.author, self.url, self.gh = author, url, list(gh)

    def _paths(self, repo) -> tuple[Path, Path]:
        if not isinstance(repo, str) or not REPO.fullmatch(repo) or repo.endswith(".git"):
            raise GitHubError("give the repository as owner/name")
        return (self.private / f"{repo.replace('/', '__')}.git",
                self.workspace / "repos" / repo.split("/")[1])

    def _run(self, argv, env=None) -> str:
        name, mail = self.author
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_TERMINAL_PROMPT": "0", "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": mail,
               "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": mail, **(env or {})}
        try:
            done = subprocess.run(argv, cwd=self.private, env=env, capture_output=True, text=True,
                                  errors="replace", timeout=300)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise GitHubError(str(exc))
        if done.returncode:
            raise GitHubError((done.stderr or done.stdout).strip()[-500:])
        return done.stdout

    def _git(self, *args, env=None) -> str:
        login = f"!{' '.join(self.gh)} auth git-credential"
        return self._run(["git", "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
                          "-c", "credential.helper=", "-c", f"credential.helper={login}", *args], env)

    def check_new(self, repo) -> None:
        data, folder = self._paths(repo)
        if data.exists() or folder.exists() or folder.is_symlink():
            raise GitHubError(f"already there: repos/{folder.name}")
        if folder.parent.is_symlink():
            raise GitHubError("the repos folder is a link")

    def clone(self, repo) -> str:
        self.check_new(repo)
        data, folder = self._paths(repo)
        folder.parent.mkdir(exist_ok=True)
        self._git("clone", f"--separate-git-dir={data}", "--", self.url(repo), str(folder))
        (folder / ".git").unlink()  # nothing in the shared folder points at the git data
        return f"repos/{folder.name}"

    def prepare(self, repo) -> dict:
        """Freeze the changes into a commit. What is shown is what gets pushed."""
        data, folder = self._paths(repo)
        if not data.is_dir() or not folder.is_dir() or folder.is_symlink():
            raise GitHubError("clone it first")
        for root, dirs, files in os.walk(folder):
            if any(n.lower() == ".git" for n in dirs + files):
                raise GitHubError(f"remove the .git inside {Path(root).relative_to(self.workspace)} first")
        here = (f"--git-dir={data}", f"--work-tree={folder}")
        with tempfile.TemporaryDirectory(dir=self.private) as tmp:
            env = {"GIT_INDEX_FILE": f"{tmp}/index"}
            self._git(*here, "read-tree", "HEAD", env=env)
            self._git(*here, "add", "-A", env=env)
            tree = self._git(*here, "write-tree", env=env).strip()
        show = ("diff", "--no-ext-diff", "--no-textconv", "--no-renames")
        names = self._git(*here, *show, "--name-only", "-z", "HEAD", tree).split("\0")[:-1]
        if not names:
            raise GitHubError("there are no changes")
        if any(n.lower().startswith(".github/") for n in names):
            raise GitHubError("changes under .github/ can run code on GitHub; make those yourself")
        diff = self._git(*here, *show, "HEAD", tree)
        secret = os.environ.get("ELEVENLABS_API_KEY")
        if secret and secret in diff:
            raise GitHubError("the changes contain your ElevenLabs key")
        base = self._git(f"--git-dir={data}", "symbolic-ref", "--short", "HEAD").strip()
        return {"repo": repo, "base": base, "tree": tree, "files": names, "diff": diff}

    def publish(self, change: dict, title: str, body: str) -> str:
        data, _ = self._paths(change["repo"])
        here = f"--git-dir={data}"
        commit = self._git(here, "commit-tree", change["tree"], "-p", "HEAD", "-m", title).strip()
        branch = f"agent-room/{time.strftime('%Y%m%d-%H%M%S')}-{commit[:7]}"
        self._git(here, "push", "origin", f"{commit}:refs/heads/{branch}")
        return self._open(change["repo"], branch, change["base"], title, body)

    def _open(self, repo, branch, base, title, body) -> str:
        return self._run(self.gh + ["pr", "create", "--draft", "--repo", repo, "--head", branch,
                                    "--base", base, "--title", title, "--body", body]).strip()


def connect(workspace: Path, private: Path) -> GitHub:
    """Use the login of the GitHub CLI."""
    probe = subprocess.run(["gh", "api", "user", "--jq", '.login + " " + (.id|tostring)'],
                           capture_output=True, text=True, timeout=30)
    if probe.returncode:
        raise GitHubError("run `gh auth login` first")
    login, ident = probe.stdout.split()
    return GitHub(workspace, private, (login, f"{ident}+{login}@users.noreply.github.com"))
