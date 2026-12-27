# Phase 1C implementation and release report

## A. Scope and readiness

The single-account implementation adds named, reusable alternatives for one accumulation goal per simulation. A calculation remains temporary until the user confirms a write. Financial observations provide context only. No account is reserved, no transaction is initiated and no baseline is approved.

**Superseded release status.** Phase 2 completed an isolated Chromium run with real login, WebSocket, Planner, MCP and temporary Delta storage. See [runtime evidence](financial-resource-model.md#runtime-acceptance). The sections below preserve the original Phase 1C test record. Production migration and deployment still require approval.

## B. Phase 1V

Before extension, six engine tests and the synthetic calculation router test passed. The router test exercised goal selection, inputs, recalculation, chart payloads, earlier result pages, stale and unauthorized requests, draft handling and Planner bypass using mocked dependencies. A separate local FastMCP HTTP process returned an unchanged synthetic goal. Neither browser automation nor a browser executable was available. See L for the live acceptance procedure.

## C. Architecture

Reuse the existing financial activity, A2A worksheet, deterministic engine, result pages, SVG chart and authenticated MCP transport. Two additional skills handle discovery and confirmed operations. Initial discovery can use the Planner. Commands declared by the agent bind to server-held keys. The router validates command, message, skill contracts, row selection and form fields. The browser receives labels and row positions. It cannot supply an alternative goal, source identifier, configuration payload or result.

The generic record interface lacks configuration-specific revision and reproduction checks. MCP therefore exposes simulation_records, commit_simulation and simulation_references. The financial agent owns the calculation and source policies. The MCP image copies those shared modules to validate commits and execute scoped reads. The SQL allowlist is unchanged. No service, dependency or cache was added.

## D. Physical schema

One new Delta table named financial_projection_configurations contains one row per revision. The application enforces uniqueness of id plus revision. The physical types match simulation_store.SCHEMA.

| Columns | Arrow type | Meaning |
|---|---|---|
| id, goal_id | required string | UUIDv7 simulation identity and existing goal |
| owner, name, status | required string | Authenticated principal, display name and active or archived state |
| operation, execution, request | required string | Transition, turn identifier and one-use action UUID |
| revision | required int64 | Starts at one and increments on each change |
| parent | nullable string | Prior id@revision, including the origin of a copy |
| created_at, updated_at | nullable timestamp(us, UTC) | Both populated on every write |
| payload | required string | Validated versioned JSON aggregate |

JSON allows the schema of the nested contract to evolve independently of the Delta header. Pydantic forbids extra fields. Schema 1 contains goal, inputs, provenance, engine, policy, fingerprint and result. Inputs retain decimal strings, percentage units, dates and explicit confirmation. The goal snapshot includes identity, name, type, scope, operator, amount, unit, deadline, status and updated timestamp. The summary retains projected and adjusted amounts, shortfall, surplus, coverage, first achievement and required payment. No monthly trajectory is stored in Delta. The optional description field was omitted.

```mermaid
erDiagram
  FINANCIAL_GOALS ||--o{ FINANCIAL_PROJECTION_CONFIGURATIONS : referenced_by
  FINANCIAL_PROJECTION_CONFIGURATIONS ||--|| GOAL_SNAPSHOT : embeds
  FINANCIAL_PROJECTION_CONFIGURATIONS ||--|| INPUTS : embeds
  FINANCIAL_PROJECTION_CONFIGURATIONS ||--|{ EVIDENCE : embeds
  FINANCIAL_PROJECTION_CONFIGURATIONS ||--|| SUMMARY : embeds
```

The embedded entities are logical parts of the payload. No existing goal identifier, narrative plan or budget is rewritten.

## E. Components and lifecycle

See ermes-agents/agents/financial-agent for policy, ermes-mcp for storage, ermes-orchestrator for worksheet validation, ermes-frontend for generic controls and ermes-evaluation for synthetic discovery cases.

```mermaid
sequenceDiagram
  participant U as User
  participant R as Router
  participant A as Financial Agent
  participant M as MCP
  U->>R: Confirm save or update
  R->>A: Signed command and private successful calculation
  A->>M: Reproduced configuration and expected revision
  M->>M: Validate signature, lock, check request, revision and goal
  M->>M: Reproduce summary and append revision
  M-->>A: Saved revision
  A-->>U: Reopened workspace
```

## F. Financial correctness

Observations are fetched explicitly, independently of recalculation. A suggestion carries its original amount, currency, retrieval timestamp, source identifier, revision, effective date or period where applicable, method and warnings. Applying it requires a separately entered amount. A confirmed calculation records the chosen amount, override flag and confirmation timestamp. Account, asset and observation identifiers remain distinct from the simulated amount. Manual and goal-derived values retain their own attribution.

```mermaid
flowchart LR
  A[Choose reference] --> B[Signed read and current goal check]
  B --> C[Monthly budget]
  B --> D[Closed month ledger]
  B --> E[Single scoped asset]
  C & D & E --> F[Observation or reason unavailable]
  F --> G[Enter amount and confirm draft]
```

* Budget lookup requires an explicit calendar month and reporting currency. Existing monthly overlap precedence and planned totals apply. Only expense lines count against expected income. Status and update time identify the source. Missing detail, conflicts and unresolved lines suppress suggestions. Explicit zero remains visible. Negative differences are informational.
* History uses the last 3, 6 or 12 closed calendar months in the reporting timezone, including all classified extraordinary activity. The existing operation-date ledger deduplicates entries and applies category sign conventions. Known transfers, settlements, investments and asset movements outside income and expense are excluded. Refunds reduce expenses where classified accordingly. Legacy categories may conflate debt, withdrawals, reversals or card payments with expenses or income. This is accounting surplus. Cash flow and uncommitted contribution capacity remain unknown.
* Report monthly totals, arithmetic mean rounded to cents, median, requested and usable counts, exclusion reasons, cutoff and journal version. The ledger requires observed month boundaries for accounts in its window and valid imports. Unresolved classifications also exclude months. This conservative heuristic can omit valid months and cannot certify completeness. Missing records never supply a zero. An observed net zero counts.
* A valuation needs one active asset explicitly scoped by the authorized goal. Bank references require an exact canonical account match, a verified import, currency agreement and agreement of the latest journal balance with the cached balance. Managed investments use the dated reported total alone. A seven-calendar-day maximum age is a conservative implementation choice. Missing, stale, future, mismatched, linked-cash and brokerage observations stay manual. No FX, net-worth fallback, cash reconciliation or ownership-share inference.
* Reopening uses the saved snapshot and original date. Live changes are shown and block ordinary saves. Explicit refresh starts from the saved version, changes the calculation date, adopts changed goal amount or deadline and requires confirmation. Incompatible units, scopes or economic types require a new simulation. Missing goals leave historical information available. No cascade deletion exists in this path.
* The original calendar-eom/1 fingerprint omits the optional reference field. An explicit price date uses calendar-eom/2. Initial target growth uses the difference in calendar month indices plus the difference in day fractions of each month, divided by twelve for annual compounding. The subsequent schedule is unchanged. A refresh carries the prior price date forward. An unavailable engine or failed reproduction gives a historical summary with a warning. A new calculation uses the current engine.

```mermaid
flowchart LR
  D[Edit assumptions] --> C[Confirm and recalculate]
  C --> V[Validate goal revision and typed inputs]
  V --> P[Pure projection]
  P --> H[Separate result and chart]
  H --> S{Explicit save?}
  S -->|No| D
  S -->|Yes| M[MCP commit]
```

## G. User workflow

1. Open a goal projection. Enter amounts, return, horizon, basis and dates. If the goal lacks a currency, establish one with a manual calculation first.
2. On a clean worksheet choose a budget month, historical window or eligible valuation. Review the warnings. Enter the amount to simulate and apply it. Confirm and select **Recalcula**. Repeat a reference lookup to refresh that observation. Changes invalidate confirmation. Unsaved fields disable commands.
3. Choose **Desa la simulació**, provide a name and confirm. Ask “Vull veure les meves simulacions financeres” to reopen the manager after expiration. Choose **Obre** on a row. Editing and recalculating leaves the former result intact. Choose **Actualitza la simulació** to rename or update, or **Desa una còpia** for independent identity.
4. Choose **Compara** and select two to four compatible active alternatives. Check dates, rates, basis and results side by side. The chart overlays common dates only. Different currencies, goals, targets, price bases or reference dates prevent comparison. Resources may overlap. There is no ranking, probability or joint feasibility assessment.
5. Select **Arxiva** and one row, then confirm. In **Arxivades** select **Restaura** and confirm. No permanent deletion is offered.

## H. Executed tests

These are isolated commands from the corresponding source or test directories. The two Python 3.13 images ran offline with read-only code mounts, synthetic temporary roots and no production volumes. Frontend source and cached dependencies were copied into a temporary Node 22 container. Python used -B and pytest disabled its cache.

| Environment | Command | Result |
|---|---|---|
| Financial agent | `python -B -m unittest discover -p 'test_*.py'` | 69 passed |
| MCP | `python -B -m unittest discover -s tests -p test_selection_snapshots.py` | 5 passed |
| MCP | `python -B -m unittest discover -s /src/tests -p test_simulation_store.py` | 5 passed |
| Orchestrator | `.venv/bin/python -B -m pytest -p no:cacheprovider -q -rs tests/test_{workspaces,category_workspace,router_planning,calculation_workspace}.py --tb=short` | 122 passed, 1 skipped |
| Backend | `python -B -m pytest -p no:cacheprovider -q tests/test_login.py tests/realtime/test_websocket.py --tb=short` | 6 passed |
| Evaluation | `.venv/bin/python -B -m unittest tests.test_evaluation.Datasets` | 10 passed |
| Frontend | `npm run build` then `node --experimental-strip-types --test tests/*.test.mjs` | TypeScript and Vite passed with a bundle size warning, 11 tests passed |

The category integration test skipped at pyarrow. The Python 3.12 router environment lacks Arrow, Delta and xlrd. The cached 3.13 financial image has those but lacks pytest and pytest-asyncio. The 3.14 agent environment also lacks matching test dependencies. No packages were installed. The evaluation loader only accepts single-turn read or ambiguous cases. Authenticated contextual save, replay, Planner call counts and rejection checks therefore live in the router integration test.

An ad hoc Python harness started an HTTP MCP subprocess on container loopback. It created a temporary goal, ran the migration, saved, restarted MCP, reopened by a new lookup, duplicated, compared, updated, refreshed, archived and restored. It verified unchanged goals, queried a budget and applied a different amount without saving. The first run completed its assertions but required stopping the temporary container because the second listener stayed open. A repeat with explicit process cleanup exited successfully. No deployed browser, live model, production financial data or screenshots were used.

## I. Performance

Median milliseconds over five warm samples after one warm-up, one offline MCP container, synthetic Delta on local storage. One goal, two initial configurations, one budget line, thirty journal rows in one observed month of a six-month window and one standalone managed valuation. The 24-month scenario used a 3% annual return and 2% inflation. Creates appended revisions of independent simulations. These timings describe small fixtures only.

| Operation | ms |
|---|---:|
| Goal selection over HTTP | 74.24 |
| Authorized local configuration read | 18.53 |
| Local create with validation | 38.00 |
| Signed local budget lookup | 24.24 |
| History aggregation with supplied categories | 13.53 |
| Managed asset lookup | 16.68 |
| Pure projection | 0.64 |
| Worksheet construction from result | 0.21 |
| Local list and two-way comparison | 27.09 |
| Contextual list through agent and HTTP MCP | 72.19 |

The exercise excludes browser and model latency. Limits are 600 projection months, 12 historical months, four alternatives and 200 matching latest records per list. The monthly ledger scans a bounded date window only on demand. Lookup reconstructs latest revisions from matching history. Larger datasets need separate profiling and pagination.

## J. Security and integrity

The authenticated principal must match the configured single login. Session, owner, active result, action permissions, version, expiry and confirmation are validated before dispatch. Signed requests expire after 90 seconds. MCP checks a separate signature domain, filters by owner and verifies the live goal snapshot for source reads and configuration commits. The private successful result supplies save inputs. Account scope comes from the goal. The browser never supplies raw valuation lookup keys. Internal services and the shared signing secret remain trusted. Household access control is outside scope.

MCP acquires the goal lock then the simulation lock. Backup uses the same order. Revision conflicts reject stale writers. The same request, execution and operation return the committed result on retry. A separate submission against a consumed request fails. Append-only rows retain lineage and financial audit fields. Write tracing records status without exporting the configuration. Existing submitted chat and result retention still apply. The current goal implementation has no cascading deletion path.

## K. Acceptance evidence

Numbers follow the requested checklist in order. Passed means demonstrated in isolation or by direct source inspection for architectural constraints.

| # | Status | Evidence |
|---|---|---|
| 1 | Passed | Original projection and router regressions |
| 2 | Passed | Confirmed create and rejection of unconfirmed command |
| 3 | Passed | Router rejected an expired selection and restored the same chart through a fresh manager with mocked storage |
| 4 | Passed | HTTP MCP restart and fresh read |
| 5 | Passed | Two independent ids for one goal |
| 6 | Passed | Lifecycle tests and HTTP harness |
| 7 | Passed | Goal rows compared before and after |
| 8 | Passed | Original date and trajectory matched |
| 9 | Passed | Stored snapshot after target changes |
| 10 | Passed | Goal difference and incompatible refresh tests |
| 11 | Passed | Read-only recalculation path and separate save command |
| 12 | Passed | Engine replay and tampered fingerprint rejection |
| 13 | Passed | Concurrent revision test accepts one writer and rejects stale updates |
| 14 | Passed | Stored payload round trip and manual override tests |
| 15 | Passed | Shared planned totals, overlap, status and zero tests |
| 16 | Passed | Window, exclusions, cutoff and warnings tested |
| 17 | Passed | Missing and explicit zero handled separately |
| 18 | Passed | No applied amount on lookup, explicit amount and required confirmation |
| 19 | Passed | Missing, stale, linked cash and currency tests |
| 20 | Passed | Two saved alternatives compared over MCP and generic chart SSR |
| 21 | Passed | Independent-resource warning in agent report and worksheet |
| 22 | Passed | Mock Planner remained uncalled for contextual commands |
| 23 | Passed | Wrong principal, scope, signature and stale command rejection |
| 24 | Passed | Synthetic roots for all financial writes |
| 25 | Passed | Schema creation only in temporary storage |
| 26 | Passed | Existing services and dependencies |
| 27 | Passed | Generic skill metadata and action validation |
| 28 | Passed | Frontend renders server-supplied values and curves |
| 29 | Partial | 228 passed, one category integration skipped |
| 30 | Passed | Projection guide, tracking entry and this document |
| 31 | Passed | Release blocker and runtime checklist below |

## L. Deployment and migration for review only

Obtain explicit approval before deployment. First rehearse against isolated storage and complete browser acceptance. Record image identifiers and checkout revisions. Quiesce writes, make an offline backup of the entire configured financial root including Delta logs and verify restoration into an isolated location. Protect the backup as financial data. Verify the shared token mount and identical login, reporting currency and timezone. From ermes-stack, with the intended environment selected, the proposed sequence is

```sh
poetry run python -m tools.compose build mcp-server financial-agent orchestrator
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m simulation_store
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait mcp-server
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait financial-agent orchestrator
poetry run python -m tools.compose ps
```

The current frontend uses a source bind mount. Refresh the browser after the matching frontend source is available. If serving static assets, publish the tested build with the same release. The migration creates only an absent table, validates existing schema and fails on incompatibility. Stop on failure. Never overwrite an incompatible table. For rollback, stop new writes and restore the previous source and images together. Leave the additive table intact for recovery. Restoring an older financial root can discard unrelated later writes and requires separate reconciliation.

### Manual acceptance on an isolated deployed stack

- [ ] Log in through the browser, open goals and select an eligible synthetic goal. Check that pending conversational drafts do not intercept the selection.
- [ ] Enter opening capital, contribution and assumptions. Calculate, inspect chart and trajectory, edit the payment and recalculate. Inspect the old historical result. Verify the underlying goal is unchanged.
- [ ] Check the actual execution trace for Planner bypass and MCP HTTP transport. Inspect failed confirmation, stale revision, wrong principal, expiration and invalid recalculation. Verify the last result survives errors.
- [ ] Save, wait for expiry, find the simulation again, restart the isolated services and reopen. Check date, goal, observations and result. Change the goal and verify snapshot warnings before explicit refresh.
- [ ] Exercise budget, history and valuation suggestions, overrides and explicit confirmation. Check missing or incompatible data. Verify dirty drafts cannot save and recalculation alone leaves storage unchanged.
- [ ] Rename, duplicate, compare, archive, restore and test concurrent updates. Inspect audit lineage and check logs for sensitive payloads. Repeat discovery in Catalan, Spanish and English.

## M. Limitations

The browser release gate and category integration remain open. No live Planner routing accuracy, production scale or backup recovery was verified. Seven days is a provisional freshness policy. Unverified import coverage, mixed currencies, ambiguous cash and legacy classification constrain useful suggestions. The summary can survive engine changes, but exact trajectory reproduction requires a supported engine and schema.

## N. Next iteration, proposed only

```mermaid
flowchart LR
  S[Saved alternatives] -.-> R[Canonical resources and ownership shares]
  R -.-> C[Verified contribution capacity]
  C -.-> A[Joint allocations and conflict checks]
  A -.-> B[Approved immutable baseline]
  B -.-> D[Actual observations and deviations]
```

Resolve ownership, overlapping investment cash, liquidity, import quality and debt semantics before assigning shared resources. Define dated capacity, allocation constraints and versioned approvals before coordinated multi-goal planning.
