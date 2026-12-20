# 08 · Performance, observability and verification

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

## Measured evidence

**Observed, 20 December 2026.** Read-only aggregation across three retained ~/.local/share/ermes/telemetry/traces*.jsonl exports at inspection time. Each sample is a span duration (endTimeUnixNano minus startTimeUnixNano divided by one million). Rows include all matching spans regardless of success or request type. The mcp.* row below only groups mcp.write.* names. No content, request IDs, customer values or individual trace records are reproduced.

| Span | Count | Median ms | Maximum ms |
|---|---:|---:|---:|
| llm.routing_plan | 56 | 11090.78 | 94911.90 |
| routing.plan | 56 | 11100.63 | 94923.52 |
| a2a.send | 55 | 483.75 | 3640.84 |
| conversation.turn | 56 | 12050.45 | 95969.91 |
| mcp.* | 152 | 235.16 | 803.02 |
| continuation.resolve | 55 | 0.03 | 0.21 |
| milvus.search | 55 | 406.11 | 1035.08 |
| intent.classification | 55 | 406.38 | 1036.18 |

This is a rolling convenience sample. Nested spans overlap. Do not add medians, equate counts with distinct users, assume identical traffic across releases or interpret the maximum as a service guarantee. Routing-model time was the largest measured median among the main stages. The milvus.search span includes the MCP bridge and embedding work. It does not isolate database time. No matching llm.intent_fallback or workflow.* spans were found in this sample. No trace ID containing conversation.turn also contained a sampled workflow.* or mcp.write.* span. The sample cannot demonstrate that every request lacked propagation or explain the specific reported responses.

## Static estimates for a warm healthy deployment

Counts are logical operations per successful turn, excluding discovery, transport initialization, retries and background persistence. Each new eligible turn normally has one subject resource call, one embedding, one index description, one Milvus search and one routing generation. Fallback adds up to one intent model decision on this code path. An unavailable MCP can skip vector work entirely. Empty plans can lead to another streamed chat completion. An SDK retry or internal model request can change physical counts.

| Path | Routing LLM | Financial LLM | A2A | Financial MCP | Storage work |
|---|---:|---:|---:|---:|---|
| Bank list | 1 | 0 | 1 | 2 | Two Arrow source loads, one join, cached get |
| Monthly journal | 1 | 0 for exact pattern, otherwise 1 | 1 | 2 | One journal read and SQL |
| Distribution over saved rows | 1 | 0 | 1 | 2 | Arrow snapshot, one aggregate, cached get |
| Distribution over dates | 1 | 1 | 1 | 2 | Date extraction then journal read and SQL |
| Assignment by ID | 1 | 0 | 1 | 1 | Categories and journal reads, journal overwrite on success |
| Budget creation start | 1 | 0 | 1 | 0 | Router receipt/active lookup and execution insert, agent SQLite transaction |
| Budget resume | 0 | 0 | 1 | 0 | No classifier search. SQLite checks and transitions. Delta read/write at commit or recovery. |
| Generic record edit | 1 | depends on input | 1 | lookup, check or save depending on stage | Version checks and entity-specific writes |

Evidence is R/RouterAgent.py:690–773,961–1140,1176–1235, F/FinancialAgent.py:155–329, F/data_selection_client.py:54–161, M/intent_classifier.py:74–102 and M/financial_datasets.py:119–199. One Delta source load can touch many files. No physical I/O counts were measured.

**Critical path.** Discovery is concurrent at startup. Intent, plan, A2A, financial extraction when needed, SELECT registration and get normally run in sequence. R/RouterAgent.py:69–79,186–355,450–585 maintains a background FastMCP connection with reconnect backoff from 1 to 10 seconds. Its async lock serializes operations including history writes. History uses a 1000-item queue and 3-second persistence bridge. Full queues can drop messages. Generic MCP bridge default is 5 seconds, subject lookup 15, domain and example reads 6 each. R/RouterAgent.py:1267 and O/task_client.py:65 use fresh HTTP clients with 40-second timeouts. F/data_selection_client.py:54–96 initializes a fresh session per operation, with 15 seconds for the selection pair and 30 for a single tool. F/journal_query.py:137–159 uses a 25-second URL timeout. Sequential inner calls can exceed an outer deadline. No automatic exactly-once retry can be inferred.

