# Ermes roadmap — Activity-aware interaction and interactive workspaces

**Status:** Proposed · **Date:** 2026-12-23  
**Scope:** Interaction architecture, orchestrator, frontend, agents, evaluation  
**Predecessor:** Responsive interaction, authenticated contextual actions and Planner bypass

## 1. Vision

Ermes should evolve from a message-oriented chatbot into an activity-aware assistant: a system in which users can work on a task continuously, inspect structured results, take contextual actions and still ask anything in natural language.

A conversational interface is powerful for exploration and uncommon requests. But requiring the user to repeatedly describe a known operation, and requiring the LLM to repeatedly rediscover its intent and arguments, is unnecessarily expensive.

The goal is not to replace the chatbot with a collection of conventional applications. It is to combine the flexibility of natural language with the speed and precision of a task-oriented interface.

> Use the LLM when interpretation or reasoning is required. Use deterministic execution when the user has already expressed an unambiguous operation through the interface.

Three complementary ideas:

1. **Activity awareness:** know what the user is currently working on, without confusing context with intent.
2. **Interactive workspaces:** keep useful results and related operations visible while the conversation continues.
3. **Proactive preparation:** use idle time selectively for bounded, inexpensive and authorized read-only work, rather than continuously speculating with the LLM.

## 2. Current baseline and motivation

Implemented in the preceding iteration (according to the implementation report):

- Real-time execution milestones, without additional inference.
- Agent-owned contextual action offers, with an authenticated, validated read-only path that bypasses the Planner.
- A2A execution shared with natural-language requests.
- Authenticated sessions and trusted identity propagation.
- A financial journal pilot, plus instrumentation for first useful response and Planner bypass.

The report marked production deployment and real end-to-end measurements of contextual actions as pending. Direct transaction categorization also remained pending write safeguards.

Historical Phoenix experiment `RXhwZXJpbWVudDo3` (30 requests, concurrency 1, unified lexical v1):

| Metric | Observed |
| --- | ---: |
| Successful responses | 26/30 |
| Timeouts | 0/30 |
| Mean end-to-end | 11.36 s |
| Median end-to-end | 9.95 s |
| P95 end-to-end | 17.02 s |
| Mean Planner | 10.08 s |
| Mean retrieval | 1.90 ms |
| Mean A2A execution (25 measured) | 824.56 ms |

The Planner accounts for approximately 89% of the mean elapsed latency in this run. Bypassing it on suitable operations removes the major source of latency, but the remaining timings are not necessarily identical to those of a complete contextual action.

Earlier implementation work demonstrated only **offline routing overhead** for the action path (1.617 ms vs 2.406 ms). These are not end-to-end measurements.

### Why the next phase is worth doing

- Financial work commonly involves repeated queries, filters, selections and categorization.
- Existing results already contain much of the context needed for subsequent operations.
- The system has generic skill contracts and secure contextual actions to build on.
- Lexical retrieval already takes milliseconds; predicting or planning everything through an LLM is not justified.

## 3. Interaction model

Ermes has three complementary ways to communicate with a user.

| Mode | Example | Planner |
| --- | --- | --- |
| Open conversation | “Com ha evolucionat el meu patrimoni?” | Normally required |
| Context-aware conversation | “Mostra'm la distribució.” while reviewing journal entries | Normally required, with relevant context |
| Explicit contextual action | Click “List all categories” | Bypassed if the existing offer is valid and executable |

The distinction is important. A workspace can reduce ambiguity, but a natural-language request is still natural language. The current activity must not override a clear request for another domain, or authorize an operation by itself.

An optional command palette provides a fourth **UI entry point**, not a fourth execution architecture: it discovers possible commands and then invokes the appropriate existing path.

### 3.1 Financial journal workspace

![Illustrative Ermes journal workspace with selected rows, contextual actions and a persistent conversation](assets/journal-workspace.png)

A typical journey:

1. The user asks: “Vull revisar els assentaments d'aquest mes.”
2. The Planner routes to the financial agent, which obtains the journal entries.
3. The agent returns a structured result and declares the journal-review activity/workspace alongside valid action offers.
4. The frontend displays a table, metrics and actions in a dedicated workspace.
5. The user selects rows, lists categories or requests a category distribution from this selection.
6. Ermes updates the useful parts of the workspace instead of forcing the user to retrieve the table again.
7. The conversation remains available for follow-up questions and unrelated requests.

