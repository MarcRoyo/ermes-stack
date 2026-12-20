# Ermes — Current architecture and implementation assessment

**External architecture context · 20 December 2026**

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

## Implementation update · Selection responsibility

This update supersedes the selection behavior described in the dated baseline below. The baseline preserves its original source revisions, test counts and measurements. This update describes the subsequent workspace implementation, with no deployment implied.

### Current boundaries

| Component | Owns | Evidence |
|---|---|---|
| Planner | One agent and skill plus public arguments. No result rows, handles or selection decision. A legacy top-level boolean is discarded before validation. | R/graphs.py, R/prompts.py, R/skill_manager.py plan_schema, R/RouterAgent.py _plan_route |
| Orchestrator | Retains the five most recent distinct handles per user, session, domain and agent in memory, newest first. Only validated tables with an ID enter history. No history for sessionless turns. Supplies references to skills tagged accepts:recent-results. | R/graphs.py ConversationExecutionState.remember, R/RouterAgent.py read_reply and execute_plan |
| Financial agent | Resolves the final journal operation locally after grouping and explicit entry safeguards. Uses producer skill and MCP result kind. Missing, ambiguous, expired or incompatible references require clarification. | F/selection_resolver.py resolve, F/FinancialAgent.py FinancialAgentExecutor.execute |
| MCP | Returns result_kind and source_truncated with existing dataset metadata. Validates snapshots and writes. The existing per-registry capacity, row limit, table version and duplicate-row checks still apply. | M/financial_datasets.py DatasetRegistry.create and journal_selection_for_update |

### Example wire changes

For “Agrupa l'última selecció per categoria”, the previous and current plan shapes respectively are

```json
{"agent":"financial","skill":"journal_category_distribution","arguments":{},"use_selection":true}
```

```json
{"agent":"financial","skill":"journal_category_distribution","arguments":{}}
```

The previous and current A2A DataPart contents respectively are

```json
{"skill":"journal_category_distribution","selection_id":"00000000-0000-4000-8000-000000000001"}
```

```json
{"skill":"journal_category_distribution","recent_results":[{"handle":"00000000-0000-4000-8000-000000000001","skill":"query_journal_entries","result_kind":"journal_rows","truncated":false}]}
```

The TextPart, message identity and task conventions are unchanged. Only the server can supply recent_results. The financial agent maps a resolved handle to the existing selection_id MCP argument. A legacy bound ID is accepted only when recent_results is absent. Other agent skills receive no additional field unless they opt in. No data rows enter this context.

### Resolution and safety

* A new report with a fresh date range uses its own query. Explicit selection words combined with recognized period bounds require clarification. Recognition is rule-based and language coverage is finite.
* An explicit latest reference, a pronoun such as “Agrupa'ls” or a bulk operation considers only the newest handle. A bank or aggregate table causes clarification. “Agrupa els assentaments anteriors per categoria” can search back for the newest compatible journal rows. Explicitly named or ordinal history is unsupported. Rejected handles are never recreated or retried with another result.
* The registry retains at most 200 visible rows. Source snapshots retain complete rows for those positions. Reports over partial sources carry a warning in the text and table title even if the summary fits. Both layers reject bulk writes on truncated sources. An explicit SQL LIMIT can define a smaller complete result.
* Aggregated and derived tables now keep their own handle with result_kind table. They cannot be treated as journal_rows. A scoped filter can run over a source snapshot, but arbitrary chained filtering of its derived output is unsupported. A subsequent explicit latest request cannot silently reuse the original source.
* Agent spans selection.resolve and selection.validate provide timing, strategy, outcome and candidate counts without message or financial content. Additional MCP and LLM calls for resolution are both zero. A successful scoped query still calls create_data_selection and get_data_from_selection. A bulk write calls its existing tool once. No process-wide list is used.

### Rollout and evidence

Deploy MCP first for authoritative metadata and truncation checks, then the financial agent, then the orchestrator to refresh discovery. Recreate selections after restarts. Earlier agent cards lack the new opt-in tag. No database or protocol migration is needed. The owner/session boundary still depends on the existing authenticated principal or local identity. Handles alone provide no new authentication.

Regression coverage includes ermes-orchestrator/tests/test_router_planning.py, tests/test_selection_integration.py, F/test_selection_resolution.py and M/tests/test_selection_snapshots.py. The integration uses a real in-process A2A server and synthetic MCP responses. Isolated Delta tests cover retention, derived compatibility, truncation and stale versions. Live model intent accuracy remains unverified.

---

## 00 · Executive summary

**Snapshot 20 December 2026** — Assessment only. The crucial distinction is between a conversational reference, a saved set of rows and a workflow. Each has a different owner and recovery behavior.

* The Python orchestrator routes a new turn through intent retrieval, optional classification by a language model and a constrained one-skill plan. An active A2A task can bypass both classifiers and planning. There is no general multi-step plan interpreter in this path (R/RouterAgent.py:690–773,1041–1235).
* The financial agent publishes 19 skills. It builds SQL and chooses tools in code. MCP owns bounded query snapshots, rule application and several record writes. The agent also writes directly to shared Delta tables. The server is only one of the writers (F/FinancialAgent.py:155–329,453–688, M/financial_datasets.py:113–340).
* The router remembers one latest result ID per conversation owner, domain and agent. Only certain individual journal results carry the internal rows needed for grouping or bulk changes. A valid account table can replace the journal reference. A report over a truncated selection only sees retained rows (R/RouterAgent.py:1187–1203,1236–1265, M/financial_datasets.py:104–199).
* Budget creation already has durable continuation, revision checks and replay protection across two SQLite stores. Generic financial drafts, pending planner approval and previous result handles remain in process memory. Saving messages to Delta does not reconstruct them (O/executions.py:104–170, F/budget_tasks.py:16–107, R/graphs.py:23–36).
* The most consequential evidence gap is the running system. Container package metadata, one deployed router marker and aggregate span durations were checked. No customer records or message content were extracted. The assessment establishes supported paths and failure conditions. It cannot attribute a specific incident to a particular planner output or restart.

### Reproducibility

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

## 01 · System architecture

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

## 02 · Orchestrator

### Turn lifecycle

```mermaid
sequenceDiagram
    participant B as Backend
    participant W as Realtime runtime
    participant R as RouterAgent
    participant DB as ExecutionRepository
    participant M as MCP
    participant L as llama.cpp
    participant A as A2A agent
    B->>W: message.commit
    W-->>R: scheduled generation and route_stream
    R->>DB: lock, claim receipt, get_active
    alt continuation
        R->>A: send with taskId or get or cancel
        A-->>R: Task status
        R->>DB: reconcile execution
    else new request
        R->>M: normalized subject resource
        opt inconclusive and fallback allowed
            R->>L: intent choice
        end
        alt eligible domain
            R->>L: constrained routing plan
            R->>A: validated text and data
            A-->>R: Message or Task
            opt Task
                R->>DB: record_task
            end
        else no route
            R->>L: streamed chat
        end
    end
    R--)M: queued conversation items
    R-->>W: result or text deltas
    W-->>B: sequenced events
```

