# Immutable financial baselines

See [approval and deployment](financial-plan-approval.md) and [monitoring readiness](financial-monitoring-readiness.md). The implementation preserves original expectations independently of the plan editor.

## Storage contract

financial_plan_baselines is a separate append-only Delta table. Every row has required UTF-8 owner, id (UUIDv7), previous, operation, request, execution, digest, stamp (UTC ISO), effective (local date), name, plan (id@revision), content (hash), evidence and payload. Sequence is required int64. Initial approvals and replacements contain the complete snapshot. A termination has its own transition ID, references the closed baseline and carries a reason instead of a snapshot. Missing references are empty strings. No update, reactivation or deletion is used.

```mermaid
stateDiagram-v2
  [*] --> Active: approve new ID
  Active --> Superseded: replace with new active ID
  Active --> Terminated: terminate
  Superseded --> [*]
  Terminated --> [*]
```

The unique scope head is the greatest sequence for the authenticated principal. If it is a termination there is no active baseline. Otherwise its ID is active. The successor row referencing a baseline supplies its exclusive end and disposition. Reapproval after termination starts another chain. Sequence numbers prevent a stale review when a scope returns to having no active ID.

```mermaid
flowchart TD
  Confirm --> Locks --> Replay
  Replay -->|identical| PriorResult
  Replay -->|new| CheckHead
  CheckHead --> Revalidate --> CompareDigest
  CompareDigest -->|mismatch| Reject
  CompareDigest -->|match| Append
  Append -->|one Delta transaction| NewHead
  NewHead --> NewActive
  NewHead --> PriorSuperseded
```

MCP acquires local advisory locks in backup order for patrimony, bank accounts, journal entries, goals, simulations, contexts, plans and baselines. All writers must honor these locks on shared storage. A failed precommit leaves the prior head unchanged. Retry an ambiguous outcome with the original operation identity. A committed request matches its original digest or is rejected. Backup includes Delta logs and snapshots. Synthetic restore into empty independent roots recovered the original active ID.

## Immutable format approval/1

The JSON snapshot holds the validated plan, name, description, calculation stamp, effective day, cutoff, consent statement, policy version, warnings, blockers and result. The plan retains the context and goal revisions and identities, dated resource valuations, provenance, ownership, allocations, protected capital, assumptions, templates, schedules, flows and price references. Manual resources remain unverified. The result preserves original plan ID and revision, summary, issues, events and trajectory. Summary contains calculation engine, policy, horizon, input fingerprint, opening and closing totals, capacity, free resource amounts, dimensions and per-goal expectations. Read target basis from the target inflation and reference pair. An empty pair denotes nominal values.

Each dated trajectory row includes aggregate opening, growth, contributions, capacity, unallocated capacity, capacity deficit, additions, transfers, requested and executed withdrawals and closing, plus closing pools and per-pool details. Join detail keys to plan.pools for canonical resource and goal identities. Detail transfers are signed net amounts. Individual legs remain in the event ledger with original date, applied close, source, destination, request, execution, gap and remaining balance. Pool growth is reconciled from the engine balances and flows and checked against total growth. The first record represents opening. Monetary data uses decimal strings and zero capacity residuals can be numeric zero. Unknown capacity is null. A projection of 600 months can include the opening and an additional partial close.

- The original coordinated input fingerprint normalizes sorted plan inputs under their engine and policy.
- Output is SHA-256 over the entire enriched result including issues, identity, summary, events and all closes.
- Content is SHA-256 over the complete immutable snapshot including output and warning text. The baseline ID, authority transitions, principal, approval instant, execution and operation identity are stored separately.
- Operation digest covers the verified request except issuance time. Canonical encoding uses sorted compact UTF-8 JSON with decimal strings. The request UUID identifies retries.

The hashes detect accidental changes within the trusted system. A storage administrator capable of replacing both payload and metadata could also replace the hashes.

