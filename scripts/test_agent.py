#!/usr/bin/env python3
"""CLI: send a single message through the agent and print the trace.

Usage:
  python scripts/test_agent.py "How do I write a validation rule?"

Requires GROQ_API_KEY in your environment or backend/.env.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path


async def run(message: str) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    backend_dir = repo_root / "backend"
    sys.path.insert(0, str(backend_dir))

    try:
        from dotenv import load_dotenv

        env_path = backend_dir / ".env"
        if env_path.exists():
            load_dotenv(env_path)
    except ImportError:
        pass

    import os
    if not os.getenv("GROQ_API_KEY"):
        print("✗ GROQ_API_KEY is not set. Get a free key at https://console.groq.com")
        print("  and either export it or add it to backend/.env")
        return 1

    from app.agent.executor import format_history, get_agent_executor
    from app.agent.tools import get_sources, reset_sources

    reset_sources()
    executor = get_agent_executor()
    history = format_history([])

    print(f"\n💬 USER: {message}\n")
    print("⏳ Running agent…\n")

    result = await executor.ainvoke({"input": message, "chat_history": history})

    print("─" * 60)
    print("🧠 INTERMEDIATE STEPS")
    print("─" * 60)
    for i, step in enumerate(result.get("intermediate_steps") or [], start=1):
        action, observation = step
        print(f"\nStep {i}:")
        print(f"  Tool:        {action.tool}")
        print(f"  Tool Input:  {action.tool_input}")
        print(f"  Log:         {(action.log or '').strip()[:200]}")
        obs = str(observation)
        print(f"  Observation: {obs[:300]}{'…' if len(obs) > 300 else ''}")

    print("\n" + "─" * 60)
    print("✅ FINAL ANSWER")
    print("─" * 60)
    print(result.get("output", "(no output)"))

    sources = get_sources()
    if sources:
        print("\n" + "─" * 60)
        print("📚 SOURCES")
        print("─" * 60)
        for s in sources:
            print(f"  • {s.get('source')} (score={s.get('score')})")
    print()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Test the agent locally")
    parser.add_argument("message", help="Message to send to the agent")
    args = parser.parse_args()
    return asyncio.run(run(args.message))


if __name__ == "__main__":
    sys.exit(main())
