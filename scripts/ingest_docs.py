#!/usr/bin/env python3
"""CLI: ingest documents into ChromaDB.

Usage:
  python scripts/ingest_docs.py --dir backend/data/sample_docs
  python scripts/ingest_docs.py --file path/to/doc.txt
  python scripts/ingest_docs.py --reset --dir backend/data/sample_docs
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest docs into ChromaDB")
    parser.add_argument("--dir", help="Directory of .txt/.md files to ingest")
    parser.add_argument("--file", help="Single .txt/.md file to ingest")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset the collection before ingesting",
    )
    args = parser.parse_args()

    if not args.dir and not args.file:
        parser.error("Provide --dir or --file")

    # Make 'app.*' importable when running from the project root
    repo_root = Path(__file__).resolve().parent.parent
    backend_dir = repo_root / "backend"
    sys.path.insert(0, str(backend_dir))

    # Load env if present
    try:
        from dotenv import load_dotenv

        env_path = backend_dir / ".env"
        if env_path.exists():
            load_dotenv(env_path)
    except ImportError:
        pass

    from app.vectorstore.chroma_client import COLLECTION_NAME, reset_collection
    from app.vectorstore.ingest import ingest_directory, ingest_texts

    if args.reset:
        print(f"⟲ Resetting collection '{COLLECTION_NAME}'…")
        reset_collection()

    total = 0
    if args.dir:
        print(f"▶ Ingesting directory: {args.dir}")
        total += ingest_directory(args.dir)
    if args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"✗ File not found: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8")
        total += ingest_texts(
            [text], metadatas=[{"source": p.name, "path": str(p)}]
        )

    print(f"✓ Ingested {total} chunk(s) into '{COLLECTION_NAME}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