## Authorized read contract for Phase 5

The baseline_records MCP tool accepts the existing signed envelope. Scope always comes from the authenticated owner. No API accepts arbitrary storage paths or replacement result payloads.

| Operation | Arguments | Result |
|---|---|---|
| baseline_active | none | sequence and active ID or null. Zero sequence means never approved. With an active ID, metadata, frozen data and latest draft revision when available |
| baseline_list | offset, default zero | ten newest-first metadata entries, more flag, original ID and head |
| baseline_open | id | metadata, original plan snapshot, summary, event expectations, warnings, output fingerprint and compact aggregate series |
| baseline_periods | id, offset | up to twelve full records including partition details, more flag and metadata |
| baseline_changes | id | original data plus current source differences |
| baseline_verify | id | explicit reproduction and output match under the supported original policy only |
| baseline_review | plan token | current eligible or blocked candidate, exact content hash, head and prior strategy when present |

For a completed period use the baseline effective interval and the exact dated record. Do not equate an omitted observation with zero. Unsupported engines still allow frozen reads. The UI discloses unavailable reproduction. Reading an individual snapshot checks its digests and decodes that single aggregate server-side. Paging bounds transport, not the cost of decoding the selected payload. History scans sequence and operation metadata only for pagination and fetches page metadata. Comparison is limited to two selected strategies. No calculations of actual performance are implemented.

## Performance

Synthetic warm local Python 3.12 medians in milliseconds, one warmup then three measurements. The small case used one goal and pool over 24 months. The maximum dimensions were five goals, twelve pools, thirty-two dated withdrawals and 600 months. Both used one explicitly manual resource. Persistence measures approval or replacement with live synthetic validation, evidence and append. Comparison includes two authorized reads and building comparison facts. Timings are independent and are not additive.

| Operation | Small | Maximum dimensions |
|---|---:|---:|
| Plan retrieval | 8.124 | 11.713 |
| Eligibility on projected data | 0.002 | 0.004 |
| Freeze with projection | 1.764 | 226.256 |
| JSON serialization | 0.155 | 22.905 |
| Content fingerprint including encoding | 0.349 | 30.405 |
| Signed review including source checks | 36.247 | 363.422 |
| Review workspace construction | 0.081 | 0.220 |
| Approval persistence | 61.565 | 520.105 |
| Active retrieval | 53.060 | 138.113 |
| Historical page | 47.881 | 167.293 |
| Comparison | 98.476 | 372.341 |

| Payload in bytes unless specified | Small | Maximum dimensions |
|---|---:|---:|
| Plan inputs | 1,171 | 9,092 |
| Trajectory | 10,618 | 1,282,888 |
| Frozen JSON | 13,682 | 1,301,503 |
| Mean Parquet bytes per append, excluding logs | 9,253 | 205,539 |
| MCP review result JSON | 3,386 | 32,802 |
| Active result JSON | 4,264 | 33,680 |
| Historical page JSON | 5,912 | 26,351 |
| Private binding characters | 322 | 322 |
| Approximate declarative review payload excluding binding | 3,790 | 22,047 |

These are serialized application payloads before transport framing. The workspace figure estimates frontend data volume, not browser heap. The existing 24,576-character binding and 65,536-byte signed request limits are unchanged. The snapshot guard rejects JSON larger than 16 MiB. Long evidence and labels can hit separate limits. There is no new cache.

## Verification

The 23 preflight checks covered coordinated and original projections, plan storage and signed routing. Before approval work, real Chromium displayed both [context differences](baselines/diff.png) and the [coverage report](baselines/coverage.png). The synthetic context changed from version 1 to 2 with capacity 400 → 410. Explicit refresh and save produced draft revision 3.

Final regression count is 276 passed, zero failed, zero skipped. Counts exclude repeated checks. The projects ran in their own test environments with synthetic roots, the Financial Agent sources available on MCP's import path, and the orchestrator's test dependencies provided locally.

