# Phase 5 implementation report

## A–D. Readiness and decisions

Synthetic verification supports a supervised bank-account pilot. No production deployment. Phase 4 approval, replacement, storage and coordinated planning ran in regression. No Phase 4 failure was observed. The first browser run exposed a new coverage reset on pool edits. The fix and regression test preserve coverage. See [source assessment and storage alternatives](financial-monitoring-readiness.md).

## E–I. Contracts and arithmetic

[Observations](financial-observations.md) covers schemas, revisions, historical coverage, pairing and attribution. [Forecasting](financial-forecasting.md) covers continuation, current and future differences, conservation and unavailable results. Source evidence cannot establish all historical closing balances or independent investment returns.

## J–K. Implementation and browser evidence

The agent owns the financial rules and workspace. MCP owns storage and authenticated transport. Existing orchestration, charts and frontend controls are reused. The evaluation dataset exercises discovery and contrasts. File counts accompany the delivery.

```mermaid
sequenceDiagram
  User->>Planner: Com va el meu pla financer?
  Planner->>Agent: Discover monitoring
  Agent->>MCP: Signed read
  MCP->>Delta: Resolve baseline and evidence
  MCP-->>Agent: Calculated page
  Agent-->>User: Workspace
  User->>Agent: Signed contextual action via router
  Agent->>MCP: Refresh or confirmed edit
  MCP->>Delta: Validate and append only on confirmation
```

Isolated Playwright Chromium used the real Planner, backend login, WebSocket, Financial Agent, MCP HTTP and disposable Delta. Discovery showed Planner bypass false and subsequent actions true. Select Consulta and an end-of-month date. [January](monitoring/stale5.png) used the superseded original with two of three comparable resources. The stale managed mark limited comparison to 100,000 against 100,500. [March](monitoring/partial5.png) used the replacement with 99,950 against 100,000 before any pool attribution.

In Moviments confirm the two 200 transfer legs, classify the 950 contribution and 1,000 scheduled purchase withdrawal, then confirm statement coverage only after checking completeness. See [matched transactions](monitoring/matched5.png). In Recursos assign 50,750, 9,000 and 40,200. Inspect [actual](monitoring/actual5.png), [monthly closes](monitoring/months5.png), [goals](monitoring/goals5.png), [forecast](monitoring/forecast5.png) and [deviations](monitoring/deviations5.png). March payment difference was +450 for the month and −50 cumulative. The withdrawal difference and unexplained residual were zero.

Desa informe created revision 8. Informes reopened [the saved report](monitoring/history5.png) after an MCP restart. April changed from [no exact marks](monitoring/before5.png) to [101,700](monitoring/after5.png) via Actualitza after two synthetic journal marks. A [replayed action](monitoring/replay5.png) was rejected. An unauthenticated backend session request returned 401. Baseline immutability and cross-owner rejection were independently tested in code. The browser run did not independently verify every immutable byte, a spend-goal purchase, a nonzero residual or a second authenticated identity.

## L. Regression evidence

Run with disposable data roots and project dependencies. The final feature run used offline service images and local project environments.