1. **Reception.** O/realtime/websocket.py:95–157,247–380 synchronizes a session and receives commands. CommandRouter._handle_message_commit (O/realtime/command_router.py:121–199) resolves attachments and schedules OrchestratorRuntime.process_message_realtime (O/runtime.py:244 onward). The receiver remains responsive during generation. O/runtime.py:154–165 and O/utils.py:705–720 bridge process_message_cmd_stream to route_stream. The runtime consumes a stream and publishes assistant and generation events.
2. **State.** R/RouterAgent.py:672–750 creates a Turn if needed, traces the interaction, locks the owner and session, claims the message and checks active SQLite state. O/continuation.py:30–76 resolves references and commands before any intent lookup. A stale reference or ambiguous answer can terminate locally. A new request retrieves or creates ConversationExecutionState in a dictionary. No historical transcript replay occurs here.
3. **Routing.** run_new_request queues the user text then iterates NodeFunctionResult transitions (R/RouterAgent.py:750–773, R/graphs.py:8–49). The graph has planner, executor, chat and end. plan_route prepares the scoped catalog, classifies and calls _plan_route. Unavailable domains, an empty decision or invalid model JSON can fall through to streamed chat. An unverified verbatim value instead requests clarification.
4. **Dispatch.** execute_plan binds protected runtime data, session files, selection and matching draft. It sends a single JSON-RPC request. read_reply extracts message text and data, validates tables and renders Markdown. record_task handles a Task separately. Transport or validation failures produce a controlled response. finish/save_response and the continuation branch queue conversation history (R/RouterAgent.py:1165–1290,721–749). Early duplicates, stale references and ambiguities precede that common path. Chat uses the current message with the Catalan system prompt (R/RouterAgent.py:873–960).

### Discovery and ranking

O/runtime.py:72–92 invokes discover_agents. R/RouterAgent.py:625–658 derives lower-case keys from nonempty *_AGENT_URL environment names. R/discovery.py:11–24 uses A2ACardResolver with concurrent gather, HTTP timeout 5 seconds and a 6-second outer card deadline. R/skill_manager.py:119–169 registers the card, rejects duplicate IDs and attempts to override standard fields, joins optional extension metadata and builds domain views. MCP resource resource://domains supplies domain definitions. The full registry is validated before replacement. Enabled intent aliases can map to several domains. A missing registry triggers a later load attempt. R/RouterAgent.py:646–657 also reads resource://intents and keeps up to four examples per subject for fallback. No periodic card invalidation was found in this path.

SkillDefinition.planner_view (R/skill_manager.py:84–91) initially keeps one example. **For nonempty messages describe at lines 185–217 ranks all examples** by accent-insensitive, case-folded word-set intersection over union. It shows the best matching example and sorts skills by the better of name or example similarity. All candidates in the eligible domains remain. This is lexical ranking, separate from Milvus intent retrieval. Only the compact card view goes to the planner. Internal handler code, database operations and full operational metadata remain outside the prompt.

### Intent decision

M/MCPCustomServer.py:1053–1094,1161–1237 defines the intents collection and loader. Each JSON filename stem is a subject. Its utterances array supplies examples, validated for nonempty strings and byte lengths. The loader compares existing subject/text pairs, assigns successive integer IDs and encodes pending documents. It does not demonstrate which records are currently indexed. The local config-agent/data directory contains finances, hora, musica, para-musica, temps, index and train JSON files. The loader scans the glob, so filenames alone cannot prove every file is a usable subject. config-agent/domains/financial.yaml:1–14 maps finances to financial. S/compose.yml:187–197,317–320 supplies the mounts.

Milvus schema has an explicit INT64 primary id, FLOAT_VECTOR vector of dimension 768, VARCHAR(512) text and subject, dynamic fields enabled. Both id and vector use AUTOINDEX. M/MCPCustomServer.py:390–471,1272 onward lazily caches the client and model.DefaultEmbeddingFunction under locks, with startup warm-up and thread-offloaded encode_queries. The running MCP container’s pymilvus.model 0.3.4 maps DefaultEmbeddingFunction to dense.onnx.OnnxEmbeddingFunction (installed pymilvus/model/__init__.py). Its constructor in pymilvus/model/dense/onnx.py defaults to GPTCache/paraphrase-albert-onnx and tokenizer GPTCache/paraphrase-albert-small-v2. No override is passed. Cached revision, effective index and corpus size are UNKNOWN.

O/information_normalization.py:6–14 replaces canonical UUIDs by <uuid> only for classification. R/RouterAgent.py:961–994 base64url-encodes the normalized text without padding for resource://{encoded}/subject. M/intent_classifier.py:19–138 and local config-agent/data/intent_classifier.yaml:1–21 specify the following.

| Decision | Configured behavior |
|---|---|
| Retrieval | top_k 10, COSINE. describe_index before search. Legacy IP normalizes query vectors and checks unit norms of returned vectors. Other metric conflicts raise. |
| Candidate | Highest individual score wins candidacy. Statistics use all returned neighbors with that subject. A rival tie or gap below 0.03 blocks even strong hits. |
| Strong | Best score at least 0.70 after margin check. No support minimum on this branch. |
| Consensus | Enabled. Best at least 0.60, subject mean at least 0.55, at least 5 returned candidates and 4 supporters, raw and weighted shares each at least 0.80. Weights are positive score squared, zero otherwise. |
| Failure | Invalid candidates raise. Insufficient evidence or ambiguity can invoke fallback. Explicit fallback_enabled=false on rejection returns out_of_scope. |

The router accepts routing_status ok with a usable subject and checks any supplied similarity against threshold. On unavailable MCP, errors or inconclusive evidence it can ask the LLM for a single enumerated intent or null, 32 tokens, 10 seconds. Only pending or draft intent supplies active_intent when present in the compact catalog. The classifier prompt covers Catalan, Spanish and English. Milvus receives no conversation history. New turns including ordinary draft replies go through this path. Task continuations, cancellations, status checks and locally rejected duplicates do not (R/RouterAgent.py:1004–1067).

### Planner contract and guardrails

