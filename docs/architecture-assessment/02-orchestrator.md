# 02 · Orchestrator

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

## Turn lifecycle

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

## Discovery and ranking

O/runtime.py:72–92 invokes discover_agents. R/RouterAgent.py:625–658 derives lower-case keys from nonempty *_AGENT_URL environment names. R/discovery.py:11–24 uses A2ACardResolver with concurrent gather, HTTP timeout 5 seconds and a 6-second outer card deadline. R/skill_manager.py:119–169 registers the card, rejects duplicate IDs and attempts to override standard fields, joins optional extension metadata and builds domain views. MCP resource resource://domains supplies domain definitions. The full registry is validated before replacement. Enabled intent aliases can map to several domains. A missing registry triggers a later load attempt. R/RouterAgent.py:646–657 also reads resource://intents and keeps up to four examples per subject for fallback. No periodic card invalidation was found in this path.

SkillDefinition.planner_view (R/skill_manager.py:84–91) initially keeps one example. **For nonempty messages describe at lines 185–217 ranks all examples** by accent-insensitive, case-folded word-set intersection over union. It shows the best matching example and sorts skills by the better of name or example similarity. All candidates in the eligible domains remain. This is lexical ranking, separate from Milvus intent retrieval. Only the compact card view goes to the planner. Internal handler code, database operations and full operational metadata remain outside the prompt.

## Intent decision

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

## Planner contract and guardrails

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

## Execution semantics

O/executions.py:61–179 and O/task_client.py:19–100 distinguish an ordinary message from a persisted task. A receipt is claimed before remote work. A task response establishes a local execution UUID, owner, conversation, endpoint, remote task/context, status and version. SQLite enforces one active execution per owner/conversation and uniqueness of agent/task. Updates check active state and version. A pool of 64 asynchronous locks serializes matching turns and can serialize unrelated hash collisions. Independent sessions can proceed concurrently.

A task can wait across turns in input-required. Resume and cancel persist working before network I/O. Status retrieves the remote task with zero history. Terminal states completed, failed, canceled and rejected release the active slot. Missing remote task on status marks failure. Uncertain transport failures retain a handle for /status. A mismatched endpoint, context or task cannot silently rebind. No automatic replay of uncertain writes or general durable queue for first dispatch was found. A failure before the first Task is recorded differs from a failure during continuation (R/RouterAgent.py:721–748,1206–1235).
