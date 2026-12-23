# Activity workspaces v1

## Using the pilot

**The conversation tells the story of the interaction, the result viewer shows what Ermes found, and the workspace enables the user to continue working.**

Sign in and ask “Digues els meus assentaments contables de desembre”. Chat shows **Moviments del diari** with the returned count. **Ver resultado** opens a read-only modal. **Abrir espacio** activates the journal panel with metrics and the eligible **Llista totes les categories** action. It reads the whole catalog. Local row focus never authorizes or filters a query.

Ask “Llista els assentaments contables de desembre sense categoritzar”. In the isolated fixture dated 23 December 2031, A contains December 1 and 31. B contains only December 31. Both workspace buttons point to revision 2 when no row was selected. The first result button still shows both rows. Both spellings work. The agent resolves the local year and uses a half-open operation-date interval plus category_id IS NULL for B. Partial counts describe retained rows only.

Switch with the collapsible vertical list. The journal panel is labeled **Diari**. Expand **Transcripción de voz** to see voice input. Closing a panel retires its workspace link. A new request returns to Chat. **Revisar consulta para actualizar** copies the original question for review. Resubmission is a fresh query under current context. An explicit refresh can replace local focus. Ordinary requests protect focused panels.

## Responsibilities

| Object | Owner and meaning |
|---|---|
| Activity definition | Agent card extension discovered and checked against the agent's own skills. Versioned type and localized presentation. |
| Activity instance | Server-issued opaque ID suggested at registration. Navigation sets active focus. A successful replacement retains it. Two independent results may have the same type. |
| Conversation | Existing session and principal, with the ordinary transcript, offers, receipts and continuation logic. |
| Workspace | A revision points to one result in an activity instance. The pilot uses one panel per instance. Six panels per authenticated connection, oldest unprotected panel evicted first. |
| Result | The agent's existing selection handle remains private. The client gets a new opaque result ID per revision and a compact assistant message reference. |
| A2A task or workflow | Existing agent or execution repository state. Closing a panel cannot cancel a task, submit approval, or change pending state. |

The browser renders escaped text cells in pages of 25. One server snapshot serves both surfaces. A local row index is never an agent argument. Legacy clients retain the Markdown renderer. The server validates table, metric and action descriptors against the agent card and selection. Unknown components, foreign skills and mismatched handles cannot register a workspace.

## Contracts

AgentCard extension URI `urn:ermes:activities:v1` with example params below.

```json
{"activities":[{"version":1,"type":"financial.transactions","locale":"ca","label":"Gestió de moviments","description":"Consulta els moviments del diari.","skills":["query_journal_entries","list_categories","assign_journal_category_by_selection"],"workspaces":["journal"],"icon":"table"}]}
```

A successful table DataPart adds `urn:ermes:workspace:v1`. Its result_ref must equal the selection_id on that same table. Sibling offers still use [the existing contract](responsive-actions.md).

```json
{"version":1,"activity":"financial.transactions","type":"journal","scope":"ledger","partial":false,"title":"Moviments del diari","description":"Resultat de la consulta","result_ref":"example-private-handle","ttl_s":60,"components":[{"type":"metric","label":"Files visibles","value":"20"},{"type":"table"},{"type":"actions"}]}
```

session.synced advertises feedback_v1, workspace_v1 and result_v1. New message.commit clients opt into all three. preserve_workspaces lists focused panel IDs. replace_workspace requests an explicit refresh. Reuse requires the same authenticated socket, conversation, agent, skill contract, activity definition, workspace type and agent scope (ledger or private parent selection). Pending plans, drafts and active executions bypass registration. Small ordinary tables stay inline. Tables over 25 rows can use the viewer without an activity.

assistant.message.completed carries result_ref, retained in the existing event history. execution_id is the server turn message ID. Example with illustrative opaque IDs follows.

```json
{"result":"r2","title":"Moviments del diari","agent":"financial","execution_id":"m2","created_at":"2031-12-23T09:00:00+00:00","row_count":1,"workspace":"w1","revision":2}
```

generation.progress carries the private live workspace descriptor (stage workspace, id, revision, activity, activity_label, agent, result, components, actions, title and TTL). The client joins by command correlation and activates only on user navigation. Losing this best-effort control leaves the historical reference available but can disable the workspace link. No action tokens are persisted.

result.page.v1 is a connection-local request and response correlated by command ID. Send result and zero-based page, plus workspace and revision for live panels. The server returns status ok with columns, rows, row_count and created_at, or stale, denied or expired. Unknown IDs and expired snapshots are indistinguishable. No event replay, model call, receipt or domain query occurs. Submitted offers and confirmed edits use the existing committed user label and assistant response path.

An example payload for workspace.navigate.v1 follows. Operations are activate, chat and close. A monotonically increasing connection-local sequence and matching revision protect navigation. There is no model call, receipt or generation for navigation.

```json
{"operation":"activate","id":"opaque-panel","revision":1,"sequence":2}
```

