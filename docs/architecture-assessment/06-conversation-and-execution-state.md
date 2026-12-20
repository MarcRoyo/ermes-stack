# 06 · Conversation and execution state

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

## Sources of truth

Each row identifies the component that reads and writes the state unless noted otherwise. “Process” means restart loses it. No explicit expiry was found for the SQLite or Delta records below. Actual backup, vacuum and retention schedules are UNKNOWN.

| State | Owner and representation | Scope and lifecycle | Evidence |
|---|---|---|---|
| Input and replay | Orchestrator InMemorySessionEventStore, event bus | Session sequence, 1000 events, subscriber queue 256. Connection control has no replay sequence. | O/main.py:61–67, O/realtime/event_store.py:27–69, websocket.py:27–48 |
| Identity and message | CommandEnvelope, Turn and ReplyReference | Session plus server identity. Authenticated or referenced turns can use command.id. Default Turn generates UUID hex and user local. | O/realtime/command_router.py:179–197, O/executions.py:174–179 |
| Transcript | Router queue to MCP save_chat_conversation_item | UTC capture_time, session_id, user_id, who_talks, message. Append Delta, best effort. Sessionless fallback string. | R/RouterAgent.py:450–585, M/MCPCustomServer.py:64–87,926–1051 |
| Active routing hints | Router conversation_states keyed (user_id, session_id) | ConversationExecutionState.last_skill, draft_intent, pending_intent. Process. No permanent active agent for ordinary messages. | R/graphs.py:23–36, R/RouterAgent.py:690–717,1041–1097 |
| Generic confirmation | Router pending_plan and pending_message | One prior request, consumed at next planning attempt. Original arguments restored on matching approval. | R/RouterAgent.py:1044–1048,1149–1163 |
| Non-task drafts | Agent produces DataPart, router retains kind and draft plus draft_owner | One current draft. Injected only into matching agent and skill. A matching null clears it. Process. | R/RouterAgent.py:1201–1205,1236–1251, F/financial_entry.py:45–104 |
| Latest table handle | Router selections dictionary | One string per (domain, agent) inside conversation. Valid table ID overwrites. No table history, type or row data in this map. | R/RouterAgent.py:1187–1202,1251–1263 |
| Query results | MCP DatasetRegistry | Global per registry in one process. Bounded by count. Agent reads by ID. No owner/session field. | M/financial_datasets.py:91–242 |
| Receipts and previous executions | Orchestrator SQLite, executions and receipts | Message claims by owner/conversation/message. Execution rows unique by agent/task. Terminal rows retained, only active rows resolved for follow-up. | O/executions.py:104–170 |
| Pending task | Orchestrator Execution.pending_interaction | Summary of remote prompt kind, optional ID, choices, supports_modification. Persisted with execution. | O/continuation.py:13–30, O/task_client.py:19–56 |
| Budget state | Financial agent SQLite .budget-tasks.sqlite3 | workflows(task PK, context, active, draft, snapshot), turns(context,message,task). Unique active context. Public task snapshot and private fields separately serialized. | F/budget_tasks.py:16–91 |
| Budget approval | Agent Draft.revision, confirmation_id and workflow_id | New approval identity after revision. Final business record stored separately. | F/budget_creation.py:41–84,150–220 |
| Model context | Router and agent construct each request | Current message, scoped metadata or explicit field subsets. No verified persistent model session or transcript-based workflow recovery. | R/RouterAgent.py:885–891,1083–1097, F/financial_entry_common.py:21–46 |

Execution fields in O/executions.py:80–99 are required strings user_id, conversation_id, agent_id, skill_id, endpoint, a2a_context_id and a2a_task_id, generated execution_id, status:TaskState, optional pending_interaction, integer state_version initially 1 and UTC created_at/updated_at. The router stores the serialized payload plus indexed identity and state. Compose sets ERMES_EXECUTION_DB=/execution-state/executions.sqlite3. Without that setting the constructor defaults to :memory:. A conversational task context is the hex SHA-256 digest of JSON [user_id, conversation_id, agent]. The task ID remains a separate provider identifier (R/RouterAgent.py:175,1208–1216).

## Operational and analytical storage

| Store | Main schema and use | Read/write path |
|---|---|---|
| Milvus intents | id, vector, text, subject. Semantic retrieval. | MCP loads examples, indexes and searches. Standalone service uses etcd and MinIO infrastructure. M/MCPCustomServer.py:1053–1094,1189–1227, S/compose.yml:341–403. |
| Delta journal_entries | record_id, import_id, operation_date/value_date date32, amount/balance decimal(20,2), description, references, account metadata, currency, imported_at, category_id/name, fingerprint | F/journal_entries.py:20–54,205–288 imports. M/financial_datasets.py:119–199,243–344 reads and overwrites categories. |
| Delta data_imports | import_id, source, file hash, status, counts, timestamps and error | Import audit in F/journal_entries.py:38–54,205–288. |
| Delta categories and category_rules | Category ID, name, type, optional parent and active/order fields. Published rules target categories. | F/categories.py:17–57 creates categories. MCP reads both for deterministic matching, M/financial_datasets.py:267–344. |
| Delta bank_accounts | bank_account_id, asset_id, IBAN, holder, BIC, currency, type, last_journal_entry_balance | F/bank_accounts.py:10–44, M/financial_records.py:251–341. Stored balance, no remote bank request. |
| Delta assets, liabilities, intitutions | Asset alias/type/status, institution link, liability type and related asset, institution names | F/patrimony_admin.py:20–78, F/FinancialAgent.py:181–211, M/financial_records.py:352–421. |
| Delta investment_accounts and managed_investment_accounts, brokerage_investment_accounts | Base account references asset. Subtypes reference account. Managed current_value, returns and contributions. Brokerage current_market_value, cash_balance and gains. valuation_at timestamps. | F/patrimony_admin.py:35–78, M/financial_records.py:126–245. Operational edits and analytical joins. |
| Delta budgets | budget_id, name, period_start/end, currency, expected_income, planned_savings, status, approval and audit timestamps | F/budgets.py:13–29,69–100, agent read/write. |
| Delta financial_goals | financial_goal_id, goal_type, scope_type/id, target_value/currency/date, comparison_operator, warning_tolerance, status | F/financial_goals.py:23–40,141–213. Agent saves and computes progress from stored valuations. |
| Delta chat_conversation_data | Timestamp and four strings listed above | MCP append. No read-before-plan query in the inspected route. M/MCPCustomServer.py:54–87,926–985. |

The same business data appears in several forms. A current journal row, a historical Arrow row, a rendered string and a persisted chat response can all differ after a write. The task status in orchestration is a projection of the remote task. The draft and committed budget are separate records. SQLite workflow transactions, Delta commits and transcript appends do not share an atomic boundary. A restart can leave the transcript and a budget intact while losing the table handle and an unrelated unsaved goal.
