# Journal category management

Ask “Mostra'm les meves categories.” The conversation shows the count and unresolved count. The read-only result preserves its original rows. The live Categories panel shows an expandable tree beside the selected path, economic class, status, description, direct dependencies and descendant impact. Narrow screens wrap the details below the tree. Selecting and expanding nodes stays local. A dialog previews each submitted change. The conversation records the selected action and response. Reopen after expiry or an uncertain network response.

## Storage and reporting

The existing categories Delta table retains id (the category_id referenced elsewhere), parent_id (nullable parent_category_id), name, description, sort_order and is_active (status). Only protected roots carry category_type. The economic codes income, expense and transfer are stable across renames and languages. The uppercase type is a compatibility projection for resolved records and an untrusted hint on unresolved records. New IDs are UUIDv7. Legacy IDs survive unchanged. New rows get UTC created_at and updated_at. Historic creation times remain null. The table version is the optimistic revision.

Sibling uniqueness uses Unicode NFKC, case folding and collapsed whitespace, including archived siblings. Accents remain significant. Only the approved migration initializes roots. A confirmed assignment or reviewed mapping classifies unresolved branches. Children require an active resolved parent. Moves keep the economic root. Restoring requires active ancestors. Archive active children first. Enabled current rules and all budget lines block archive. Archived children, disabled rules and historical rule revisions still block deletion. Journal entries allow archive. No operation cascades.

The journal stores one nullable direct ID. category_name is a historic label and may lag renames. Direct distributions group by ID and currency and use a representative stored name. Use resolve for the current path. For a monthly rollup, filter deduplicated entries by operation date, then call aggregate and select one ancestor or disjoint subtrees within a currency. Each entry contributes once at each level. Adding a parent to its descendants double counts. Monthly budget comparisons still use direct IDs. Different parents may have children of the same name.

Income and expense are personal reporting classifications. They do not determine debits, credits, account balances or balancing postings. No ledger accounts, import lineage, fingerprints or journal rows are rewritten. Transfers are excluded from consumption. Classify both legs explicitly. No pairing or reconciliation is inferred. Post-migration unresolved and uncategorized amounts are excluded from income and expense. Review these exclusions before relying on totals. Historical reports use today's hierarchy.

## Migration and rollback

Read-only local inspection found 30 active, parentless UUIDv4 rows at revision 31. One had an INCOME hint and 29 had EXPENSE. With no mapping the dry run proposes three new roots and leaves 30 unresolved, zero reassignments and zero dangling references. The 545 journal rows contained 214 direct references. Fourteen rule revisions contained 25 enabled current references and 137 historical or disabled references. Three budgets contained 29 line references. No recurring definitions or other live category foreign keys were found. External rule documents must pass active-ID validation at publication.

### Initialize only the roots

Run from ermes-stack with the updated financial agent running. The repository wrapper loads config.yaml. The command below is read-only. Reports contain private names and IDs.

```sh
poetry run python -m tools.compose exec -T financial-agent python -u categories.py /data
```

Check the proposed three roots, empty assignments and affected lists, 30 unresolved IDs, no issues and no dangling references. The inspected revision was 31. If the revision or report changes, review the new report before approval. An empty mapping preserves every existing classification decision. **Only after explicit approval**, take a verified Delta backup, pause other financial writes and run the following for the reviewed revision.

```sh
poetry run python -m tools.compose exec -T financial-agent python -u categories.py /data --apply-revision 31
poetry run python -m tools.compose exec -T financial-agent python -u categories.py /data
```

Expect revision 32, no proposed roots, 33 total categories in the manager and 30 pending. An initialization against an already initialized current revision is a no-op. A stale revision is rejected. After an interrupted response always inspect the current revision before considering a retry.

### Classify existing categories

Open the active workspace or choose **Actualitzar les categories**. Select **Despeses**, then **Crear categoria sota**, enter **Habitatge** and confirm. Expand **Pendents de classificació**, select **Aigua**, choose **Classificar** and select **Despeses / Habitatge**. Optionally select **Electricitat** and **Gas** in the dialog before confirming. The pending group is a display label. No synthetic row enters Delta or the historical result.

One confirmation covers the selected branch and up to 200 additional unresolved siblings. The server verifies all offers and the shared destination. Any invalid target, cycle, collision or revision conflict rejects the whole batch. A resolved branch can move only inside its economic root. Reopening the worksheet requests fresh offers through a bound read action. An expired session requires a fresh query. Historical results always show their original read-only pages.

An optional offline mapping can be previewed from the financial agent environment with `python categories.py "$ERMES_FINANCIAL_DATA_ROOT" --mapping reviewed.json`.

The mapping import is a JSON object keyed by existing UUID. Values are economic codes or parent UUID strings. Omit undecided IDs. Review the affected descendants as well as direct assignments. Unknown parents, cycles, collisions, archived ancestors and dangling references require repair before applying. An empty object initializes only the roots. Existing bank imports leave category IDs null. Rule import UUIDs accept both v4 and v7. There is no separate category import table.

Only after separate approval, quiesce writers, take a verified full Delta backup, rerun the dry run and append `--apply-revision N` to the reviewed command using its current revision (−1 for a missing table). The operation commits one categories version. Verify a fresh dry run, root types, all IDs, dependencies and unresolved totals before reopening writes. If verification fails before further writes, restore the saved categories version with Delta restore and revert the application versions under maintenance. After subsequent writes, assess new references first and use a consistent full backup or a reviewed forward correction. Never revert just the catalog if newer IDs are referenced.

## Contracts and deployment

The existing list_categories skill opens financial.category_management and financial.category_manager. add_category prepares a creation dialog. A signed manage_categories action handles create, edit, assign, move, archive, restore and delete. The MCP tools category_hierarchy and manage_categories share the agent data layer. The read returns paths, active state, classification, dependency counts and revision. The write requires a signed envelope. No SQL, arbitrary HTML or scripts are accepted as UI definitions.

The table carries the existing workspace and worksheet v1 descriptors. The tree worksheet uses save mode, period tree, ordered node keys, offered actions and destinations. The authenticated server validates the owner, conversation, active panel, result, revision, skill policy, caption and confirmation, then signs the resolved keys. The 120-second panel and 90-second signature windows are separate. A success follows the traced Delta commit. The refreshed worksheet replaces the live revision. The existing editor supports up to 500 nodes. Larger catalogs remain read-only, subject to result size limits.

Run the following only with deployment approval from ermes-stack using the existing Compose environment. Keep the forms secret private and the MCP endpoint internal. Rebuild only the affected services. Reopen the session to rediscover the card.

```sh
poetry run python -m tools.compose build mcp-server financial-agent orchestrator frontend
poetry run python -m tools.compose up -d --force-recreate --no-deps mcp-server financial-agent orchestrator frontend
```

All processes must share the same local financial volume and honor advisory locks. Catalog mutations take journal, categories, rules and budget locks in backup order. Journal assignments, rule publication and budget edits validate references while holding their respective locks. Preview reads across tables are independent snapshots. Out-of-band Delta writes, external copies and multiple tenants are outside these guarantees. The MCP container now needs read-only access to the existing forms secret. No model rebuild is required.