The workspace is not an authoritative copy of the financial data. It is a view of results and references issued by the agent. The data source remains the existing financial/MCP storage.

### 3.2 Activity-aware natural language

![Illustrative monthly budget workspace and a context-aware conversation](assets/activity-aware-context.png)

The same phrase can refer to different operations depending on the active workspace:

| Active activity | User says | Likely reference |
| --- | --- | --- |
| Journal review | “Mostra'm la distribució.” | Journal categories |
| Monthly budget | “Mostra'm la distribució.” | Budget categories |
| Portfolio review | “Mostra'm la distribució.” | Investment allocation |

The domain agent declares the activity and associated skills. The orchestrator uses that information as **soft context** for lexical retrieval and the Planner. If multiple interpretations remain plausible, ask or use the existing abstention mechanism.

If the active workspace is financial and the user asks “Quin temps farà demà?”, the weather candidate must remain discoverable. Do not hard-filter the registry by activity.

### 3.3 Command palette

![Illustrative command palette with related financial commands and global search](assets/command-palette.png)

A keyboard shortcut such as Ctrl+K opens a lightweight command palette.

- Initially show actions already available in the active workspace.
- Search registered skill metadata and multilingual examples (Catalan, Spanish and English).
- Rank related skills higher, while allowing global search across agents.
- Mark actions that require arguments, confirmation or a fresh result.
- Selecting a valid offer can execute directly. Selecting merely a skill description cannot bypass argument validation or authorization.
- Require explicit selection; never execute on typing or highlighting a suggestion.

This creates a scalable way to discover functionality without displaying hundreds of buttons or requiring the user to remember the exact phrasing of every skill.

*The three images are reconstructed design mockups of the previous interactive examples, not screenshots of a running Ermes deployment. Their records, counts, amounts and UI styling are illustrative.*

## 4. Core concepts and responsibilities

| Concept | Meaning | Owner |
| --- | --- | --- |
| Skill | Executable capability, with its input contract and policy | Domain agent |
| Activity descriptor | Type of task and related capabilities | Domain agent |
| Activity context | An instance of an active task within a conversation or workspace | Orchestrator lifecycle; domain payload owned by agent |
| Workspace | User-visible collection of result views and actions | Generic frontend; agent declares content |
| Result reference | Server-resolved identifier for an existing result or snapshot | Issuing server/agent |
| Selection | Domain-specific selection of records | Existing agent/MCP selection mechanism |
| Action offer | Server-issued capability for a particular operation | Existing authenticated action pipeline |
| Conversation | Messages, interaction history and active workflow state | Existing conversation mechanism |

Activity and workflow are related, but not interchangeable. An activity may remain open for a long time and allow multiple independent operations. A stateful workflow (e.g. creating a budget through several steps) has required inputs, a current step, cancellation and possibly confirmation. Retain the existing workflow lifecycle and give it priority over ambient workspace context, subject to explicit user navigation or cancellation.

A workspace is also not a skill. It may show several skills' outputs and provide links to multiple agent capabilities. Several workspaces can coexist in one conversation or across its existing supported scope.

### 4.1 Agent-owned declarations

An example activity descriptor (illustrative, not a finalized protocol):

```json
{
  "activity_type": "financial.transaction_management",
  "title": "Journal review",
  "related_skills": [
    "query_journal_entries",
    "journal_category_distribution",
    "assign_journal_category_by_record_id"
  ]
}
```

The financial agent knows what journal review means, which operations are useful, and how financial records and selections must be resolved. The orchestrator does not need hardcoded financial phrases or knowledge of account types, categories or ledger records.

Potential activities in later domains include portfolio review, monthly budgeting, music exploration, weather planning and stack maintenance. The core orchestration infrastructure should be identical.

### 4.2 Minimal runtime context