R/graphs.py:14–21 defines a frozen strict RoutingPlan with required agent and skill strings, arguments object defaulting to {}, use_selection boolean defaulting to false and forbidden extra keys. R/RouterAgent.py:1068–1141 builds domains, catalog, attachment_count, selections (agent keys), draft and last_skill (agent/skill pairs), pending (prior plan) and message. It does not send actual rows, saved IDs, draft fields or general dialogue history. The schema allows one of the eligible skill schemas or {}. Generation has a 384-token budget and 120-second deadline. There are no step IDs, dependency edges, parallel plan branches or model replanning loop.

Selected instructions from R/prompts.py:5–25, with line wrapping normalized:

> Copy the agent key and skill id from the same catalog entry, even when multiple agents offer the same id.
>
> If a required argument is missing, return {}.
>
> For optional selection set top-level use_selection to true only when the user refers to the previous result. Prefer the active draft for corrections, answers, confirmation or cancellation. For explicit approval of a pending action return the same agent and skill.

R/skill_manager.py:14–83 supplies input JSON types, required keys and enum constraints. The router decodes fenced JSON, checks membership and domain, rejects protected fields skill, draft, session_id, attachments, selection_id and confirmed, and validates with Draft202012Validator. A compatibility branch discards echoed arguments for declared empty-input skills. Verbatim strings must occur with word boundaries in the original message. This checks presence, not semantic role.

Pending approval is cleared on entry and can be restored by a new confirmation request. An accepted matching approval reuses the saved plan and original text. A bare approval for a different action is blocked. A new skill during an active task requires the single-turn tag, no confirmation and no declared write. Selection and attachment tags, literal multilingual approval words and the working-tree previous-selection regex are embedded in generic routing. Financial schema and SQL remain agent-side (R/RouterAgent.py:1041–1049,1142–1221).

Example valid one-action plan for a category report:

```json
{"agent":"financial","skill":"journal_category_distribution","arguments":{},"use_selection":true}
```

### Execution semantics

O/executions.py:61–179 and O/task_client.py:19–100 distinguish an ordinary message from a persisted task. A receipt is claimed before remote work. A task response establishes a local execution UUID, owner, conversation, endpoint, remote task/context, status and version. SQLite enforces one active execution per owner/conversation and uniqueness of agent/task. Updates check active state and version. A pool of 64 asynchronous locks serializes matching turns and can serialize unrelated hash collisions. Independent sessions can proceed concurrently.

A task can wait across turns in input-required. Resume and cancel persist working before network I/O. Status retrieves the remote task with zero history. Terminal states completed, failed, canceled and rejected release the active slot. Missing remote task on status marks failure. Uncertain transport failures retain a handle for /status. A mismatched endpoint, context or task cannot silently rebind. No automatic replay of uncertain writes or general durable queue for first dispatch was found. A failure before the first Task is recorded differs from a failure during continuation (R/RouterAgent.py:721–748,1206–1235).

## 03 · Financial agent

F/FinancialAgent.py:453–480,679–697 constructs a Uvicorn A2AStarletteApplication on port 9997 with FinancialHandler, FinancialAgentExecutor and BudgetTasks. Card version 1.0.0 advertises text and application/json input, text output and streaming=false. The actual message may also contain a DataPart. F/agent_skills.py:29–165,171–245 supplies skills and extension metadata. There is no independent general planner here. execute checks current_task first, then dispatches structured skill IDs. invoke also recognizes a small text command set. Model calls are specialized for extraction or query generation.

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant F as FinancialAgentExecutor
    participant L as Model
    participant M as MCP
    participant D as Delta
    participant W as BudgetTasks
    O->>F: TextPart and skill DataPart
    alt journal or account report
        opt SQL or date extraction needed
            F->>L: constrained question
            L-->>F: SQL or date bounds
        end
        F->>M: create_data_selection
        M->>D: read tables unless using retained rows
        M-->>F: metadata
        F->>M: get_data_from_selection
        M-->>F: rows
        F-->>O: text and table
    else budget creation or continuation
        F->>W: turn with context and message identity
        opt current confirmation
            W->>D: save_budget
        end
        W-->>F: Task snapshot
        F-->>O: Task status and interaction
    end
