# Coordinated draft financial plans

## Architecture decision

The original Goal, Pool, Allocation and Projection enforce one manually confirmed goal and pool. Their fingerprints are part of saved simulation history. Relaxing those checks would change their meaning. A second independent compound-interest implementation would risk conflicting results. Keep those contracts intact and expose shared calendar, inflation and effective rate primitives from projection_engine. A separate financial-agent module coordinates typed partitions, monthly flows and independent goal evaluations. The planning Context remains authoritative for initial planning limits and capacity. A saved simulation supplies a pinned template only.

Use one append-only Delta aggregate, like planning contexts. Splitting identity and versions into two tables would require two commits and recovery of partial updates. A single immutable revision permits one atomic append, consistent backup, schema versioning and an audit chain, at the cost of grouping revisions for latest reads and repeating bounded snapshots. Future approval can point to an existing revision without changing it.

## Relationships and lifecycle

```mermaid
erDiagram
  PLAN ||--|{ REVISION : groups
  CONTEXT_REVISION ||--o{ REVISION : supplies
  REVISION ||--|{ TARGET : snapshots
  GOAL ||--o{ TARGET : identifies
  SIMULATION_REVISION o|--o{ TARGET : seeds
  REVISION ||--|{ PARTITION : contains
  RESOURCE ||--o{ PARTITION : funds
  TARGET o|--o{ PARTITION : receives
  REVISION ||--o{ FLOW : schedules
```

These are logical relationships. The physical financial_plans Delta table stores required UTF-8 id (UUIDv7), owner, name, description, status, operation, execution, request, digest and payload, required int64 revision, nullable parent (id@revision) and created_at and updated_at timestamps in UTC microseconds. The JSON payload contains the strict version 1 plan, compact summary and UTC calculation timestamp from the save-time reproduction. The as-of date is the plan start. Goals retain their identifier, scope, status, update time, amount, comparison, dates and currency. Target behavior, override amount, deadline, reserve start and optional inflation and price reference are local. Simulation templates supply target terms with their original id and revision. Opening money, returns and contributions require explicit assignment. No automatic import of simulation capital.

```mermaid
flowchart LR
  Manager --> Context --> Draft
  Draft --> Project --> Inspect
  Inspect --> Draft
  Inspect --> Confirm --> Append
  Append --> History
  Append --> Reopen --> Draft
  Reopen --> Refresh --> Draft
  Append --> Archive --> Restore --> Reopen
  Confirm -->|duplicate| NewIdentity
```

Start with “Vull crear un pla financer a llarg termini.” Select Nou pla, a saved context with limits, then Objectius or Simulacions. Choose each behavior, attach funds explicitly and add schedules. Each row opens its editor. Recalcula produces the coverage report. Informe selects charts, conflicts and the event ledger. Return to Editor to save or duplicate after review. Plans leaves the current draft. Only confirmed saves persist. Opening history reads pinned snapshots, even if a source changes later. Current drafts display changed references. Actualitza fonts imports the latest context and goal definitions into working memory. It retains local goal overrides when they differ from the prior definition. Review mappings and recalculate before saving. There is no approved status.

## Monthly policy

```mermaid
flowchart TD
  Validate --> Opening --> Growth --> Contributions --> Additions --> Transfers
  Transfers --> BeforeSpend --> Withdrawals --> Evaluate --> Reconcile
  Reconcile -->|next close| Growth
  Reconcile --> Summary
```

coordinated-eom/1 and partitions/1 project one context currency. The start is an opening close. The stop is month-end shifted by the specified number of months. An intra-month start adds a partial close with actual remaining days divided by calendar days. Earnings use the shared effective annual factor raised to fractional months divided by twelve. Rates range from −50% to 100%. Each partition rounds to cents half-even before aggregation. Monthly schedules include each close inside both dates, with a full contribution on a partial close. Capacity overrides replace net available capacity for inclusive closes. Overlaps fail validation. Unknown capacity prevents a positive allocation verdict. Schedules are unconditional assumptions. Over-capacity payments still enter the hypothetical trajectory with explicit dated errors. No conditional schedules or automatic redistribution.

