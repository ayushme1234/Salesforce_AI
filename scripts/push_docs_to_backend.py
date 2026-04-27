#!/usr/bin/env python3
"""CLI: push local docs to a deployed Salesforce AI Assistant backend.

Usage:
  python scripts/push_docs_to_backend.py \\
      --url https://your-backend.onrender.com \\
      --dir backend/data/sample_docs

If your backend is protected with an INGEST_TOKEN, set it via:
  --token <your-token>
or the INGEST_TOKEN env var.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import urllib.request
import json


def main() -> int:
    parser = argparse.ArgumentParser(description="Push docs to a deployed backend")
    parser.add_argument("--url", required=True, help="Backend base URL (no trailing slash)")
    parser.add_argument("--dir", required=True, help="Directory of .txt/.md files")
    parser.add_argument("--token", default=os.getenv("INGEST_TOKEN", ""),
                        help="X-Ingest-Token header (or set INGEST_TOKEN env)")
    args = parser.parse_args()

    docs_dir = Path(args.dir)
    if not docs_dir.exists():
        print(f"✗ Directory not found: {docs_dir}", file=sys.stderr)
        return 1

    documents = []
    metadatas = []
    for f in sorted(docs_dir.rglob("*")):
        if f.suffix.lower() in {".txt", ".md"}:
            documents.append(f.read_text(encoding="utf-8"))
            metadatas.append({"source": f.name, "path": str(f.relative_to(docs_dir))})

    if not documents:
        print(f"✗ No .txt or .md files found in {docs_dir}", file=sys.stderr)
        return 1

    payload = json.dumps({"documents": documents, "metadatas": metadatas}).encode("utf-8")
    req = urllib.request.Request(
        f"{args.url.rstrip('/')}/ingest",
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    if args.token:
        req.add_header("X-Ingest-Token", args.token)

    print(f"▶ Posting {len(documents)} document(s) to {args.url}/ingest …")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8")
            print(f"✓ {resp.status} {body}")
    except urllib.error.HTTPError as e:
        print(f"✗ HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