```

### Complete published inventory

Public parameters exclude the ordinary user text. A dash means no extra planner field or no dependency in that column. ? denotes optional. Q means create_data_selection followed by get_data_from_selection. Record and edit groups expand in section 04. Every result includes human-readable text or a task status message. R/W denotes domain effects, even though read queries register ephemeral results. Last column lists multi-turn mode and actual confirmation. The extension sets requires_confirmation=false for all 19 skills. Confirmation in the last column is implemented by the agent.

| Skill | Purpose | Public arguments | Internal inputs | Additional output | MCP | Effect | Selection | Turns / confirm |
|---|---|---|---|---|---|---|---|---|
| list_budgets | Period list | — | root | table | — | R | — | one / no |
| create_budget | Create period budget | — | task, context, interaction, text | Task | — | W | — | task / yes |
| edit_budget | Modify budget | — | draft, reference, version | draft | — | W | — | draft / yes |
| create_financial_goal | Save target | — | fields, draft, goal ID | draft | — | W | — | draft / yes |
| list_financial_goals_with_status | Compare targets and valuations | — | root, local date | table | — | R | — | one / no |
| list_accounting_entries | All imported entries | — | fixed SQL | table | Q | R | — | one / no |
| read_attached_file | UTF-8 or XLS to Markdown | — | session_id, attachments | — | — | R | — | one / no |
| import_attached_file | Import statements | — | session_id, attachments | summary | — | W | — | one / no |
| query_journal_entries | Filter or summarize entries | record_id? | text, SQL | table | Q | R | — | one / no |
| query_bank_accounts | Exact account matches | filters? | BankAccountFilters | table | Q | R | — | one / no |
| add_category | Create category | name, type, parent_id?, description?, is_active?, sort_order? | CategoryRequest | ID in text | — | W | — | one / no |
| list_categories | Ordered category list | — | fixed SQL | table | Q | R | — | one / no |
| assign_journal_category_by_selection | Assign to saved rows | category | selection_id | count in text | same name | W | required | one / no |
| assign_journal_category_by_record_id | Assign one entry | record_id, category | UUID validation | target in text | same name | W | — | one / no |
| auto_categorize_journal_entries | Apply rules | — | selection_id | counts in text | same name | W | required | one / no |
| journal_category_distribution | Counts and sums | — | selection_id? or date bounds | table | Q | R | optional | one / no |
| financial_entry | Create financial entity | — | inferred kind, draft, fields | draft | record group | W | — | draft / yes |
| edit_financial_record | Update supported entity | — | draft, targets, versions, changes | draft | edit group | W | — | draft / yes |
| query_patrimony | Holdings by group | view | fixed join or list | table | Q | R | — | one / no |

Evidence for dispatch and output is F/FinancialAgent.py:133–329,330–452,485–688. Budget, goal and category paths use local services. Attachment paths require one matching nonsymlink file (lines 81–90). Statement work goes through F/journal_entries.py:205–288. F/financial_entry.py:36–104 handles missing kind, retains original_request and delegates to entity-specific functions. F/financial_entry_common.py:21–75,75–228 extracts allowed fields, resolves institutions, validates drafts and calls named tools. Edit supports bank, managed, brokerage and institution with entity-specific limits. Generic assets and liabilities lack that edit path. F/financial_entry_goals.py:39–76 checks ready on approval and saves locally. F/financial_entry_budgets.py:15–106 supplies extraction and the separate budget editing path.

### Selection-dependent behavior

The router consumes use_selection. F receives only selection_id when bound. JournalSelectionRequest validates a UUID for bulk writes. The optional report passes a string to select_data. It does not enumerate MCP datasets or independently choose a prior ID. F/FinancialAgent.py:69–73,558–646 recognizes certain grouping phrases and can redirect an auto-category, selection assignment, list or query plan. It cannot retroactively bind a missing reference. A selection word without an ID triggers “Torna a seleccionar els assentaments abans d’agrupar-los.” Failure after a bound read produces a different message containing “assentaments comptables” (lines 305–318). A message alone cannot identify which router branch lost context.

F/FinancialAgent.py:101–121,587–622 also detects a narrow explicit entry edit inside a selection plan. Ambiguous IDs can lead to clarification. The record skill uses verbatim planner fields. The MCP update checks exactly one matching entry. None of these layers implements conversational disambiguation among older tables.

F/journal_query.py:31–94 handles recognized list/month wording deterministically, otherwise generates SELECT text from the current question and schema. Explicit record filtering validates UUID before interpolation. F/journal_query.py:95–159 asks for inclusive ISO start/end bounds for an unscoped distribution. The selection branch bypasses date extraction and uses fixed COUNT(*), SUM(amount), currency grouped by category_name and currency, displaying missing categories as Uncategorized. It removes the result selection_id so a summary does not replace its input. Additional date words on this branch do not add a filter. The report returns signed totals per currency with no conversion. A general query returning aggregates has different retention behavior.

### Interactive budget

F/budget_creation.py:41–84,94–149,150–220 implements a private Draft. Missing fields are name, period_start and period_end. Deterministic patterns recognize quoted names, short bare answers, explicit modifications, ISO dates, currency, income, savings and status. F/budgets.py:29–67 validates date order and values. The workflow asks in its selected language and changes from collecting_information to awaiting_confirmation with a revision-specific confirmation ID. A change invalidates the previous approval. Cancellation discards the active interaction. Confirmation must carry the current interaction ID. Defaults can yield a stored budget with business status draft despite a completed creation task.

BudgetTasks.turn opens SQLite BEGIN IMMEDIATE, checks context, message replay and active workflow, advances the draft and stores both private draft and public task snapshot. Completed and cancelled map to completed and canceled. Other draft statuses, including failed save, map to input-required in this adapter. A repeat can discover a previously persisted workflow UUID before attempting another save. F/budgets.py:69–100 takes an exclusive file lock, requires UUIDv7, treats identical content as a repeat and checks original timestamps for edits. This provides recovery across some lost acknowledgements. SQLite and Delta have separate commits. Restart continuity depends on retained stores and the original remote task identity (F/budget_tasks.py:16–107).

## 04 · MCP server and selection infrastructure

M/MCPCustomServer.py:33–37,150–158 and final mcp.run block initialize FastMCP with the literal name “Dice Roller”, two registries and HTTP on 0.0.0.0:8182. M/poetry.lock pins fastmcp 2.13.1, mcp 1.22.0 and pymilvus 2.6.17. Read-only importlib.metadata inspection in ermes-stack-mcp-server-1 confirmed all three versions. The running orchestrator has fastmcp 3.4.11, mcp 1.30.0 and a2a-sdk 0.3.22. The running financial agent has mcp 1.22.0 and a2a-sdk 0.3.22. No package installation was performed. F/data_selection_client.py:54–161 initializes a streamable HTTP ClientSession for each operation and calls named tools. Decorators expose discovery metadata including readOnlyHint and destructiveHint on relevant operations. The financial agent does not dynamically choose from a list_tools response.

Transport functions map storage and validation exceptions into ToolError. Financial record functions in M/financial_records.py work against filesystem configuration and Delta via shared admin modules. DatasetRegistry combines query validation, SQL execution, retention and category updates. There is no uniform repository interface between all tools and storage. M/MCPCustomServer.py:926–1051,1053–1288 also exposes history persistence, intent administration and domain/subject resources. These belong to the orchestrator or administration paths. No user/session authorization check was found in the financial tool signatures or registry lookups. The identity fields of the history tool are not propagated into dataset calls.

### Financial tool inventory

Types below use s for string, map for JSON object, targets for list of strings, versions for string-to-string map. Changes and fields are maps. A lookup returns records with identifiers, fields and version snapshots or a target and candidates for disambiguation. Validation returns valid=true, saving returns saved=true. Edit responses can also contain changed. The handler line is in M/MCPCustomServer.py. The listed service is the source of validation and persistence behavior.

| Handler and line | Inputs | Purpose and result | Service and effects |
|---|---|---|---|
| check_financial_record 160 | kind:s, fields | Validate proposed entity, valid | financial_records.validate_financial_record:99, config schemas and existing relations |
| create_financial_record 172 | kind:s, fields | Persist confirmed entity, saved | save_financial_record:109, Delta asset, liability, bank, institution or investment relations |
| find_managed_investment_accounts 184 | targets, brokerage=false | Resolve investment snapshots | find_managed_records:152, read assets and investment tables |
| check_managed_investment_update 196 | versions, changes, brokerage=false | Validate changes | edit_managed_records:181, read current versions |
| update_managed_investment_accounts 208 | same | Commit changes | edit_managed_records with save, investment relations |
| find_bank_accounts 220 | targets | Resolve bank and asset | find_bank_records:259, Delta read |
| check_bank_account_update 232 | versions, changes | Validate bank edit | edit_bank_record:282, bank and asset checks |
| update_bank_account 244 | versions, changes | Save bank edit | edit_bank_record with save, Delta write |
| find_institutions 256 | targets | Resolve institution | find_institutions:363, institution table |
| check_institution_update 268 | versions, changes | Validate institution edit | write_institution:379, save false |
| update_institution 280 | versions, changes | Save institution changes | write_institution with save |
| create_dataset 292 | query:s | Independent SELECT result including rows | datasets.create, process cache only |
| list_datasets 312 | none | datasets metadata array | datasets.list, read cache |
| create_data_selection 318 | query:s, selection_id:s? | SELECT and return metadata | data_selections.create, Arrow or retained input, new cache item |
| list_data_selections 328 | none | selections metadata array | data_selections.list, process-wide |
| get_data_from_selection 334 | selection_id:s | Retrieve metadata plus rows | data_selections.get, no query rerun |
| assign_journal_category_by_selection 343 | selection_id:s, category:s | updated_rows:int, category_name:s | DatasetRegistry:243, locked journal overwrite |
| assign_journal_category_by_record_id 355 | record_id:UUID, category:s | same | DatasetRegistry:247, unique current ID lookup and overwrite |
| auto_categorize_journal_entries 367 | selection_id:s | five counts | DatasetRegistry:293, read rules/catalog and conditionally overwrite journal |

The alternate datasets pair and list_data_selections are published facilities. The ordinary financial client uses create_data_selection and get_data_from_selection. F/financial_entry_common.py:57–75,128–147,217 onward and F/financial_entry_{bank_accounts,managed_investment_accounts,institutions}.py bind the record tools. Brokerage uses a flag on the investment path. M/financial_records.py:36–123 separates bank fields from asset fields, normalizes identifiers and checks conflicting relationships. A validation result alone is not a reservation. The saving tool accepts fields and kind without a confirmation token.

**PARTIAL coverage.** Accounting entries are imported statement records. No bank transfer execution, live bank balance fetch, brokerage order execution or dedicated budget/goal CRUD tool appeared in this inventory. financial_goals is queryable through the SQL allowlist. budgets is absent there. Budget and goal handlers operate directly on Delta. Category creation and statement ingestion also bypass MCP (F/categories.py:42–57, F/journal_entries.py:205–288).

### Selection representation and lifetime

M/financial_datasets.py:25–75 parses one DuckDB SELECT with sqlglot. It checks unqualified tables and functions and rejects unsupported relations, CTEs, subqueries, INTO and set operations. Allowed sources include journal_entries, categories, bank_accounts, financial_goals, assets, liabilities, intitutions (spelling in code), investment_accounts and managed/brokerage subtype tables. The function list includes COUNT, SUM, AVG, date operations and string functions. A new DuckDB connection disables external access, uses two threads and a 256 MB limit. Tables are registered from Arrow. A five-second interrupt timer covers SQL execution after loading. There is no equivalent total deadline on all storage work in this function.

M/financial_datasets.py:91–212 defines two levels of state.

* A UUID4 string keys a dictionary entry containing a display dataset and optional JournalSelection. Display rows are lists of strings or null. Metadata includes id, columns, row_count and truncated. Oversized or absent LIMIT is rewritten to 201 for overflow detection. Only 200 visible rows are stored. A requested smaller limit is respected. An explicit LIMIT 200 can hide the existence of further rows. Order follows query output, with no default chronological ordering guaranteed.
* A trackable query must read only journal_entries, without joins, grouping, DISTINCT, HAVING, QUALIFY, aggregates, windows or reserved row-position references. The initial query appends a hidden position column. Arrow take reconstructs **complete source rows for visible positions** even when the display query projects fewer columns. JournalSelection(version:int, keys:tuple[tuple,...], rows:pa.Table) stores the Delta version and complete row tuples. It is not merely a record_id list.
* An input selection must exist, contain a journal snapshot and have a journal-only query. The server queries those retained rows without refreshing the journal. A derived result is registered with a fresh ID but cannot itself acquire trackable rows through that branch. No parent ID, query text, date bounds, owner, session, creation time or named history is stored. The display and snapshot stay unchanged after journal writes.
* Each registry holds 100 entries. On insertion at capacity the first inserted key is evicted. Reads do not refresh position. There is no time TTL, durable backing, individual delete tool or update-in-place tool in this implementation. Restart clears memory. A lock protects dictionary access inside a process. Another worker cannot reconstruct a handle from Delta.

For updates, journal_selection_for_update:214–242 takes the journal import lock, checks the **whole table version** and uses a Counter of full row tuples to match multiplicity. Empty, missing, stale or unmatched rows fail. _resolve_category:267 matches ID then normalized name, requiring a unique result. _assign_category:285 replaces category columns and overwrites the table. The direct UUID path bypasses selection version checks and requires exactly one current row. auto_categorize_journal_entries:293–344 applies enabled deterministic rules against active categories, skips already assigned rows, counts conflicts and unmatched entries, and writes only if assignments exist. It reports updated_rows, already_categorized_rows, unmatched_rows, conflicting_rows and skipped_inference_rules.

Thus generic display data and retention mechanics are reusable in shape. Table access, hidden row tracking, compatibility checks and writable semantics are financial-specific. **NOT IMPLEMENTED** in this registry are cross-domain typed selection ownership, arbitrary result chaining and conversational resolution of older snapshots.

## 05 · Contracts and schemas

### Edge and runtime

B/realtime/websocket.py:222–250 and O/realtime/websocket.py:460 onward expose /v1/ws at each hop. O/realtime/protocol.py:7–27 defines CommandEnvelope(version:literal 1, type:str, id:str, session_id:str, timestamp:datetime). EventEnvelope adds sequence:int ≥1 and optional correlation_id. O/realtime/commands.py:12–72 forbids extra payload fields. session.sync takes optional last_sequence. message.commit requires keyboard source and text, with up to ten file_id UUID references. Text can be blank with attachments. draft_id and nonnegative revision must appear together. They describe the input editor, distinct from a financial draft. reply_to_task is optional ReplyReference(task_id:str, interaction_id?:str, context_id?:str).

```json
{"version":1,"id":"cmd-1","type":"message.commit","session_id":"demo","timestamp":"2026-12-20T10:00:00Z","payload":{"source":"keyboard","text":"Llista els pressupostos","attachments":[]}}
```

O/realtime/events.py:159–196 uses message_id and generation_id strings, optional reply_to on started, delta text on assistant.message.delta and IDs on completed. Error payloads have code, message, retryable=false and optional details. B/filestorage.py:11–34 defines POST /v1/filestorage/files with raw body, filename and optional session_id, returning StoredFile(id:UUID,name:str,size:int), HTTP 201. Compose mounts the same store read-only at /attachments in orchestrator and agent. The planner sees counts. Authorized attachment handlers get the conversation ID and file references (R/RouterAgent.py:1181–1186).

### Published skills versus private schemas

O virtual environment inspection via importlib.metadata returned a2a-sdk 0.3.22 and mcp 1.30.0. Installed a2a.types.AgentCard.model_fields["protocol_version"] defaults to 0.3.0. F/requirements.txt pins a2a-sdk[http-server] 0.3.22 and mcp 1.22.0. The installed agent test libraries are separate from the deployed image. The card's version 1.0.0 is application metadata. R/skill_manager.py:14–93 and F/FinancialAgent.py:453–471 use standard AgentSkill records plus custom urn:ermes:skills:v1 and urn:ermes:interaction:v1 extensions. The latter declares multi_turn, supports_resume, supports_cancel and supports_modification for create_budget.

Actual serialized edit_budget skill followed by the separate assign_journal_category_by_selection extension value, extracted from F/agent_skills.py without starting a server:

```json
{"description":"Edit a budget by name or ID after confirmation.","examples":["Modifica l’estalvi del pressupost de gener"],"id":"edit_budget","name":"Edit budget","tags":["finance","budgets"]}
```

```json
{
  "inputs": [
    {
      "name": "category",
      "type": "financial.category_reference.v1",
      "description": "Category name or ID",
      "required": true
    }
  ],
  "outputs": [
    {
      "name": "response",
      "type": "common.text.v1"
    }
  ],
  "exclusions": [
    "A journal entry identified by record UUID"
  ],
  "preconditions": [
    {
      "id": "selection",
      "description": "A journal selection is available"
    }
  ],
  "effects": [
    {
      "id": "assign_journal_category_by_selection",
      "description": "Use only when the user refers to a previous selection. Assign the category to all selected rows."
    }
  ],
  "execution": {
    "side_effect": "write",
    "idempotent": false,
    "requires_confirmation": false,
    "required_permissions": []
  }
}
```

Input descriptors hold name, semantic type, optional description, required and verbatim flags, optional enum and json_type. A semantic UUID type can still be a plain JSON string until the agent parses it. The planner validates filters only as an object. F/bank_account_query.py:10–46 rejects extra keys and accepts optional asset_id, bank_account_id and institution_id UUIDs, plus bounded text iban, account_holder, institution_short_name, bic, currency, account_type, alias and status. F/categories.py:17–25 requires nonempty name and INCOME or EXPENSE, defaults description to empty, is_active to true and sort_order to zero. F/agent_skills.py:171–190 restricts view to assets, liabilities, brokerage, managed or institutions. The card publishes semantic output labels. SQL templates, complete draft representation, database versions and tool arguments stay internal.

### A2A binding and MCP round trip

R/RouterAgent.py:1267–1290 uses A2AClient.send_message over HTTP JSON-RPC with independent request and message IDs. The following synthetic report request illustrates consumption of use_selection by the router. No user identity, original SQL or full history is in its DataPart.

```json
{"jsonrpc":"2.0","id":"rpc-1","method":"message/send","params":{"message":{"kind":"message","messageId":"m-1","role":"user","parts":[{"kind":"text","text":"Agrupa l'última selecció per categoria."},{"kind":"data","data":{"skill":"journal_category_distribution","selection_id":"00000000-0000-4000-8000-000000000001"}}]}}}
```

F/data_selection_client.py:21–83 and M/MCPCustomServer.py:318–340 exchange structuredContent. The two tool calls below omit MCP session framing. The create response is the final dataset without rows. Only its id is required by SelectionMetadata. DataSelection consumes columns, rows, truncated and id, ignoring row_count.

```json
[
  {"name":"create_data_selection","arguments":{"query":"SELECT COALESCE(category_name, 'Uncategorized') AS category_name, COUNT(*) AS entry_count, SUM(amount) AS total_amount, currency FROM journal_entries GROUP BY journal_entries.category_name, currency ORDER BY category_name, currency","selection_id":"00000000-0000-4000-8000-000000000001"}},
  {"name":"get_data_from_selection","arguments":{"selection_id":"00000000-0000-4000-8000-000000000002"}},
  {"id":"00000000-0000-4000-8000-000000000002","columns":["category_name","entry_count","total_amount","currency"],"row_count":1,"truncated":false,"rows":[["Demo","2","3.00","EUR"]]}
]
```

Illustrative A2A reply with shortened text. F/FinancialAgent.py:133–153,305–318,673–677 normally includes Markdown text alongside the table. R/RouterAgent.py:86–114,1236–1265 accepts AgentTable(title?:str,selection_id?:str,columns:list[str],rows:list[list[str]],truncated:bool=false). Null MCP cells become empty strings. The grouped table deliberately omits its new ID.

```json
{"jsonrpc":"2.0","id":"rpc-1","result":{"kind":"message","role":"agent","messageId":"m-2","parts":[{"kind":"text","text":"Journal entries by category"},{"kind":"data","data":{"format":"table","title":"Journal entries by category","columns":["category_name","entry_count","total_amount","currency"],"rows":[["Demo","2","3.00","EUR"]],"truncated":false}}]}}
```

### Task protocol

O/task_client.py:19–100 uses SDK Message, Task, TaskStatus, TextPart, GetTaskRequest and CancelTaskRequest. A Task status message can carry interaction metadata. record_task also reads artifact text when message parts are absent. Tasks/get and tasks/cancel use ermes.context metadata for agent-side comparison. A continuation sends taskId and contextId, a new messageId and ermes.interaction_id. Ermes-specific fields live inside standard metadata. Example result and subsequent request, with shortened opaque identifiers:

```json
{"jsonrpc":"2.0","id":"rpc-2","result":{"kind":"task","id":"t1","contextId":"ctx1","status":{"state":"input-required","message":{"kind":"message","messageId":"a1","role":"agent","taskId":"t1","contextId":"ctx1","parts":[{"kind":"text","text":"Quin nom vols donar al pressupost?"}],"metadata":{"ermes.interaction":{"kind":"text","id":"wf:1","revision":1,"confirmation_id":null,"actions":["modify","cancel","answer"]}}}}}}
```

```json
{"jsonrpc":"2.0","id":"rpc-3","method":"message/send","params":{"message":{"kind":"message","role":"user","messageId":"m3","taskId":"t1","contextId":"ctx1","metadata":{"ermes.interaction_id":"wf:1"},"parts":[{"kind":"text","text":"Pressupost de prova"}]}}}
```

The financial adapter returns snapshots through the SDK event queue. Its public capability disables A2A streaming. The observed client path uses send/get/cancel. Streaming subscriptions, push notifications, artifact production, alternative transports and task history download are not used in this workflow. The WebSocket's streamed presentation is separate. A missing-task error code −32001 on status becomes MissingTask. Other malformed task responses raise Conflict (O/task_client.py:65–100, F/budget_tasks.py:93–107).

## 06 · Conversation and execution state

### Sources of truth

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

### Operational and analytical storage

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

## 07 · End-to-end cases

**Evidence boundary.** These are static paths for the supplied utterances. Each JSON object describes a valid candidate plan. No production prompt was submitted and no actual classifier decision or financial result is asserted. Tests cited below exercise controlled branches. For each new turn, R/RouterAgent.py:1041–1140 attempts subject retrieval including one query embedding and one Milvus search when healthy. The intended subject is finances, mapped to financial. An inconclusive lookup can add one LLM classification before one routing generation. Rejection, empty plans and unavailable services can change the outcome. Ordinary successful turns enqueue two conversation writes. A2A text is the original request in all cases.

### A · Mostra'm els meus comptes bancaris.

```json
{"agent":"financial","skill":"query_bank_accounts","arguments":{}}
```

With this decision the executor sends skill and no filters. F/FinancialAgent.py:176–180,620–631 validates an empty BankAccountFilters. F/bank_account_query.py:25–46 produces a join of bank_accounts to assets by asset_id, ordered by institution and IBAN. MCP creates the result and retrieves the same ID. It reads stored Delta data and does no account-provider lookup. No financial model call is needed. The response is a table titled Comptes bancaris or a localized empty/error response. A returned ID can become the latest financial selection despite the join lacking a journal snapshot.

### B · November movements, then explicit grouping

“Mostra'm els moviments bancaris de novembre.” followed by “Agrupa l'última selecció per categoria.”

```json
[
  {"agent":"financial","skill":"query_journal_entries","arguments":{}},
  {"agent":"financial","skill":"journal_category_distribution","arguments":{},"use_selection":true}
]
```

This array illustrates two independent decisions. F/journal_query.py:12–60 requires assentaments in the deterministic monthly pattern. The supplied moviments bancaris wording falls through to generate_sql for this first plan. November bounds and row eligibility therefore depend on model output. A supported individual-row SELECT creates snapshot S1. The router retains its ID. On the second new turn the planner sees agent availability. The router binds S1 for the optional report. The working tree additionally recognizes última selecció for declared reads even with a missing flag. The running router source check did not find that fallback.

```mermaid
sequenceDiagram
    participant R as Router
    participant F as Financial
    participant M as MCP
    R->>F: query_journal_entries with November text
    F->>M: generated SELECT
    M-->>F: S1 metadata then rows on get
    F-->>R: table with S1
    R->>F: journal_category_distribution with S1
    F->>M: group retained S1 rows
    M-->>F: S2 metadata then summary on get
    F-->>R: counts and totals without S2 ID