## Instrumentation

O/executions.py:17–58 permits local OTLP HTTP export at the configured collector endpoint, otherwise a no-op tracer. BatchSpanProcessor and OpenInference attributes accompany conversation.turn, conversation.response, conversation.state.load/update, continuation.resolve, execution.resume/cancel/reconcile, intent.normalize, intent.classification, milvus.search, routing.plan, llm.routing_plan, a2a.send and a2a.task.continue. R/RouterAgent.py:672–748,961–1067,1216–1222 attaches session/message, decision, classifier evidence, agent and skill attributes. Error handling includes type-only status and logs in several paths. ERMES_TRACE_CONVERSATIONS=true in S/compose.yml:93–97 enables content capture. M/MCPCustomServer.py:1313–1320 also logs decoded questions. Raw exports and logs can therefore contain sensitive text.

F/budget_creation.py:20–35,169–198 and F/budget_tasks.py:50–91 emit workflow.state.load, transition, extract_fields, validate, confirm, commit and state.persist under the workflow prefix. M/write_tracing.py:14–49 wraps storage operations in mcp.write.* spans with OK/ERROR and suppresses exception details. T/collector.yaml:1–23 accepts OTLP HTTP on 4318 with 524288-byte body limit and sends traces to Phoenix at evaluation:6006 and rotating JSONL files (1 MB, two backups). No corresponding metrics pipeline or reliable cross-service trace-context injection/extraction was verified in the inspected A2A and MCP clients. Session, command, generation, message, task and trace identifiers serve different scopes.

## Test record

All commands used PYTHONDONTWRITEBYTECODE=1 and existing environments. Results are local, without a live financial query or real model inference.

| Working directory and command | Observed |
|---|---|
| ermes-orchestrator · `.venv/bin/python -m pytest -p no:cacheprovider -q tests/test_{router_planning,execution_continuity,budget_integration,information_normalization}.py --disable-warnings -rs` (Bash) | 84 passed, 1 skipped, 31 warnings. Missing pyarrow in that interpreter skipped test_budget_creation_over_a2a. |
| ermes-mcp · `../ermes-orchestrator/.venv/bin/python -m unittest discover -s tests` | 6 passed |
| ermes-agents/agents/financial-agent · `PYTHONPATH=/tmp/ermes-cat-deps python3 -m unittest discover` | 24 passed with pre-existing temporary libraries |

ermes-orchestrator/tests/test_router_planning.py uses synthetic cards, AsyncMock model plans and transport fixtures. It covers discovery, validation, selection scope, attachments, confirmation, drafts and the local fallback. tests/test_execution_continuity.py:93–230 exercises a survey provider, SQLite reopen, concurrent duplicates, owner/version binding, conflict, cancellation and reconciliation. tests/test_budget_integration.py:13 onward contains a cross-checkout ASGI budget test with temporary Delta and simulated restart. M/tests/test_intent_classifier.py checks scoring and search with supplied candidates and mocks. F/test_budget_creation.py:31–109 covers edits, recovery, Spanish, cancellation, isolation and spans. F/test_budgets.py and test_financial_goals.py exercise local persistence/valuation. F/test_journal_query.py:8–145 checks SQL selection and dispatch using mocks. Its aggregation example uses SQLite, not the complete DuckDB/MCP pipeline.

No production end-to-end run was performed. Missing evidence includes a real multilingual model accuracy benchmark, multiple-worker selection continuity, large-selection aggregate completeness, authenticated user separation through every hop and crash injection at each cross-store boundary.
