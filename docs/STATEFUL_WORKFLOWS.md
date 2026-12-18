# Stateful conversations and agent workflows

**Status** — Architecture assessment and proposal, 18 December 2026  
**Scope** — WebSocket v1, the unified Planner, A2A agents and MCP  
**Decision requested** — Pilot one active, agent-owned A2A task per conversation using the installed SDK.

## 1. Recommendation

Give the orchestrator one question to answer before planning a turn. Does this
message belong to an execution already waiting for input? If so, send the
message to its owner with the existing task and context IDs. The agent knows
what it asked, how to validate the answer and when a write is authorized.
Otherwise use the unified Planner for a new request.

Remove `budget_draft_plan`, `budget_plan` **and** the named-budget shortcut in
`plan_route` together once the pilot passes. Moving those expressions to a
router plug-in would leave the same ownership problem. Test new budget requests
through the real classifier and Planner before removal. Task continuity alone
cannot repair a first message that never reaches the agent.

This is a proposal. The code paths below describe the checked-out working trees,
including the pending named-budget changes. Paths are relative to the named
repository. See also [WebSocket protocol](WEBSOCKET_PROTOCOL.md) and
[Delta data model](DELTA_DATA_MODEL.md).

## 2. Current message path

The diagram follows a keyboard commit. Reconnect replay and background history
writes can overlap processing. The backend relays both directions.

```mermaid
sequenceDiagram
    actor U as Frontend or CLI
    participant B as Backend
    participant W as Orchestrator realtime
    participant R as RouterAgent
    participant M as MCP and Milvus
    participant L as LLM
    participant A as A2A agent
    U->>B: session.sync then message.commit
    B->>W: Relay session and command IDs
    W-->>B: message.committed with new message ID
    B-->>U: Committed event
    W->>R: Runtime stream with session, text, attachments
    R--)M: Queue transcript append through worker
    alt Recognized budget shortcut
        R->>R: Construct financial plan in router
    else Ordinary turn
        R->>M: Read subject for encoded message
        M-->>R: Intent decision and fallback policy
        opt Unresolved and fallback allowed
            R->>L: Classify with compact catalog and active intent
            L-->>R: Intent or null
        end
        R->>R: Resolve domains and scope skills
        opt Available domains
            R->>L: Request schema-constrained plan
            L-->>R: Agent, skill and arguments or empty plan
        end
    end
    alt Executable plan
        R->>A: message/send with text and data, fresh messageId
        A-->>R: Message with text and optional draft or table
        R->>R: Update in-memory session state
    else Planner confirmation required
        R->>R: Retain pending plan and prompt
    else No domain, empty plan or planner error
        R->>L: General conversational generation
    end
    R-->>W: Response stream
    W-->>B: Sequenced assistant and generation events
    B-->>U: Relay events
```

### Identity and propagation

| Identifier | Current producer and lifetime | Where it stops |
| --- | --- | --- |
| Session | `ermes-frontend/src/App.tsx` creates a `ses_` UUID and reuses localStorage. Tabs can share it. `ermes-cli/internal/client/client.go` creates a fresh random session inside each `SendMessageStream`. | `session.sync` binds the socket. The orchestrator checks subsequent session IDs. `_run_route` keys its dictionary by session and copies it into `conversation_id`. No separate durable conversation ID. |
| Command | Frontend `src/realtime/websocket.ts` or CLI generates `cmd_` per send. | `realtime/command_router.py` uses it as event correlation ID. Repeating a commit can create a second turn. |
| User message | CommandRouter generates `msg_` plus UUID4 after resolving attachments and publishes `message.committed`. | Runtime receives it. `runtime.py` forwards text, session and attachments through `utils.py`, dropping the user message and correlation IDs from the routing call. |
| Response | `realtime/generation_stream.py` allocates `gen_` and assistant `msg_` IDs. `reply_to` points at the user message. `event_publisher.py` creates `evt_` IDs and sequences. | Client replay and presentation. A generation represents a response turn, even when a workflow needs more input. |
| A2A | `RouterAgent.send_message` creates separate UUIDs for JSON-RPC request and user `messageId` per call. | No outbound `taskId` or `contextId`. Only attachment handling explicitly supplies a session ID in skill data. No stable mapping back to the committed message. |