```mermaid
flowchart LR
  External -->|addition| A
  A -->|internal transfer| B
  B -->|withdrawal| Spent
  Protected -->|no outflows| ReserveCheck
```

Each plan-local pool is a partition of one canonical resource and belongs to at most one goal. The unassigned portion of each limit stays outside projected wealth. An explicitly free pool remains inside. Opening sums cannot exceed confirmed limits net of ownership and protection. Reject linked or duplicate account identities. Unverified manual resources and stale valuations carry warnings. User-provided event labels identify and describe flows. Source and destination resolve to partitions, hence goals. External capital requires an explicit new-money declaration. Identical origins and duplicate schedule signatures are rejected. The engine cannot recognize a false declaration under a different name.

Original event dates remain in the ledger. Post all events at their month-end in the diagram order, then by ascending key within each class. A later day in a month can therefore finance an earlier one. This model cannot establish daily liquidity. An unavailable balance produces partial execution and an explicit gap without borrowing or recourse to another pool. Protected partitions cannot fund any transfer or withdrawal. For each close assert nonnegative balances and exact opening plus rounded growth plus contributions plus additions less executed withdrawals equals closing. Internal transfers cancel. Amounts are nominal unless a goal or withdrawal has an explicit inflation rate and price date. Index once using shared calendar price months.

Accumulation measures first achievement and deadline coverage after outflows. Reserve checks include opening when applicable and report minimum, first breach, count and maximum shortfall. Spending checks before withdrawal distinguish target attainment from scheduled spending funded, missing and remaining after consumption. Review the event ledger for individual payments. Allocation consistency, projected outcomes and data quality are separate. Compare two to four independent alternatives with matching currency, horizon, goal IDs, behaviors, target amounts, dates and price references. Rates can differ. No ranking or recommendation.

## Security and integrity

The signed read skill list_financial_plans shares the existing planning activity. manage_financial_plans is contextual only. The router checks the authenticated single account, conversation, active workspace, expiry, command schema, selected rows, skill contract, revision and confirmation. It binds private identifiers server-side. The agent verifies the signed envelope, keeps draft inputs out of the model and invalidates calculation on edits. MCP verifies a second signature, owner and operation, checks the expected head, pinned context and goal snapshots, and reproduces the summary before appending. The same request and digest returns the prior result. Conflicting reuse fails. The digest excludes issuance time. Writes acquire goals, simulations, contexts and plans locks in backup order. Archive and restore copy the prior payload. A copy starts at revision one with parent lineage. Only the single configured principal is supported.

## Future work

```mermaid
flowchart LR
  DraftRevision -. proposed .-> Review
  Review -. explicit approval .-> ImmutableBaseline
  ImmutableBaseline -.-> Monitoring
  ActualObservations -.-> Monitoring
  Monitoring -.-> Deviations
```

All dotted transitions are future design only. Before approval, specify consent, immutable baseline identity, evidence retention, drift review and version-compatible replay. No transaction execution, optimization, automatic corrections or monitoring is included.


## Bounds and performance

The existing 32-asset catalogue, 12 planning limits and five simultaneous goal strategies remain bounded. At most 12 partitions, 32 flows and 600 months keep schedules, event expansion and the chart within the declarative API. Reports page at 100 rows, charts group up to four lines, and the manager and individual history each reject lists above 100. Long names and large evidence can hit the independent 24,576-character binding or 65,536-byte signed request limit earlier. Storage reads group revisions in memory. Revisit pagination and indexed lookups before scaling beyond one account.

Synthetic local Python 3.12 warm medians in milliseconds, one warmup then five samples except 20 for projection. Small uses one goal and pool over 36 months. Large uses five goals, twelve resources and pools with distinct rates, 32 dated withdrawals over 600 months. These are local timings, without a remote model or network.

| Operation | Small | Large |
|---|---:|---:|
| Typed parse | 0.017 | 0.134 |
| Normalize and validate mappings and schedules | 0.015 | 0.141 |
| Project including per-period allocation checks | 0.569 | 27.931 |
| Editor | 0.075 | 0.209 |
| Project and construct report | 0.847 | 27.407 |
| Compare two plans with reproduction | 1.608 | 54.376 |

