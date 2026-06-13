"""Headless client that replays the Mindbody *app's* API calls.

This is a skeleton. The endpoints, headers, and payloads marked TODO are
filled in from your traffic capture (see ../README.md → "Mapping the calls").
The app's flow is short — login, list, book — so this stays small.

Design notes
------------
* No browser, no Cloudflare JS challenge: we talk to the same JSON backend the
  Android app uses, so calls are fast.
* Auth uses a bearer token that we persist + refresh, mirroring the app.
* httpx with a single client so the connection/headers are reused.
"""
from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass

import httpx
import yaml

TOKEN_FILE = pathlib.Path(__file__).resolve().parent.parent / "tokens.json"  # gitignored


@dataclass
class StudioConfig:
    site_id: str
    base_url: str
    token_url: str
    client_id: str
    scope: str

    @classmethod
    def load(cls, path: str = "config/studio.yaml") -> "StudioConfig":
        data = yaml.safe_load(pathlib.Path(path).read_text())
        return cls(
            site_id=str(data["site_id"]),
            base_url=data["api"]["base_url"],
            token_url=data["auth"]["token_url"],
            client_id=data["auth"]["client_id"],
            scope=data["auth"].get("scope", ""),
        )


class MindbodyClient:
    def __init__(self, cfg: StudioConfig):
        self.cfg = cfg
        # Replicate the app's headers from your capture (User-Agent matters; some
        # backends gate on a mobile UA / app version). Fill in from flows.jsonl.
        self._http = httpx.Client(
            base_url=cfg.base_url,
            headers={
                "User-Agent": "TODO: copy the app's User-Agent from capture",
                "Accept": "application/json",
            },
            timeout=15.0,
        )
        self._token: str | None = None
        self._load_token()

    # --- auth ---------------------------------------------------------------
    def _load_token(self) -> None:
        if TOKEN_FILE.exists():
            self._token = json.loads(TOKEN_FILE.read_text()).get("access_token")
            if self._token:
                self._http.headers["Authorization"] = f"Bearer {self._token}"

    def _save_token(self, payload: dict) -> None:
        TOKEN_FILE.write_text(json.dumps(payload))
        self._token = payload.get("access_token")
        self._http.headers["Authorization"] = f"Bearer {self._token}"

    def login(self, email: str, password: str) -> None:
        """Replicate the app's OAuth password/token exchange.

        TODO from capture: exact token_url, grant_type, body shape, client_id.
        Typical Mindbody shape (confirm!):
            POST {token_url}
            grant_type=password&username=...&password=...&client_id=...&scope=...
        """
        resp = httpx.post(
            self.cfg.token_url,
            data={
                "grant_type": "password",
                "username": email,
                "password": password,
                "client_id": self.cfg.client_id,
                "scope": self.cfg.scope,
            },
        )
        resp.raise_for_status()
        self._save_token(resp.json())

    # --- booking ------------------------------------------------------------
    def list_classes(self, date: str) -> list[dict]:
        """TODO from capture: real path + query params for the class list."""
        raise NotImplementedError("Fill in from captures/flows.jsonl")

    def book(self, class_id: str) -> dict:
        """TODO from capture: add-to-cart / checkout sequence (fewer clicks in app)."""
        raise NotImplementedError("Fill in from captures/flows.jsonl")
