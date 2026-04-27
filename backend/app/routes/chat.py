"""POST /chat — streaming agent endpoint."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.agent.executor import format_history, get_agent_executor
from app.agent.tools import get_sources, reset_sources
from app.models.schemas import ChatRequest, ChatResponse, SourceCitation
from app.utils.streaming import StreamingAgentCallbackHandler, sse_format


router = APIRouter()
log = logging.getLogger(__name__)


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    Run the ReAct agent on the user's message. If `stream=True` (default),
    stream every reasoning step + the final answer back as SSE events.
    Otherwise return a single JSON response.
    """
    if request.stream:
        return StreamingResponse(
            _stream_agent(request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",  # disable nginx buffering
                "Connection": "keep-alive",
            },
        )
    return await _run_agent_sync(request)


async def _run_agent_sync(request: ChatRequest) -> ChatResponse:
    """Non-streaming path — runs the agent and returns the consolidated result."""
    reset_sources()
    executor = get_agent_executor()
    history = format_history([m.model_dump() for m in request.history])

    try:
        result = await executor.ainvoke(
            {"input": request.message, "chat_history": history}
        )
    except Exception as e:
        log.exception("agent failed")
        raise HTTPException(status_code=500, detail=f"Agent error: {e}") from e

    answer = result.get("output", "")
    trace = []
    for step in result.get("intermediate_steps", []) or []:
        action, observation = step
        trace.append(
            {
                "tool": getattr(action, "tool", ""),
                "tool_input": str(getattr(action, "tool_input", "")),
                "log": getattr(action, "log", ""),
                "observation": str(observation)[:1200],
            }
        )
    sources = [SourceCitation(**s) for s in get_sources()]
    return ChatResponse(answer=answer, sources=sources, trace=trace)


async def _stream_agent(request: ChatRequest) -> AsyncIterator[str]:
    """Run the agent and yield SSE frames for each reasoning step."""
    reset_sources()
    queue: asyncio.Queue = asyncio.Queue()
    handler = StreamingAgentCallbackHandler(queue)
    executor = get_agent_executor()
    history = format_history([m.model_dump() for m in request.history])

    async def runner() -> None:
        try:
            await executor.ainvoke(
                {"input": request.message, "chat_history": history},
                config={"callbacks": [handler]},
            )
        except Exception as e:
            log.exception("agent stream failed")
            await queue.put(sse_format("error", {"text": str(e)}))
        finally:
            # Push sources, then a 'done' frame, then the sentinel.
            sources = get_sources()
            await queue.put(sse_format("sources", {"sources": sources}))
            await queue.put(sse_format("done", {}))
            await queue.put(None)

    task = asyncio.create_task(runner())

    try:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield item
    finally:
        if not task.done():
            task.cancel()