| Repository | Commands | Passed |
|---|---|---:|
| Financial Agent | `python -B -m unittest discover -p 'test_*.py'` | 90 |
| MCP | `python -B -m unittest discover -s tests -p test_selection_snapshots.py` | 5 |
| MCP | `python -B -m unittest discover -s tests -p 'test_*store.py'` | 22 |
| MCP | `python -B -m unittest discover -s tests -p test_delta_backups.py` | 6 |
| Orchestrator | `python -B -m pytest -q tests/test_{workspaces,category_workspace,router_planning,calculation_workspace}.py` | 123 |
| Backend | `python -B -m pytest -q tests/test_login.py tests/realtime/test_websocket.py` | 6 |
| Evaluation | `python -B -m unittest tests.test_evaluation.Datasets` | 13 |
| Frontend | `npm run build` and `node --experimental-strip-types --test tests/*.test.mjs` | 11 |

TypeScript and Vite succeeded. Existing Python dependency deprecations and Vite chunk-size warning remain. The initial storage equality test included the latest draft revision in the expected immutable result. The revised assertion checks that the live revision advances while every other field stays identical. Chromium caught a command collision between editing a draft row and replacing an approval. Dispatch now checks the private workspace binding first. test_edit_is_not_supersession guards both paths.

### Isolated browser acceptance

Playwright drove Chromium with real login, WebSockets, local Gemma inference, router, Financial Agent, MCP HTTP and disposable Delta. The complete sequence ran in multiple authenticated sessions on a fresh synthetic copy after the dispatch fix. The initial language request used inference. Contextual commands emitted bypass=true. The evaluation JSONL exercises 19 read-only routes. The signed router test exercises bypass and refusal of a fabricated approval action.

1. Opened Projecte. The [stale alternative](baselines/blocked.png) displayed the changed capacity and had no approval command. A direct signed attempt to approve this blocked revision failed. An anonymous Chromium socket was rejected, an unauthenticated session probe returned 401, and a different signed principal was rejected.
2. Inspected [revision 3](baselines/review.png), accepted the monthly timing, reference, target and withdrawal warnings and explicitly confirmed. The vehicle had a 10 shortfall. A [replayed approval](baselines/stale.png) with a fresh message ID was rejected. Click to review took 634 ms for the blocked case and 363 ms for the valid case.
3. Edited the monthly contribution from 350 to 365 and saved revision 4. The [active revision](baselines/independent.png) remained 3 with final capital 21,390. The frozen monthly rows retained 350.
4. Restarted the disposable MCP. Asking for the approved plan retrieved revision 3. The [replacement review](baselines/replace.png) took 1,039 ms and identified both versions. Explicit consent activated revision 4. Opened the superseded revision and [compared strategies](baselines/comparison.png).
5. Confirmed termination. The active view reported no active strategy. [History](baselines/history.png) retained the superseded and terminated records. [Evidence](baselines/evidence.png) remained accessible.

Two additional Chromium sessions used Python runtime instrumentation in the disposable MCP. Ten baseline reads triggered zero calls to coordinated.project. The [superseded Savings trajectory](baselines/frozen.png) retained the original contribution of 350. A first string check expected trailing decimals. A numeric cell check confirmed the value.

## Acceptance matrix

All results below refer to synthetic scope. Test names are in test_approval.py and test_baseline_store.py unless indicated.

