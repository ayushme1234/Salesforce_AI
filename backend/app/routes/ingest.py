"""POST /ingest — embed and store documents in ChromaDB."""
from __future__ import annotations

import logging
import os
from typing import Optional

from fastapi import APIRouter, Header, HTTPException

from app.models.schemas import IngestRequest, IngestResponse
from app.vectorstore.chroma_client import COLLECTION_NAME
from app.vectorstore.ingest import ingest_texts


router = APIRouter()
log = logging.getLogger(__name__)


@router.post("/ingest", response_model=IngestResponse)
async def ingest(
    request: IngestRequest,
    x_ingest_token: Optional[str] = Header(default=None, alias="X-Ingest-Token"),
) -> IngestResponse:
    """Ingest a list of raw text documents into the vector store.

    If the INGEST_TOKEN env var is set, requests must include a matching
    `X-Ingest-Token` header. Leave INGEST_TOKEN empty to disable auth (e.g.
    while developing locally).
    """
    expected = os.getenv("INGEST_TOKEN", "").strip()
    if expected:
        if not x_ingest_token or x_ingest_token != expected:
            raise HTTPException(status_code=401, detail="Invalid or missing ingest token")

    if not request.documents:
        raise HTTPException(status_code=400, detail="No documents provided")
    try:
        count = ingest_texts(
            request.documents,
            metadatas=request.metadatas,
            ids=request.ids,
        )
    except Exception as e:
        log.exception("ingest failed")
        raise HTTPException(status_code=500, detail=f"Ingest failed: {e}") from e

    return IngestResponse(
        ingested=count,
        collection=COLLECTION_NAME,
        message=f"Successfully ingested {count} chunk(s) into '{COLLECTION_NAME}'.",
    )