The server can resolve the active opaque panel to the instance, result and source agent. Table rows stay out of ranking and Planner prompts. Confirmed edits send only verified identifiers and category metadata to the owning agent. Existing recent_results and agent selection resolution remain independent. Future opt-in A2A context could carry verified opaque handles only to their owning agent. A future lexical boost could break near ties after global retrieval, retaining mandatory candidates, expansion and all unrelated domains.

## Lifetime and safety

| Event | Behavior |
|---|---|
| Switch or close | Only the active matching panel can redeem its bound offers. Closing removes its view. Other tabs and workflow state remain. |
| New claimed turn | Existing single-use offers are consumed or invalidated. Previous views remain visible as stale. Only a new agent result can issue fresh offers. |
| TTL, changed contract, revoked eligibility, active task or pending confirmation | Recheck before dispatch, reject without Planner fallback. The server clock is authoritative. |
| MCP eviction or external Delta update | No live notification channel. Views are explicitly snapshots even during the 60-second interaction window. Remembered reference eviction blocks redemption. The sole direct read is independent of the snapshot and fetches the current global category list. A confirmed edit requires a current selection version. |
| Disconnect, reconnect, refresh, expiration, logout or restart | No restoration of panels or offers. Server offer redemption also checks a socket nonce. Browser state resets. Replayed result links report expiration on the new connection. Existing durable receipts and tasks retain their own lifecycle. |

