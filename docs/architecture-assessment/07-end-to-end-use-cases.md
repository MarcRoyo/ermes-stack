# 07 · End-to-end cases

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

**Evidence boundary.** These are static paths for the supplied utterances. Each JSON object describes a valid candidate plan. No production prompt was submitted and no actual classifier decision or financial result is asserted. Tests cited below exercise controlled branches. For each new turn, R/RouterAgent.py:1041–1140 attempts subject retrieval including one query embedding and one Milvus search when healthy. The intended subject is finances, mapped to financial. An inconclusive lookup can add one LLM classification before one routing generation. Rejection, empty plans and unavailable services can change the outcome. Ordinary successful turns enqueue two conversation writes. A2A text is the original request in all cases.

## A · Mostra'm els meus comptes bancaris.

```json
{"agent":"financial","skill":"query_bank_accounts","arguments":{}}
```

With this decision the executor sends skill and no filters. F/FinancialAgent.py:176–180,620–631 validates an empty BankAccountFilters. F/bank_account_query.py:25–46 produces a join of bank_accounts to assets by asset_id, ordered by institution and IBAN. MCP creates the result and retrieves the same ID. It reads stored Delta data and does no account-provider lookup. No financial model call is needed. The response is a table titled Comptes bancaris or a localized empty/error response. A returned ID can become the latest financial selection despite the join lacking a journal snapshot.

## B · November movements, then explicit grouping

“Mostra'm els moviments bancaris de novembre.” followed by “Agrupa l'última selecció per categoria.”

```json
[
  {"agent":"financial","skill":"query_journal_entries","arguments":{}},
  {"agent":"financial","skill":"journal_category_distribution","arguments":{},"use_selection":true}
]
```

This array illustrates two independent decisions. F/journal_query.py:12–60 requires assentaments in the deterministic monthly pattern. The supplied moviments bancaris wording falls through to generate_sql for this first plan. November bounds and row eligibility therefore depend on model output. A supported individual-row SELECT creates snapshot S1. The router retains its ID. On the second new turn the planner sees agent availability. The router binds S1 for the optional report. The working tree additionally recognizes última selecció for declared reads even with a missing flag. The running router source check did not find that fallback.

```mermaid
sequenceDiagram
    participant R as Router
    participant F as Financial
    participant M as MCP
    R->>F: query_journal_entries with November text
    F->>M: generated SELECT
    M-->>F: S1 metadata then rows on get
    F-->>R: table with S1
    R->>F: journal_category_distribution with S1
    F->>M: group retained S1 rows
    M-->>F: S2 metadata then summary on get
    F-->>R: counts and totals without S2 ID
```

The report makes no additional date-model call. It groups only retained rows. If S1 was truncated, category totals cover at most 200 entries and a small S2 may itself appear untruncated. No compatible ID means the report cannot use the original source. An aggregate, expired or overwritten handle also fails. See M/financial_datasets.py:119–199 and F/FinancialAgent.py:305–318,639–650. ermes-orchestrator/tests/test_router_planning.py:711–732 tests the missing-flag fix with a mock card. F/test_journal_query.py:96 onward independently tests a misrouted grouping request with mocked transport and SQLite aggregation.

## C · Implicit filtering then sum

After the same November request, “Mostra'm només els superiors a 100 euros.” and “Quina és la suma?” introduce an implicit parent and then an implicit measure. **NOT IMPLEMENTED** as a reliable chained operation. No successful dependent plan is claimed.

```json
{"agent":"financial","skill":"query_journal_entries","arguments":{},"use_selection":true}
```

This illustrates a structurally expressible but rejected combination. The query skill has no accepts:selection tag (F/agent_skills.py:68–74). R/RouterAgent.py:1197–1203 rejects the flag. Without it, F/FinancialAgent.py:268–302 calls select_data(sql) without parent rows. A new request may undergo another embedding/search and SQL generation independently of November. It can replace the earlier handle. A bare sum may instead fall back to chat. Even direct MCP filtering of S1 yields a derived result with no new JournalSelection. Neither the full date constraint nor amount semantics can be inferred reliably from the metadata. No verified final sum exists.

## D · Interactive budget

```json
{"agent":"financial","skill":"create_budget","arguments":{}}
```

“Vull crear un nou pressupost.” enters intent and planning once. A2A starts a task with the scoped context. F/FinancialAgent.py:679–687 submits initial input to BudgetTasks. The name prompt has kind text. “Extraescolars gener.” qualifies as a short answer after punctuation normalization. The next prompt wants dates. “Del 2027-01-01 al 2027-01-31.” fits the continuation date grammar. “Canvia el nom a activitats gener.” matches a modification and F/budget_creation.py:94–119 recognizes the rename. “Confirma.” carries the latest interaction ID. Each accepted continuation reuses the same task/context. The final save uses workflow_id and writes a single budget if validation succeeds. The task completes and the active slot clears.

```mermaid
sequenceDiagram
    participant R as Router
    participant A as BudgetTasks
    participant D as Delta budgets
    R->>A: create_budget, scoped context
    A-->>R: input-required text
    R->>A: same task, name
    A-->>R: input-required date
    R->>A: date range
    A-->>R: preview with approval A
    R->>A: modify name
    A-->>R: revised preview with approval B
    R->>A: confirm B
    A->>D: save by workflow UUID
    A-->>R: completed
```

The successful path uses five A2A sends, one routing decision and no financial MCP business tool. Continuations require no new embedding, search or language model. SQLite records task transitions at both ends. History still uses MCP. O/continuation.py:30–76, F/budget_creation.py:150–220 and F/budget_tasks.py:50–91 implement the transitions. The related cross-repository test uses a more explicit quoted name and exercises restart, stale confirmation, duplicate delivery, status and cancellation. That test was skipped in this environment.

## E · Topic interruption

A question such as “Quin és el valor actual de la cartera gestionada?” is a new intent under resolve because of its form. It can enter the normal embedding/search and planning path. Candidate:

```json
{"agent":"financial","skill":"query_patrimony","arguments":{"view":"managed"}}
```

R/RouterAgent.py:1143–1148 requires a single-turn tag while another execution is active. F/agent_skills.py:157–164 publishes finance only for this skill. Therefore this plan would be blocked **before** financial A2A dispatch or MCP reads, with the active-task message. The budget remains active. A valid reply, task reference or /resume plus the answer can continue it. /new does not remove that execution guard. A free-form “continue” outside the expected answer grammar can require clarification. Without the active task, the query would read stored valuation columns through joins, with no demonstrated live pricing operation. This is partial interruption support, not general task suspension and switching.

## F · Earlier table

After multiple successful financial tables, a report plan like B can use only the last retained reference. The planner gets no ordered result history. selection_id is a protected argument and use_selection is boolean. No ordinal or named result selector exists in RoutingPlan. A new turn can incur the normal intent and planning work but cannot encode “the second table before this one”. MCP list_data_selections may still contain the data but lacks conversational association. A wrong latest journal snapshot could pass compatibility checks, while a latest account table fails. No deterministic earlier-table response is supported (R/graphs.py:14–36, R/RouterAgent.py:1083–1097,1121–1124,1251–1263, M/financial_datasets.py:201–222).
