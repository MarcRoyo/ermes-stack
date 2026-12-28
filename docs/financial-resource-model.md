# Planning resources and exploratory funding

## Existing architecture and decision

The financial catalogue already has an economic identity in assets.asset_id. Bank accounts have bank_account_id and a link to that asset. Their account_holder text gives no verified percentage. The cached last_journal_entry_balance lacks an observation date. Phase 1C checks the latest journal operation, balance and import status. Investment accounts link to assets and to managed or brokerage subtypes by investment_account_id. Managed current_value has valuation_at. Brokerages also report cash_balance and a settlement account. Neither that field nor cash_account_asset_id establishes whether cash is included. Liabilities have no reliable outstanding principal. Neither income nor debt service can be inferred from these links.

Use asset identity once, retaining account and observation identifiers as evidence. Exclude both ends of a possible cash overlap. Treat unsupported assets and missing or stale valuations as unavailable. User declarations remain conditional. Planning ownership and liquidity need explicit confirmation regardless of login. The seven-day window from Phase 1C is a conservative upper bound for observed bank and standalone managed balances only. It cannot certify liquidity or intraday freshness.

Goals store targets. Simulations describe alternatives for one goal, with dated evidence and a single pool. Neither represents shared ownership, protected amounts or recurring limits. Monthly budgets and classified journal history describe different observations. Writing planning limits into any of these would change their meaning.

## Chosen persistence boundary

Use one owner-scoped, versioned financial_planning_contexts aggregate per named set of assumptions. Separate capital and capacity tables would permit independent reuse but require selecting and coordinating two revisions on every check. A unified snapshot gives one consistent revision, lifecycle and audit history. Sharing independently versioned assumptions can be revisited when plans exist. Keep proposed allocations in expiring signed workspace state only. Use existing MCP locking, append-only Delta revisions and signed commands. No approved plan, accounting record, automatic recommendation or reservation is created.

## Runtime acceptance

Phase 1V ran before Phase 2 implementation using temporary service containers on a shared loopback network without external connectivity. The test used the local Gemma 3 4B model, the live orchestrator, backend, financial agent, MCP, Vite and Chromium via Playwright. Only synthetic financial storage and test credentials were mounted. The existing simulation migration ran twice. These were source-mounted tests with cached dependencies.

Login succeeded and the browser connected to /v1/ws. The backend rejected an anonymous session with HTTP 401 and unauthenticated WebSockets with 403. The Planner discovered goals from “Com van els meus objectius financers?”. The first direct projection prompt produced a draft for a new goal, which was cancelled. After adding a Catalan retrieval example, “Projecta el meu objectiu financer 'Example'” opened the projection on retest. Broader model accuracy remains unmeasured.

The browser exposed invalid numeric patterns on select fields and duplicate sibling keys retaining old controls. After both fixes the test retrieved a monthly budget, partial history and scoped managed valuation. It confirmed 70 of an observed 100, calculated and rendered two lines, saved, changed the payment from 500 to 450, recalculated, updated, duplicated and compared two alternatives. The prior result page still showed 500. Archive and restore succeeded. Replaying a prior action with a fresh message id returned the expired or unauthorized response. After replacing the MCP process, the manager reopened the stored 450 payment with two chart lines. WebSocket feedback reported Planner bypass for contextual steps and normal planning for discovery.

Temporary browser and model memory limits were adjusted after process failures. The live test does not certify production capacity, household isolation or all possible user wording.

## Data and identity

```mermaid
erDiagram
  ASSETS ||--o| BANK_ACCOUNTS : identifies
  ASSETS ||--o| INVESTMENT_ACCOUNTS : identifies
  INVESTMENT_ACCOUNTS ||--o| MANAGED_INVESTMENT_ACCOUNTS : subtype
  INVESTMENT_ACCOUNTS ||--o| BROKERAGE_INVESTMENT_ACCOUNTS : subtype
  FINANCIAL_PLANNING_CONTEXTS ||--o{ LIMIT : embeds
  LIMIT }o--o| ASSETS : snapshots
  FINANCIAL_PLANNING_CONTEXTS ||--o| CAPACITY : embeds
  CAPACITY ||--o{ COMMITMENT : embeds
  FINANCIAL_GOALS ||--o{ FINANCIAL_PROJECTION_CONFIGURATIONS : alternatives
```