The backend gateway is `ermes-backend/ermes_backend/realtime/websocket.py`.
The orchestrator entry points are under `ermes_orchestrator/`. The legacy
`utils.py` call to `chat_agent.route` can omit the session, sharing the
dictionary key `None`. Voice capture has a separate optional
`ERMES_VOICE_SESSION_ID`. Neither is safe to assume belongs to a browser user.
Client-generated session IDs alone do not prove ownership.

WebSocket `draft_id` and `revision` identify composed input. They have no
link to a financial preview. Although the command models include draft and
generation cancellation, `CommandRouter.dispatch` currently handles only
`message.commit` after socket synchronization. Reusing these IDs or treating
a generation cancellation as a task cancellation would change their meaning.

### Three different forms of state

| State | Storage and retrieval today | Consequence |
| --- | --- | --- |
| UI event stream | `main.py` creates an in-memory store of 1,000 events per session and a bus with 256 queued events per subscriber. `realtime/websocket.py` validates the replay window and serves events after the last sequence. The frontend reducer ignores already seen sequences. | Reconnect can repair display gaps within the window. Replay does not execute commands or recover tasks after restart. |
| Transcript | `RouterAgent.save_chat_conversation_item` enqueues user messages, agent answers and sometimes assistant fragments. A worker calls MCP, which appends capture time, session, user, speaker and text to Delta at `./delta_data/chat_conversation_data` on a mounted volume. | The router currently writes the literal strings `"session_id"` and `"user_id"`. No message key, task reference or transcript read-back into planning was found. Queue overflow, MCP downtime or timeout can lose entries. Never use these rows to infer confirmation or rebuild a draft. |
| Operational execution | `agents/RouterAgent/graphs.py` defines `ConversationExecutionState`. The process dictionary holds pending plan, intent and message, draft owner, intent and payload, selections by domain and agent, and last skill. | No expiry or recovery observed. The financial agent receives a copy of the draft on matching dispatch. MCP selections live separately in `financial_datasets.DatasetRegistry` and can expire. |

### Routing and execution today

- At discovery, `RouterAgent.discover_agents` reads configured agent URLs,
  resolves cards and registers skills. `skill_manager.py` normalizes public
  skills and `urn:ermes:skills:v1` metadata. MCP supplies `resource://domains`
  and compact intent examples. The in-memory registry filters unavailable domains.
- Every `_run_route` starts at the Planner node. Budget-specific paths inspect
  Catalan text before classification. Normally `classify_intent` reads
  `resource://{encoded}/subject`. MCP uses Milvus similarity and consensus.
  The fallback classifier can see an active intent but can still choose another
  domain. Explicit disabled fallback skips this classifier on an unresolved response.
- The LLM Planner receives scoped candidates, the message, attachment count,
  selections, last skill and draft owner, and pending plan context. Schema,
  domain and protected-argument checks precede dispatch. Some skills trigger
  a router-owned pending confirmation. A planner exception can lead to general
  chat, which cannot verify operational outcomes.
- `execute_plan` resolves the selected card, adds protected context and sends a
  non-streaming A2A request with a 40-second HTTP timeout. `read_reply` accepts
  a successful **Message** only. Tables update selections. A draft object
  sets the owner and payload, and a null draft from that owner clears them.
  One draft slot can be overwritten by a second workflow.

### Budget lifecycle

In `ermes-agents/agents/financial-agent/`, `agent_skills.py` delegates draft
confirmation to the agent. `FinancialAgentExecutor.execute` reads the incoming
skill and draft and calls `financial_entry_budgets.budget_turn`. The latter
extracts changes, resolves an existing budget by unique name or ID for edits,
tracks original fields and version, and invokes `budgets.prepare_budget`.
A create requires a name and both dates. Once valid, it previews a UUIDv7-backed
draft. Edits invalidate readiness. Confirmation checks readiness and edit mode
before saving. Cancellation clears the draft.

