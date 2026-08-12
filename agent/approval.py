"""Human-in-the-loop approval gate for side-effecting tool calls."""
from __future__ import annotations

from typing import Callable


class Approver:
    """Prompts a human before a gated tool runs. IO is injectable for testing."""

    def __init__(self, input_fn: Callable[[str], str] = input,
                 output_fn: Callable[[str], None] = print):
        self._input = input_fn
        self._output = output_fn

    def approve(self, tool_name: str, arguments: dict) -> bool:
        self._output(f"\n[approval needed] {tool_name}({arguments})")
        answer = self._input("Approve this action? [y/N] ").strip().lower()
        return answer in ("y", "yes")


class AutoApprover:
    """Non-interactive approver (tests / trusted batch runs)."""

    def __init__(self, decision: bool = True):
        self.decision = decision

    def approve(self, tool_name: str, arguments: dict) -> bool:
        return self.decision
