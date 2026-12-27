# Financial plan approval

## Decision record

Keep the existing draft and simulation policies. Putting approvals on draft rows would couple a save to a change in authority and require reading unrelated edits to discover the active baseline. Separate snapshot and event tables require cross-table recovery. Instead one new append-only Delta aggregate stores each scope transition and its complete immutable content together. A replacement is one append linking its predecessor. Read costs include decoding one selected payload. This is acceptable at the tested bounds. See [storage and evidence](financial-plan-baselines.md).

```mermaid
erDiagram
  PLAN ||--|{ REVISION : has
  CONTEXT_REVISION ||--o{ REVISION : supplies
  REVISION ||--o{ BASELINE : authorizes
  PRINCIPAL ||--o{ BASELINE : approves
  BASELINE ||--|{ EXPECTED_CLOSE : freezes
  BASELINE o|--o| BASELINE : supersedes
```

## User flow

Ask “Mostra'm els meus plans financers.” Open Plans, choose Revisa aprovació and select one saved draft. A natural-language approval request opens the baseline workspace with access to Plans. Discovery is read-only. Check the revision, effective date, assumptions, resource limits, negative returns, schedules, event funding and goal outcomes. Inspect all table pages. A blocked review exposes no approval command. Correct the source, explicitly refresh the draft, recalculate and save a new revision before reviewing again.

Choose Aprova or Substitueix, select the acknowledgment and confirm the operation in the browser. The consent covers all assumptions, allocations, payments, expenditure, warnings, projected gaps and the meaning of approval. Approval leaves real accounts untouched. It does not guarantee success. Approval applies only to the selected saved revision. Saving more edits leaves it unchanged.

Base aprovada opens the current expectation. Trajectòria pages 12 records at a time. Fons filters to a partition. Evidència displays identifiers and recorded consent. Canvis de fonts explicitly checks current references. Verifica el càlcul explicitly attempts reproduction under the original policy. Bases aprovades opens history. Compare two entries on the same page or use Inicial i activa. A replacement displays A and B assumptions, schedules, event outcomes and compatible capital series. Differences describe strategy choices only. Finalitza accepts an optional reason and requires confirmation. No earlier strategy is automatically reinstated.

```mermaid
sequenceDiagram
  actor User
  participant Agent
  participant MCP
  participant Delta
  User->>Agent: Select saved revision
  Agent->>MCP: Signed review
  MCP->>Delta: Read current references and scope head
  MCP->>MCP: Run shared Financial Agent approval policy
  MCP-->>User: Review with blocks or consent request
  User->>Agent: Acknowledge and confirm
  Agent->>MCP: Signed content digest, warnings and expected head
  MCP->>MCP: Lock, re-read and validate exact content
  MCP->>Delta: Append one transition
  MCP-->>User: Frozen expectation
```

## Eligibility and dates

Only the latest saved, nonarchived revision is eligible. A former strategy needs a fresh saved draft with current references. The existing coordinated engine validates currency, ownership, account overlap, mappings, allocations, rates, dates, spending and reserve restrictions. Invalid calculations and inconsistent summaries fail closed. Unknown or exceeded capacity, unfunded transfers, stale or future observations, missing mappings, changed goals, changed context or live valuation differences block approval. A structural failure before a review can be constructed returns an error. Goal shortfalls, negative return assumptions, reserve breaches, incomplete spending, referenced estimates and monthly timing require acknowledgment. Warning identifiers group repeated issues by kind, with separate negative rate identifiers per pool. The digest covers all individual issues.

Manual resources remain explicitly unverified conditional declarations. Their original limits, provenance and quality remain frozen. No approval proves user declarations accurate or detects undisclosed overlap. Planning limits and contribution capacity are assumptions. Budget or history references supporting a confirmed capacity remain original dated evidence, without automatic recomputation.

The server uses ERMES_TIMEZONE, default Europe/Madrid. The opening as-of date must equal the local approval day. No backdating or scheduled activation is supported. The review cutoff and effective date are this calendar day. The plan calculation timestamp comes from the saved payload, and observations retain their own dates. Observed resources must pass the existing seven-day window and match live canonical data. Approval and termination stamps are server UTC instants. Within a calendar day the append sequence orders transitions. Authority runs from a transition up to its successor, exclusive. An intra-month approval uses the existing partial close. Crossing local midnight invalidates the reviewed offer.

## Authorization

One configured principal supplies the scope from the verified signed envelope. No client scope selector exists. The router binds owner, session, workspace revision, expiry, command, permitted selections and confirmation. A baseline mutation also requires the signed write skill. MCP checks the signature and 90-second freshness, current scope sequence, active identity, expected revision, exact content and warning set under lock. Request UUID plus digest makes the same operation idempotent and rejects different use of that UUID. Execution identity is retained. The generic write tracer omits exception content. Extending to households would require server-issued authorized scopes and proof that scopes cannot overlap.

## Deployment and recovery

No production rollout was performed. Before an authorized rollout, record source revisions and image IDs, pause writers and follow the [backup procedure](activity-workspaces.md#còpies--delta-backup-workspace). Use Crear copia, inspect both roots, then Confirmar copia. Keep the unencrypted package private and verify a recovery to independent storage. Check mounts, login, currency, timezone and shared form key. From ermes-stack run the following in order and stop on failure.

```sh
poetry run python -m tools.compose build mcp-server financial-agent orchestrator
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m simulation_store
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m planning_store
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m plan_store
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m baseline_store
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait mcp-server
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait financial-agent orchestrator
poetry run python -m tools.compose ps
```

Migrations create absent tables and reject incompatible schemas. Verify discovery, authorized reads and backup inclusion before resuming writes. For rollback, pause writers, take a second backup, restore prior source and image tags, repeat both up commands and check health. Keep the additive table and history. For separately authorized data recovery reconcile later writes first. Select Actualizar and Restaurar on the verified package, inspect every affected table, then Confirmar restauración. This replaces both roots and can remove tables missing in the package. Reconnect and verify history and scope head.
