# 04 · MCP server and selection infrastructure

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

M/MCPCustomServer.py:33–37,150–158 and final mcp.run block initialize FastMCP with the literal name “Dice Roller”, two registries and HTTP on 0.0.0.0:8182. M/poetry.lock pins fastmcp 2.13.1, mcp 1.22.0 and pymilvus 2.6.17. Read-only importlib.metadata inspection in ermes-stack-mcp-server-1 confirmed all three versions. The running orchestrator has fastmcp 3.4.11, mcp 1.30.0 and a2a-sdk 0.3.22. The running financial agent has mcp 1.22.0 and a2a-sdk 0.3.22. No package installation was performed. F/data_selection_client.py:54–161 initializes a streamable HTTP ClientSession for each operation and calls named tools. Decorators expose discovery metadata including readOnlyHint and destructiveHint on relevant operations. The financial agent does not dynamically choose from a list_tools response.

Transport functions map storage and validation exceptions into ToolError. Financial record functions in M/financial_records.py work against filesystem configuration and Delta via shared admin modules. DatasetRegistry combines query validation, SQL execution, retention and category updates. There is no uniform repository interface between all tools and storage. M/MCPCustomServer.py:926–1051,1053–1288 also exposes history persistence, intent administration and domain/subject resources. These belong to the orchestrator or administration paths. No user/session authorization check was found in the financial tool signatures or registry lookups. The identity fields of the history tool are not propagated into dataset calls.

## Financial tool inventory

Types below use s for string, map for JSON object, targets for list of strings, versions for string-to-string map. Changes and fields are maps. A lookup returns records with identifiers, fields and version snapshots or a target and candidates for disambiguation. Validation returns valid=true, saving returns saved=true. Edit responses can also contain changed. The handler line is in M/MCPCustomServer.py. The listed service is the source of validation and persistence behavior.

| Handler and line | Inputs | Purpose and result | Service and effects |
|---|---|---|---|
| check_financial_record 160 | kind:s, fields | Validate proposed entity, valid | financial_records.validate_financial_record:99, config schemas and existing relations |
| create_financial_record 172 | kind:s, fields | Persist confirmed entity, saved | save_financial_record:109, Delta asset, liability, bank, institution or investment relations |
| find_managed_investment_accounts 184 | targets, brokerage=false | Resolve investment snapshots | find_managed_records:152, read assets and investment tables |
| check_managed_investment_update 196 | versions, changes, brokerage=false | Validate changes | edit_managed_records:181, read current versions |
| update_managed_investment_accounts 208 | same | Commit changes | edit_managed_records with save, investment relations |
| find_bank_accounts 220 | targets | Resolve bank and asset | find_bank_records:259, Delta read |
| check_bank_account_update 232 | versions, changes | Validate bank edit | edit_bank_record:282, bank and asset checks |
| update_bank_account 244 | versions, changes | Save bank edit | edit_bank_record with save, Delta write |
| find_institutions 256 | targets | Resolve institution | find_institutions:363, institution table |
| check_institution_update 268 | versions, changes | Validate institution edit | write_institution:379, save false |
| update_institution 280 | versions, changes | Save institution changes | write_institution with save |
| create_dataset 292 | query:s | Independent SELECT result including rows | datasets.create, process cache only |
| list_datasets 312 | none | datasets metadata array | datasets.list, read cache |
| create_data_selection 318 | query:s, selection_id:s? | SELECT and return metadata | data_selections.create, Arrow or retained input, new cache item |
| list_data_selections 328 | none | selections metadata array | data_selections.list, process-wide |
| get_data_from_selection 334 | selection_id:s | Retrieve metadata plus rows | data_selections.get, no query rerun |
| assign_journal_category_by_selection 343 | selection_id:s, category:s | updated_rows:int, category_name:s | DatasetRegistry:243, locked journal overwrite |
| assign_journal_category_by_record_id 355 | record_id:UUID, category:s | same | DatasetRegistry:247, unique current ID lookup and overwrite |
| auto_categorize_journal_entries 367 | selection_id:s | five counts | DatasetRegistry:293, read rules/catalog and conditionally overwrite journal |