```json
{
  "activity_id": "activity-123",
  "activity_type": "financial.transaction_management",
  "workspace_ref": "journal-review",
  "agent_id": "financial-agent",
  "result_ref": "result-123",
  "revision": 3,
  "related_skills": [
    "query_journal_entries",
    "journal_category_distribution"
  ]
}
```

An actual runtime instance must also be scoped to the authenticated user and conversation. Identifiers are examples; Codex should reuse the established ID and state conventions, including server-generated UUIDs if appropriate.

Keep only lightweight runtime context in the orchestrator. Do not place all rows, bank records, selection contents or skill contracts into the conversation state or every Planner prompt. Resolve detailed records only when required by the relevant agent.

### 4.3 Declarative workspace views

Agents return a small, versioned, schema-validated workspace descriptor. Start with a very restricted set of generic renderers.

```json
{
  "schema_version": 1,
  "workspace_ref": "journal-review",
  "activity_id": "activity-123",
  "title": "Journal review",
  "result_ref": "result-123",
  "revision": 3,
  "components": [
    {
      "type": "metrics",
      "items": [
        {"label": "Entries to review", "value": 18},
        {"label": "Categorized", "value": 42}
      ]
    },
    {
      "type": "table",
      "result_ref": "result-123",
      "columns": [
        {"key": "date", "label": "Date"},
        {"key": "description", "label": "Description"},
        {"key": "amount", "label": "Amount"},
        {"key": "category", "label": "Category"}
      ]
    },
    {
      "type": "action_bar",
      "actions": [
        {
          "label": "List all categories",
          "offer_ref": "offer-123"
        }
      ]
    }
  ]
}
```

These field names describe the contract's intent. Adapt them to the existing A2A result parts, realtime events and action descriptor rather than establishing a competing protocol. The agent issues an actual offer through the current secure mechanism; a label or identifier received from the browser cannot confer permissions.

The frontend owns layout, responsive rendering, accessibility, selection gestures and rendering of supported component types. Treat everything returned by agents as data: no injected HTML, arbitrary JavaScript, remote executable components or direct client access to MCP tools.

## 5. Proposed architecture

```mermaid
flowchart TD
    UI[Frontend: chat, workspaces, command palette]
    B[Authenticated backend gateway]
    O[Orchestrator]
    C[Activity and workspace context]
    R[Unified lexical retrieval]
    P[LLM Planner]
    V[Existing deterministic validation and policy checks]
    A[A2A agent execution]
    S[Domain agent: skills, activities, results, actions]
    D[(MCP and domain data)]
    UI --> B --> O
    O <--> C
    O -- Natural language --> R --> P --> V
    O -- Explicit action offer --> V
    V --> A --> S
    S <--> D
    S -- Result and workspace descriptors --> O
    O -- Versioned realtime updates --> B
    B --> UI
    C -. Soft context .-> R
    C -. Compact context .-> P
```

### Repository responsibilities

| Repository | Proposed additions |
| --- | --- |
| `ermes-frontend` | Generic workspace host, metrics/table/action bar, workspace navigation, command palette; consume existing realtime events and offer invocation |
| `ermes-backend` | Authenticate and relay new interaction events, enforce conversation/ownership scope; no financial semantics |
| `ermes-orchestrator` | Bounded activity/workspace registry; lifecycle and revision checks; context-aware retrieval; existing Planner/action pathways |
| Financial agent repository | Declare journal-review activity, structured results, useful read-only action offers; preserve selection ownership |
| `ermes-mcp-server` | Remain the domain data/tool layer; reuse existing selection and data-access tools; no UI behavior |
| `ermes-evaluation` | Repeatable interaction/latency tests, correctness and bypass metrics |
| `ermes-stack` | Existing deployment workflow; no new infrastructure necessary for this MVP |

Use the actual repository and module names after inspecting the current implementation.

## 6. Activity-aware retrieval

Keep unified multilingual lexical intent/skill retrieval as the current baseline. Add a bounded score contribution for eligible skills associated with the active activity; do not introduce a separate activity classifier.

A conceptual ranking:

```text
rank_score = lexical_relevance + capped_activity_bonus
```

