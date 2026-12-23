"""Local-only HTTP server: one page, a small JSON API and a server-sent event stream."""
from __future__ import annotations

import hmac
import json
import queue
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

MAX_UPLOAD_BYTES = 25_000_000
PAGE = Path(__file__).with_name("static") / "index.html"
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
       "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")


def make_server(room, token: str, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # the URL carries the token

        def _reply(self, status, body, ctype="application/json"):
            data = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", CSP)
            self.end_headers()
            self.wfile.write(data)

        def _local(self) -> bool:
            """Refuse other host names (DNS rebinding) and other sites' requests."""
            port = self.server.server_address[1]
            hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            origin = self.headers.get("Origin")
            return (self.headers.get("Host") in hosts
                    and (origin is None or origin in {f"http://{h}" for h in hosts}))

        def _authorised(self, given) -> bool:
            return hmac.compare_digest((given or "").encode(), token.encode())

        def do_GET(self):
            url = urlparse(self.path)
            query = parse_qs(url.query)
            if not self._local():
                return self._reply(403, {"error": "forbidden"})
            if url.path == "/":
                return self._reply(200, PAGE.read_text(encoding="utf-8"), "text/html")
            if not self._authorised(query.get("t", [""])[0]):
                return self._reply(403, {"error": "forbidden"})
            if url.path == "/api/state":
                return self._reply(200, room.snapshot())
            if url.path == "/api/files":
                return self._reply(200, room.list_files())
            if url.path == "/api/file":
                text = room.read_file(query.get("p", [""])[0])
                if text is None:
                    return self._reply(404, {"error": "not found"})
                return self._reply(200, {"text": text})
            if url.path == "/api/events":
                return self._events()
            return self._reply(404, {"error": "not found"})

        def _events(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            events = room.subscribe()
            try:
                while True:
                    try:
                        line = f"data: {json.dumps(events.get(timeout=15))}\n\n"
                    except queue.Empty:
                        line = ": keep-alive\n\n"
                    self.wfile.write(line.encode("utf-8"))
                    self.wfile.flush()
            except OSError:
                pass  # the page was closed
            finally:
                room.unsubscribe(events)

        def do_POST(self):
            url = urlparse(self.path)
            asking = url.path in ("/api/ask", "/api/send", "/api/github", "/api/youtube")  # the approval helper: its own secret, and it cannot answer
            boarding = url.path == "/api/board"  # the user's Claude app: read and post only
            secret = room.ask_secret if asking else room.board_token if boarding else token
            header = "X-Ask" if asking else "X-Board" if boarding else "X-Token"
            allowed = bool(secret) and hmac.compare_digest((self.headers.get(header) or "").encode(),
                                                           secret.encode())
            if not self._local() or not allowed:
                return self._reply(403, {"error": "forbidden"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
                upload = url.path == "/api/upload"
                if not 0 <= length <= (MAX_UPLOAD_BYTES if upload else 1_000_000 if asking or boarding else 100_000):
                    return self._reply(413, {"error": "too large"})
                if upload:
                    saved = room.add_file(parse_qs(url.query).get("p", [""])[0], self.rfile.read(length))
                    if saved is None:
                        return self._reply(400, {"error": "cannot save that file"})
                    return self._reply(200, {"path": saved})
                body = json.loads(self.rfile.read(length) or b"{}")
                path = url.path
                if boarding:
                    return self._reply(200, room.board(body))
                if path == "/api/github":
                    return self._reply(200, room.use_github(body))
                if path == "/api/youtube":
                    return self._reply(200, room.upload_video(body))
                if path == "/api/send":
                    return self._reply(200, room.send_email(body))
                if asking:
                    return self._reply(200, room.ask(str(body.get("tool", "")), body.get("input")))
                if path == "/api/answer":
                    ok = room.answer(body.get("id"), body.get("allow"))
                elif path == "/api/chat":
                    ok = room.chat(str(body.get("text", "")), str(body.get("to", "all")),
                                   int(body.get("rounds", 1)), body.get("write") is True,
                                   body.get("commands") is True, body.get("web") is True,
                                   body.get("together") is True)
                elif path == "/api/handoff":
                    ok = room.handoff(str(body.get("target", "")), str(body.get("repo", "")),
                                      str(body.get("task", "")))
                elif path == "/api/plan":
                    ok = room.plan(str(body.get("text", "")))
                elif path == "/api/approve":
                    ok = room.approve(body.get("tasks"), body.get("commands") is True, body.get("web") is True)
                elif path == "/api/stop":
                    room.stop()
                    ok = True
                else:
                    return self._reply(404, {"error": "not found"})
            except (ValueError, TypeError, AttributeError):
                return self._reply(400, {"error": "bad request"})
            return self._reply(200 if ok else 409, {"ok": ok})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    room.ask_url = f"http://127.0.0.1:{server.server_address[1]}/api/ask"
    return server
