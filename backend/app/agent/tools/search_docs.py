"""Tool 1 — Semantic search over the Salesforce documentation in ChromaDB."""
from __future__ import annotations

from typing import List, Tuple

from langchain_core.tools import Tool

from app.vectorstore.chroma_client import get_collection
from app.vectorstore.ingest import get_embeddings


# Module-level state populated as the agent runs so the route can attach
# citations to the final response. Reset per-request from chat.py.
LAST_SOURCES: List[dict] = []


def _format_results(query: str, top_k: int = 3) -> Tuple[str, List[dict]]:
    """Run the similarity search and return (formatted_string, sources_list)."""
    collection = get_collection()
    if collection.count() == 0:
        return (
            "No documents have been ingested yet. Ask the user to ingest "
            "Salesforce documentation first via /ingest.",
            [],
        )

    embeddings = get_embeddings()
    query_vec = embeddings.embed_query(query)

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    if not docs:
        return ("No relevant documents found for this query.", [])

    formatted_blocks: List[str] = []
    sources: List[dict] = []
    for i, (doc, meta, dist) in enumerate(zip(docs, metas, distances), start=1):
        meta = meta or {}
        source = meta.get("source", "unknown")
        page = meta.get("page")
        score = round(1.0 - float(dist), 4) if dist is not None else None
        snippet = doc[:300] + ("..." if len(doc) > 300 else "")

        header = f"[Result {i}] source={source}"
        if page is not None:
            header += f" page={page}"
        if score is not None:
            header += f" score={score}"
        formatted_blocks.append(f"{header}\n{doc}")

        sources.append(
            {
                "source": source,
                "page": page,
                "snippet": snippet,
                "score": score,
            }
        )

    formatted = "\n\n---\n\n".join(formatted_blocks)
    return formatted, sources


def search_docs(query: str) -> str:
    """
    Tool function: search Salesforce documentation semantically and return
    the top-3 results formatted for the agent to read. Side-effect: populates
    LAST_SOURCES with structured citations for the API response layer.
    """
    global LAST_SOURCES
    query = (query or "").strip()
    if not query:
        return "Empty query — please supply a search string."

    formatted, sources = _format_results(query, top_k=3)
    # Accumulate sources across multiple tool calls in a single agent run.
    LAST_SOURCES.extend(sources)
    return formatted


def reset_sources() -> None:
    """Clear accumulated sources — call before each new agent run."""
    global LAST_SOURCES
    LAST_SOURCES = []


def get_sources() -> List[dict]:
    """Return the citations gathered during this agent run, deduped by snippet."""
    seen = set()
    out: List[dict] = []
    for s in LAST_SOURCES:
        key = (s.get("source"), s.get("snippet", "")[:80])
        if key in seen:
            continue
        seen.add(key)
        out.append(s)
    return out


# LangChain Tool wrapper
search_docs_tool = Tool(
    name="search_docs",
    description=(
        "Semantic search over the Salesforce documentation knowledge base. "
        "Use this for any question about Salesforce concepts, configuration, "
        "best practices, objects (Account, Contact, Opportunity, etc.), "
        "validation rules, flows, permissions, profiles, or platform features. "
        "Input: a focused natural-language query (e.g. 'how to create a validation rule'). "
        "Returns top-3 matching passages with their source filenames."
    ),
    func=search_docs,
)
