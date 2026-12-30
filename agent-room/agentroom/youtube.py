"""Upload a video to the user's YouTube channel. Sign-in is kept in memory only."""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import shutil
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
SCOPE = "https://www.googleapis.com/auth/youtube.upload"
FIELDS = {"file", "title", "description", "privacy", "made_for_kids", "altered_or_synthetic"}


class YouTubeError(Exception):
    pass


def problem(video) -> str | None:
    if not isinstance(video, dict) or set(video) - FIELDS:
        return "only file, title, description, privacy, made_for_kids and altered_or_synthetic are supported"
    title, description = video.get("title"), video.get("description", "")
    if not isinstance(title, str) or not title.strip() or len(title) > 100 or len(title.splitlines()) > 1:
        return "title must be one line of 1 to 100 characters"
    if not isinstance(description, str) or len(description) > 5000 or set("<>") & set(title + description):
        return "description must be at most 5000 characters, and neither may contain < or >"
    if video.get("privacy") not in ("private", "unlisted", "public"):
        return "privacy must be private, unlisted or public"
    if type(video.get("made_for_kids")) is not bool or type(video.get("altered_or_synthetic")) is not bool:
        return "say true or false for made_for_kids and altered_or_synthetic"
    if not isinstance(video.get("file"), str):
        return "give the video file's path inside the shared folder"
    return None


class YouTube:
    def __init__(self, client_id: str, client_secret: str, open_url=urllib.request.urlopen):
        self.client_id, self._secret, self._open = client_id, client_secret, open_url
        self._tokens: dict = {}

    def _token_request(self, fields: dict) -> None:
        data = urlencode({"client_id": self.client_id, "client_secret": self._secret, **fields}).encode()
        try:
            with self._open(urllib.request.Request(TOKEN_URL, data=data), timeout=60) as response:
                got = json.load(response)
            self._tokens = {**self._tokens, **got, "until": time.time() + int(got["expires_in"]) - 60}
        except (OSError, ValueError, KeyError) as exc:
            raise YouTubeError(f"Google sign-in failed: {exc}")

    def sign_in(self, browser=webbrowser.open, wait=300) -> None:
        """Google's desktop sign-in: your browser returns a code to this computer only."""
        state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        got = {}

        class Back(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                query = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
                if query.get("state") == state and "code" in query:
                    got["code"] = query["code"]
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Done. You can close this tab." if got else b"Not accepted.")

        with HTTPServer(("127.0.0.1", 0), Back) as server:
            back = f"http://127.0.0.1:{server.server_address[1]}"
            url = AUTH_URL + "?" + urlencode({
                "client_id": self.client_id, "redirect_uri": back, "response_type": "code", "scope": SCOPE,
                "state": state, "code_challenge": challenge, "code_challenge_method": "S256",
                "access_type": "offline", "prompt": "consent"})
            print(f"Sign in to YouTube in your browser. If it did not open, visit:\n{url}", flush=True)
            browser(url)
            end = time.time() + wait
            while not got and time.time() < end:
                server.timeout = max(0.1, end - time.time())
                server.handle_request()
        if not got:
            raise YouTubeError("no sign-in arrived")
        self._token_request({"grant_type": "authorization_code", "code": got["code"],
                             "code_verifier": verifier, "redirect_uri": back})

    def upload(self, path: Path, video: dict) -> str:
        if time.time() >= self._tokens.get("until", 0):
            self._token_request({"grant_type": "refresh_token",
                                 "refresh_token": self._tokens.get("refresh_token", "")})
        auth = {"Authorization": f"Bearer {self._tokens['access_token']}"}
        size = path.stat().st_size
        body = {"snippet": {"title": video["title"], "description": video.get("description", "")},
                "status": {"privacyStatus": video["privacy"],
                           "selfDeclaredMadeForKids": video["made_for_kids"],
                           "containsSyntheticMedia": video["altered_or_synthetic"]}}
        try:
            start = urllib.request.Request(UPLOAD_URL, data=json.dumps(body).encode(), method="POST", headers={
                **auth, "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/*"})
            with self._open(start, timeout=60) as response:
                session = response.headers["Location"]
            if not session or not session.startswith("https://"):
                raise YouTubeError("YouTube did not give an upload address")
            with open(path, "rb") as f:
                put = urllib.request.Request(session, data=f, method="PUT", headers={
                    **auth, "Content-Length": str(size), "Content-Type": "video/*"})
                with self._open(put, timeout=3600) as response:
                    done = json.load(response)
            return f"https://youtu.be/{done['id']} ({done.get('status', {}).get('privacyStatus', 'unknown')})"
        except urllib.error.HTTPError as exc:
            raise YouTubeError(f"YouTube refused it ({exc.code}): {exc.read()[:500].decode('utf-8', 'replace')}")
        except (OSError, ValueError, KeyError) as exc:
            raise YouTubeError(f"upload failed: {exc}")


def freeze(source: Path, folder: Path) -> Path:
    """Copy the video out of the shared folder, so what was approved is what gets uploaded."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{secrets.token_hex(8)}{source.suffix}"
    shutil.copyfile(source, target)
    return target


def connect(client_file: Path) -> YouTube:
    try:
        client = json.loads(client_file.read_text(encoding="utf-8"))["installed"]
        hub = YouTube(client["client_id"], client["client_secret"])
    except (OSError, ValueError, KeyError, TypeError):
        raise YouTubeError("that is not a Google 'Desktop app' client file")
    hub.sign_in()
    return hub
