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

This diagram records the Phase 4 assessment. The [implemented observation contract](financial-observations.md) and [monitoring results](financial-deviation-monitoring.md) supersede the proposed paths.

## Phase 5 pre-implementation source matrix

Inspected the source schemas and read paths without accessing production data. The authorized single account owns the observation namespace. Plan ownership percentages are frozen assumptions. Source currency must match the approved reporting currency. The retrieval timestamp describes the read, never the financial date.

| Dataset and identity | Meaning, financial date and history | Provenance, duplication and scope |
|---|---|---|
| assets.asset_id and liabilities.liability_id | Current alias, status, type and currency. No general historical valuation ledger | Link only the approved asset. No net worth or debt inference |
| bank_accounts.bank_account_id | Current IBAN and last_journal_entry_balance are mappings and a snapshot | Unique active asset and IBAN required. Exclude settlement and linked cash accounts |
| journal_entries.record_id and record_fingerprint | Signed amount, post-entry balance, operation_date, optional value_date, account_number and currency. Transaction evidence on its actual date | import_id, imported_at and Delta version. Duplicate identities, conflicting entries and ambiguous intraday order compromise coverage |
| data_imports.import_id | Import status, rejected_records and conflicting_records describe ingestion | Completed clean batches only. Latest import time cannot certify statement completeness |
| investment_accounts.investment_account_id | Current type, asset_id and cash_account_asset_id | Reject ambiguous composition, linked cash and duplicate accounts |
| managed_investment_accounts.investment_account_id | current_value at valuation_at is a replaceable snapshot. total_contributions, total_withdrawals and total_withholdings are cumulative. Return fields are derived | No reliable flow history or reset contract. Retain dated marks explicitly. Never add linked cash |
| brokerage_investment_accounts.investment_account_id | current_market_value, cash_balance, gains and valuation_at are snapshot fields | settlement_account_asset_id can overlap. Excluded until composition and instrument history are established |
| categories.category_id and monthly.ledger | Hierarchical reporting policy, sign and journal operation month. Derived budget and surplus measures | Category changes can restate history. Reporting classification is context only and does not prove a plan transfer |
| financial_planning_contexts, financial_plans, financial_plan_baselines | UUIDv7 identities, revisions, effective instants, frozen ownership, limits, currency and partition mappings | Plan-local pools are virtual. Strategy changes cannot establish actual movement. Approval fingerprints identify the exact expected state |

## Observation architecture decision

Pure live derivation loses overwritten marks and makes past interpretations unstable. A second journal would duplicate imports and corrections. Use a hybrid. Read the bounded journal and current source marks, then append only explicitly confirmed monitoring snapshots to financial_observations. Keep evidence, allocations and report interpretation in one revision for one baseline and completed close. This avoids separate attribution and report commits. Retain all revisions and source fingerprints. A refresh alone writes nothing. Revisions for different closes are independent cumulative views and must never be summed.
