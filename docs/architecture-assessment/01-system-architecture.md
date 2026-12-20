# 01 · System architecture

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

**CONFIGURED** — S/compose.yml:1–456 is the service inventory. Lines 12–134 wire frontend, FastAPI backend and orchestrator. Lines 135–245 define speech output, music, configuration and financial agents. Lines 246–340 configure evaluation, evaluation UI, telemetry and MCP. Lines 341–456 define etcd, MinIO, standalone Milvus and llama-server. Documentation is also a service. These are service declarations, not a census of running processes.

```mermaid
flowchart LR
  UI[Frontend] <-->|WebSocket v1| B[Backend gateway]
  B <-->|internal WebSocket| O[Orchestrator]
  O -->|A2A JSON RPC| F[Financial agent]
  O -->|A2A| A[Music and config agents]
  O -->|MCP resources and tools| M[FastMCP]
  F -->|MCP HTTP| M
  O -->|chat completions| L[llama.cpp]
  F -->|extraction and SQL| L
  O --> E[(SQLite executions)]
  F --> W[(SQLite workflows)]
  F --> D[(Shared financial Delta)]
  M --> D
  M --> V[(Milvus intents)]
  V --> K[etcd and MinIO]
  O -.->|queued history via MCP| M
  M --> H[(Chat Delta)]
  O -.-> C[OTLP collector]
  F -.-> C
  M -.-> C
  C --> P[Phoenix and rotating file]
```

Solid edges are request/response dependencies or storage access. The WebSocket is bidirectional and asynchronous. Dotted edges are background operations. Awaited A2A and MCP calls remain on the critical path even when performed with asynchronous clients. B/realtime/websocket.py:40–147,222–248 relays frames in both directions. O/realtime/command_router.py:121–199 schedules generation separately from the receiver. Agent execution uses threads for blocking Python and storage calls (F/FinancialAgent.py:485–655).

**Configuration and dependency boundaries.** RouterAgent.__init__ (R/RouterAgent.py:117–175) configures Pydantic AI OpenAIChatModel with OpenAIProvider at LLAMA_BASE_URL plus /v1, model alias gemma-3-4b-it-GGUF. The active Agent is constructed without an MCP toolset. F/journal_query.py:137–159 sends its own JSON chat completion, temperature zero, model override ERMES_FINANCIAL_QUERY_MODEL. S/compose.yml:404–429 selects the model file, projection file, GPU layers and context size (default 8192). The alias does not identify a verified loaded checkpoint. Embeddings use the PyMilvus model helper inside MCP, separately from chat generation (M/MCPCustomServer.py:446–470).

The shared runtime interfaces are A2A, HTTP MCP, JSON, Arrow and Delta. No common Ermes SDK package was found governing all services. M/Dockerfile final COPY directives and S/compose.yml:303–320 import domain_registry.py from the configuration agent and patrimony_admin.py, financial_ids.py, bank_accounts.py and bank_accounts_admin.py from the financial agent at image build time. An agent checkout change alone does not update the copies inside an existing MCP image. The same host financial directory is mounted at /data and /financial-data. The config tree is read-only in MCP. Execution SQLite and MCP conversation data have separate mounts (S/compose.yml:93–102,216–230,317–320).

**Identity is PARTIAL.** B/main.py:123–134 and B/realtime/websocket.py:230–248 accept and relay a socket. B/realtime/orchestrator_ws.py:25–45 opens a second connection. O/realtime/websocket.py:332–336 uses an authenticated principal when present. Otherwise the command router defaults to local. O/executions.py:174–179 represents server-owned identity separately from client session IDs. There is no demonstrated end-to-end authenticated subject forwarded by this gateway to financial tools. A task context digest scopes routing. It is not proof of authorization. The deployed ingress, network access rules and effective tenancy remain UNKNOWN.
