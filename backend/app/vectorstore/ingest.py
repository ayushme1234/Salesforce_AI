"""Document ingestion + embedding pipeline for ChromaDB.

Uses sentence-transformers locally on CPU so no external embedding API is
needed. The default model is ~80 MB and runs comfortably on Render's free
web service.
"""
from __future__ import annotations

import hashlib
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Iterable, List, Optional

from langchain_huggingface import HuggingFaceEmbeddings

from app.vectorstore.chroma_client import get_collection


EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-MiniLM-L3-v2")


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Construct (and cache) a local HuggingFace embedding model.

    Uses paraphrase-MiniLM-L3-v2 by default — a 17 MB / 384-dim model that
    runs in well under 200 MB RAM. Substantially cheaper than the bigger
    all-MiniLM-L6-v2 (90 MB, ~280 MB peak) and quality is nearly identical
    for short-paragraph English documents.
    """
    return HuggingFaceEmbeddings(
        model_name=EMBED_MODEL,
        model_kwargs={"device": "cpu"},
        # Smaller batch size = lower memory peak during embed_documents()
        encode_kwargs={"normalize_embeddings": True, "batch_size": 4},
    )


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> List[str]:
    """
    Split text into overlapping chunks, breaking on paragraph/sentence boundaries
    when possible. Returns a list of chunks.
    """
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: List[str] = []
    current: List[str] = []
    current_len = 0

    for para in paragraphs:
        if current_len + len(para) + 1 > chunk_size and current:
            chunks.append("\n\n".join(current))
            tail = "\n\n".join(current)[-overlap:] if overlap > 0 else ""
            current = [tail, para] if tail else [para]
            current_len = sum(len(c) for c in current)
        else:
            current.append(para)
            current_len += len(para) + 2

    if current:
        chunks.append("\n\n".join(current))

    final: List[str] = []
    for c in chunks:
        if len(c) <= chunk_size * 1.5:
            final.append(c)
            continue
        sentences = re.split(r"(?<=[.!?])\s+", c)
        buf: List[str] = []
        buf_len = 0
        for s in sentences:
            if buf_len + len(s) > chunk_size and buf:
                final.append(" ".join(buf))
                buf = [s]
                buf_len = len(s)
            else:
                buf.append(s)
                buf_len += len(s) + 1
        if buf:
            final.append(" ".join(buf))
    return [c for c in final if c.strip()]


def detect_code_block(chunk: str) -> bool:
    """Heuristic: does this chunk contain a code block?"""
    return bool(
        re.search(r"```[a-zA-Z]*\n", chunk)
        or re.search(r"^\s{4,}\S", chunk, re.MULTILINE)
        or re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\s+.+\bFROM\b", chunk, re.IGNORECASE)
        or re.search(r"\b(class|public|trigger|void|Apex)\b.+\{", chunk)
    )


def detect_language(chunk: str) -> Optional[str]:
    """Best-effort code language tag detection."""
    m = re.search(r"```([a-zA-Z0-9]+)", chunk)
    if m:
        return m.group(1).lower()
    if re.search(r"\bSELECT\b.+\bFROM\b", chunk, re.IGNORECASE):
        return "soql"
    if re.search(r"\b(trigger|public class|Apex)\b", chunk):
        return "apex"
    if re.search(r"<aura:|<lightning:", chunk):
        return "lwc"
    return None


def _stable_id(source: str, idx: int, content: str) -> str:
    """Deterministic content-addressed ID so re-ingest is idempotent."""
    h = hashlib.sha1(f"{source}:{idx}:{content}".encode("utf-8")).hexdigest()[:16]
    return f"{Path(source).stem}-{idx}-{h}"


def ingest_texts(
    texts: Iterable[str],
    metadatas: Optional[List[dict]] = None,
    ids: Optional[List[str]] = None,
    source_label: str = "inline",
) -> int:
    """
    Embed and ingest a list of raw texts. Each text is chunked, embedded
    locally with sentence-transformers, and added to the configured
    ChromaDB collection. Returns the total number of chunks ingested.
    """
    texts_list = list(texts)
    if not texts_list:
        return 0

    metadatas = metadatas or [{} for _ in texts_list]
    if len(metadatas) != len(texts_list):
        raise ValueError("metadatas length must match texts length")

    collection = get_collection()
    embeddings = get_embeddings()

    all_chunks: List[str] = []
    all_metas: List[dict] = []
    all_ids: List[str] = []

    for i, (text, meta) in enumerate(zip(texts_list, metadatas)):
        chunks = chunk_text(text)
        source = meta.get("source", source_label)
        for j, c in enumerate(chunks):
            chunk_meta = dict(meta)
            chunk_meta["source"] = source
            chunk_meta["chunk_index"] = j
            chunk_meta["is_code"] = detect_code_block(c)
            lang = detect_language(c)
            if lang:
                chunk_meta["language"] = lang
            all_chunks.append(c)
            all_metas.append(chunk_meta)
            if ids and i < len(ids):
                all_ids.append(f"{ids[i]}-{j}")
            else:
                all_ids.append(_stable_id(source, j, c))

    if not all_chunks:
        return 0

    # Small batches keep memory pressure low on the 512 MB free Render tier.
    # Each batch produces vectors of size 384 floats × batch_size, so 8 = ~12 KB
    # of vector data per loop iteration plus PyTorch's working set.
    BATCH = 8
    for start in range(0, len(all_chunks), BATCH):
        batch_chunks = all_chunks[start : start + BATCH]
        batch_metas = all_metas[start : start + BATCH]
        batch_ids = all_ids[start : start + BATCH]
        vectors = embeddings.embed_documents(batch_chunks)
        collection.upsert(
            ids=batch_ids,
            embeddings=vectors,
            documents=batch_chunks,
            metadatas=batch_metas,
        )

    return len(all_chunks)


def ingest_directory(directory: str) -> int:
    """Ingest all .txt and .md files from a directory."""
    p = Path(directory)
    if not p.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    texts: List[str] = []
    metadatas: List[dict] = []
    for f in sorted(p.rglob("*")):
        if f.suffix.lower() in {".txt", ".md"}:
            try:
                texts.append(f.read_text(encoding="utf-8"))
                metadatas.append({"source": f.name, "path": str(f.relative_to(p))})
            except Exception as e:
                print(f"Skipping {f}: {e}")

    return ingest_texts(texts, metadatas=metadatas)