Only financial_planning_contexts is new physical storage. Limit, capacity and commitment are strict nested payload contracts. The schema reuses the simulation revision header without goal_id.

| Columns | Arrow type | Meaning |
|---|---|---|
| id, owner, name, status | Required string | UUIDv7 context, configured principal, name and active or archived state |
| operation, execution, request, digest | Required string | Transition, execution identifier, idempotency key and request digest excluding issue time |
| revision | Required int64 | Append-only version starting at 1 |
| parent | Nullable string | Previous id@revision |
| created_at, updated_at | Nullable UTC microsecond timestamps | Populated on each append |
| payload | Required string | Strict JSON version 1 with currency, limits and optional capacity |

Each limit snapshots asset key, account, name, type, currency, amount, date, method and revision, quality and potential links. Manual keys derive from normalized names, stay outside patrimony and prevent a verified aggregate. A context can hold up to 12 limits and 8 commitments. Capacity includes dates, end-of-month timing, confirmed signed surplus, optional source evidence, margin, commitments and confirmation timestamp. Explicit zero and missing information have distinct meanings.

```mermaid
flowchart LR
  A[Existing assets] --> B[Resolve accounts and linked cash]
  B --> C{Unique and independent?}
  C -->|No| D[Flag overlap or unsupported composition]
  C -->|Yes| E[Check dated valuation and currency]
  E --> F[Confirm ownership, liquidity, protection and net limit]
  M[Manual declaration] --> G[Conditional only]
```

A bank must have a matching verified journal observation. A managed account requires a standalone reported value. Brokerages, linked cash and duplicate account identities are blocked. The storage layer rechecks the live observation during a save. Missing or changed evidence cannot silently replace a snapshot. Refresh displays latest values beside saved values. A falling value can invalidate a limit. Increases never raise it automatically. Liquidity is user-confirmed. Restricted, illiquid or unknown liquidity blocks a usable limit. Maximum planning capital is ownership-adjusted value rounded down to cents less protection, floored at zero. The explicit limit is already net. Protection is never subtracted again.

## Using the workspaces

1. Ask “Quins recursos financers tinc disponibles?” or “Show my financial planning resources.” Select a resource with **Selecciona**. Use **Confirma el límit** to set ownership percentage, liquidity, protected amount and net planning limit. Use **Exclou el recurs** to remove a limit.
2. **Declara un recurs manual** creates a conditional draft. Confirm its limit before saving. Review [monthly capacity and commitments](financial-contribution-capacity.md). **Desa el context** requires a name and explicit confirmation. **Contextos desats** reopens a revision. Use the archive or restore command there. **Consulta valoracions actuals** retrieves observations without changing the saved configuration.
3. **Tria simulacions simultànies** lists active simulations. Select one to five and confirm their inclusion. Only one alternative per goal is allowed. The one-row action selects only that scenario. Select **Edita** for each goal. **Assigna capital** sets an amount per resource. Enter zero to clear an amount. **Edita l’aportació** sets a monthly amount and dates. **Valida les assignacions** checks the draft. Changing the selected set creates a new proposal. **Torna als recursos** and **Reprèn les propostes** allow changes before revalidation. Saving a context excludes allocation drafts.
4. Review the signed remaining amounts, individual excesses, unmapped capital and periods with deficits. No funds move. No ranking or automatic correction occurs.

![Reopened context in the synthetic browser](financial-planning-context.png)

![Exploratory allocation check in the synthetic browser](financial-allocation-validation.png)

## Allocation checks

```mermaid
flowchart TD
  S[Explicit saved alternatives] --> G[Require distinct goals and matching currency]
  G --> M[Map each opening amount explicitly]
  M --> R[Check every resource limit]
  G --> P[Monthly change points]
  P --> C[Compare against confirmed capacity]
  R & C --> V[Report conflicts, gaps and evidence quality]
```

The existing projection contract retains a single Goal, Pool and Allocation. Both calendar policies and saved fingerprints are unchanged. The agent reproduces each selected simulation, checks the current goal and takes the proposed opening and contribution from its inputs. The first possible payment follows the calculation date. Payments stop at the simulated deadline unless edited explicitly. The validator checks nominal funding constraints, without calculating coordinated growth or recycling capital. An unmapped opening amount remains visible even if aggregate capital appears sufficient. Deficits by resource are added without offsetting them against spare funds elsewhere. Recurring validation uses change points as described in the capacity guide.

