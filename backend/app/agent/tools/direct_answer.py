"""Tool 3 — Direct LLM passthrough for general / conversational questions."""
from __future__ import annotations

import os
from functools import lru_cache

from langchain_core.tools import Tool
from langchain_groq import ChatGroq


GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


@lru_cache(maxsize=1)
def _get_llm() -> ChatGroq:
    """Cache a single ChatGroq instance for reuse across calls."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")
    return ChatGroq(model=GROQ_MODEL, api_key=api_key, temperature=0.2)


def direct_answer(query: str) -> str:
    """
    Generate a direct LLM answer with no retrieval. Best for greetings,
    clarifying questions, generic explanations, and small talk where the
    knowledge base would not add value.
    """
    query = (query or "").strip()
    if not query:
        return "Empty query."

    llm = _get_llm()
    system = (
        "You are a concise Salesforce assistant. Answer the user's question "
        "directly and briefly using only general knowledge. If the question "
        "actually requires looking up specific Salesforce documentation or "
        "code, say so explicitly so the calling agent can retry with the "
        "appropriate retrieval tool."
    )
    response = llm.invoke(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": query},
        ]
    )
    return response.content if hasattr(response, "content") else str(response)


direct_answer_tool = Tool(
    name="direct_answer",
    description=(
        "Answer a general question directly with the LLM — NO document "
        "retrieval. Use this for greetings, definitions of widely-known "
        "terms, conversational replies, or when the user is asking something "
        "that does NOT depend on Salesforce-specific documentation. "
        "Input: the user's question verbatim."
    ),
    func=direct_answer,
)