`budgets.save_budget` uses a file lock, compares the original update timestamp
for edits, treats an identical retry with the same ID as a no-op, and writes
the mounted Delta budget table. These protections do not deduplicate two
independent creations with different IDs. Today an unquoted answer like
“Extraescolars gener” can be reclassified or interpreted as a month. The
agent needs an explicit expected field, even after routing is fixed.

## 3. Installed A2A behavior

Verified locally in the orchestrator virtual environment and running Python
containers. No SDK upgrade is required for the proposed pilot.

| Component | SDK | Advertised protocol | Card version | Streaming |
| --- | --- | --- | --- | --- |
| Orchestrator client | 0.3.22 | Client using the 0.3 models | n/a | Uses message/send |
| Financial agent | 0.3.22 | 0.3.0 | 1.0.0 | false |
| Config agent | 0.3.22 | 0.3.0 | 1.0.0 | false |
| Music agent | 0.3.22 | 0.3.0 | 1.0.0 | true |

The separate AudioServer card returned empty protocol and application version
fields. Its streaming flag does not establish task support. The Ermes
WebSocket envelope version 1 is independent of all these versions.

**Observed SDK behavior.** Paths below are inside the installed `a2a` package.

- `types.py` defines `Message`, `Task`, `TaskStatus`, `TaskState.input_required`
  and the send result alternatives. `server/agent_execution/context.py`
  generates missing IDs and exposes `current_task`. A supplied context ID
  must match the loaded task. Send both IDs on resume.
- `server/request_handlers/default_request_handler.py` loads by task ID,
  rejects missing and terminal tasks, and passes the existing task to the
  executor. Terminal states are completed, failed, canceled and rejected.
  A context ID alone does not select a task. On the first send let the
  SDK allocate the task and context IDs, then retain the returned pair for
  that provider. Do not copy one provider’s task ID to another.
- `server/tasks/task_manager.py` moves the previous status message into
  history and appends the next input. It mutates the task in place.
  `inmemory_task_store.py` locks individual operations and returns the stored
  object. This is neither a per-turn transaction nor duplicate protection.
- `server/tasks/task_updater.py` exposes `submit`, `requires_input`, `complete`,
  `failed`, `reject` and `cancel`. The default for `requires_input(final=...)`
  is false. Use `final=True` to end the current response while waiting for input.

**Executed probe.** An isolated Python executor used the installed
`DefaultRequestHandler` and `InMemoryTaskStore`. On the first
`on_message_send` it called `submit()` then `requires_input(final=True)`.
A second send with a new message ID and both returned IDs exposed
`current_task.status.state == input-required` and completed with the same
task ID. A third send to that completed task raised `ServerError`.
This exercised the SDK handler in process, without network transport,
real agents, cancellation, failure recovery or a persistent store.

**Ermes today.** All three Python agents configure that handler and store,
but enqueue plain messages via `new_agent_text_message`. The financial
executor's `cancel` is unimplemented. No execution handle is retained by
the client. Returning a Task today would fail the router's Message check.
The current draft round trip is application-level continuity, not A2A resumption.

## 4. Minimal design and gaps

| Gap | Proposed owner and smallest change |
| --- | --- |
| Every turn can re-enter classification | Orchestrator checks an active execution before the Planner. New requests always enter the unified Planner. |
| Router stores business data and recognizes budget wording | Agent keeps private fields and transitions by task ID. Router stores only an execution reference and generic lifecycle information. |
| Bare responses are ambiguous | A waiting task receives the next ordinary reply. The agent validates it in context and can ask for clarification. Provide explicit new-request, resume and cancel controls. |
| Lost or repeated writes | Deduplicate committed turns and agent actions, preserve the original operation ID, reconcile uncertain results and require a fresh preview after changes. |
| Restart or task expiry | Fail closed with an expired-workflow response. Do not invent a new task from “confirma”. Pilot accepts loss of uncommitted drafts. |
| Session isolation | Bind the reference to a trusted caller and session. Verify agent, task, context and expected revision. Do not accept client-supplied agent addresses or task ownership. |