| # | Criterion | Evidence | Result |
|---|---|---|---|
| 1 | A specific immutable financial plan revision can be reviewed for approval. | Review screenshot of revision 3 | Pass |
| 2 | Approval eligibility is determined deterministically. | test_shortfall and test_block | Pass |
| 3 | Structural financial inconsistencies block approval. | test_block, over-allocation rejected | Pass |
| 4 | Projected financial shortfalls can be explicitly acknowledged. | test_shortfall, consent screenshot | Pass |
| 5 | Unverified assumptions remain distinguishable from verified observations. | test_chain manual_unverified | Pass |
| 6 | Approval requires explicit user confirmation. | Consent selection plus browser confirmation | Pass |
| 7 | Approval is bound to the exact reviewed revision and fingerprint. | test_chain stale offer, test_denied content mismatch | Pass |
| 8 | Approval evidence is persistently retained. | Evidence screenshot | Pass |
| 9 | Approved financial inputs remain immutable. | test_chain after draft update | Pass |
| 10 | Complete expected monthly baseline trajectories are preserved. | test_maximum, 602 records | Pass |
| 11 | Resource-level expectations are retrievable. | test_maximum, 12 details at final close | Pass |
| 12 | Goal-level expectations are retrievable. | test_shortfall and review screenshot | Pass |
| 13 | Contribution and expenditure expectations are retrievable. | test_frozen checks contributions, transfers and withdrawal | Pass |
| 14 | Original calculation policies and engine versions are preserved. | test_chain disabled engine | Pass |
| 15 | Historical baseline retrieval does not require recalculation. | test_chain raises on any project call during reads | Pass |
| 16 | Editing a financial plan does not modify its approved baseline. | Independent revision screenshot | Pass |
| 17 | Only one authoritative active baseline exists per supported scope and effective period. | test_chain and scope head | Pass |
| 18 | Concurrent approvals cannot violate the active-baseline invariant. | test_races initial approval | Pass |
| 19 | Baseline replacement is atomic or uses a verified recoverable protocol. | test_races replacement and test_atomic_failure | Pass |
| 20 | Superseded baselines remain accessible. | Browser opened superseded original | Pass |
| 21 | Terminated baselines remain accessible. | Evidence screenshot after termination | Pass |
| 22 | Baseline history can be inspected. | History screenshot | Pass |
| 23 | Approved baselines can be compared. | Comparison screenshot | Pass |
| 24 | Stale approval actions are rejected. | Stale screenshot and test_chain | Pass |
| 25 | Unauthorized approval actions are rejected. | Anonymous socket rejection, 401 and test_denied | Pass |
| 26 | Replayed approval actions cannot create unintended mutations. | Browser replay and test_chain | Pass |
| 27 | Maximum supported baseline payloads are handled safely. | test_maximum plus measured Delta payload | Pass |
| 28 | Baseline retrieval after service restart is verified. | Browser restart retrieved revision 3 | Pass |
| 29 | Backup and recovery behavior is verified. | test_restore and six backup tests | Pass |
| 30 | Existing financial plans and simulations remain compatible. | Original projection and plan suites | Pass |
| 31 | Fully specified contextual actions bypass the Planner. | WebSocket traces and signed router test | Pass |
| 32 | The orchestrator remains domain-agnostic. | Only router tests changed | Pass |
| 33 | The frontend contains no authoritative financial approval rules. | Frontend unchanged | Pass |
| 34 | Relevant automated tests pass. | Regression table above | Pass |
| 35 | Complete isolated browser acceptance passes. | Browser sequence above | Pass |
| 36 | No production financial records are modified. | Disposable data roots only | Pass |
| 37 | No production migration is executed. | Migrations only on temporary roots | Pass |
| 38 | Stable read contracts for Phase 5 are documented. | Authorized read contract above | Pass |
| 39 | Actual financial observation readiness is assessed. | financial-monitoring-readiness.md matrix | Pass |
| 40 | No deviation calculations or corrective actions are introduced. | Only strategy facts and frozen expectations exposed | Pass |
| 41 | Architecture documentation is updated. | Five diagrams across three guides | Pass |

## Monitoring references

[Monitoring](financial-deviation-monitoring.md) resolves the owner and effective baseline for each completed close. Original and current selections are explicit comparisons within their horizons. Reports pin baseline identity and content. Replacement leaves those reports unchanged. Compare scope before interpreting differences across reports.
