# Monthly budgets and financial monitoring

## Pilot

Ask “Vull veure com van les finances aquest mes.”, “Vull veure les finances del mes de novembre.” or “Vull comparar les despeses d'aquest mes amb el pressupost.” The read-only skill `monthly_financial_overview` publishes `financial.budget_monitoring` with a `monthly_overview` workspace. Open Finances to see the budget ID and state, planned and recorded amounts, savings deviation, exclusions and coverage. Each category shows remaining funds, utilization and exceptions. Veure moviments uses the existing journal skill and MCP select_data with the original month, currency and category. This live query can include duplicates or newer rows. Uncategorized amounts appear separately in the metrics.

Ask “Vull crear un nou pressupost mensual.” The skill `plan_monthly_budget` opens Pla under `financial.budget_planning` with a `monthly_plan` workspace. Select a target, enter income and compare expenses against any of the twelve months preceding the original query month. Change reference freely. Copiar transfers one nonnegative historical amount. Enter zero for an explicit zero limit or clear a cell to omit it. Review highlighted changes, totals and savings before confirming Desar esborrany. A changed target prompts before discarding edits. Reopen for a different history window. Unsaved inputs live in browser memory.

Existing drafts load for revision. Approved and closed monthly records are read-only. Overlapping periods and inactive lines can block saving. Legacy headers without lines show the implied total when income and savings are available. Saving a legacy draft recalculates savings from its new lines. Use the existing confirmed edit_budget conversation separately for approval.

## Accounting and coverage

- One shared global ledger and one reporting currency, default EUR. Other currencies are skipped without FX conversion. Operation dates are calendar dates through today in ERMES_TIMEZONE, default Europe/Madrid. A month without a year uses the current local year.
- The agent scans the selected month and preceding twelve months from a Delta journal snapshot. It uses each category directly once, without rolling children into parents. Repeated record IDs or fingerprints are counted once. Missing identifiers and distinct copies of the same movement can defeat deduplication.
- In the category manager select Ingressos or Despeses to change the reporting sign for the entire branch. Confirm the change and reopen the monthly report. The nullable root setting `invert_sign` defaults to false for income and true for expenses, including existing catalogs. Reversing a sign multiplies by −1 and preserves offsets. Stored movements, budget inputs and historical result snapshots stay unchanged. Current reports and planning history use the current setting for all months.
- Actual income rows show the signed difference from their target in Estat. Disponible and Consum apply to expenses only. When older budgets include income or transfer lines, the report sums only expense lines and derives projected savings from expected income less planned expenses. The saved budget is unchanged. Refunds offset expenses when posted to the corresponding expense category. Uncategorized entries are excluded from both totals. After migration unresolved categories are excluded too. No eligible postings means unknown actuals. A missing budget or line has no limit. Utilization is undefined at zero.
- After [category migration](category-manager.md), the economic root determines classification. The following legacy behavior applies only before migration. Category descriptions can specify exactly `ermes:transfer`, `ermes:settlement`, `ermes:asset`, `ermes:investment` or `ermes:refund`. The first four are excluded from consumption and reported separately. A short set of exact translated category names also maps to roles in monthly.py. The nearest recognized category or ancestor wins. Classify both legs. The journal lacks reliable pairing, settlement, investment and reversal flags. Check classifications before interpreting savings.
- Coverage shows journal version, latest import timestamp for eligible postings, open periods, skipped rows, missing audit links and possible staleness after seven days. Averages require at least three past months with observed first and last day postings for each account seen in the window, identified movements and completed imports without recorded conflicts or rejects. This proxy can omit quiet months and cannot prove that every statement was imported. Separate category, import and budget reads can change independently.
- For future goals, derive historical savings and deviations by period from recorded income and expense plus the applicable plan. Track explicit goal contributions separately once allocation rules exist. Investment totals alone do not identify a goal.

## Contracts and safeguards

The standard workspace and immutable session result carry metrics, table and actions. The optional urn:ermes:worksheet:v1 extension supplies row navigation or editable entries, period presets and bounded history. The pilot supports up to 500 keys and 240 preset months. Larger descriptors fall back to results without worksheet actions. Local reference changes, copying and arithmetic make no Planner calls. Reopen after session loss, snapshot eviction, expiration or revision conflicts.

The orchestrator binds the agent contract, owner, conversation, revision, result and action to the socket for up to 30 minutes. It signs validated submissions with a dedicated shared secret. The agent checks the signature and 90-second issue window and rechecks scope, category eligibility, revision and decimal amounts. Browser totals and history carry no write authority. A rejected validation can be corrected while the binding remains valid.

The existing budgets Delta table gains nullable scope, source and lines on write. Each line contains a stable category_id and decimal128(20,2) planned amount. Header, UUIDv7, timestamps, computed planned savings and lines commit together under the budget lock. No journal totals are persisted. All writers must honor the shared file locks. If a response is lost, reopen and inspect the saved revision before retrying. Existing workspace spans and result fetch/render metrics remain available.

## Scoped deployment after approval

From ermes-stack with the existing dependencies running, verify the shared data root and reporting currency. The wrapper initializes auth/forms with restricted permissions and mounts it read-only into both consumers. Coordinate their restart and refresh the browser.

```sh
poetry run python -m tools.compose config --quiet
poetry run python -m tools.compose build financial-agent orchestrator frontend
poetry run python -m tools.compose up -d --no-deps --wait financial-agent
poetry run python -m tools.compose up -d --no-deps --wait orchestrator frontend
```

Check the pilot reads and planner without confirming a production save. Test a full save and revision on isolated data. No model rebuild or new MCP tool is required.
