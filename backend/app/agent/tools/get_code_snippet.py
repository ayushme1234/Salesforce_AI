"""Tool 2 — Retrieve code snippets (Apex / SOQL / LWC) from ChromaDB."""
from __future__ import annotations

from typing import List

from langchain_core.tools import Tool

from app.agent.tools.search_docs import LAST_SOURCES
from app.vectorstore.chroma_client import get_collection
from app.vectorstore.ingest import get_embeddings


def get_code_snippet(query: str) -> str:
    """
    Search the vector store with an `is_code=True` metadata filter and return
    the most relevant code blocks, prefixed with their detected language tag.
    """
    query = (query or "").strip()
    if not query:
        return "Empty query — please describe the code snippet you need."

    collection = get_collection()
    if collection.count() == 0:
        return (
            "No documents have been ingested yet, so no code snippets are "
            "available. Ingest Salesforce documentation first."
        )

    embeddings = get_embeddings()
    query_vec = embeddings.embed_query(query)

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=3,
        where={"is_code": True},
        include=["documents", "metadatas", "distances"],
    )

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    if not docs:
        # Fall back to unfiltered search if no code-tagged chunks exist.
        results = collection.query(
            query_embeddings=[query_vec],
            n_results=3,
            include=["documents", "metadatas", "distances"],
        )
        docs = (results.get("documents") or [[]])[0]
        metas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]
        if not docs:
            return "No code snippets found for this query."

    blocks: List[str] = []
    for i, (doc, meta, dist) in enumerate(zip(docs, metas, distances), start=1):
        meta = meta or {}
        lang = meta.get("language", "text")
        source = meta.get("source", "unknown")
        score = round(1.0 - float(dist), 4) if dist is not None else None
        header = f"[Snippet {i}] language={lang} source={source}"
        if score is not None:
            header += f" score={score}"
        blocks.append(f"{header}\n```{lang}\n{doc}\n```")

        LAST_SOURCES.append(
            {
                "source": source,
                "page": meta.get("page"),
                "snippet": doc[:300] + ("..." if len(doc) > 300 else ""),
                "score": score,
            }
        )

    return "\n\n".join(blocks)


get_code_snippet_tool = Tool(
    name="get_code_snippet",
    description=(
        "Retrieve concrete CODE EXAMPLES from the Salesforce knowledge base — "
        "Apex classes, triggers, SOQL queries, LWC components, validation rule "
        "formulas, etc. Use this ONLY when the user explicitly wants code, a "
        "syntax example, or a working snippet. For conceptual questions, use "
        "search_docs instead. Input: a focused query describing the code you need "
        "(e.g. 'apex trigger to update related contacts')."
    ),
    func=get_code_snippet,
)
