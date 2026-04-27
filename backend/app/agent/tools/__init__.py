"""Agent tools registry."""
from app.agent.tools.search_docs import (
    search_docs_tool,
    reset_sources,
    get_sources,
)
from app.agent.tools.get_code_snippet import get_code_snippet_tool
from app.agent.tools.direct_answer import direct_answer_tool
from app.agent.tools.generate_diagram import generate_diagram_tool


ALL_TOOLS = [
    search_docs_tool,
    get_code_snippet_tool,
    generate_diagram_tool,
    direct_answer_tool,
]


__all__ = [
    "ALL_TOOLS",
    "search_docs_tool",
    "get_code_snippet_tool",
    "generate_diagram_tool",
    "direct_answer_tool",
    "reset_sources",
    "get_sources",
]
