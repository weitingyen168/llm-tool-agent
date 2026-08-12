"""The agent: a bounded tool-use loop with a human approval gate."""
from __future__ import annotations

import json

from agent.llm import LLMClient
from agent.tools import ToolRegistry

DEFAULT_SYSTEM = (
    "You are a helpful assistant. Use the provided tools when they help answer "
    "the user. When you have the answer, reply in plain text."
)


class Agent:
    def __init__(self, llm: LLMClient, registry: ToolRegistry, approver,
                 max_steps: int = 8, system: str | None = None):
        self.llm = llm
        self.registry = registry
        self.approver = approver
        self.max_steps = max_steps
        self.system = system or DEFAULT_SYSTEM

    def run(self, user_input: str) -> str:
        messages: list[dict] = [
            {"role": "system", "content": self.system},
            {"role": "user", "content": user_input},
        ]

        for _ in range(self.max_steps):
            resp = self.llm.complete(messages, self.registry.schemas())

            if not resp.tool_calls:
                return resp.content or ""

            messages.append({
                "role": "assistant",
                "content": resp.content or "",
                "tool_calls": [
                    {
                        "id": c.id,
                        "type": "function",
                        "function": {"name": c.name, "arguments": json.dumps(c.arguments)},
                    }
                    for c in resp.tool_calls
                ],
            })

            for call in resp.tool_calls:
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": self._run_tool(call.name, call.arguments),
                })

        return "stopped: reached max steps without a final answer"

    def _run_tool(self, name: str, arguments: dict) -> str:
        tool = self.registry.get(name)
        if tool is None:
            return f"error: unknown tool '{name}'"
        if tool.requires_approval and not self.approver.approve(name, arguments):
            return "denied: the user did not approve this action"
        try:
            return str(tool.handler(**arguments))
        except Exception as exc:  # surface errors back to the model, don't crash
            return f"error: {exc}"