- Apply the bonus only to plausible candidates; an unrelated but explicit user intent should not be demoted out of the candidate set.
- Keep existing mandatory candidates and expansion/abstention behavior.
- Provide the compact activity type, agent, and relevant result/selection reference to the Planner only if relevant.
- Never send all open workspaces or their result tables to the model.
- Preserve global skill discovery and multilingual examples.
- Let the domain agent resolve references and selection semantics, not the orchestrator.

MVP test cases should include the same ambiguous phrase across several activities, a clear domain switch, stale or absent workspace context, unsupported requests, and a pending multi-turn workflow.

## 7. Preparation during idle time

There is value in exploiting time between messages, but the best initial prediction is **what actions are useful in the activity**, not the exact next sentence the user will type.

| Technique | Recommendation |
| --- | --- |
| Return related actions with the result | Implement now; no extra inference |
| Prepare command palette index at registry refresh | Implement early; cheap and bounded |
| Suggest frequent next actions from observed activity sequences | Later; use aggregate counts, overridable suggestions |
| Warm a small read-only result or category list | Later; only when measured useful, authorized and freshness-controlled |
| Lexical matching while the user types | Later, optionally locally and debounced; suggestions only |
| LLM planning while the user types | Defer; high resource, privacy and cancellation costs |
| Predict and execute financial writes | Never implicitly execute |

Example: when a journal query completes, the agent can expose its available category-list action immediately and may later prefetch the authorized category list if the measured cost is justified. If the user instead switches to investments, discard obsolete preparation.

Rules for any future background worker:

- No additional LLM calls by default. Current hardware and WSL paging history argue strongly against speculative inference.
- Only allowlisted, read-only work; no mutation, save, send or confirmation.
- Bound concurrency, result size, TTL and total memory; prioritize foreground requests.
- Bind caches to user/conversation/agent and relevant resource versions; invalidate when dependent data or permissions change.
- Cancel or ignore obsolete work on workspace change, logout, expiry or revision mismatch.
- Do not transmit unsent drafts or persist keystrokes by default. Prefer local suggestions; require a deliberate design decision before remote draft processing.
- Measure hit rate, wasted work, memory and latency; remove preparation that does not yield net benefit.

No separate prediction microservice or vector database is necessary for the first iteration.

## 8. State, security and consistency

The previous contextual action implementation establishes a useful trust boundary. Workspaces must extend it, not bypass it.

### Lifecycle

- A successful result can open or update a workspace. Ordinary messages and errors must continue to work even if no workspace descriptor is provided.
- Keep multiple workspaces with an explicit active workspace pointer; start with a bounded in-process registry only if consistent with existing state ownership and deployment topology.
- Key authoritative state by authenticated owner and conversation (plus existing tenant/session boundaries as required). Do not use a client-supplied identity.
- Maintain monotonic revisions and stable refs; reject stale updates and offers bound to obsolete selections/results.
- Handle reconnect, logout, expiry, invalidation and restart explicitly. If a workspace cannot be recovered, display that it expired and let the user query again. An in-memory registry is not durable or shared between replicas.
- An activity can be closed or switched without cancelling an unrelated execution accidentally; preserve pending confirmations, execution continuity and duplicate delivery protection.

### Operations

For a direct action, use the existing secure offer mechanism to validate identity, conversation, target, action expiry, skill registration, typed arguments, selection ownership, current resource state and authorization before A2A dispatch.

A visible row selection is presentation state until the server/domain agent validates or creates its corresponding selection reference. The frontend must not invent a selection ID or send trusted record values masquerading as server facts.

Write actions, even if explicitly chosen in the UI, remain subject to the existing write policies, fresh record checks, idempotency, confirmation where required, and source/audit traceability. Keep journal categorization out of direct execution in the first workspace release. The later implementation should bind a preview and confirmation to the exact records, category and resource revision, then refresh affected results from authoritative storage.

## 9. Implementation roadmap

