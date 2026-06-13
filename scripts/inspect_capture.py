"""Summarize captures/flows.jsonl so you can find the booking calls fast.

After capturing one real booking in the app, run:
    python scripts/inspect_capture.py

It prints each Mindbody API call (method, host+path, status) in order, so you
can spot the login (token) call and the add-to-cart / checkout calls, then copy
their details into config/studio.yaml and mindbody/client.py.

Pass --full to also dump request/response bodies for a given index:
    python scripts/inspect_capture.py --full 7
"""
from __future__ import annotations

import argparse
import json
import pathlib
from urllib.parse import urlsplit

FLOWS = pathlib.Path(__file__).resolve().parent.parent / "captures" / "flows.jsonl"


def load() -> list[dict]:
    if not FLOWS.exists():
        raise SystemExit(f"No capture found at {FLOWS}. Run the capture first (see README).")
    return [json.loads(line) for line in FLOWS.read_text().splitlines() if line.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", type=int, metavar="INDEX", help="dump bodies for one call")
    args = ap.parse_args()

    flows = load()
    if args.full is not None:
        rec = flows[args.full]
        print(json.dumps(rec, indent=2, ensure_ascii=False))
        return

    for i, rec in enumerate(flows):
        u = urlsplit(rec["url"])
        path = u.path + (("?" + u.query) if u.query else "")
        if len(path) > 70:
            path = path[:67] + "..."
        print(f"{i:3}  {rec['method']:6} {rec['status'] or '---':>4}  {u.netloc}{path}")


if __name__ == "__main__":
    main()