Large without events measured 26.294 ms, a 1.637 ms difference including event validation and fingerprinting. Binding lengths were 1,132 and 11,704. Local signed synthetic Delta calls for a separate one-goal 24-month fixture measured 9.878 ms for opening a plan, 8.310 ms for context retrieval and 37.970 ms for generating and committing a create request. The browser measured 379 and 425 ms from opening the recalculation command to seeing the report control, including both clicks. No monthly MCP access or new cache.

## Verification

The domain suite ran before persistence. Final selected suites passed 263 tests with zero failures and zero skips. Counts exclude repeated runs. Commands below were run in their respective environments with synthetic roots, the Financial Agent modules on the MCP test path and test-only dependencies available to the orchestrator.

| Repository | Command | Passed |
|---|---|---:|
| agents, financial-agent | `python -B -m unittest discover -p 'test_*.py'` | 85 |
| mcp | `python -B -m unittest discover -s tests -p test_selection_snapshots.py` | 5 |
| mcp | `python -B -m unittest discover -s tests -p 'test_*store.py'` | 15 |
| mcp | `python -B -m unittest discover -s tests -p test_delta_backups.py` | 6 |
| orchestrator | `python -B -m pytest -q tests/test_{workspaces,category_workspace,router_planning,calculation_workspace}.py` | 123 |
| backend | `python -B -m pytest -q tests/test_login.py tests/realtime/test_websocket.py` | 6 |
| evaluation | `python -B -m unittest tests.test_evaluation.Datasets` | 12 |
| frontend | `node --experimental-strip-types --test tests/*.test.mjs` | 11 |

Frontend npm run build passed tsc and Vite with a chunk-size warning. Some Python dependencies emitted deprecations. The initial backup-lock test lacked a temporary destination. Creating that fixture corrected it. The evaluation JSONL covers single-turn routing. Signed contextual bypass and replay require session state and run in the router test and browser.

### Synthetic browser evidence

Chromium and Playwright used real login, WebSockets, local Gemma inference, router, Financial Agent, MCP HTTP and disposable Delta. No production service was restarted. Natural-language creation opened the manager. Two preliminary automation runs selected the wrong date field and the command toggle instead of a row link. Targeting the actual date and return link fixed the test. The complete run selected Exploratory v1, Example and Car, split 80 into two funds and scheduled 500 against 400 capacity. The withdrawal of 50 consumed 40 and left 10 unfunded. Editing to 350 and recalculating allowed explicit save. Replacing the isolated MCP and agent and asking for the plans reopened the saved draft. A copy at 375 finished at 22,915 versus 21,390. Both retained the 10 shortfall. Inspection displayed a read-only historical revision. A second save advanced the original to revision two. Replaying the edit with a fresh message ID failed. An unauthenticated backend session probe returned 401. Initial planning used inference and subsequent contextual actions emitted bypass=true. The final additional coverage view and context difference details were verified in unit tests after the browser run.

![Editor](financial-plans/editor.png)
![Capacity conflict](financial-plans/conflicts.png)
![Recalculated alternative](financial-plans/updated.png)
![Withdrawal ledger](financial-plans/events.png)
![Alternative comparison](financial-plans/compare.png)
![Historical revision](financial-plans/history.png)
![Stale action](financial-plans/stale.png)

## Acceptance matrix

All rows refer to synthetic scope. Test names refer to test_coordinated.py unless the store, router or browser is named.

