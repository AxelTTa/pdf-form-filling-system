#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path

import requests


BASE_URL = "https://platform.reducto.ai"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--instructions", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=Path("data/results/reducto"))
    parser.add_argument("--flatten", action="store_true")
    parser.add_argument("--provider", choices=["openai", "anthropic", "google"])
    args = parser.parse_args()

    api_key = os.environ.get("REDUCTO_API_KEY")
    if not api_key:
        print("Missing REDUCTO_API_KEY. Set it, then rerun this command.")
        return 2

    args.out_dir.mkdir(parents=True, exist_ok=True)
    headers = {"Authorization": f"Bearer {api_key}"}

    with args.pdf.open("rb") as f:
        upload_resp = requests.post(
            f"{BASE_URL}/upload",
            headers=headers,
            files={"file": (args.pdf.name, f, "application/pdf")},
            timeout=120,
        )
    upload_path = args.out_dir / "upload_response.json"
    upload_path.write_text(upload_resp.text, encoding="utf-8")
    upload_resp.raise_for_status()
    upload_json = upload_resp.json()

    edit_options = {"flatten": bool(args.flatten)}
    if args.provider:
        edit_options["llm_provider_preference"] = args.provider

    payload = {
        "document_url": upload_json["file_id"],
        "edit_instructions": args.instructions.read_text(encoding="utf-8"),
        "edit_options": edit_options,
    }
    payload_path = args.out_dir / "edit_payload.json"
    payload_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    edit_resp = requests.post(
        f"{BASE_URL}/edit",
        headers={**headers, "Content-Type": "application/json"},
        json=payload,
        timeout=600,
    )
    edit_path = args.out_dir / "edit_response.json"
    edit_path.write_text(edit_resp.text, encoding="utf-8")
    edit_resp.raise_for_status()
    edit_json = edit_resp.json()

    schema = edit_json.get("form_schema")
    if schema:
        (args.out_dir / "form_schema.json").write_text(json.dumps(schema, indent=2), encoding="utf-8")

    document_url = edit_json.get("document_url")
    if document_url:
        download = requests.get(document_url, timeout=180)
        download.raise_for_status()
        out_pdf = args.out_dir / "filled.pdf"
        out_pdf.write_bytes(download.content)
        print(f"Downloaded edited PDF to {out_pdf}")
    else:
        print("Edit succeeded but no document_url was returned.")

    print(f"Wrote {upload_path}")
    print(f"Wrote {edit_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
