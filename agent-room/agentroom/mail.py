"""Send one plain-text email through Gmail. The password lives only in this process's memory."""
from __future__ import annotations

import re
import smtplib
import ssl
from email.message import EmailMessage

ADDRESS = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")  # plain letters only: no look-alikes


def problem(draft) -> str | None:
    """Why this draft cannot be sent, or None."""
    if not isinstance(draft, dict) or set(draft) - {"to", "cc", "subject", "body"}:
        return "only to, cc, subject and body are supported (no bcc or attachments)"
    to, cc = draft.get("to"), draft.get("cc") or []
    if not isinstance(to, list) or not isinstance(cc, list) or not to or len(to) + len(cc) > 10:
        return "give 1 to 10 recipients, as lists"
    if not all(isinstance(a, str) and ADDRESS.fullmatch(a) for a in to + cc):
        return "a recipient is not a plain email address"
    subject, body = draft.get("subject"), draft.get("body")
    if not isinstance(subject, str) or not isinstance(body, str) or len(subject.splitlines()) > 1:
        return "subject must be one line and body must be text"
    return None


class Mailer:
    def __init__(self, address: str, password: str, send=None):
        self.address = address
        self._password = password.replace(" ", "")  # Google shows app passwords in groups
        self._send = send or self._smtp

    def message(self, draft) -> EmailMessage:
        message = EmailMessage()
        message["From"] = self.address
        message["To"] = ", ".join(draft["to"])
        if draft.get("cc"):
            message["Cc"] = ", ".join(draft["cc"])
        message["Subject"] = draft["subject"]
        message.set_content(draft["body"])
        return message

    def preview(self, draft) -> str:
        cc = f"Cc: {', '.join(draft['cc'])}\n" if draft.get("cc") else ""
        return (f"From: {self.address}\nTo: {', '.join(draft['to'])}\n{cc}"
                f"Subject: {draft['subject']}\n\n{draft['body']}")

    def deliver(self, draft) -> None:
        self._send(self.message(draft))

    def _connect(self):
        server = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30)
        return server

    def check(self) -> None:
        with self._connect() as server:
            server.login(self.address, self._password)

    def _smtp(self, message) -> None:
        with self._connect() as server:
            server.login(self.address, self._password)
            server.send_message(message)
