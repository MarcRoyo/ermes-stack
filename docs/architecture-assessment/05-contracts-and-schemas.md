# 05 · Contracts and schemas

**Evidence key** — O = `ermes-orchestrator/ermes_orchestrator/`, R = O + `agents/RouterAgent/`, F = `ermes-agents/agents/financial-agent/`, M = `ermes-mcp/`, B = `ermes-backend/ermes_backend/`, S = `ermes-stack/`, T = `ermes-telemetry/`. File references use working-tree line numbers. Unqualified code findings are **IMPLEMENTED** by static inspection. **CONFIGURED** means declared settings, **PARTIAL** indicates a boundary, **NOT IMPLEMENTED** means absent in this scope, **DOCUMENTED** means prose only and **UNKNOWN** means insufficient evidence. Examples are synthetic, never production captures.

## Edge and runtime

B/realtime/websocket.py:222–250 and O/realtime/websocket.py:460 onward expose /v1/ws at each hop. O/realtime/protocol.py:7–27 defines CommandEnvelope(version:literal 1, type:str, id:str, session_id:str, timestamp:datetime). EventEnvelope adds sequence:int ≥1 and optional correlation_id. O/realtime/commands.py:12–72 forbids extra payload fields. session.sync takes optional last_sequence. message.commit requires keyboard source and text, with up to ten file_id UUID references. Text can be blank with attachments. draft_id and nonnegative revision must appear together. They describe the input editor, distinct from a financial draft. reply_to_task is optional ReplyReference(task_id:str, interaction_id?:str, context_id?:str).

```json
{"version":1,"id":"cmd-1","type":"message.commit","session_id":"demo","timestamp":"2026-12-20T10:00:00Z","payload":{"source":"keyboard","text":"Llista els pressupostos","attachments":[]}}
```

O/realtime/events.py:159–196 uses message_id and generation_id strings, optional reply_to on started, delta text on assistant.message.delta and IDs on completed. Error payloads have code, message, retryable=false and optional details. B/filestorage.py:11–34 defines POST /v1/filestorage/files with raw body, filename and optional session_id, returning StoredFile(id:UUID,name:str,size:int), HTTP 201. Compose mounts the same store read-only at /attachments in orchestrator and agent. The planner sees counts. Authorized attachment handlers get the conversation ID and file references (R/RouterAgent.py:1181–1186).

## Published skills versus private schemas

O virtual environment inspection via importlib.metadata returned a2a-sdk 0.3.22 and mcp 1.30.0. Installed a2a.types.AgentCard.model_fields["protocol_version"] defaults to 0.3.0. F/requirements.txt pins a2a-sdk[http-server] 0.3.22 and mcp 1.22.0. The installed agent test libraries are separate from the deployed image. The card's version 1.0.0 is application metadata. R/skill_manager.py:14–93 and F/FinancialAgent.py:453–471 use standard AgentSkill records plus custom urn:ermes:skills:v1 and urn:ermes:interaction:v1 extensions. The latter declares multi_turn, supports_resume, supports_cancel and supports_modification for create_budget.

Actual serialized edit_budget skill followed by the separate assign_journal_category_by_selection extension value, extracted from F/agent_skills.py without starting a server:

```json
{"description":"Edit a budget by name or ID after confirmation.","examples":["Modifica l’estalvi del pressupost de gener"],"id":"edit_budget","name":"Edit budget","tags":["finance","budgets"]}
```

```json
{
  "inputs": [
    {
      "name": "category",
      "type": "financial.category_reference.v1",
      "description": "Category name or ID",
      "required": true
    }
  ],
  "outputs": [
    {
      "name": "response",
      "type": "common.text.v1"
    }
  ],
  "exclusions": [
    "A journal entry identified by record UUID"
  ],
  "preconditions": [
    {
      "id": "selection",
      "description": "A journal selection is available"
    }
  ],
  "effects": [
    {
      "id": "assign_journal_category_by_selection",
      "description": "Use only when the user refers to a previous selection. Assign the category to all selected rows."
    }
  ],
  "execution": {
    "side_effect": "write",
    "idempotent": false,
    "requires_confirmation": false,
    "required_permissions": []
  }
}
```

Input descriptors hold name, semantic type, optional description, required and verbatim flags, optional enum and json_type. A semantic UUID type can still be a plain JSON string until the agent parses it. The planner validates filters only as an object. F/bank_account_query.py:10–46 rejects extra keys and accepts optional asset_id, bank_account_id and institution_id UUIDs, plus bounded text iban, account_holder, institution_short_name, bic, currency, account_type, alias and status. F/categories.py:17–25 requires nonempty name and INCOME or EXPENSE, defaults description to empty, is_active to true and sort_order to zero. F/agent_skills.py:171–190 restricts view to assets, liabilities, brokerage, managed or institutions. The card publishes semantic output labels. SQL templates, complete draft representation, database versions and tool arguments stay internal.

