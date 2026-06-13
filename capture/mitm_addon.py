"""mitmproxy addon: isolate and log Mindbody app API calls.

Run with:
    mitmdump -s capture/mitm_addon.py --listen-port 8080

Writes one JSON object per matching request/response to captures/flows.jsonl
(gitignored). Each record has enough to replay the call later:
method, url, request headers/body, response status/body.

Only hosts containing one of HOST_HINTS are logged, so you get the API calls
and not every analytics/CDN beacon. Adjust HOST_HINTS after a first pass if you
see the real API on a different host.
"""
from __future__ import annotations

import json
import pathlib
import time

from mitmproxy import http

HOST_HINTS = ("mindbody", "mindbodyonline")

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "captures"
OUT_DIR.mkdir(exist_ok=True)
OUT_FILE = OUT_DIR / "flows.jsonl"


def _interesting(host: str) -> bool:
    host = host.lower()
    return any(h in host for h in HOST_HINTS)


def _body(message) -> str | None:
    try:
        return message.get_text(strict=False)
    except Exception:
        return None


def response(flow: http.HTTPFlow) -> None:
    if not _interesting(flow.request.pretty_host):
        return
    record = {
        "ts": time.time(),
        "method": flow.request.method,
        "url": flow.request.pretty_url,
        "request_headers": dict(flow.request.headers),
        "request_body": _body(flow.request),
        "status": flow.response.status_code if flow.response else None,
        "response_headers": dict(flow.response.headers) if flow.response else {},
        "response_body": _body(flow.response) if flow.response else None,
    }
    with OUT_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"[capture] {record['method']} {record['url']} -> {record['status']}")