The status distinguishes within_confirmed_limits, overallocated, incomplete_information, ambiguous_resource_overlap and unsupported_configuration. The UI displays Catalan descriptions. A known excess can coexist with missing data. Inspection of the issues and unmapped columns remains necessary. The validator uses the selected snapshot until explicit refresh. It cannot certify resources have remained unchanged externally since the last read.

## Security and lifecycle

A single configured principal is supported. The router checks active workspace, session, result, revision, expiry, skill contract, typed values and confirmation. A selection carries its private binding to the same agent. Resource identifiers are resolved from that binding. Only signed planning_records and commit_planning_context calls reach the new MCP interface. No generic SQL exposure was added. MCP verifies signatures, scopes reads, checks expected revision and compares request digests. A repeated identical command returns the prior revision. A different command cannot reuse its request key. Writes lock patrimony, bank accounts, journal and planning contexts in backup order. Append-only history links operation and execution to the prior revision. Tracing records write status. Existing single-account and trusted internal-service boundaries apply.

The bounded worksheet carries the current catalogue and selected proposals. Reads occur on discovery, open, explicit refresh, source selection or save. Editing an allocation does not reload the journal. The implementation caps the catalogue at 32 assets, worksheet bindings at 24,576 characters and the context list at 200. It fails on larger inputs. There is no separate cache or automatic forecasting.

## Verification and performance

Temporary synthetic roots only. Executed tests with bytecode generation and pytest caching disabled. Initial resource tests passed before capacity development, then capacity before validation. Final totals count each suite once. Python 3.12 router tests used a temporary pip target containing the financial agent's pinned pyarrow 22.0.0, deltalake 1.2.1 and xlrd 2.0.2. The previously skipped category integration passed. No dependency manifest changed.

| Environment | Command | Passed |
|---|---|---:|
| Financial Agent | `python -B -m unittest discover -p 'test_*.py'` | 76 |
| MCP | `python -B -m unittest discover -s tests -p test_selection_snapshots.py` | 5 |
| MCP | `python -B -m unittest discover -s /src/tests -p 'test_*store.py'` | 9 |
| Orchestrator | `.venv/bin/python -B -m pytest -p no:cacheprovider -q -rs tests/test_{workspaces,category_workspace,router_planning,calculation_workspace}.py --tb=short` | 123 |
| Backend | `python -B -m pytest -p no:cacheprovider -q tests/test_login.py tests/realtime/test_websocket.py --tb=short` | 6 |
| Evaluation | `.venv/bin/python -B -m unittest tests.test_evaluation.Datasets` | 11 |
| Frontend | `npm run build` then `node --experimental-strip-types --test tests/*.test.mjs` | 11 |

All 241 passed with no skips or failures. The build emitted a bundle-size warning. Some Python dependencies emitted deprecation warnings. Twelve synthetic discovery cases exercise Catalan, Spanish and English, including budget, patrimony and simulation contrasts. Contextual actions are tested through the router because the evaluation format accepts single-turn discovery only.

Median milliseconds after discarding one warm-up, local CPU and temporary Delta. Five measured catalogue and write samples, 100 measured pure and agent samples. One managed account, one goal for browser interaction, five constructed proposals for the microbenchmark. The catalogue included a related financial data fixture with budget and journal records. No production measurements.

| Operation | ms |
|---|---:|
| Local catalogue with observation reads | 19.44 |
| In-memory identity and overlap resolution | 0.013 |
| Capacity | 0.0014 |
| Five-proposal validation | 0.075 |
| Worksheet construction without validation | 0.127 |
| Signed agent validation and rendering | 0.564 |
| Context creation including source recheck | 54.26 |
| One browser validation including two clicks and visible response | 349 |

The last observation is a single end-to-end sample. It excludes initial discovery and LLM inference. Larger catalogues, simultaneous users and journal-heavy workloads remain unmeasured.

## Acceptance matrix

The numbers correspond to the Phase 2 brief. Evidence is isolated execution or direct architecture inspection.