### Proposed boundary

Reuse `ConversationExecutionState` with one optional active reference containing
provider key, skill ID, A2A context ID, task ID, lifecycle state, turn revision,
last prompt message ID and expiry. Keep per-command receipts separately.
Keep existing selection references and non-workflow pending plans. Eliminate
duplicate confirmation ownership for task-enabled skills. No budget names,
fields, domain regexes or draft JSON belong in this reference.

The agent owns a private map keyed by task ID with owner binding, original
skill, expected input, validated draft, preview revision, pending operation ID
and bounded turn receipts. Reuse the SDK store for public task lifecycle.
Do not place private state in task history, artifacts or returned metadata.
Keep the two stores behind one agent-side transition function, expiring both
together. Never reconstruct a missing private draft from public text.

For the first pilot, enable task handling only for a provider and skill
that advertise an optional, versioned Ermes workflow extension. Keep
`urn:ermes:skills:v1` unchanged because its local models forbid extra fields.
A separate optional extension should declare supported skill IDs and version.
Do not infer support from streaming, a draft output or the SDK version.
A phased rollout must allow an old client to keep requesting legacy Messages.
Use explicit client opt-in before returning a Task. Exercise negotiation
over the actual HTTP client before relying on it.

### Proposed turn flow

```mermaid
sequenceDiagram
    actor U as User
    participant O as Orchestrator
    participant P as Unified Planner
    participant A as Agent and A2A task store
    participant D as Existing Delta storage
    U->>O: Vull crear un nou pressupost
    O->>P: New request, classify and plan once
    P-->>O: Validated provider and skill
    O->>A: message/send with skill and stable messageId
    A-->>O: Task input-required, taskId, contextId, name prompt
    O-->>U: Quin nom vols donar al pressupost?
    U->>O: Extraescolars gener
    O->>A: Same taskId and contextId, new messageId
    A-->>O: Task input-required, date prompt
    O-->>U: Indica les dates d’inici i fi
    U->>O: Del 2027-01-01 al 2027-01-31
    O->>A: Resume task
    A-->>O: Task input-required, preview and confirmation prompt
    O-->>U: Present preview
    U->>O: Confirma
    O->>A: Resume matching task and preview revision
    A->>D: Save once using stable budget ID and version checks
    A-->>O: Task completed with result
    O-->>U: Show result and release active reference
```

1. **Start.** Resolve one committed turn to a stable identity. With no waiting
   task, run the ordinary classifier, domain lookup, Planner and validation.
   Send the selected skill only on creation. A legacy Message uses the existing
   renderer. For a Task, validate its IDs and state, render the latest status
   message through the existing text/table path and retain the reference.
2. **Continue.** For a waiting task, send the next ordinary reply to the
   original provider with both IDs and a fresh per-turn message ID. Do not
   repeat the original arguments or trust a replacement skill. Skip Milvus,
   intent LLM and Planner. Recheck availability and ownership. Never forward a
   stale confirmation to a different provider or fall back to chat on failure.
3. **Interpret.** The financial agent distinguishes awaiting name, dates
   and confirmation. A plain name is literal while awaiting a name. Validate
   dates, ask again on errors and accept edits before confirmation. Invalidate
   an old preview on any change. Only the current confirmed revision may save.
4. **Interrupt.** For the pilot, reserve explicit session controls such as
   `/new`, `/resume` and `/cancel`. A new request suspends the old reference
   and enters planning. Allow independent one-shot reads. Require explicit
   cancellation or completion before opening a second workflow or pending
   write. An ambiguous change of topic should prompt a choice, not silently
   overwrite a draft. The agent must reject input that does not fit its step.
5. **Finish.** Clear the reference on completed, canceled, rejected or failed
   after retaining the result receipt. Submitted or working means wait or
   query status, never send a second execution. Treat auth-required, unknown
   states, mismatched IDs and unsupported artifacts as explicit exceptions.
   Cancellation must reach the agent and be acknowledged. Disconnecting or
   stopping token generation does not establish cancellation of a write.

