# Financial goal projections

See [Phase 1C](financial-projection-configurations.md) for optional persistence, financial observations and release gates. The original calculation path remains available without saving.

## Scope and user interaction

Phases 1A and 1B implement an exploratory accumulation projection for one existing goal, one manually confirmed pool and one monthly allocation. The strategy is to reuse the calculation contract for coordinated plans later. No new service, permanent projection table, migration or goal update is involved.

Ask “Project my financial goal”, “Projecta l’objectiu 'Example'” or “Proyecta este objetivo financiero”. Alternatively open the current goal list and choose **Projecta l’objectiu**. A unique name or stable UUID resolves an existing goal. Ambiguous names, unspecified goals and plural requests offer individual selection. The goal list keeps its existing progress calculation. The simulation displays stored status independently from forecast coverage.

The supported types are `project`, `cash_value` and `investment_value` with `gte`. Confirm that the intended outcome is point-in-time accumulation. Debt, continuous reserve maintenance, retirement, passive income and net worth have different semantics. A future purchase is evaluated for funding only. No expenditure is posted or deducted after the deadline.

Enter or confirm the simulated amount, deadline, currency, calculation date, horizon, opening balance, monthly payment, effective annual return and target basis. Use an explicit zero for no payment or no return. Enter inflation only for current purchasing power. Percent fields use 5 for 5%. Select the confirmation checkbox after editing, then choose **Recalcula**. A missing deadline or currency can be supplied for the simulation. A stored currency cannot be changed. Monetary inputs use two minor digits and one of EUR, USD, GBP or CHF. No currency conversion is provided.

The result includes the adjusted target, deadline balance, shortfall, surplus, coverage, first achievement observation, funded status at the deadline, total contributions, investment gain or loss and minimum constant payment. The chart plots balance and threshold with vertical date markers. The paged table gives each observation date, opening balance, payment, growth, closing balance and threshold.

**Assumptions are hypothetical.** The simulation cannot establish availability, affordability, exclusive allocation or collective feasibility. It excludes taxes, fees, unexpected expenses and market volatility. No probability, guarantee, automatic recommendation or transaction is generated.

## Components and trust boundaries

```mermaid
flowchart LR
    UI[Generic form, SVG chart and table] <--> BE[Authenticated realtime relay]
    BE <--> R[Router and workspace session]
    R -->|Initial intent| P[Lexical retrieval and Planner]
    R -->|Signed start, selection or calculation| A[Financial agent]
    A -->|Goal SELECT| M[MCP data selection]
    M --> D[(Existing financial goals)]
    A -->|Typed immutable input| E[Pure projection engine]
    E --> A
    A -->|Declarative result| R
```

The existing goal list optionally adds a server-bound row action. The new read skill `project_financial_goal` advertises `requires:signed-context`. The activity is `financial.long_term_planning`. Its views are `financial.goal_list` and `financial.goal_projection`. The router retains the private row keys. Selection sends a row number and revision. The calculation submits only the advertised typed fields. The agent resolves the stored record again by UUID and checks its update timestamp. A target override affects only simulation inputs. The free-text plan is excluded from retrieval.

MCP's existing create/get data selection pair accepts financial_goals in the SQL allowlist. Creation retains an in-memory selection, so the tool itself is annotated as stateful. The financial query is a SELECT and never writes a financial table. The result limit is 200. A truncated lookup fails explicitly and requests the UUID. The existing list action is bounded to 500 rows. No unrelated financial table is required for recalculation. The existing current-status listing still uses its existing portfolio valuation path.

The deployment has one configured login behind a trusted backend bridge. The financial agent checks that exact principal against ERMES_LOGIN_USER, the signed action, session presence, target skill and a 90-second signature window. This relies on the existing trusted internal MCP boundary and its single-account financial store. There is no per-row household ACL. Do not extend access to other principals without a scoped data access model. No automatic financial valuation requests are made. The manual opening balance has no observation cutoff. Existing chat and tracing retention policies still apply to submitted messages and results.

## Recalculation

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant R as Orchestrator
    participant A as Financial agent
    participant M as MCP
    U->>F: Edit local assumptions
    U->>F: Recalculate
    F->>R: Workspace, result, revision, typed fields
    R->>R: Validate owner, active binding, contract, expiry and arguments
    R->>A: Signed calculation with server-bound key
    A->>M: Read goal by UUID
    M-->>A: Goal definition and update timestamp
    A->>A: Check revision, normalize and project
    A-->>R: Metrics, chart, input snapshot and rows
    R->>R: Retain separate result and advance view revision
    R-->>F: Replacement workspace
