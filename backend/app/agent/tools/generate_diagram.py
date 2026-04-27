"""Tool 4 — Generate a Mermaid diagram for visual explanation.

The LLM writes Mermaid syntax directly. The frontend renders it as SVG
using mermaid.js. Supported diagram types:
 - flowchart (graph TD): processes, decision trees
 - erDiagram: object relationships
 - sequenceDiagram: order of operations, API calls
 - stateDiagram-v2: record lifecycles, status transitions
"""
from __future__ import annotations

import os
from functools import lru_cache

from langchain_core.tools import Tool
from langchain_groq import ChatGroq


GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


@lru_cache(maxsize=1)
def _get_llm() -> ChatGroq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")
    return ChatGroq(model=GROQ_MODEL, api_key=api_key, temperature=0.0)


SYSTEM_PROMPT = """You are a Mermaid diagram generator for Salesforce concepts.

Given a description of what to diagram, produce ONLY valid Mermaid syntax — no
prose, no markdown fences, no explanation. Pick the most appropriate diagram
type from these four:

1. flowchart  — for processes, decision trees, save order, code execution flow
   Syntax:  graph TD;  A[Step 1] --> B{Decision?};  B -->|Yes| C;  B -->|No| D
2. erDiagram — for object relationships (Account/Contact/Opportunity etc.)
   Syntax:  ACCOUNT ||--o{ CONTACT : "has"
3. sequenceDiagram — for order of operations across actors / API calls
   Syntax:  participant A;  A->>B: message;  B-->>A: response
4. stateDiagram-v2 — for record lifecycles, status transitions
   Syntax:  [*] --> Draft;  Draft --> Submitted: submit;  Submitted --> Approved

Rules:
- Output ONLY the Mermaid code, starting with the diagram type keyword.
- Do NOT wrap in ```mermaid``` or any other markdown.
- Keep it focused: 5-15 nodes is ideal. More is overwhelming.
- Use clear, short labels. Avoid full sentences in node names.
- Use --> for solid arrows, -.-> for dashed (optional/conditional flows).
- For flowcharts, prefer TD (top-down) over LR unless the flow is clearly horizontal.
- Quote labels containing spaces or special chars: A["Some Label"]

Example outputs:

graph TD
    A[User saves record] --> B[Validation rules]
    B --> C{Valid?}
    C -->|No| D[Show error]
    C -->|Yes| E[Before-save flows]
    E --> F[Before triggers]
    F --> G[Save to DB]

erDiagram
    ACCOUNT ||--o{ CONTACT : has
    ACCOUNT ||--o{ OPPORTUNITY : owns
    OPPORTUNITY ||--o{ OPPORTUNITY_LINE_ITEM : contains
    OPPORTUNITY_LINE_ITEM }o--|| PRODUCT : references

sequenceDiagram
    participant User
    participant LWC
    participant Apex
    participant DB
    User->>LWC: clicks Save
    LWC->>Apex: imperative call
    Apex->>DB: DML insert
    DB-->>Apex: success
    Apex-->>LWC: returns id
    LWC-->>User: shows toast

stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted: submit
    Submitted --> InReview: assigned
    InReview --> Approved: approve
    InReview --> Rejected: reject
    Approved --> [*]
    Rejected --> Draft: revise"""


def generate_diagram(description: str) -> str:
    """Generate a Mermaid diagram from a description.

    Returns the raw Mermaid syntax. The frontend sniffs the first keyword
    to decide rendering. Wrap the LLM output in a fenced block tagged
    `mermaid` so the chat protocol can route it appropriately.
    """
    description = (description or "").strip()
    if not description:
        return "```mermaid\ngraph TD\n    A[Empty description]\n```"

    llm = _get_llm()
    response = llm.invoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": description},
    ])
    code = response.content if hasattr(response, "content") else str(response)
    code = (code or "").strip()

    # Strip code fences if the LLM produced them despite instructions
    if code.startswith("```"):
        first_newline = code.find("\n")
        if first_newline > 0:
            code = code[first_newline + 1 :]
        if code.endswith("```"):
            code = code[:-3].rstrip()

    # Validate it starts with a known diagram keyword; otherwise fall back
    valid_starts = ("graph ", "flowchart ", "erDiagram", "sequenceDiagram", "stateDiagram")
    if not any(code.startswith(s) for s in valid_starts):
        return (
            "```mermaid\n"
            "graph TD\n"
            "    A[Diagram generation failed]\n"
            f"    A --> B[\"Got: {code[:40]}...\"]\n"
            "```"
        )

    return f"```mermaid\n{code}\n```"


generate_diagram_tool = Tool(
    name="generate_diagram",
    description=(
        "Produce a Mermaid diagram (rendered visually in the UI) to illustrate "
        "a Salesforce concept. Use this when the question is about a process, "
        "an order of operations, object relationships, or a state lifecycle and "
        "a picture would help more than prose. Examples: 'show the trigger save "
        "order', 'diagram Account-Contact-Opportunity relationships', 'visualize "
        "the OAuth web server flow', 'state diagram for opportunity stages'. "
        "Input: a one-sentence description of what to diagram. Returns Mermaid "
        "syntax wrapped in a ```mermaid``` code fence."
    ),
    func=generate_diagram,
)
