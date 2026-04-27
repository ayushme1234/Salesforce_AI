"""Persistent ChromaDB client and collection helpers."""
from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

import chromadb
from chromadb.config import Settings


PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "salesforce_docs")


@lru_cache(maxsize=1)
def get_chroma_client() -> chromadb.api.ClientAPI:
    """Return a singleton persistent ChromaDB client."""
    os.makedirs(PERSIST_DIR, exist_ok=True)
    client = chromadb.PersistentClient(
        path=PERSIST_DIR,
        settings=Settings(anonymized_telemetry=False, allow_reset=True),
    )
    return client


def get_collection(name: Optional[str] = None) -> chromadb.api.models.Collection.Collection:
    """Get or create the named collection (defaults to env CHROMA_COLLECTION)."""
    client = get_chroma_client()
    collection_name = name or COLLECTION_NAME
    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def reset_collection(name: Optional[str] = None) -> None:
    """Delete and recreate a collection — useful for re-ingestion."""
    client = get_chroma_client()
    collection_name = name or COLLECTION_NAME
    try:
        client.delete_collection(collection_name)
    except Exception:
        # Collection may not exist yet — that's fine.
        pass
    client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )
