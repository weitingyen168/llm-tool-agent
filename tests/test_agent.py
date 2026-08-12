import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.approval import AutoApprover  # noqa: E402
from agent.core import Agent  # noqa: E402
from agent.llm import LLMResponse, ToolCall  # noqa: E402
from agent.tools import Tool, ToolRegistry  # noqa: E402


class FakeLLM:
    """Returns scripted responses; records the messages it was given."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.seen = []

    def complete(self, messages, tools):
        self.seen.append(list(messages))
        return self._responses.pop(0)


def _registry(handler=lambda a, b: a + b, requires_approval=False):
    reg = ToolRegistry()
    reg.register(Tool(
        name="add",
        description="add",
        parameters={"type": "object",
                    "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                    "required": ["a", "b"]},
        handler=handler,
        requires_approval=requires_approval,
    ))
    return reg


def test_calls_tool_then_returns_final_answer():
    llm = FakeLLM([
        LLMResponse(tool_calls=[ToolCall(id="1", name="add", arguments={"a": 2, "b": 3})]),
        LLMResponse(content="The sum is 5."),
    ])
    agent = Agent(llm, _registry(), AutoApprover(True))
    out = agent.run("add 2 and 3")
    assert out == "The sum is 5."
    # The tool result (5) was fed back to the model on the second call.
    tool_msgs = [m for m in llm.seen[1] if m.get("role") == "tool"]
    assert tool_msgs and tool_msgs[0]["content"] == "5"


def test_denied_approval_blocks_tool():
    ran = {"v": False}

    def handler(text):
        ran["v"] = True
        return "did it"

    reg = ToolRegistry()
    reg.register(Tool(
        name="save",
        description="save",
        parameters={"type": "object", "properties": {"text": {"type": "string"}},
                    "required": ["text"]},
        handler=handler,
        requires_approval=True,
    ))
    llm = FakeLLM([
        LLMResponse(tool_calls=[ToolCall(id="1", name="save", arguments={"text": "x"})]),
        LLMResponse(content="ok"),
    ])
    agent = Agent(llm, reg, AutoApprover(False))
    out = agent.run("save x")
    assert out == "ok"
    assert ran["v"] is False  # handler never executed
    tool_msgs = [m for m in llm.seen[1] if m.get("role") == "tool"]
    assert "denied" in tool_msgs[0]["content"]


def test_unknown_tool_is_reported():
    llm = FakeLLM([
        LLMResponse(tool_calls=[ToolCall(id="1", name="nope", arguments={})]),
        LLMResponse(content="done"),
    ])
    agent = Agent(llm, _registry(), AutoApprover(True))
    assert agent.run("x") == "done"
    tool_msgs = [m for m in llm.seen[1] if m.get("role") == "tool"]
    assert "unknown tool" in tool_msgs[0]["content"]


def test_stops_at_max_steps():
    # Always asks for a tool -> never returns a final answer.
    class Loop:
        def complete(self, messages, tools):
            return LLMResponse(tool_calls=[ToolCall(id="1", name="add", arguments={"a": 1, "b": 1})])

    agent = Agent(Loop(), _registry(), AutoApprover(True), max_steps=3)
    assert "max steps" in agent.run("loop forever")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("agent tests passed")