```

The report makes no additional date-model call. It groups only retained rows. If S1 was truncated, category totals cover at most 200 entries and a small S2 may itself appear untruncated. No compatible ID means the report cannot use the original source. An aggregate, expired or overwritten handle also fails. See M/financial_datasets.py:119–199 and F/FinancialAgent.py:305–318,639–650. ermes-orchestrator/tests/test_router_planning.py:711–732 tests the missing-flag fix with a mock card. F/test_journal_query.py:96 onward independently tests a misrouted grouping request with mocked transport and SQLite aggregation.

### C · Implicit filtering then sum

After the same November request, “Mostra'm només els superiors a 100 euros.” and “Quina és la suma?” introduce an implicit parent and then an implicit measure. **NOT IMPLEMENTED** as a reliable chained operation. No successful dependent plan is claimed.

```json
{"agent":"financial","skill":"query_journal_entries","arguments":{},"use_selection":true}
```

This illustrates a structurally expressible but rejected combination. The query skill has no accepts:selection tag (F/agent_skills.py:68–74). R/RouterAgent.py:1197–1203 rejects the flag. Without it, F/FinancialAgent.py:268–302 calls select_data(sql) without parent rows. A new request may undergo another embedding/search and SQL generation independently of November. It can replace the earlier handle. A bare sum may instead fall back to chat. Even direct MCP filtering of S1 yields a derived result with no new JournalSelection. Neither the full date constraint nor amount semantics can be inferred reliably from the metadata. No verified final sum exists.

### D · Interactive budget

```json
{"agent":"financial","skill":"create_budget","arguments":{}}
```

“Vull crear un nou pressupost.” enters intent and planning once. A2A starts a task with the scoped context. F/FinancialAgent.py:679–687 submits initial input to BudgetTasks. The name prompt has kind text. “Extraescolars gener.” qualifies as a short answer after punctuation normalization. The next prompt wants dates. “Del 2027-01-01 al 2027-01-31.” fits the continuation date grammar. “Canvia el nom a activitats gener.” matches a modification and F/budget_creation.py:94–119 recognizes the rename. “Confirma.” carries the latest interaction ID. Each accepted continuation reuses the same task/context. The final save uses workflow_id and writes a single budget if validation succeeds. The task completes and the active slot clears.

```mermaid
sequenceDiagram
    participant R as Router
    participant A as BudgetTasks
    participant D as Delta budgets
    R->>A: create_budget, scoped context
    A-->>R: input-required text
    R->>A: same task, name
    A-->>R: input-required date
    R->>A: date range
    A-->>R: preview with approval A
    R->>A: modify name
    A-->>R: revised preview with approval B
    R->>A: confirm B
    A->>D: save by workflow UUID
    A-->>R: completed
