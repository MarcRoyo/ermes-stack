# 03 · Financial agent

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

F/FinancialAgent.py:453–480,679–697 constructs a Uvicorn A2AStarletteApplication on port 9997 with FinancialHandler, FinancialAgentExecutor and BudgetTasks. Card version 1.0.0 advertises text and application/json input, text output and streaming=false. The actual message may also contain a DataPart. F/agent_skills.py:29–165,171–245 supplies skills and extension metadata. There is no independent general planner here. execute checks current_task first, then dispatches structured skill IDs. invoke also recognizes a small text command set. Model calls are specialized for extraction or query generation.

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant F as FinancialAgentExecutor
    participant L as Model
    participant M as MCP
    participant D as Delta
    participant W as BudgetTasks
    O->>F: TextPart and skill DataPart
    alt journal or account report
        opt SQL or date extraction needed
            F->>L: constrained question
            L-->>F: SQL or date bounds
        end
        F->>M: create_data_selection
        M->>D: read tables unless using retained rows
        M-->>F: metadata
        F->>M: get_data_from_selection
        M-->>F: rows
        F-->>O: text and table
    else budget creation or continuation
        F->>W: turn with context and message identity
        opt current confirmation
            W->>D: save_budget
        end
        W-->>F: Task snapshot
        F-->>O: Task status and interaction
    end
```

## Complete published inventory

Public parameters exclude the ordinary user text. A dash means no extra planner field or no dependency in that column. ? denotes optional. Q means create_data_selection followed by get_data_from_selection. Record and edit groups expand in section 04. Every result includes human-readable text or a task status message. R/W denotes domain effects, even though read queries register ephemeral results. Last column lists multi-turn mode and actual confirmation. The extension sets requires_confirmation=false for all 19 skills. Confirmation in the last column is implemented by the agent.

| Skill | Purpose | Public arguments | Internal inputs | Additional output | MCP | Effect | Selection | Turns / confirm |
|---|---|---|---|---|---|---|---|---|
| list_budgets | Period list | — | root | table | — | R | — | one / no |
| create_budget | Create period budget | — | task, context, interaction, text | Task | — | W | — | task / yes |
| edit_budget | Modify budget | — | draft, reference, version | draft | — | W | — | draft / yes |
| create_financial_goal | Save target | — | fields, draft, goal ID | draft | — | W | — | draft / yes |
| list_financial_goals_with_status | Compare targets and valuations | — | root, local date | table | — | R | — | one / no |
| list_accounting_entries | All imported entries | — | fixed SQL | table | Q | R | — | one / no |
| read_attached_file | UTF-8 or XLS to Markdown | — | session_id, attachments | — | — | R | — | one / no |
| import_attached_file | Import statements | — | session_id, attachments | summary | — | W | — | one / no |
| query_journal_entries | Filter or summarize entries | record_id? | text, SQL | table | Q | R | — | one / no |
| query_bank_accounts | Exact account matches | filters? | BankAccountFilters | table | Q | R | — | one / no |
| add_category | Create category | name, type, parent_id?, description?, is_active?, sort_order? | CategoryRequest | ID in text | — | W | — | one / no |
| list_categories | Ordered category list | — | fixed SQL | table | Q | R | — | one / no |
| assign_journal_category_by_selection | Assign to saved rows | category | selection_id | count in text | same name | W | required | one / no |
| assign_journal_category_by_record_id | Assign one entry | record_id, category | UUID validation | target in text | same name | W | — | one / no |
| auto_categorize_journal_entries | Apply rules | — | selection_id | counts in text | same name | W | required | one / no |
| journal_category_distribution | Counts and sums | — | selection_id? or date bounds | table | Q | R | optional | one / no |
| financial_entry | Create financial entity | — | inferred kind, draft, fields | draft | record group | W | — | draft / yes |
| edit_financial_record | Update supported entity | — | draft, targets, versions, changes | draft | edit group | W | — | draft / yes |
| query_patrimony | Holdings by group | view | fixed join or list | table | Q | R | — | one / no |

Evidence for dispatch and output is F/FinancialAgent.py:133–329,330–452,485–688. Budget, goal and category paths use local services. Attachment paths require one matching nonsymlink file (lines 81–90). Statement work goes through F/journal_entries.py:205–288. F/financial_entry.py:36–104 handles missing kind, retains original_request and delegates to entity-specific functions. F/financial_entry_common.py:21–75,75–228 extracts allowed fields, resolves institutions, validates drafts and calls named tools. Edit supports bank, managed, brokerage and institution with entity-specific limits. Generic assets and liabilities lack that edit path. F/financial_entry_goals.py:39–76 checks ready on approval and saves locally. F/financial_entry_budgets.py:15–106 supplies extraction and the separate budget editing path.

## Selection-dependent behavior

The router consumes use_selection. F receives only selection_id when bound. JournalSelectionRequest validates a UUID for bulk writes. The optional report passes a string to select_data. It does not enumerate MCP datasets or independently choose a prior ID. F/FinancialAgent.py:69–73,558–646 recognizes certain grouping phrases and can redirect an auto-category, selection assignment, list or query plan. It cannot retroactively bind a missing reference. A selection word without an ID triggers “Torna a seleccionar els assentaments abans d’agrupar-los.” Failure after a bound read produces a different message containing “assentaments comptables” (lines 305–318). A message alone cannot identify which router branch lost context.

F/FinancialAgent.py:101–121,587–622 also detects a narrow explicit entry edit inside a selection plan. Ambiguous IDs can lead to clarification. The record skill uses verbatim planner fields. The MCP update checks exactly one matching entry. None of these layers implements conversational disambiguation among older tables.

F/journal_query.py:31–94 handles recognized list/month wording deterministically, otherwise generates SELECT text from the current question and schema. Explicit record filtering validates UUID before interpolation. F/journal_query.py:95–159 asks for inclusive ISO start/end bounds for an unscoped distribution. The selection branch bypasses date extraction and uses fixed COUNT(*), SUM(amount), currency grouped by category_name and currency, displaying missing categories as Uncategorized. It removes the result selection_id so a summary does not replace its input. Additional date words on this branch do not add a filter. The report returns signed totals per currency with no conversion. A general query returning aggregates has different retention behavior.

## Interactive budget

F/budget_creation.py:41–84,94–149,150–220 implements a private Draft. Missing fields are name, period_start and period_end. Deterministic patterns recognize quoted names, short bare answers, explicit modifications, ISO dates, currency, income, savings and status. F/budgets.py:29–67 validates date order and values. The workflow asks in its selected language and changes from collecting_information to awaiting_confirmation with a revision-specific confirmation ID. A change invalidates the previous approval. Cancellation discards the active interaction. Confirmation must carry the current interaction ID. Defaults can yield a stored budget with business status draft despite a completed creation task.

BudgetTasks.turn opens SQLite BEGIN IMMEDIATE, checks context, message replay and active workflow, advances the draft and stores both private draft and public task snapshot. Completed and cancelled map to completed and canceled. Other draft statuses, including failed save, map to input-required in this adapter. A repeat can discover a previously persisted workflow UUID before attempting another save. F/budgets.py:69–100 takes an exclusive file lock, requires UUIDv7, treats identical content as a repeat and checks original timestamps for edits. This provides recovery across some lost acknowledgements. SQLite and Delta have separate commits. Restart continuity depends on retained stores and the original remote task identity (F/budget_tasks.py:16–107).
