# Observations, reconciliation and resource attribution

See the [source matrix and persistence decision](financial-monitoring-readiness.md). The Financial Agent supplies pure rules to MCP. One authorized login owns its plans and evidence. This assumes one financial data root per installation.

```mermaid
flowchart LR
  Imports --> Journal --> Marks
  Managed --> Marks
  Marks --> Evidence
  Manual --> Unverified --> Evidence
  Evidence --> Revision
```

A completed month must match a frozen trajectory date. Bank evidence uses operation date, post-entry balance and a clean import with an identifiable transaction. An earlier mark is stale. Absent or ambiguous evidence cannot supply an exact close. Value date, import time and report generation time serve distinct purposes. Managed values depend on the surviving dated snapshot. There is no interpolation or historical backfill. Saved revisions preserve their own evidence even when a source changes.

```mermaid
flowchart LR
  Approved --> Identity --> Currency --> Composition --> Dated
  Composition -->|overlap| Exclude
  Dated --> Ownership --> Protection --> Scope
  Scope -->|partial mandate| Confirmation
```

For bank assets match the approved account, asset and unique IBAN. Exclude overlapping cash and unsupported brokerage valuations. Apply frozen ownership and protection. Where the original available amount, limit and deployed funds do not align, require an explicit comparable portion. Manual amounts on eligible missing or stale resources remain unverified. A subset comparison sums the same eligible keys on each side.

```mermaid
flowchart LR
  Comparable --> Split
  Split --> ConfirmedPools
  Split --> Unassigned
  Split -->|excess| Reject
  ConfirmedPools --> Goal
```

Never use forecast proportions to split balances. Confirm each pool separately. Pool amounts plus the unassigned remainder equal available capital. No whole-plan continuation until all pools are specified and the remainder is zero.

```mermaid
flowchart LR
  Journal --> Candidates --> ConfirmPair --> Internal
  Journal --> Classify --> External
  Journal --> Unresolved
  Internal --> State
  External --> State
  Unresolved --> State
  ConfirmedPools --> State
```

Opposite signed amounts on the same day and currency across resources are candidates. Confirm both legs once. Their sum must be zero. Split other movements by amount and compatible direction, optionally naming an event. Unassigned amounts remain visible. Review ambiguous dates, fees and unmatched transfers manually. A reporting category or projected surplus cannot confirm a payment. Complete flow comparisons require explicit statement confirmation, fully classified movements and eligible full bank coverage. Editing classifications invalidates confirmation. Editing pool splits preserves it.

## Storage and safeguards

MCP monitoring_records reads and commit_monitoring writes signed requests. financial_observations is an append-only Delta table. Non-null strings are id (UUIDv7), owner, baseline, day, stamp, operation, request, execution, digest, integrity and payload. revision is non-null int64. Canonical JSON groups source versions, marks, references, choices, baseline content fingerprint, state and report. One owner, baseline and day define a revision stream. Never sum successive cumulative reports.

The existing planning lock precedes the observation file lock. Writers recheck the evidence token and revision, compare request digests for retries and append one confirmed revision. History checks integrity and reads the saved report. A change to any captured source version, even an unrelated import, resets live choices. Review them again. Refresh alone persists nothing. File locking assumes cooperating writers on the same filesystem. The journal query filters dates and accounts before materialization, rejecting more than 10,000 rows. Small reference tables are read whole. Pages expose up to 20 movements. A saved payload above 16 MiB fails. Protect backups like financial records.
