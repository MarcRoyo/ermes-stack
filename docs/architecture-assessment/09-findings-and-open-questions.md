# 09 · Responsibility matrix and findings

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

| Responsibility | Current owner | Shared boundary and evidence |
|---|---|---|
| Intent definitions and classification | Configuration files, MCP and router | MCP searches and scores. Router normalizes, checks and falls back. M/intent_classifier.py:60–138, R/RouterAgent.py:961–1067 |
| Agent discovery and selection | Router | Agent publishes card, router validates and selects a pair. R/discovery.py:11–24, R/skill_manager.py:119–217 |
| Skill selection and plan generation | Router LLM and schema validator | Agent descriptions and lexical ordering affect decisions. R/RouterAgent.py:1068–1141 |
| Execution management | Router SQLite plus A2A provider | Receipt, active task reference and reconciliation versus authoritative remote task. O/executions.py:104–170, O/task_client.py:19–100 |
| Domain extraction | Planner and financial agent | Typed fields plus agent SQL, regular expressions and extraction prompts. F/journal_query.py:31–159, F/financial_entry_common.py:21–46 |
| Selection recognition | Planner, router and financial agent | Flag, read-only phrase fallback and domain phrase checks. R/RouterAgent.py:1187–1202, F/FinancialAgent.py:558–646 |
| Selection resolution and previous results | Router | Latest handle by scoped key. MCP validates compatibility. R/RouterAgent.py:1236–1265, M/financial_datasets.py:119–128 |
| Selection persistence | MCP memory | Display dataset and optional snapshot. M/financial_datasets.py:91–212 |
| Conversation history | Router producer and MCP writer | Best-effort queue to Delta. R/RouterAgent.py:450–585, M/MCPCustomServer.py:926–1051 |
| Conversation state | Orchestrator | Replay store, transient routing state and durable task references have different keys and lifetimes. O/main.py:61–67, R/graphs.py:23–36 |
| Workflow and draft management | Financial agent and router | Budget state private to agent. Other draft dictionaries returned to router. F/budget_tasks.py:16–91, R/RouterAgent.py:1243–1251 |
| Confirmation | Router for declared policies, agent for financial drafts | Matching approvals, ready flags or interaction IDs. R/RouterAgent.py:1149–1163, F/budget_creation.py:150–184 |
| Domain validation | Agent, MCP and shared modules | Field, schema, version and relation checks. F/budgets.py:29–100, M/financial_records.py:24–123 |
| Authorization | PARTIAL | Principal and task-context checks. End-to-end per-record policy unverified. O/realtime/websocket.py:330–336, F/budget_tasks.py:93–107 |
| Final persistence | Agent and MCP | Direct Delta writes by both. F/journal_entries.py:205–288, M/financial_datasets.py:285–344 |
| Error recovery | Router, agent and storage helpers | Reconnect, status reconciliation, receipt checks, revision validation and idempotent budget save. R/RouterAgent.py:203–355,721–749, F/budgets.py:69–100 |

## Findings with architectural consequences

1. **IMPLEMENTED — reusable mechanisms already present.** The domain-to-skill registry, JSON Schema plan validation, task references, typed interaction descriptors, revisioned approvals, conversation-scoped locks and optimistic updates are separate working mechanisms. Budget creation demonstrates their combined use. Other draft skills use only a subset. See O/continuation.py:13–76, O/executions.py:61–170 and F/budget_tasks.py:16–91.
2. **PARTIAL — result semantics.** Planner visibility means the router has some ID. It does not imply journal compatibility, completeness, current version or MCP availability. SQL grouping and updates use different validity rules. A stale snapshot can still answer a report but cannot pass the version gate for updates. Evidence in M/financial_datasets.py:119–128,175–199,214–242.
3. **PARTIAL — distributed decision making.** Card descriptions, ranking, model output and agent phrase checks can choose different operations. Late rerouting does not recompute the original plan's bindings. The local router fallback is narrower than general language understanding and only covers optional reads. Evidence in R/skill_manager.py:185–217, R/RouterAgent.py:1187–1203 and F/FinancialAgent.py:558–646.
4. **PARTIAL — identity and replay.** For ordinary local commands without a reference the command router can omit Turn. A generated message ID need not equal a retried command ID. Receipt uniqueness applies to IDs actually reaching ExecutionRepository. Session isolation in that repository does not establish financial storage ownership. Evidence in O/realtime/command_router.py:184–193, O/executions.py:127–131,174–179.
5. **PARTIAL — persistence and scaling.** File locks and local SQLite transactions coordinate limited operations. Neither a shared volume nor Delta reconstructs process-local selections, card caches or pending approvals. A deployment with multiple replicas would depend on which process served each step. No claim is made about actual replica counts. Evidence in S/compose.yml:93–103,216–230,303–320 and M/financial_datasets.py:113–129.
6. **PARTIAL — coupling and latency.** MCP compiles agent-owned Python files into its image. Both writers depend on matching Arrow schemas, path names and locks. Fresh clients, serial model calls, Arrow materialization and journal overwrite are visible cost centers. Only the aggregate timing evidence in section 08 quantifies observed duration. See M/Dockerfile final stage, F/data_selection_client.py:54–96 and M/financial_datasets.py:142–185,285–336.
7. **NOT IMPLEMENTED in scope.** No general multi-action planner, historical table selector, agent-independent durable snapshot registry, shared transaction across agent/MCP stores or universal permission enforcement was identified. The basis is the concrete plan, registry and execution shapes in sections 02, 04 and 06.

## Open evidence questions

**UNKNOWN** — Which source revisions built each image? Which principal does the deployed gateway supply? What Milvus corpus and checkpoint revision served each request? What was the exact plan, selected ID and process lifetime during the reported failure? Which retention and backup settings protect SQLite and Delta? How often do fallback, truncation and stale selection failures occur across representative workloads? Can a single trace be followed across all services under a controlled request? These remain open because package versions, static code and sampled span durations do not establish those facts.