A new request such as “vull modificar el pressupost 'extraescolars-gener-2027'
perque es digui 'gener-2027'” has no task to resume. Improve financial intent
examples and the edit skill description at their sources. Evaluate the
classifier and Planner together against create, edit, list and index examples.
Keep name extraction, lookup and confirmation in the financial agent.

## 5. Concurrency, recovery and observability

**Today.** The WebSocket handler checks socket/session consistency. Independent
commits launch background tasks. `runtime.py` serializes generation with one
process-wide asyncio lock. Event-store locks and replay cutoffs protect event
ordering, not command execution. A duplicate command can receive a new
message ID. The MCP client serializes calls and reconnects with backoff.
Reconnection is not a write retry guarantee. No persistent A2A turn receipt
or workflow-level retry policy was found.

**Pilot safeguards**

- Before publishing a second commit, atomically claim a key consisting of
  caller, session and command ID. Retain the original message ID, payload
  fingerprint and result or in-flight future. Reuse a matching receipt and
  reject conflicting content. Clients must reuse IDs on transport retry.
- Serialize turn admission and transitions per session. Keep the existing
  runtime lock until shared audio, queues and model state are proven safe.
  At the agent, serialize by task and check receipts before SDK history
  mutation where possible. Deduplicate starts by stable message ID too.
  Reject stale revision or prompt replies, including two distinct confirmations
  from different tabs. WebSocket v1 has no dedicated prompt revision field.
  Add an optional negotiated reply binding before supporting concurrent writers.
- On a timeout after dispatch, retain an uncertain state. If a task ID is
  known, look up status through the SDK before retrying. Without an ID,
  reconcile against the agent's start receipt. Do not blindly replay a write.
  A completed task rejects a new send, so use status or the cached result.
  Storage-level idempotency is still required across a crash after a save.
- Bound receipt and task retention, expire inactive drafts, and reject
  stale confirmations after expiry. If the orchestrator loses all memory,
  an unbound confirmation must never authorize a new operation. Sessionless
  paths may use one-shot reads only until they carry stable identity.
- Restrict the in-memory pilot to one process per service and a trusted
  single-user environment. A session string or opaque A2A ID is not
  authentication. Multi-user access needs verified principal propagation
  and checks on send, lookup and cancellation. Avoid replaying mixed legacy
  transcript rows under a real user identity.

**Persistence decision.** No new service, library or database is needed for
in-process continuity. The existing mounted Delta tables already hold durable
business records. Neither a transcript nor a task store in RAM provides
restart recovery. If that becomes a requirement, first test separate
versioned agent snapshots, turn receipts and orchestrator references on
existing storage. Validate atomic updates, ownership, retention and crash
reconciliation before promising recovery. Do not claim exactly-once delivery.

**Telemetry.** `ermes-mcp/write_tracing.py` wraps selected storage operations
in `mcp.write.*` spans with a batch OTLP/HTTP exporter and a no-op fallback.
`ermes-stack/compose.yml` points MCP at port 4318.
`ermes-telemetry/collector.yaml` writes rotating `traces.jsonl` files.
The SDK has tracing decorators, but an end-to-end exported trace through
the orchestrator and financial agent was not established. Direct budget
saves bypass the MCP write wrapper. Start with structured transition logs
and the existing collector where export is configured. Record provider,
skill, transition, latency, duplicate outcome, fallback reason and opaque
correlation keys. Avoid raw prompts, names, drafts and financial data.
Current prompt logging needs review before expanding telemetry.

## 6. Implementation map and reusable components

All paths below are proposed work, not runtime changes in this assessment.

