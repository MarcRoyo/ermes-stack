# Phase 5 observation readiness

Read-only assessment of source contracts. No production records were inspected. The [frozen read contract](financial-plan-baselines.md) supplies expectations only.

| Observation | Evidence in Financial Agent | Readiness and missing information |
|---|---|---|
| Bank balances | projection_references.py valuation checks journal_entries.balance, operation and value dates, record identity and last_journal_entry_balance | Conditional latest observation. A prior dated entry is evidence for its date only. Historical coverage, opening continuity and duplicate reconciliation are needed for arbitrary closes. |
| Investments | managed_investment_accounts.current_value and valuation_at, planning.py resolve | Current dated managed valuation only. Require historical marks, composition and independent flow evidence. Brokerage cash overlap and unsupported portfolios remain unresolved. |
| Contributions and withdrawals | Journal amounts, account links and import IDs in monthly.py | Candidate cash movements. Missing confirmed investment-flow direction, fees, counterpart and allocation evidence. |
| Transfers | Bank account and asset links in planning.py | Links alone cannot identify both legs. Need paired transaction evidence and currency reconciliation before excluding internal flows. |
| Expenditure | monthly.py groups dated journal entries and categories | Conditional totals for reconciled periods. Need coverage, exclusions, refunds and explicit matching before associating a payment with a planned event. |
| Goal funding | financial_goals.py scopes and target definitions | Target and account links provide no independent historical goal ownership. Require explicit dated allocations. |
| Virtual pools | coordinated.py partitions a single resource | No independent actual balances. An account valuation cannot identify how much belongs to each pool. Require separate observations or user-confirmed splits with conservation checks. |
| Coverage and cutoff | monthly.py imported_at, import_id and operation_date, projection_references.py source revisions | Last import time is a retrieval clue. It cannot certify completeness. Require source-specific coverage windows, gaps, currency, corrections and evidence IDs. |

A future observation contract should include authorized scope, canonical asset and account, measurement type, amount and currency, effective instant, ingestion cutoff, provenance and source revision, quality and coverage, and any confirmed flow or allocation references. Missing evidence remains unknown. Begin with comparable, dated, account-level bank observations for reconciled periods. Add managed investment marks after preserving history. Defer attribution and pool-level monitoring until evidence exists.

Current deviation would compare an actual state with its same-date expectation. Contribution and expenditure deviations would compare confirmed flows with the appropriate period schedules. Forecast deviation would compare a separate updated projection with a future approved expectation. Comparing two approvals shows a strategy revision. None of these concepts permits inferring investment performance from balance changes alone.

```mermaid
flowchart LR
  FrozenBaseline -. expected period .-> Comparability
  FutureObservations -. dated evidence .-> Comparability
  Comparability -. missing coverage .-> Unknown
  Comparability -. comparable .-> FutureMonitoring
  SeparateForecast -. future comparison .-> FutureMonitoring
```

Dotted paths are proposed only. No observation persistence, transaction matching, forecast replacement, deviations or corrective actions were added.