```

The successful path uses five A2A sends, one routing decision and no financial MCP business tool. Continuations require no new embedding, search or language model. SQLite records task transitions at both ends. History still uses MCP. O/continuation.py:30–76, F/budget_creation.py:150–220 and F/budget_tasks.py:50–91 implement the transitions. The related cross-repository test uses a more explicit quoted name and exercises restart, stale confirmation, duplicate delivery, status and cancellation. That test was skipped in this environment.

### E · Topic interruption

A question such as “Quin és el valor actual de la cartera gestionada?” is a new intent under resolve because of its form. It can enter the normal embedding/search and planning path. Candidate:

```json
{"agent":"financial","skill":"query_patrimony","arguments":{"view":"managed"}}
```

R/RouterAgent.py:1143–1148 requires a single-turn tag while another execution is active. F/agent_skills.py:157–164 publishes finance only for this skill. Therefore this plan would be blocked **before** financial A2A dispatch or MCP reads, with the active-task message. The budget remains active. A valid reply, task reference or /resume plus the answer can continue it. /new does not remove that execution guard. A free-form “continue” outside the expected answer grammar can require clarification. Without the active task, the query would read stored valuation columns through joins, with no demonstrated live pricing operation. This is partial interruption support, not general task suspension and switching.

### F · Earlier table

After multiple successful financial tables, a report plan like B can use only the last retained reference. The planner gets no ordered result history. selection_id is a protected argument and use_selection is boolean. No ordinal or named result selector exists in RoutingPlan. A new turn can incur the normal intent and planning work but cannot encode “the second table before this one”. MCP list_data_selections may still contain the data but lacks conversational association. A wrong latest journal snapshot could pass compatibility checks, while a latest account table fails. No deterministic earlier-table response is supported (R/graphs.py:14–36, R/RouterAgent.py:1083–1097,1121–1124,1251–1263, M/financial_datasets.py:201–222).

## 08 · Performance, observability and verification

### Measured evidence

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

### Static estimates for a warm healthy deployment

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

### Instrumentation

O/executions.py:17–58 permits local OTLP HTTP export at the configured collector endpoint, otherwise a no-op tracer. BatchSpanProcessor and OpenInference attributes accompany conversation.turn, conversation.response, conversation.state.load/update, continuation.resolve, execution.resume/cancel/reconcile, intent.normalize, intent.classification, milvus.search, routing.plan, llm.routing_plan, a2a.send and a2a.task.continue. R/RouterAgent.py:672–748,961–1067,1216–1222 attaches session/message, decision, classifier evidence, agent and skill attributes. Error handling includes type-only status and logs in several paths. ERMES_TRACE_CONVERSATIONS=true in S/compose.yml:93–97 enables content capture. M/MCPCustomServer.py:1313–1320 also logs decoded questions. Raw exports and logs can therefore contain sensitive text.

F/budget_creation.py:20–35,169–198 and F/budget_tasks.py:50–91 emit workflow.state.load, transition, extract_fields, validate, confirm, commit and state.persist under the workflow prefix. M/write_tracing.py:14–49 wraps storage operations in mcp.write.* spans with OK/ERROR and suppresses exception details. T/collector.yaml:1–23 accepts OTLP HTTP on 4318 with 524288-byte body limit and sends traces to Phoenix at evaluation:6006 and rotating JSONL files (1 MB, two backups). No corresponding metrics pipeline or reliable cross-service trace-context injection/extraction was verified in the inspected A2A and MCP clients. Session, command, generation, message, task and trace identifiers serve different scopes.

### Test record

All commands used PYTHONDONTWRITEBYTECODE=1 and existing environments. Results are local, without a live financial query or real model inference.

| Working directory and command | Observed |
|---|---|
| ermes-orchestrator · `.venv/bin/python -m pytest -p no:cacheprovider -q tests/test_{router_planning,execution_continuity,budget_integration,information_normalization}.py --disable-warnings -rs` (Bash) | 84 passed, 1 skipped, 31 warnings. Missing pyarrow in that interpreter skipped test_budget_creation_over_a2a. |
| ermes-mcp · `../ermes-orchestrator/.venv/bin/python -m unittest discover -s tests` | 6 passed |
| ermes-agents/agents/financial-agent · `PYTHONPATH=/tmp/ermes-cat-deps python3 -m unittest discover` | 24 passed with pre-existing temporary libraries |

ermes-orchestrator/tests/test_router_planning.py uses synthetic cards, AsyncMock model plans and transport fixtures. It covers discovery, validation, selection scope, attachments, confirmation, drafts and the local fallback. tests/test_execution_continuity.py:93–230 exercises a survey provider, SQLite reopen, concurrent duplicates, owner/version binding, conflict, cancellation and reconciliation. tests/test_budget_integration.py:13 onward contains a cross-checkout ASGI budget test with temporary Delta and simulated restart. M/tests/test_intent_classifier.py checks scoring and search with supplied candidates and mocks. F/test_budget_creation.py:31–109 covers edits, recovery, Spanish, cancellation, isolation and spans. F/test_budgets.py and test_financial_goals.py exercise local persistence/valuation. F/test_journal_query.py:8–145 checks SQL selection and dispatch using mocks. Its aggregation example uses SQLite, not the complete DuckDB/MCP pipeline.

No production end-to-end run was performed. Missing evidence includes a real multilingual model accuracy benchmark, multiple-worker selection continuity, large-selection aggregate completeness, authenticated user separation through every hop and crash injection at each cross-store boundary.

## 09 · Responsibility matrix and findings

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

### Findings with architectural consequences

1. **IMPLEMENTED — reusable mechanisms already present.** The domain-to-skill registry, JSON Schema plan validation, task references, typed interaction descriptors, revisioned approvals, conversation-scoped locks and optimistic updates are separate working mechanisms. Budget creation demonstrates their combined use. Other draft skills use only a subset. See O/continuation.py:13–76, O/executions.py:61–170 and F/budget_tasks.py:16–91.
2. **PARTIAL — result semantics.** Planner visibility means the router has some ID. It does not imply journal compatibility, completeness, current version or MCP availability. SQL grouping and updates use different validity rules. A stale snapshot can still answer a report but cannot pass the version gate for updates. Evidence in M/financial_datasets.py:119–128,175–199,214–242.
3. **PARTIAL — distributed decision making.** Card descriptions, ranking, model output and agent phrase checks can choose different operations. Late rerouting does not recompute the original plan's bindings. The local router fallback is narrower than general language understanding and only covers optional reads. Evidence in R/skill_manager.py:185–217, R/RouterAgent.py:1187–1203 and F/FinancialAgent.py:558–646.
4. **PARTIAL — identity and replay.** For ordinary local commands without a reference the command router can omit Turn. A generated message ID need not equal a retried command ID. Receipt uniqueness applies to IDs actually reaching ExecutionRepository. Session isolation in that repository does not establish financial storage ownership. Evidence in O/realtime/command_router.py:184–193, O/executions.py:127–131,174–179.
5. **PARTIAL — persistence and scaling.** File locks and local SQLite transactions coordinate limited operations. Neither a shared volume nor Delta reconstructs process-local selections, card caches or pending approvals. A deployment with multiple replicas would depend on which process served each step. No claim is made about actual replica counts. Evidence in S/compose.yml:93–103,216–230,303–320 and M/financial_datasets.py:113–129.
6. **PARTIAL — coupling and latency.** MCP compiles agent-owned Python files into its image. Both writers depend on matching Arrow schemas, path names and locks. Fresh clients, serial model calls, Arrow materialization and journal overwrite are visible cost centers. Only the aggregate timing evidence in section 08 quantifies observed duration. See M/Dockerfile final stage, F/data_selection_client.py:54–96 and M/financial_datasets.py:142–185,285–336.
7. **NOT IMPLEMENTED in scope.** No general multi-action planner, historical table selector, agent-independent durable snapshot registry, shared transaction across agent/MCP stores or universal permission enforcement was identified. The basis is the concrete plan, registry and execution shapes in sections 02, 04 and 06.

### Open evidence questions

**UNKNOWN** — Which source revisions built each image? Which principal does the deployed gateway supply? What Milvus corpus and checkpoint revision served each request? What was the exact plan, selected ID and process lifetime during the reported failure? Which retention and backup settings protect SQLite and Delta? How often do fallback, truncation and stale selection failures occur across representative workloads? Can a single trace be followed across all services under a controlled request? These remain open because package versions, static code and sampled span durations do not establish those facts.
