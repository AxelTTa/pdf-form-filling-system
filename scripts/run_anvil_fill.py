#!/usr/bin/env python3
import argparse
import base64
import os
from pathlib import Path

import requests


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template-id", default=os.environ.get("ANVIL_TEMPLATE_ID"))
    parser.add_argument("--payload", type=Path, default=Path("config/anvil_payload.example.json"))
    parser.add_argument("--out", type=Path, default=Path("data/results/anvil_filled.pdf"))
    parser.add_argument("--latest-draft", action="store_true", help="Use versionNumber=-1 for unpublished template changes")
    args = parser.parse_args()

    api_key = os.environ.get("ANVIL_API_KEY")
    if not api_key:
        print("Missing ANVIL_API_KEY. Set it, then rerun this command.")
        return 2
    if not args.template_id:
        print("Missing Anvil template ID. Set ANVIL_TEMPLATE_ID or pass --template-id.")
        print("Create/publish a Standardized Template in Anvil first; Anvil does not fill arbitrary local PDFs directly.")
        return 2

    token = base64.b64encode(f"{api_key}:".encode("ascii")).decode("ascii")
    url = f"https://app.useanvil.com/api/v1/fill/{args.template_id}.pdf"
    params = {"versionNumber": "-1"} if args.latest_draft else None

    resp = requests.post(
        url,
        params=params,
        headers={
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
        },
        data=args.payload.read_bytes(),
        timeout=180,
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    if resp.headers.get("content-type", "").startswith("application/pdf"):
        args.out.write_bytes(resp.content)
        print(f"Wrote filled PDF to {args.out}")
        return 0

    error_path = args.out.with_suffix(".error.txt")
    error_path.write_text(resp.text, encoding="utf-8")
    print(f"Anvil returned status {resp.status_code}; wrote body to {error_path}")
    resp.raise_for_status()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