| Repository | Files | Responsibility and reuse |
| --- | --- | --- |
| ermes-orchestrator | `ermes_orchestrator/agents/RouterAgent/graphs.py`, `RouterAgent.py`, `skill_manager.py` in the same folder | Extend conversation state and capability discovery. Add generic task dispatch and result handling. Reuse RoutingPlan, SkillDefinition, Execution, AgentTable and existing validation. Retire budget branches after migration. |
| ermes-orchestrator | `ermes_orchestrator/realtime/command_router.py`, `runtime.py`, `utils.py` under `ermes_orchestrator/` | Carry stable IDs, claim receipts and preserve response correlation. Keep event replay separate. |
| ermes-orchestrator | `tests/test_router_planning.py`, `tests/realtime/` | Test legacy messages, real task resumption, no extra planning, retries and isolation. Replace tests that assume budget regexes. |
| ermes-agents | `agents/financial-agent/FinancialAgent.py`, `agent_skills.py`, `financial_entry_budgets.py`, `test_budgets.py` | Opt into tasks, keep private state, handle expected input, cancellation and preview revisions. Reuse `budgets.py` validation, locking and version checks. |
| ermes-cli | `internal/client/client.go` and its calling command | Preserve a session for a conversation or accept an explicit session option. Keep isolated one-shot calls possible. |
| ermes-mcp | `MCPCustomServer.py` and `write_tracing.py` | Separate follow-up for transcript identifiers and compatible schema evolution. Use existing classifier and resources. No task storage required here. |
| ermes-orchestrator | `docs/INTENT_ROUTING.md` | Document task routing and fallback at cutover. |
| ermes-stack | `docs/WEBSOCKET_PROTOCOL.md`, `docs/WEBSOCKET_IMPLEMENTATION.md` | Specify optional reply binding and controls if exposed on the wire. |
| Optional UI and transport | `ermes-frontend/src/realtime/{protocol,websocket,reducer}.ts`, `src/App.tsx`, `ermes-backend/ermes_backend/realtime/websocket.py` | Text controls fit current transport. Add UI status, stable retry IDs and versioned prompt references later. Verify relay compatibility and caller identity. |

Reuse SDK `AgentCard`, `AgentExtension`, `MessageSendParams`, `Message`,
`TextPart`, `DataPart`, `Task`, `TaskStatus`, `TaskState`, `RequestContext`,
`TaskUpdater`, `DefaultRequestHandler` and `InMemoryTaskStore`. Ermes already
has typed WebSocket envelopes, file references and a Pydantic skill contract.
The agent produces extension dictionaries and the router parses local models.
No common Ermes workflow package was found. Use contract fixtures across
repositories before considering a shared package. Config and music agents,
Milvus, llama.cpp, TTS and the collector need no changes for the first pilot.

## 7. Incremental rollout and acceptance criteria

1. **Baseline.** Capture current create, rename, cancellation, unrelated
   index request and fallback cases. Test real first-turn routing separately
   from mocked Planner tests. Add an HTTP SDK contract test with both Message
   and Task responses. Verify wrong contexts and terminal task errors.
2. **Identity.** Thread the committed IDs through the runtime. Add bounded
   command receipts and session serialization. Correct transcript identity
   separately. Verify two simultaneous commits and a reconnect replay produce
   one execution per distinct command.
3. **Generic client first.** Accept both response types behind opt-in.
   Add a synthetic non-financial workflow proving the router needs no domain
   logic. Test missing owner, timeout, cancellation, expiry and restart.
4. **Agent pilot.** Implement agent-owned budget steps and task receipts.
   Test the five-turn example with temporary storage. Expect one initial
   classification and plan, four resumed sends, one stable task/context pair,
   five distinct message IDs and one save. A duplicated confirmation must
   produce no second write. Verify cancellation, corrections and stale edits.
5. **Cutover.** Require successful first-turn creation and named edit without
   shortcuts, then remove the budget-specific router paths and migrate the
   routing guide. Keep the legacy Message path for other agents and drain
   active tasks before rollback. Measure classifier calls per continuation,
   duplicate suppression, stale confirmations and unresolved outcomes.

**Open decisions:** authenticated identity source, retention periods, whether
uncommitted drafts must survive restarts, and how the UI exposes interruptions.
These decisions affect production guarantees. They need not block an isolated
single-user SDK pilot.