```

The generic calculate mode requires a read skill. The router checks the prior endpoint, skill contract, activity, session, owner, active view, result, workspace revision and action label. The accepted action bypasses Planner inference and follows the normal execution path. Conversation locking serializes overlapping submissions. A successful replacement invalidates the previous binding. The agent ends its own chat draft when presenting a worksheet. Unrelated drafts must be resolved separately.

Local edits leave the last successful chart and metrics in place with a warning. A failed calculation preserves the local draft. Confirmation is cleared when inputs change. The historical **Ver resultado** action reads retained rows, original inputs, metrics and policy details independently of the current form. These snapshots are connection-scoped, bounded to 30 minutes, 24 results and an aggregate 8 MiB, and can be evicted sooner. They are unsuitable as durable financial baselines.

## Calculation contract and policy

The financial agent's projection_engine module uses immutable Projection, Goal, Pool and Allocation inputs. The calculation date is explicit. Future integrations must supply a new policy for non-manual observations, multiple pools or multiple goals. The current policy rejects these inputs. The result contains the normalized input object, fingerprint, engine version, dated Point sequence, deadline point and summary measures. Presentation adds stored goal metadata and limitations.

The policy is calendar-eom/1 and the engine is accumulation/1. The horizon is 1–600 months after the calculation month, ending on that month's last day. The opening balance is observed at the close of the calculation date. No payment is credited on that date. A partial first month includes a contribution only if its month-end is still ahead. The timeline includes the start, every later month-end and the exact deadline. A mid-month deadline splits the month, preserving the later month-end contribution exclusively for later observations. February uses its calendar length, including leap years.

For each segment let f be elapsed calendar days divided by days in the segment's calendar month. A complete month has f = 1. With annual effective return r, inflation i, and end-of-month contribution C, the rules are

```text
factor = (1 + r) ** (f / 12)
closing = opening * factor + (C if month_end else 0)
fixed_nominal threshold = original simulation amount
current_purchasing_power threshold = previous threshold * (1 + i) ** (f / 12)
gap = deadline capital - deadline threshold
shortfall = max(0, -gap)
surplus = max(0, gap)
coverage = deadline capital / deadline threshold
```

By default the inflation reference date is the calculation date. Supplying an earlier price date selects calendar-eom/2 and retains the original purchasing-power basis across refreshes. Zero inflation is explicit. Rates are bounded from −50% to +100% with at most six fractional percentage digits. Amounts are below 10^18 and nonnegative. The simulated target must be positive. The deadline must be between the calculation date and the horizon, inclusive. An expired deadline requires a new simulation date. No retrospective position is inferred.

First achievement is the first qualifying observation, including the start. Intra-period crossings between observations are not estimated. Later loss of coverage is possible. Deadline coverage is evaluated separately. An absent first date means the threshold was not observed within the horizon. Shortfall measures a target gap, independent of any approved plan.

Decimal arithmetic uses 50 significant digits and half-even rounding. Internal balances keep calculation precision. Only displayed amounts are rounded to cents. A relative threshold tolerance of 10^-42 suppresses residual exponentiation noise. Coverage can exceed 100%. The minimum payment uses the affine deadline balance B + kC, where B follows the zero-payment path and k follows the same growth path with unit payments. If B covers the target, return zero. If k is zero and B is insufficient, report unavailable. Otherwise round (target − B)/k upward to cents and replay the schedule to verify coverage and cent minimality.

The fingerprint is SHA-256 over sorted compact JSON including policy, goal ID, explicit dates, currency, allocation, pool, source and normalized decimal strings. Numerically equivalent inputs share a fingerprint. Result handles are intentionally transient and excluded.

## Verification and performance

Use temporary synthetic roots. Run financial agent unittest discovery, MCP selection snapshots, orchestrator router and workspace pytest suites, backend login and realtime tests, frontend type checking, Vite build and Node tests. The synthetic financial-projections-synthetic-v1 evaluation cases cover three languages and contrasts with current status and monthly monitoring. The cross-repository calculation test checks actual lexical ranking against these cases when the evaluation checkout is present. It mocks initial Planner selection and MCP transport. Production evaluation allowlists remain unchanged.

Aligned reference cases cover 10,000 plus 24 payments of 500 at zero return against 25,000, a year of 5% growth and five years of 2% target inflation. Additional tests cover incomplete periods, negative rates, confirmation, stale and altered submissions, concurrent replay, access checks, no additional Planner calls and retained history.

The engine performs a bounded number of linear passes, with no external cache. A local synthetic 600-month benchmark with 5% return and 2% inflation measured approximately 9 ms for the engine and 1.5 ms for result construction. A separate temporary single-goal Delta selection took approximately 29 ms in the MCP registry. These are isolated measurements, excluding network and browser latency. The frontend test renders the generic form and chart on the server. Production services, live MCP transport and browser interaction were not exercised.

## Future work

Phase 1C adds explicit saving and separately attributed observations. Confirm ownership, financial freshness, investment cash treatment and unique funding allocations before coordinating goals. Approved versions, plan baselines, actual observations, deviation monitoring and advanced liability models remain separate future capabilities.

## Coordinated projections

[Phase 3](financial-plans.md) reuses the effective rate and price calendar primitives. Existing calendar-eom policies and simulation fingerprints retain their single-goal meaning. Draft plans use explicit allocations and a separate month-end event policy. A saved simulation can seed goal terms without transferring its opening balance.
