# Agent API

Install from the repository root, configure `.env`, then:

```python
from codex_db.agent import DatabaseAgent

agent = DatabaseAgent.from_env()
result = agent.ask("What was India's wheat production in 2020?", history=[])
```

`result` contains `status`, `answer`, `data` (original database rows), `warnings`,
and `trace` (actual tool calls and results). Status is `ok`, `no_data`,
`needs_clarification`, or `error`. An optional `on_progress` callback receives
plain progress messages. History is a bounded list of role/content messages.

Four request-local STDIO MCP tools inspect schema, search actual metadata,
execute guarded SELECT queries, and verify stored result IDs. The model never
supplies the authoritative result table. Callers should display units and scope,
show warnings, and handle clarification/error states explicitly.

Implementation is under `src/codex_db`. Official CLI and configuration are
project-owned under ignored `.runtime`; no local Codex Mix customization is included.
