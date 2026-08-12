"""CLI: a small REPL wiring a real LLM to example tools.

    python -m agent.cli

Requires OPENAI_API_KEY (and optionally OPENAI_BASE_URL / OPENAI_MODEL), which
you can put in a .env file (see .env.example).
"""
from __future__ import annotations

import os

from agent.approval import Approver
from agent.core import Agent
from agent.llm import OpenAIClient
from agent.tools import Tool, ToolRegistry


def _save_note(text: str) -> str:
    with open("notes.txt", "a", encoding="utf-8") as fh:
        fh.write(text.rstrip() + "\n")
    return "note saved to notes.txt"


def build_registry() -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(Tool(
        name="add",
        description="Add two numbers and return the sum.",
        parameters={
            "type": "object",
            "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
            "required": ["a", "b"],
        },
        handler=lambda a, b: a + b,
    ))
    reg.register(Tool(
        name="save_note",
        description="Append a note to notes.txt on disk.",
        parameters={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
        handler=_save_note,
        requires_approval=True,  # write action -> human approval gate
    ))
    return reg


def main() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:
        pass

    llm = OpenAIClient(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    agent = Agent(llm, build_registry(), Approver())
    print("Tool-using agent (Ctrl-C to exit). Try: 'add 2 and 3', or 'save a note'.")
    while True:
        try:
            question = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question:
            print("agent>", agent.run(question))


if __name__ == "__main__":
    main()