| Phase | Deliverable | Definition of done |
| --- | --- | --- |
| 0 — Verify baseline | Existing authenticated contextual action pilot | Deployed only with approval; basic real end-to-end latency and authorization checks |
| 1 — Activity context | Agent declaration + bounded registry | Context attached to existing results, explicit switch/close, workflow preserved |
| 2 — Interactive workspace | Generic table, metrics, action bar | Journal pilot renders without domain-specific frontend or orchestrator logic; read-only offers execute securely |
| 3 — Activity-aware retrieval | Soft ranking boost and compact context | Ambiguous follow-ups improve; unrelated and multilingual requests remain reachable |
| 4 — Command palette | Related and global skill discovery | Existing retrieval reused; no execution from unvalidated skill metadata |
| 5 — Safe repetitive writes | Journal categorization interaction | Explicit preview/authorization, freshness, confirmation policy, idempotency and audit tested |
| 6 — Preparation and learning | Bounded read-only preparation, frequency-based suggestions | Demonstrated net latency gain with resource and privacy safeguards |
| 7 — Expand domains | Budget, patrimony and other workspaces | Generic contracts reused; no growing domain-specific switch statements in core |

For the immediate Codex task, implement a **small vertical slice of phases 1–3** with the existing financial journal read-only action. Do not build every future component in one change. The palette and write actions are subsequent iterations.

## 10. Evaluation and acceptance criteria

Separate actual latency from perceived responsiveness and functional correctness.

| Metric | Proposed objective (not a measured result) |
| --- | --- |
| Click → acknowledgment | P95 under 200 ms on a healthy local stack |
| Click → useful read-only result | Aim for P50 under 1 s; analyze P95 and data-dependent cost |
| Click → completed workspace update | Report P50/P95 by action and result size |
| Direct valid read-only action LLM requests | Exactly zero |
| Context-aware natural-language latency | No significant regression; track input/output tokens |
| Candidate recall on existing dataset | No regression on verified labeled cases |
| Invalid/stale/cross-user offer accepted | Zero in the security regression suite |
| Pending workflow continuity | All existing regression tests pass |

Do not interpret the under-one-second goal as a promise for arbitrary natural-language requests. The current model and hardware still impose a substantial cost when inference is necessary.

Use correlated OpenTelemetry spans and existing Phoenix/evaluation conventions to measure:

- client action timestamp, acknowledged, first useful result and final UI update;
- Planner bypass reason, skill/agent, activity type, workspace revision and action outcome;
- lexical retrieval, Planner inference, A2A and MCP where available;
- stale offer rejections, cache hits/misses, expired context and domain-switch behavior;
- completion, correctness, timeouts, missing measurements and coverage.

Avoid exporting financial records, credentials, drafts or unbounded workspace payloads to telemetry. Use approved low-cardinality identifiers and correlation IDs appropriately.

Pilot sequence with deterministic test data:

1. Open a journal workspace using natural language.
2. Invoke the existing category-list read-only offer.
3. Verify zero Planner requests and correct in-place result rendering.
4. Switch to another workspace and back; check revision/selection handling.
5. Ask a natural-language financial follow-up and an explicit unrelated-domain question.
6. Attempt expired, stale, unauthorized, malformed and duplicate actions.
7. Disconnect/reconnect; check pending workflow, logout and session expiry.
8. Compare equivalent operations on the same host and dataset with inference concurrency and memory conditions controlled.

Prefer a bounded production-read-only evaluation after deployment approval; use synthetic or isolated data for mutation/security tests. Avoid broad benchmarking during memory pressure. Do not claim a production performance gain from mocked or offline routing measurements.

## 11. Critical assessment and alternatives

### Benefits

1. Removes redundant inference from common explicit operations.
2. Makes context and results visible and reusable while retaining open conversation.
3. Keeps domain capability definitions with agents as the catalog grows.

### Risks

1. **Complexity drift:** a full UI framework and activity engine could duplicate domain applications, consume memory and make upgrades difficult. Keep components and state small.
2. **Context lock-in:** over-weighting the current activity can silently misroute new tasks. Preserve global retrieval and ask clarification when uncertain.
3. **Stale and unauthorized actions:** persistent views can look current after underlying data changes. Bind actions to identity, valid offers and current revisions; never treat visual state as data truth.

An opposing approach would be to optimize the LLM alone (smaller models, shorter prompts, better hardware) while keeping Ermes a pure chatbot. This is worth pursuing independently for arbitrary requests, but it does not eliminate the cost of repeatedly interpreting unambiguous clicks or the usability problem of long conversations filled with repeated tables.

