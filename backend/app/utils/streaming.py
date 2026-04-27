"""Server-Sent Events streaming helpers."""
from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncIterator, Dict, Literal

from langchain_core.callbacks import AsyncCallbackHandler


EventType = Literal["thought", "tool_use", "tool_result", "token", "final_answer", "sources", "error", "done"]


def sse_format(event_type: str, data: Dict[str, Any]) -> str:
    """Serialize a payload as an SSE 'data: ...\\n\\n' frame with a typed event."""
    payload = json.dumps({"type": event_type, **data}, ensure_ascii=False)
    return f"event: {event_type}\ndata: {payload}\n\n"


class StreamingAgentCallbackHandler(AsyncCallbackHandler):
    """
    Async callback handler that pushes ReAct trace events into an asyncio Queue.
    The route handler reads the queue and yields SSE frames to the client.
    """

    def __init__(self, queue: asyncio.Queue) -> None:
        self.queue = queue

    async def on_agent_action(self, action, **kwargs) -> None:  # type: ignore[override]
        # action.log usually contains the model's preceding "Thought:" line
        thought = (getattr(action, "log", "") or "").strip()
        # Trim out the trailing "Action:" portion if present
        if "\nAction:" in thought:
            thought = thought.split("\nAction:")[0].strip()
        if thought.lower().startswith("thought:"):
            thought = thought[len("thought:"):].strip()

        if thought:
            await self.queue.put(sse_format("thought", {"text": thought}))

        await self.queue.put(
            sse_format(
                "tool_use",
                {"tool": action.tool, "input": str(action.tool_input)},
            )
        )

    async def on_tool_end(self, output: str, **kwargs) -> None:  # type: ignore[override]
        text = output if isinstance(output, str) else str(output)
        # Truncate noisy results in the trace; the agent still sees the full text
        preview = text if len(text) <= 1200 else text[:1200] + "…"
        await self.queue.put(sse_format("tool_result", {"text": preview}))

    async def on_agent_finish(self, finish, **kwargs) -> None:  # type: ignore[override]
        output = (finish.return_values or {}).get("output", "")
        await self.queue.put(sse_format("final_answer", {"text": output}))

    async def on_llm_error(self, error: BaseException, **kwargs) -> None:  # type: ignore[override]
        await self.queue.put(sse_format("error", {"text": f"LLM error: {error}"}))

    async def on_tool_error(self, error: BaseException, **kwargs) -> None:  # type: ignore[override]
        await self.queue.put(sse_format("error", {"text": f"Tool error: {error}"}))


async def queue_to_sse(queue: asyncio.Queue) -> AsyncIterator[str]:
    """Drain an asyncio.Queue of SSE frames until a 'done' sentinel is seen."""
    while True:
        item = await queue.get()
        if item is None:  # sentinel
            break
        yield item
