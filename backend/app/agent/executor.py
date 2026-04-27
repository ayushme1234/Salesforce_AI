"""LangChain ReAct AgentExecutor wired to Llama via Groq (free tier)."""
from __future__ import annotations

import os
from functools import lru_cache
from typing import List

from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq

from app.agent.tools import ALL_TOOLS


GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


REACT_PROMPT = PromptTemplate.from_template(
    """You are an AI Salesforce Assistant. You answer questions about Salesforce
configuration, administration, Apex, SOQL, LWC, flows, and best practices by
reasoning step-by-step and using tools when appropriate.

You have access to the following tools:

{tools}

Use the following format strictly:

Question: the input question you must answer
Thought: reason about what to do; decide whether you need a tool
Action: the action to take, must be exactly one of [{tool_names}]
Action Input: the input string for the action
Observation: the result of the action
... (Thought / Action / Action Input / Observation can repeat 1-3 times)
Thought: I now know the final answer
Final Answer: the final answer to the user, in clear markdown

Routing guidance:
- For Salesforce concepts, configuration, or platform questions -> search_docs
- For requests for code samples (Apex, SOQL, LWC, formulas) -> get_code_snippet
- For questions about processes, order of operations, object relationships,
  state transitions, or anything where a picture is worth 1000 words ->
  generate_diagram (this tool produces a Mermaid diagram rendered visually)
- For greetings, generic small-talk, or non-Salesforce questions -> direct_answer
- You can use multiple tools in sequence — e.g. search_docs to gather info,
  then generate_diagram to visualise the relationships, then summarize.
- Do not call the same tool more than twice in a row.

Conversation so far:
{chat_history}

Begin!

Question: {input}
Thought:{agent_scratchpad}"""
)


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    """Cached ChatGroq instance configured for ReAct."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Get a free key at https://console.groq.com "
            "and set it in your .env or in your hosting platform's environment variables."
        )
    return ChatGroq(
        model=GROQ_MODEL,
        api_key=api_key,
        temperature=0.1,
        # `stop` makes the model halt after producing an Observation token
        # so the agent framework can run the tool.
        stop_sequences=["\nObservation:", "\nObservation"],
    )


@lru_cache(maxsize=1)
def get_agent_executor() -> AgentExecutor:
    """Build (and cache) the ReAct AgentExecutor."""
    llm = get_llm()
    agent = create_react_agent(llm=llm, tools=ALL_TOOLS, prompt=REACT_PROMPT)
    executor = AgentExecutor(
        agent=agent,
        tools=ALL_TOOLS,
        verbose=False,
        handle_parsing_errors=(
            "Output could not be parsed. Re-emit your response in the strict "
            "Thought / Action / Action Input format, or finish with 'Final Answer:'."
        ),
        max_iterations=5,
        early_stopping_method="force",
        return_intermediate_steps=True,
    )
    return executor


def format_history(history: List[dict]) -> str:
    """Render prior turns as plain text for the prompt's chat_history slot."""
    if not history:
        return "(no prior turns)"
    lines: List[str] = []
    for msg in history[-10:]:
        role = msg.get("role", "user").capitalize()
        content = (msg.get("content") or "").strip()
        if content:
            lines.append(f"{role}: {content}")
    return "\n".join(lines) if lines else "(no prior turns)"