| Command or suite | Result |
|---|---|
| Financial Agent python -B -m unittest discover -p 'test_*.py' | 99 passed |
| Agent python -B -m unittest test_monitoring after adding a spend-goal case | 10 passed including 9 already in discovery |
| MCP unittest discover -s tests with test_selection_snapshots.py, test_*store.py and test_delta_backups.py separately | 5, 25 and 6 passed |
| MCP unittest discover -s tests -p test_observation_store.py after adding concurrency, source revision and archive cases | 6 passed including 3 already in the store run |
| Orchestrator pytest tests/test_{workspaces,category_workspace,router_planning,calculation_workspace}.py | 123 passed |
| Backend pytest tests/test_login.py tests/realtime/test_websocket.py | 6 passed |
| Evaluation python -B -m unittest tests.test_evaluation.Datasets | 14 passed, dataset validation only |
| npm run build and node --experimental-strip-types --test tests/*.test.mjs | build succeeded, 11 passed |

No skips reported in these runs. Dependency deprecations and Vite bundle-size warning remain. An early fixture used an incompatible amount type and was corrected to Decimal before acceptance.

## M. Measurements

Local warm Python medians in ms, five measured iterations after warmup. Two accounts, three pools, two goals, four nonzero movements and a 24-month plan. Baseline 20.18, sources 40.67 including Arrow journal filter and conversion 3.11 and evidence construction 0.23. Empty attribution revision lookup 2.91. Current read 61.63. January partial read 58.83. April stale sources 35.61. Reconciliation 0.13, continuation 1.97, analysis 2.03, page serialization 0.57 and overview construction 0.12. Encoded page 9,695 bytes and calculation record 14,159 bytes. One real browser refresh took 578 ms from opening the refresh control through visible updated capital.

Three warm iterations with 3,000 normalized synthetic movements, 600 months and two goals. Timings overlap. These measure calculation after ingestion. They exclude large Delta scans, populated attribution retrieval and browser rendering.

| Resources / pools | Candidate matching | Classification and state | Forecast | Deviations | Page | Workspace | Page / record bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 / 2 | 7.44 | 26.06 | 17.39 | 1.50 | 3.35 | 0.23 | 62823 / 1769704 |
| 5 / 12 | 9.10 | 25.41 | 32.23 | 1.60 | 3.33 | 0.22 | 66973 / 1780314 |

## N. Security and recovery

See [storage safeguards](financial-observations.md#storage-and-safeguards). Records.test_concurrent verified one winner. test_source_revision rejected an obsolete save and preserved historical interpretation. test_restore recovered a report into independent storage.

## O. Acceptance by criterion

Test names refer to test_monitoring.py and test_observation_store.py unless qualified. Pass describes the stated supported scope.

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Financial source readiness has been assessed. | Pass | Readiness source matrix |
| 2 | Dated financial observations have explicit provenance. | Pass | measurements reference, source version and batch |
| 3 | Historical observations are supported by actual evidence. | Partial | test_exact, surviving marks and saved revisions only |
| 4 | Missing observations remain distinguishable from zero. | Pass | test_exact |
| 5 | Stale observations remain explicitly identified. | Pass | test_exact and January |
| 6 | Manual observations retain their verification status. | Pass | test_manual |
| 7 | Comparable financial scope is validated. | Pass | comparable, test_subset and January |
| 8 | Canonical resource identities are reused. | Pass | measurements asset and account checks |
| 9 | Investment and associated cash balances are not double-counted. | Pass | test_exact excludes associated cash, brokerage unsupported |
| 10 | Confirmed internal transfers cancel at aggregate scope. | Pass | test_transfers and matched transactions |
| 11 | External contributions are distinguished from internal transfers. | Pass | test_transfers and March payment |
| 12 | Budget surplus is not treated as an executed contribution. | Pass | reconcile consumes journal evidence only |
| 13 | Unclassified financial movements remain visible. | Pass | test_transfers and Moviments |
| 14 | Virtual pool balances are not fabricated. | Pass | test_virtual |
| 15 | Explicit resource attribution is supported. | Pass | March assignments |
| 16 | Over-attribution is rejected. | Pass | test_virtual and test_revision |
| 17 | Unattributed capital remains visible. | Pass | test_virtual and Recursos |
| 18 | Partial financial coverage is clearly disclosed. | Pass | January 2/3 and April 0/2 |
| 19 | Comparable-subset monitoring is supported. | Pass | test_subset and January |
| 20 | Actual financial state is constructed deterministically. | Pass | reconcile and test_scope stable token |
| 21 | Updated forecasts use comparable actual opening balances. | Pass | test_continuation and March forecast |
| 22 | Historical contributions are not replayed. | Pass | test_continuation |
| 23 | Completed expenditure is not executed twice. | Pass | test_continuation completed withdrawal |
| 24 | Unknown financial event status is handled explicitly. | Pass | test_continuation unknown warning |
| 25 | Original approved assumptions remain unchanged. | Pass | test_continuation frozen digest |
| 26 | Current capital deviation is calculated correctly. | Pass | test_subset and March −50 |
| 27 | Contribution deviation is calculated correctly. | Pass | test_flows and March −50 cumulative |
| 28 | Expenditure deviation is calculated correctly. | Pass | test_expense_and_forecast_difference, 1500 overspend and −1500 capital impact |
| 29 | Forecast deviation is calculated correctly. | Pass | test_expense_and_forecast_difference and forecast screenshot |
| 30 | Goal-level deviations require sufficient attribution. | Pass | test_flows and Objectius |
| 31 | Attribution components reconcile to the total deviation. | Pass | test_flows conservation |
| 32 | Unexplained residual remains explicit. | Pass | test_subset −2000 and March zero |
| 33 | Unsupported investment-performance explanations are prevented. | Pass | Residual disclaimer and absence of return inference |
| 34 | Historical baseline selection respects effective periods. | Pass | test_date and January versus March |
| 35 | Baseline replacement does not erase historical expectations. | Pass | January original after replacement |
| 36 | Monitoring results expose source evidence and limitations. | Pass | Recursos, Moviments and coverage notes |
| 37 | The monitoring workspace distinguishes baseline, actual and forecast. | Pass | March overview and forecast |
| 38 | Missing actual observations are not visually fabricated. | Pass | April unavailable and monthly closes |
| 39 | Contextual refresh bypasses the Planner. | Pass | Browser WebSocket bypass true |
| 40 | Unauthorized operations are rejected. | Pass | test_scope and HTTP 401 |
| 41 | Stale revisions are rejected. | Pass | test_revision, test_concurrent and browser replay |
| 42 | Historical financial evidence remains interpretable. | Pass | test_source_revision and test_restore |
| 43 | Existing approved baselines remain immutable. | Pass | test_continuation digest and test_revision active ID |
| 44 | Existing financial planning functionality remains compatible. | Pass | Agent and MCP regression suites |
| 45 | The orchestrator remains domain-agnostic. | Pass | Only orchestrator tests changed |
| 46 | The frontend contains no authoritative financial formulas. | Pass | No frontend changes |
| 47 | Relevant automated tests pass. | Pass | Section L |
| 48 | Complete isolated browser acceptance passes. | Partial | Section K identifies browser coverage gaps |
| 49 | No production financial records are modified. | Pass | Disposable roots only |
| 50 | No production migration or backfill is executed. | Pass | Synthetic migrations only |
| 51 | No automatic corrective actions are introduced. | Pass | Read and explicit observation operations only |
| 52 | Architecture documentation is updated. | Pass | Linked guides and seven diagrams |

## P. Deployment proposal

No production commands executed. Require Phase 4 migrations first. Pause writers, record image IDs and revisions, create a private verified backup of both roots and rehearse recovery per [approval deployment](financial-plan-approval.md#deployment-and-recovery). Check shared keys, timezone, currency and data mounts. From ermes-stack after authorization run in order, stopping on failure.

```sh
poetry run python -m tools.compose build mcp-server financial-agent
poetry run python -m tools.compose run --rm --no-deps mcp-server python -m observation_store
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait mcp-server
poetry run python -m tools.compose up -d --no-deps --force-recreate --wait financial-agent
poetry run python -m tools.compose ps
```

Migration creates the absent table and validates schema on repeat. Verify authenticated discovery, report retrieval and inclusion in a new backup. No backfill job. Review eligible historical closes individually and save only confirmed reports. For rollback pause writes, back up current history, restore prior images and recreate both services. Keep the additive table. Older backup tooling may omit it. Recover data separately only after reconciling later writes and validating both roots in isolation.

## Q–R. Remaining work

Defer Phase 6. Establish historical investment marks and cash composition, evidence for missing dates and complete statement coverage. Resolve ambiguous transfers and confirm goal attribution manually. Test spend-goal shortfalls, mixed portfolios, high-collision transfers and populated-history latency before wider rollout. No automatic corrections or investment-performance inference.