A conventional financial dashboard alone would be fast for fixed workflows, but it would sacrifice the agent's open-ended, multilingual interaction and would tend to require domain-specific UI changes for each new operation. The proposed hybrid avoids both extremes, provided the generic contracts stay small.

## 12. Instructions for Codex — first implementation slice

The following is a standalone implementation brief. Inspect the repositories first; the names and schemas above are illustrative, not instructions to duplicate existing components.

---

### Objective

Extend the existing responsive interaction and authenticated contextual action implementation with a minimal, generic activity-aware workspace. Deliver a read-only journal-review vertical slice. Keep existing natural-language behavior and execution safeguards.

### Inspect before modifying

- Read repository `AGENTS.md`, the existing responsive-actions documentation and the actual A2A result, realtime event, frontend reducer, action validation and workflow continuation contracts.
- Check Git status in each affected repository; preserve unrelated user changes.
- Identify the trusted user/conversation state owner, existing offer store, result/selection mechanisms, authentication propagation, and skill registry/lexical retrieval code.
- Confirm what has already been deployed versus only implemented and tested.

### Implement

1. Add minimal versioned activity/workspace metadata to the existing agent result protocol. The descriptor declares activity type, display name, owning agent, related skills, result reference, revision and supported UI parts. Reuse existing ID conventions. Keep ordinary results backward compatible.
2. Add a bounded per-owner/per-conversation runtime registry for several workspaces and the active workspace pointer, using existing state machinery where possible. Validate updates, scope references, guard expiry and revisions; support switch and close. Avoid a new database or microservice.
3. Extend the financial agent's journal query result to declare a journal-review activity with a structured table (or reference to the existing result), simple metrics derived from actual results, and the already implemented read-only category-list offer. No invented values and no new write actions. Reuse domain-owned selection logic.
4. Add a generic workspace renderer to the frontend for table, metrics and action bar. Keep conversation input and existing progress feedback visible. Offer activation must call the same authenticated action path as before. Unsupported components degrade safely to ordinary result/chat display; no arbitrary HTML or executable layouts.
5. Supply minimal relevant workspace context to retrieval/Planner and introduce a small bounded related-skill ranking bonus with tests for explicit domain switching and multilingual requests. Do not hard-filter by current activity or add an activity classifier, LLM fallback or semantic retrieval.
6. Extend realtime protocol handling, reducer and reconnect behavior using existing compatibility patterns. Backend validates scope and relays events without domain-specific logic. Do not accept client-provided authoritative result data or authorization decisions.
7. Add instrumentation for workspace open/update, active activity changes, offer invocation, time to acknowledgment and time to first useful updated result. Keep sensitive data out of telemetry.

### Out of scope

- Direct categorization writes, generalized UI scripting, automatic execution, speculative LLM calls, draft upload, prediction service, persistent long-term workspace storage, new semantic/vector infrastructure, a full command palette, a full financial dashboard and model/hardware changes.
- No production rebuild/restart, unrestricted Phoenix run, financial writes, commit or push without separate approval.

### Test and report

Run focused unit/integration tests for existing Planner behavior, global/multilingual retrieval, active workflow continuation, trusted identity, stale and cross-user offers, duplicate delivery, workspace revisions, switching/closing, fallback rendering and direct read-only dispatch with zero Planner calls. Use isolated synthetic data as needed. Verify frontend types/build with the repo's established safe workflow.

Report:

- architecture changes and how existing components were reused;
- changed files by repository, and actual test results including skips;
- offline measurements vs real runtime measurements (do not mix them);
- known limitations, deployment/rollback instructions, and the smallest next iteration.

The MVP is accepted when one authenticated user can open the financial journal workspace with natural language, interact with its authorized read-only offer without inference, continue talking freely and leave the workspace without breaking existing workflows or other domains.

---

## 13. Guiding principle

**Agent-owned domain knowledge, generic interaction infrastructure, deterministic trusted actions, and natural language whenever it adds value.**

Ermes should feel fast not because it guesses every future message, but because it uses the appropriate execution path for the user's task and keeps useful context available.