| # | Result | Evidence |
|---|---|---|
| 1 | Passed | Live Chromium projection and simulation lifecycle, restart, stale replay and original result |
| 2 | Passed | Resource identity test and live catalogue |
| 3 | Passed | Existing asset and account keys retained by resolver |
| 4 | Passed | Duplicate identities and cash links excluded from independent resources |
| 5 | Passed | Brokerage and linked cash ambiguity tests |
| 6 | Passed | Ownership input required, null and invalid shares tested |
| 7 | Passed | Liquidity contract and blocked classifications |
| 8 | Passed | Live 80 limit on 100 with 10 protected |
| 9 | Passed | Existing valuation reader and changed observation rejection |
| 10 | Passed | Manual namespace and conditional status tests |
| 11 | Passed | Resource snapshots and retained reference of 960 versus confirmed 500 |
| 12 | Passed | Live saved capacity reopened after restart |
| 13 | Passed | Shared budget and ledger code and regression tests |
| 14 | Passed | Included and additional commitments, duplicate names and unknown state tested |
| 15 | Passed | Negative net and negative budget evidence tests |
| 16 | Passed | Explicit browser assignment to a resolved account |
| 17 | Passed | 35,000 on one 25,000 resource despite 100,000 total |
| 18 | Passed | Browser and domain test both showed a deficit of 50 |
| 19 | Passed | Inclusive overlap and disjoint intervals tested |
| 20 | Passed | No automatic inclusion, duplicate goal selection rejected |
| 21 | Passed | Partial mapping test reports 70 missing |
| 22 | Passed | Missing, stale, manual and unknown coverage prevent a verified result |
| 23 | Passed | Live bypass events and mocked Planner call count |
| 24 | Passed | Browser confirmation, signed write and unconfirmed request rejection |
| 25 | Passed | Goal, simulation and engine regressions |
| 26 | Passed | Wrong principal, anonymous browser session and stale actions rejected |
| 27 | Passed | Temporary data roots for financial mutations |
| 28 | Passed | Both migrations ran only on isolated roots |
| 29 | Passed | Generic binding propagation only in router production code |
| 30 | Passed | Browser receives server results without allocation formulas |
| 31 | Passed | All selected suites executed including category integration |
| 32 | Passed | Updated guides, diagrams, screenshots and tracking |
| 33 | Passed | Validator returns issues only. No account mutation or automatic adjustment |

## Deployment for review

No production rollout was performed. Obtain approval first. Record previous images and source revisions. Pause financial writers and back up the entire financial root with Delta logs. Verify a restore in separate storage. Confirm the login, shared form key, currency, timezone and mounts agree. Use matching agent and MCP sources. Run from ermes-stack in the intended environment.

```sh
poetry run python -m tools.compose build mcp-server financial-agent orchestrator
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m simulation_store
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m planning_store
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait mcp-server
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait financial-agent orchestrator
poetry run python -m tools.compose ps
```

The current frontend uses a source bind mount. Reload the matching frontend or publish the matching tested static build. Both migrations only create missing tables and reject incompatible schemas. Stop on any failure. Verify discovery, source visibility, read-only validation, authorization and backup inclusion before resuming writes. Roll back application sources and images together. Preserve the additional table and any new revisions. Only restore data from verified backups after reconciling intervening changes.

## Phase 3 prerequisites

```mermaid
flowchart LR
  A[Confirmed context revision] -.-> B[Future plan with selected goal revisions]
  B -.-> C[Shared dated resource ledger]
  C -.-> D[Coordinated projection and conflict checks]
  D -.-> E[Explicit approval and immutable baseline]
```

The current model supports exploratory limit checks. Phase 3 still needs an immutable selection of context, simulation and goal revisions, dated balances and withdrawals, explicit reuse rules, coordinated cash-flow ordering, resource-specific restrictions, time-varying contribution intervals and a separate approval lifecycle. Establish ownership and associated cash semantics before extending support. No coordinated plan or financial advice is implemented.

## Coordinated drafts

[Phase 3](financial-plans.md) pins a saved context revision. Partition each resource limit across free or goal-specific pools. The remaining limit stays outside projected balances. A draft cannot claim the full amount separately for multiple goals. Refresh explicitly after the context changes.

## Approved expectations

[Financial approval](financial-plan-approval.md) checks current observations and pins the resource evidence in an immutable snapshot. Manual resources retain their unverified identity. Virtual partitions have no independently observed balance. See [monitoring readiness](financial-monitoring-readiness.md).

## Observed resources

[Observation reconciliation](financial-observations.md) reuses the approved resource and account keys. A limit is a planning choice. Observing the account requires a dated mark and allocating that capital to virtual goals requires separate confirmation.
