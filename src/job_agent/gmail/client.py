"""Gmail access, read-only. First use opens a browser to approve; token.json is saved."""

from __future__ import annotations

import base64
from dataclasses import dataclass

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from job_agent.config import Config

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


@dataclass(frozen=True)
class Email:
    id: str
    thread_id: str
    sender: str
    subject: str
    date: str
    html: str
    text: str


def credentials(cfg: Config) -> Credentials:
    creds = None
    if cfg.token_path.exists():
        creds = Credentials.from_authorized_user_file(str(cfg.token_path), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:  # staged-check: ok
        creds.refresh(Request())
    else:
        if not cfg.credentials_path.exists():
            raise FileNotFoundError(f"Missing OAuth client file: {cfg.credentials_path}")
        flow = InstalledAppFlow.from_client_secrets_file(str(cfg.credentials_path), SCOPES)
        creds = flow.run_local_server(port=0, login_hint=cfg.gmail_account)
    cfg.token_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


class Gmail:
    def __init__(self, cfg: Config):
        self._svc = build("gmail", "v1", credentials=credentials(cfg), cache_discovery=False)

    def profile_email(self) -> str:
        return self._svc.users().getProfile(userId="me").execute()["emailAddress"]

    def search(self, query: str, limit: int = 100) -> list[str]:
        ids: list[str] = []
        cursor = None
        while len(ids) < limit:
            resp = (
                self._svc.users()
                .messages()
                .list(userId="me", q=query, pageToken=cursor, maxResults=min(100, limit))  # staged-check: ok
                .execute()
            )
            ids += [m["id"] for m in resp.get("messages", [])]
            cursor = resp.get("nextPageToken")
            if not cursor:
                break
        return ids[:limit]

    def get(self, msg_id: str) -> Email:
        msg = self._svc.users().messages().get(userId="me", id=msg_id, format="full").execute()
        headers = {h["name"].lower(): h["value"] for h in msg["payload"].get("headers", [])}
        html, text = _bodies(msg["payload"])
        return Email(
            id=msg["id"],
            thread_id=msg["threadId"],
            sender=headers.get("from", ""),
            subject=headers.get("subject", ""),
            date=headers.get("date", ""),
            html=html,
            text=text,
        )


def _bodies(part: dict) -> tuple[str, str]:
    html, text = "", ""
    mime = part.get("mimeType", "")
    data = part.get("body", {}).get("data")
    if data:
        decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        if mime == "text/html":
            html = decoded
        elif mime == "text/plain":
            text = decoded
    for sub in part.get("parts", []) or []:
        h, t = _bodies(sub)
        html = html or h
        text = text or t
    return html, text