| # | Criterion | Evidence | Result |
|---|---|---|---|
| 1 | Several financial goals can be included in one coordinated plan. | Editor screenshot, two goals | Pass |
| 2 | Plans reference specific planning context revisions. | test_refresh_and_history | Pass |
| 3 | Goal and context snapshots are preserved. | Store test_preserve_snapshots | Pass |
| 4 | Opening capital is not double-counted. | test_transfer and test_calendar_and_multiple_sources | Pass |
| 5 | Contribution schedules are validated by period. | test_capacity | Pass |
| 6 | Explicit dated capacity changes are supported. | test_capacity, 12 affected closes | Pass |
| 7 | Financial events affect resource balances deterministically. | test_order_and_prices | Pass |
| 8 | Scheduled expenditure consumes capital. | test_consumption, events screenshot | Pass |
| 9 | Internal transfers preserve aggregate capital. | test_transfer, 100000 conserved | Pass |
| 10 | Protected reserves cannot be silently consumed. | test_reserve | Pass |
| 11 | Funding shortfalls are explicitly identified. | test_multi_period_and_partial | Pass |
| 12 | Unsupported borrowing is prevented. | test_consumption, capped execution | Pass |
| 13 | Goal outcomes are evaluated independently. | test_reserve and comparison screenshot | Pass |
| 14 | Allocation consistency and projected outcomes remain distinct. | test_quality_and_duplicates and report screenshot | Pass |
| 15 | Data-quality limitations remain visible. | test_quality_and_duplicates, stale observation in test_calendar_and_multiple_sources | Pass |
| 16 | Existing single-goal simulations remain compatible. | ProjectionTests and signed simulation selection | Pass |
| 17 | Existing planning contexts remain compatible. | Existing planning and planning store suites | Pass |
| 18 | Plans can be explicitly saved and reopened. | Browser save and MCP replacement | Pass |
| 19 | Historical plan revisions remain immutable. | Store test_history and test_preserve_snapshots | Pass |
| 20 | Changed financial inputs require explicit refresh. | test_refresh_and_history | Pass |
| 21 | Alternative plans can be compared. | Comparison screenshot | Pass |
| 22 | Contextual recalculation bypasses the Planner. | Router test_calculation and WebSocket trace | Pass |
| 23 | Unauthorized operations are rejected. | HTTP 401, store test_security and router owner rejection | Pass |
| 24 | Stale revisions are rejected. | Stale screenshot and store test_race | Pass |
| 25 | No authoritative financial formulas exist in the frontend. | No frontend changes, agent-generated chart series | Pass |
| 26 | The orchestrator remains domain-agnostic. | Only router tests changed | Pass |
| 27 | Relevant automated tests pass. | 263 passing tests | Pass |
| 28 | Complete isolated browser acceptance passes. | 15 browser steps described above | Pass |
| 29 | No production financial records are modified. | Disposable data root and temporary test directories | Pass |
| 30 | No production migration is executed. | Two plan migrations only on isolated fixture plus temporary unit roots | Pass |
| 31 | No automatic financial corrective actions are introduced. | Engine returns reports and issues only | Pass |
| 32 | Architecture documentation is updated. | Five diagrams and linked guides | Pass |

## Deployment and rollback

Production rollout is pending. Record current source revisions and immutable image IDs. Pause financial writers. In the [backup workspace](activity-workspaces.md#còpies--delta-backup-workspace), select Crear copia, review both data roots and Confirmar copia. Keep the ZIP private. Verify its manifest and restore into a separate test environment before proceeding. Check the configured financial root, timezone, currency, shared form key and login. From ermes-stack after authorization run the following, stopping on any failure.

```sh
poetry run python -m tools.compose build mcp-server financial-agent orchestrator
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m simulation_store
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m planning_store
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m plan_store
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait mcp-server
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait financial-agent orchestrator
poetry run python -m tools.compose ps
```

Migrations create missing tables and reject incompatible schemas. Verify discovery, authorized reads, historical replay and backup inclusion before resuming writes. No frontend or backend release change is required beyond Phase 2. To roll back, pause writers, preserve a second backup, restore prior application source and image tags, repeat the two up commands and check service health. Retain the additive table and new revisions. Only for approved data recovery after reconciling intervening writes, select Actualizar and Restaurar on the verified package, review every affected table and Confirmar restauración. This replaces both live roots and can remove tables missing from the package. Reconnect and verify reads.

## Phase 4 update

The original Phase 3 future-work diagram describes the state at that release. [Approval](financial-plan-approval.md) and [immutable expectations](financial-plan-baselines.md) now use a separate aggregate. A new draft revision never replaces an approval. Monitoring remains future work.