The [single-user login](responsive-actions.md#local-sign-in) establishes authenticated ownership at the orchestrator. Possessing a panel ID confers no authority. The ordinary direct validator still checks origin agent, endpoint, skill contract, policy, protected inputs, enabled domain, owner, session, confirmation and attachments. A panel adds revision, active focus, connection, expiry and source contract checks. The protocol is single-account and does not provide tenant isolation inside financial storage.

### Reviewing and changing categories

Ask “digues els assentaments contables de desembre” for the whole month or “llista els assentaments contables de desembre sense categoritzar” for uncategorized entries. Open **Diari**. Each row starts with its current category. Change any row directly, or check rows across pages and use **Asignar a selección** to give them one category. The header checkbox toggles the current page. You can override individual rows after a bulk choice. Unchecking a row leaves its staged change intact.

Changed rows show an accent, the original value and **Deshacer**. Restoring the original category removes that change. **Limpiar** clears the entire draft and selection. **Aplicar** counts all changed rows across pages. Review the before and after values for each row and choose **Confirmar** for one submission. Chat records the requested category counts and the agent's actual outcome. Requery to see current data. Historical results stay unchanged.

Clients and server negotiate workspace_edit_v1. The financial agent performs one extra catalog read for eligible results and supplies urn:ermes:table-editor:v1 with the display and value columns, record key, write skill, argument and active choices. Missing or truncated catalogs and incomplete selections remain read-only. The orchestrator keeps the record mapping private and supplies original values and choices. The browser sends message.commit with edit containing workspace, revision, result, confirmed and changes. Each change contains an absolute zero-based row index and a choice ID.

The edit binding is single-use, scoped to the authenticated connection and conversation, and expires after 15 minutes or another turn. The orchestrator checks the active view, revision, latest reference, skill contract, endpoint, permissions, workflow and summary. It binds each row to its original category and stable record ID. The existing assign_journal_category_by_selection skill receives a protected workspace_subset envelope. MCP assign_journal_categories validates the entire batch under the journal lock, including membership, unique IDs, original values, active category IDs and names, and journal version. One Delta overwrite commits all changes. The selection version prevents a second commit against an old snapshot. After an uncertain response, verify current data before retrying. This deployment assumes the existing single-account journal and trusted internal A2A and MCP services.

## Snapshot limits and scoped verification

Each authenticated socket retains up to 24 immutable snapshots for 30 minutes, with an estimated 8 MiB total cell budget (UTF-8 bytes plus 64 per cell). Python overhead varies. Access and registration prune expired entries. Oldest snapshots are evicted first. An oversized result receives an explicit size warning. Closing a panel does not evict snapshots. There is no disk migration or background prefetch. Eligible editing adds the category read described above. Registration costs a linear pass over returned cells. Opening a page adds one socket round trip.

With an existing authenticated stack and isolated test data, run from ermes-stack after deployment approval.

```sh
poetry run python -m tools.compose build mcp-server financial-agent orchestrator frontend
poetry run python -m tools.compose up -d --no-deps --wait mcp-server financial-agent
poetry run python -m tools.compose up -d --no-deps --wait orchestrator frontend
```

Reconnect, run both requests above and compare the two modal timestamps and counts. Check that opening each surface sends only navigation or page commands. Check the original link after reconnect, then try an unrelated request. No llama.cpp rebuild is needed.

## Measurement and rollback

workspace.register spans include workspace.reused and conversation.summary_bytes. result.page spans record result.status. Browser interactionMetrics tracks submission to completed summary and reference. ResultTable exports resultMetrics for fetch, render, first page and expiry. Compare routing and MCP traces per request. The fixture observed two mocked Planner calls and two DuckDB selection calls total, including inspection and activation. Live MCP counts and browser timings remain unmeasured.

### Earlier prototype baseline

The following measurements predate paged snapshots.


The frontend interactionMetrics object retains submit, acceptance, first useful DOM commit, terminal, offer acceptance, direct starts and bypasses. Workspace counters record opening, refresh, switch, close, explicit close without recorded selection or submitted action, and rejected bound offers. Last open and refresh measure submit to React layout effect. Last render measures terminal handling to layout effect. Switch measures local navigation to layout effect. No optimistic result counts as a financial commit. These are local diagnostics, not durable analytics. Phoenix schemas and experiments are unchanged.

Offline checks used synthetic data only. With Node 24, 100,000 six-panel reducer switches averaged 0.44 µs. Production React static rendering of the trusted workspace body with 20 synthetic rows, two columns and a metric took 4.02 ms median and 4.98 ms mean over 30 iterations after five warmups. Verified 20 selectable rows and escaped script text. These exclude browser layout, network, server processing and model latency. No interactive browser or live inference benchmark was run.

Run the orchestrator pytest suite including the sibling agent integration dependencies, backend tests, financial-agent unittest discovery, frontend typecheck and `node tests/workspaces.test.mjs` with Node 24. For rollback, revert the frontend to omit workspace_v1 and navigation, then restore the previous agent and orchestrator code. Reconnect to drop ephemeral state. No data migration or model change.

Deferred possibilities include a global command palette, personalized action ordering, generic input forms, agent-owned versioned read preparation, linked panels and cross-agent interaction with explicit consent and scoped references. Speculative prefill stays disabled pending evidence of safe cancellation, privacy and resource headroom.

## Còpies · Delta backup workspace

The Config Agent skill `manage_backups` opens activity `system.backups` for creation, restore and browsing. Try “vull crear una nova copia de seguretat de Ermes”, “vull restaurar una copia de seguretat” or “digues els backups que tinc al meu disc dur”. The skill only opens the workspace. The authenticated client lists packages through `workspace.backups.v1`. No Planner or agent can commit a backup by sending a text reply.

### Use and export

1. Choose a folder. The initial list includes the backup root and its immediate subfolders. The root is the default save location. Enter a new subfolder name to create it with the next confirmed backup.
2. Choose **Crear copia** and review the destination and tables. **Confirmar copia** writes the package. Wait for the success message before copying the ZIP elsewhere.
3. To restore, put a trusted Ermes ZIP in the configured directory or an immediate subfolder, retaining the generated filename. Choose **Actualizar**, then **Restaurar** on that package. Review all affected tables, including any live tables absent from the archive. **Confirmar restauración** replaces the live Delta data. Reconnect and repeat open queries after restoration.

The default host folder is `${ERMES_DATA_ROOT}/backups`. Optionally set `env.ERMES_BACKUP_DIRECTORY` in config.yaml to a dedicated absolute path outside the data tree, for example a mounted external disk. Ensure it is mounted and writable by the host user before starting the stack. The workspace sees this directory only. Keep backups private. The ZIP is unencrypted and includes financial data, conversation data and retained historical files. Checksums detect corruption. Only restore packages from trusted sources.

### Scope and recovery

Each `ermes.delta.v1` ZIP includes a UTC timestamp, table locations and versions, SHA-256 checksums, and all files in each live top-level Delta table directory, including Parquet, checkpoints and transaction logs. The two roots are documented in [the Delta model](DELTA_DATA_MODEL.md). History already removed by vacuum cannot be recovered. The package excludes credentials, JSON configuration, attachments, model files, SQLite workflow state, telemetry, caches and old recovery directories. Restore limits are 200,000 files and a 32 MiB manifest.

The orchestrator restricts requests to the authenticated connection and active workspace revision. A separate service token protects the MCP storage endpoint. A preview is valid for two minutes and one use. Package changes or live version changes require another review. The workspace expires after 30 minutes. Package transfers use disk on the host. Plan for space for both the live data and staged copy.

Use a quiet maintenance window for restore. Stop independent writers and avoid running queries while replacing tables. Ermes holds the participating write locks, verifies the staged files, moves previous tables into `.before-restore-<id>` inside each affected data root, then installs replacements. A normal installation error triggers reverse renames. A sequence of filesystem renames across two volumes cannot guarantee an atomic switch during a machine crash. If interrupted, stop writers, inspect both roots and retained directories, and verify table versions before resuming. Keep the recovery directories until the restored installation has been verified.

### Scoped rollout

After deployment approval, run from ermes-stack. The Compose wrapper initializes the backup folder and dedicated service token. Start storage and discovery before the orchestrator.

```sh
poetry run python -m tools.compose build mcp-server config-agent orchestrator frontend
poetry run python -m tools.compose up -d --no-deps --wait mcp-server config-agent
poetry run python -m tools.compose up -d --no-deps --wait orchestrator frontend
```
