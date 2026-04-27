"""FastAPI application entry point — Groq + HuggingFace + ChromaDB."""
from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.chat import router as chat_router
from app.routes.ingest import router as ingest_router
from app.vectorstore.chroma_client import COLLECTION_NAME, get_collection


load_dotenv()

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("salesforce-ai")


app = FastAPI(
    title="Salesforce AI Assistant",
    description="Agentic RAG backend powered by LangChain + Llama (Groq) + ChromaDB",
    version="1.0.0",
)


# CORS — comma-separated list from CORS_ORIGINS env, "*" for wildcard.
cors_env = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
if cors_env.strip() == "*":
    cors_origins = ["*"]
else:
    cors_origins = [o.strip() for o in cors_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(chat_router, tags=["chat"])
app.include_router(ingest_router, tags=["ingest"])


@app.on_event("startup")
async def _startup_auto_ingest() -> None:
    """Auto-ingest bundled sample docs in the background on startup.

    Free tier Render redeploys wipe the ChromaDB store. This hook makes
    sure the collection always gets repopulated automatically after every
    redeploy without the user having to call /ingest manually.
    """
    from app.utils.autoingest import schedule_auto_ingest
    schedule_auto_ingest()


@app.get("/")
async def root() -> dict:
    """Root endpoint — quick sanity check."""
    return {
        "name": "Salesforce AI Assistant",
        "version": "1.0.0",
        "endpoints": ["/chat", "/ingest", "/health", "/docs"],
    }


@app.get("/health")
async def health() -> dict:
    """Health check — verifies LLM credentials and Chroma collection size.

    UptimeRobot pings this endpoint every 5 minutes to keep the Render
    free-tier service from sleeping.
    """
    has_groq = bool(os.getenv("GROQ_API_KEY"))
    try:
        count = get_collection().count()
    except Exception:
        count = -1

    return {
        "status": "ok",
        "groq_configured": has_groq,
        "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "embed_model": os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-MiniLM-L3-v2"),
        "collection": COLLECTION_NAME,
        "chunk_count": count,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )
