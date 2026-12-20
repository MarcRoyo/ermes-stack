# 00 · Executive summary

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

> **Subsequent implementation** — See the [selection responsibility update](ERMES_ARCHITECTURE_CONTEXT.md#implementation-update--selection-responsibility) for the current five-result history, agent-owned resolution, payloads and truncation policy. The assessment below records the earlier baseline.

**Snapshot 20 December 2026** — Assessment only. The crucial distinction is between a conversational reference, a saved set of rows and a workflow. Each has a different owner and recovery behavior.

* The Python orchestrator routes a new turn through intent retrieval, optional classification by a language model and a constrained one-skill plan. An active A2A task can bypass both classifiers and planning. There is no general multi-step plan interpreter in this path (R/RouterAgent.py:690–773,1041–1235).
* The financial agent publishes 19 skills. It builds SQL and chooses tools in code. MCP owns bounded query snapshots, rule application and several record writes. The agent also writes directly to shared Delta tables. The server is only one of the writers (F/FinancialAgent.py:155–329,453–688, M/financial_datasets.py:113–340).
* The router remembers one latest result ID per conversation owner, domain and agent. Only certain individual journal results carry the internal rows needed for grouping or bulk changes. A valid account table can replace the journal reference. A report over a truncated selection only sees retained rows (R/RouterAgent.py:1187–1203,1236–1265, M/financial_datasets.py:104–199).
* Budget creation already has durable continuation, revision checks and replay protection across two SQLite stores. Generic financial drafts, pending planner approval and previous result handles remain in process memory. Saving messages to Delta does not reconstruct them (O/executions.py:104–170, F/budget_tasks.py:16–107, R/graphs.py:23–36).
* The most consequential evidence gap is the running system. Container package metadata, one deployed router marker and aggregate span durations were checked. No customer records or message content were extracted. The assessment establishes supported paths and failure conditions. It cannot attribute a specific incident to a particular planner output or restart.

## Reproducibility

Repositories are sibling checkouts under the common workspace parent. The following inventory includes status-only discovery. Source inspection concentrated on agents, orchestrator, MCP, backend, stack and telemetry. Evaluation was checked for deployment context. CLI, docs repository, frontend, llama.cpp wrapper and TTS were inventoried only. Their runtime roles below derive from Compose. No requested checkout was inaccessible. Live volumes, secrets, production records, model weights, application logs and telemetry content fields were intentionally outside scope. Selected non-record configuration under `~/.local/share/ermes/config-agent` was readable, with no Git revision assumed.

| Checkout | Branch | HEAD | At entry |
|---|---|---|---|
| ermes-agents | master | c6fb922543d0a4dad2ae279f5ff1cb2ba75a48e9 | Clean |
| ermes-backend | master | e6e24e8b696e37815160ef4af0f33f0377bf5b75 | Clean |
| ermes-cli | master | 5360dc8c8d17d691b28d2abe0b4d886bb93fdc90 | Clean |
| ermes-docs | master | 4feb90f2a00e5839455fbf58ea5508f8b62ec350 | Clean |
| ermes-evaluation | master | 730a2ed12c7c25099c54dc36134244f88a5ef2d4 | Clean |
| ermes-frontend | master | 9c6d60306695f222001abd0d4003f9768cc404b2 | Clean |
| ermes-llamacpp | master | d0cbb3567d43934ae8d10df162d063e2c127c118 | Clean |
| ermes-mcp | master | 1aa4ce272b0323452ad6e1707c48d85525503f24 | Clean |
| ermes-orchestrator | master | 90f58db1d9d8e2407364ff3b02e96f7d2f8598a7 | Two existing edits |
| ermes-stack | master | 303398068d0532e98108354f0b4f16871eb81e90 | Clean |
| ermes-telemetry | master | 4f5f45655fc72de3696d7806a8751884c12bbcf0 | Clean |
| ermes-tts | master | 3e1b6b4820c5f55f0d677cde26baf915708f50b3 | Clean |

O/agents/RouterAgent/RouterAgent.py (+11/−1) and ermes-orchestrator/tests/test_router_planning.py (+24/−0) predate the assessment. Both are included in observed working-tree behavior. In particular the explicit-selection fallback is absent from the recorded orchestrator HEAD. A read-only source check inside ermes-stack-orchestrator-1 found no `previous_selection =` marker in the deployed RouterAgent.py. This instance lacks the working-tree fallback. No service was restarted. S/docs/STATEFUL_WORKFLOWS.md:1–9 labels a pilot as a proposal (**DOCUMENTED**). The task code and tests provide stronger evidence of what now exists.
