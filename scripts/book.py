"""CLI: log in and book a class via the headless replay client.

    python scripts/book.py --date 2026-06-14 --class-id 12345

Not runnable until the TODOs in mindbody/client.py are filled from your capture.
"""
from __future__ import annotations

import argparse
import os

from dotenv import load_dotenv

from mindbody.client import MindbodyClient, StudioConfig


def main() -> None:
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="class date, e.g. 2026-06-14")
    ap.add_argument("--class-id", help="book this class id directly")
    args = ap.parse_args()

    cfg = StudioConfig.load()
    client = MindbodyClient(cfg)

    if "Authorization" not in client._http.headers:
        client.login(os.environ["MINDBODY_EMAIL"], os.environ["MINDBODY_PASSWORD"])

    if args.class_id:
        print(client.book(args.class_id))
    else:
        for c in client.list_classes(args.date):
            print(c)


if __name__ == "__main__":
    main()
