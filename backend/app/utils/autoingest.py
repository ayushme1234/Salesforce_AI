"""Background startup task: auto-ingest bundled sample docs.

Runs after the FastAPI app boots, in a background thread so it doesn't block
the HTTP server (which would cause Render's 5-second health check to fail).

Behavior:
- If the Chroma collection is empty AND `data/sample_docs/` has files, ingest them.
- If the collection already has chunks (e.g. someone manually ingested via /ingest),
  skip — never double-ingest.
- If `AUTO_INGEST_ON_STARTUP=false` env var is set, skip entirely.
- All errors are caught and logged — startup never crashes because of ingest.
"""
from __future__ import annotations

import logging
import os
import threading
from pathlib import Path


log = logging.getLogger("salesforce-ai.autoingest")


# Resolve the data directory relative to the backend root, not CWD.
# backend/app/utils/autoingest.py  →  go up 3 levels to backend/, then into data/sample_docs/
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_DOCS_DIR = BACKEND_DIR / "data" / "sample_docs"


def _run_ingest() -> None:
    """Actual ingest work — runs in a background thread."""
    try:
        # Lazy imports so we don't pay the cost (model load, etc.) at module import time.
        from app.vectorstore.chroma_client import get_collection
        from app.vectorstore.ingest import ingest_directory, ingest_texts

        # Idempotency check: skip if collection already has chunks.
        try:
            existing = get_collection().count()
        except Exception as e:
            log.warning("auto-ingest: could not count existing chunks (%s); proceeding anyway", e)
            existing = 0

        if existing > 0:
            log.info("auto-ingest: collection already has %d chunks, skipping", existing)
            return

        # Find docs dir (env override allowed)
        docs_dir = Path(os.getenv("AUTO_INGEST_DIR", str(DEFAULT_DOCS_DIR)))
        if not docs_dir.exists():
            log.info("auto-ingest: docs directory %s does not exist, skipping", docs_dir)
            return

        # Memory-safe default: on free tier (512 MB RAM), ingesting all 7 reference
        # docs at once can OOM the embedding model. So by default, ingest ONLY
        # salesforce_guide.txt (~14 chunks). Set AUTO_INGEST_ALL=true to ingest
        # every .txt/.md file in the directory (recommended only on paid tiers
        # with more RAM, OR when each file is small).
        ingest_all = os.getenv("AUTO_INGEST_ALL", "false").strip().lower() in ("true", "1", "yes")

        if ingest_all:
            files = list(docs_dir.rglob("*.txt")) + list(docs_dir.rglob("*.md"))
            if not files:
                log.info("auto-ingest: no .txt or .md files in %s, skipping", docs_dir)
                return
            log.info("auto-ingest: ingesting %d file(s) from %s (AUTO_INGEST_ALL=true)",
                     len(files), docs_dir)
            count = ingest_directory(str(docs_dir))
        else:
            # Free-tier default: only ingest salesforce_guide.txt
            primary = docs_dir / "salesforce_guide.txt"
            if not primary.exists():
                # Fall back to first .txt file if salesforce_guide.txt is missing
                txt_files = sorted(docs_dir.rglob("*.txt"))
                if not txt_files:
                    log.info("auto-ingest: no .txt files in %s, skipping", docs_dir)
                    return
                primary = txt_files[0]

            log.info("auto-ingest: ingesting %s (memory-safe default for free tier; "
                     "set AUTO_INGEST_ALL=true to load all docs)", primary.name)
            count = ingest_texts(
                [primary.read_text(encoding="utf-8")],
                metadatas=[{"source": primary.name}],
            )

        log.info("auto-ingest: completed — %d chunk(s) added to collection", count)

    except Exception as e:
        # Never let auto-ingest crash the server. Log loudly and move on —
        # the user can always manually ingest via /ingest endpoint.
        log.exception("auto-ingest: failed (%s) — service continues without docs; "
                      "ingest manually via /ingest if needed", e)


def schedule_auto_ingest() -> None:
    """Kick off auto-ingest in a background thread.

    Returns immediately so the FastAPI startup completes fast and Render's
    health check passes.
    """
    if os.getenv("AUTO_INGEST_ON_STARTUP", "true").strip().lower() in ("false", "0", "no"):
        log.info("auto-ingest: disabled via AUTO_INGEST_ON_STARTUP env var")
        return

    thread = threading.Thread(target=_run_ingest, name="auto-ingest", daemon=True)
    thread.start()
    log.info("auto-ingest: scheduled in background thread")