## A2A binding and MCP round trip

R/RouterAgent.py:1267–1290 uses A2AClient.send_message over HTTP JSON-RPC with independent request and message IDs. The following synthetic report request illustrates consumption of use_selection by the router. No user identity, original SQL or full history is in its DataPart.

```json
{"jsonrpc":"2.0","id":"rpc-1","method":"message/send","params":{"message":{"kind":"message","messageId":"m-1","role":"user","parts":[{"kind":"text","text":"Agrupa l'última selecció per categoria."},{"kind":"data","data":{"skill":"journal_category_distribution","selection_id":"00000000-0000-4000-8000-000000000001"}}]}}}
```

F/data_selection_client.py:21–83 and M/MCPCustomServer.py:318–340 exchange structuredContent. The two tool calls below omit MCP session framing. The create response is the final dataset without rows. Only its id is required by SelectionMetadata. DataSelection consumes columns, rows, truncated and id, ignoring row_count.

```json
[
  {"name":"create_data_selection","arguments":{"query":"SELECT COALESCE(category_name, 'Uncategorized') AS category_name, COUNT(*) AS entry_count, SUM(amount) AS total_amount, currency FROM journal_entries GROUP BY journal_entries.category_name, currency ORDER BY category_name, currency","selection_id":"00000000-0000-4000-8000-000000000001"}},
  {"name":"get_data_from_selection","arguments":{"selection_id":"00000000-0000-4000-8000-000000000002"}},
  {"id":"00000000-0000-4000-8000-000000000002","columns":["category_name","entry_count","total_amount","currency"],"row_count":1,"truncated":false,"rows":[["Demo","2","3.00","EUR"]]}
]
```

Illustrative A2A reply with shortened text. F/FinancialAgent.py:133–153,305–318,673–677 normally includes Markdown text alongside the table. R/RouterAgent.py:86–114,1236–1265 accepts AgentTable(title?:str,selection_id?:str,columns:list[str],rows:list[list[str]],truncated:bool=false). Null MCP cells become empty strings. The grouped table deliberately omits its new ID.

```json
{"jsonrpc":"2.0","id":"rpc-1","result":{"kind":"message","role":"agent","messageId":"m-2","parts":[{"kind":"text","text":"Journal entries by category"},{"kind":"data","data":{"format":"table","title":"Journal entries by category","columns":["category_name","entry_count","total_amount","currency"],"rows":[["Demo","2","3.00","EUR"]],"truncated":false}}]}}
```

## Task protocol

O/task_client.py:19–100 uses SDK Message, Task, TaskStatus, TextPart, GetTaskRequest and CancelTaskRequest. A Task status message can carry interaction metadata. record_task also reads artifact text when message parts are absent. Tasks/get and tasks/cancel use ermes.context metadata for agent-side comparison. A continuation sends taskId and contextId, a new messageId and ermes.interaction_id. Ermes-specific fields live inside standard metadata. Example result and subsequent request, with shortened opaque identifiers:

```json
{"jsonrpc":"2.0","id":"rpc-2","result":{"kind":"task","id":"t1","contextId":"ctx1","status":{"state":"input-required","message":{"kind":"message","messageId":"a1","role":"agent","taskId":"t1","contextId":"ctx1","parts":[{"kind":"text","text":"Quin nom vols donar al pressupost?"}],"metadata":{"ermes.interaction":{"kind":"text","id":"wf:1","revision":1,"confirmation_id":null,"actions":["modify","cancel","answer"]}}}}}}
```

```json
{"jsonrpc":"2.0","id":"rpc-3","method":"message/send","params":{"message":{"kind":"message","role":"user","messageId":"m3","taskId":"t1","contextId":"ctx1","metadata":{"ermes.interaction_id":"wf:1"},"parts":[{"kind":"text","text":"Pressupost de prova"}]}}}
```

The financial adapter returns snapshots through the SDK event queue. Its public capability disables A2A streaming. The observed client path uses send/get/cancel. Streaming subscriptions, push notifications, artifact production, alternative transports and task history download are not used in this workflow. The WebSocket's streamed presentation is separate. A missing-task error code −32001 on status becomes MissingTask. Other malformed task responses raise Conflict (O/task_client.py:65–100, F/budget_tasks.py:93–107).