The alternate datasets pair and list_data_selections are published facilities. The ordinary financial client uses create_data_selection and get_data_from_selection. F/financial_entry_common.py:57–75,128–147,217 onward and F/financial_entry_{bank_accounts,managed_investment_accounts,institutions}.py bind the record tools. Brokerage uses a flag on the investment path. M/financial_records.py:36–123 separates bank fields from asset fields, normalizes identifiers and checks conflicting relationships. A validation result alone is not a reservation. The saving tool accepts fields and kind without a confirmation token.

**PARTIAL coverage.** Accounting entries are imported statement records. No bank transfer execution, live bank balance fetch, brokerage order execution or dedicated budget/goal CRUD tool appeared in this inventory. financial_goals is queryable through the SQL allowlist. budgets is absent there. Budget and goal handlers operate directly on Delta. Category creation and statement ingestion also bypass MCP (F/categories.py:42–57, F/journal_entries.py:205–288).

## Selection representation and lifetime

M/financial_datasets.py:25–75 parses one DuckDB SELECT with sqlglot. It checks unqualified tables and functions and rejects unsupported relations, CTEs, subqueries, INTO and set operations. Allowed sources include journal_entries, categories, bank_accounts, financial_goals, assets, liabilities, intitutions (spelling in code), investment_accounts and managed/brokerage subtype tables. The function list includes COUNT, SUM, AVG, date operations and string functions. A new DuckDB connection disables external access, uses two threads and a 256 MB limit. Tables are registered from Arrow. A five-second interrupt timer covers SQL execution after loading. There is no equivalent total deadline on all storage work in this function.

M/financial_datasets.py:91–212 defines two levels of state.

* A UUID4 string keys a dictionary entry containing a display dataset and optional JournalSelection. Display rows are lists of strings or null. Metadata includes id, columns, row_count and truncated. Oversized or absent LIMIT is rewritten to 201 for overflow detection. Only 200 visible rows are stored. A requested smaller limit is respected. An explicit LIMIT 200 can hide the existence of further rows. Order follows query output, with no default chronological ordering guaranteed.
* A trackable query must read only journal_entries, without joins, grouping, DISTINCT, HAVING, QUALIFY, aggregates, windows or reserved row-position references. The initial query appends a hidden position column. Arrow take reconstructs **complete source rows for visible positions** even when the display query projects fewer columns. JournalSelection(version:int, keys:tuple[tuple,...], rows:pa.Table) stores the Delta version and complete row tuples. It is not merely a record_id list.
* An input selection must exist, contain a journal snapshot and have a journal-only query. The server queries those retained rows without refreshing the journal. A derived result is registered with a fresh ID but cannot itself acquire trackable rows through that branch. No parent ID, query text, date bounds, owner, session, creation time or named history is stored. The display and snapshot stay unchanged after journal writes.
* Each registry holds 100 entries. On insertion at capacity the first inserted key is evicted. Reads do not refresh position. There is no time TTL, durable backing, individual delete tool or update-in-place tool in this implementation. Restart clears memory. A lock protects dictionary access inside a process. Another worker cannot reconstruct a handle from Delta.

For updates, journal_selection_for_update:214–242 takes the journal import lock, checks the **whole table version** and uses a Counter of full row tuples to match multiplicity. Empty, missing, stale or unmatched rows fail. _resolve_category:267 matches ID then normalized name, requiring a unique result. _assign_category:285 replaces category columns and overwrites the table. The direct UUID path bypasses selection version checks and requires exactly one current row. auto_categorize_journal_entries:293–344 applies enabled deterministic rules against active categories, skips already assigned rows, counts conflicts and unmatched entries, and writes only if assignments exist. It reports updated_rows, already_categorized_rows, unmatched_rows, conflicting_rows and skipped_inference_rules.

Thus generic display data and retention mechanics are reusable in shape. Table access, hidden row tracking, compatibility checks and writable semantics are financial-specific. **NOT IMPLEMENTED** in this registry are cross-domain typed selection ownership, arbitrary result chaining and conversational resolution of older snapshots.
