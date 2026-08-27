# LLM Tool-Using Agent (with Human-in-the-Loop Approval)

![CI](https://github.com/weitingyen168/llm-tool-agent/actions/workflows/ci.yml/badge.svg)

A small, provider-agnostic AI agent that reasons in a loop, calls **tools** to
get things done, and — crucially — **asks a human to approve any side-effecting
action** before it runs. Pairs naturally with any tool source, including MCP
servers.

> Clean-room implementation demonstrating a safe tool-using agent pattern.
> **No data or fabricated examples** — the demo tools are trivial (`add`,
> `save_note`).

## Why the approval gate matters
Autonomous agents are useful right up until they *do* something irreversible.
This agent separates **read** tools (run freely) from **write** tools
(`requires_approval=True`), which are gated behind a human yes/no before they
execute. That single boundary is what makes an agent safe to deploy.

## How it works
```
user ─▶ Agent.run()
          │  ┌───────────────────────────────────────────┐
          └─▶│ loop (bounded by max_steps):               │
             │   LLM.complete(messages, tool schemas)     │
             │     ├─ final text? -> return               │
             │     └─ tool call?                          │
             │          ├─ read tool  -> run              │
             │          └─ write tool -> Approver.approve │
             │               approved -> run              │
             │               denied   -> tell the model   │
             └───────────────────────────────────────────┘
```

The agent depends only on an `LLMClient` protocol, so it's provider-agnostic
(OpenAI or any compatible gateway) and trivially testable with a fake client.

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # add your OPENAI_API_KEY
python -m agent.cli
```

## Add your own tool
```python
registry.register(Tool(
    name="search",
    description="Search the knowledge base.",
    parameters={"type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"]},
    handler=my_search_fn,
    requires_approval=False,   # read-only -> no gate
))
```
Point `handler` at an MCP server's tool call to turn this into an MCP client
agent (e.g. against my `rag-mcp-server`).

## Tests
```bash
python tests/test_approval.py
python tests/test_agent.py
# or: pytest -q
```
Tests use a scripted fake LLM — no API key, no network, no data.

## Design notes
- **Dependency-inverted LLM**: the loop knows nothing about OpenAI specifics.
- **Bounded loop** (`max_steps`) so a misbehaving model can't spin forever.
- **Errors are returned to the model**, not raised, so the agent can recover.

## License
MIT © 2026 Wei-Ting Yen
