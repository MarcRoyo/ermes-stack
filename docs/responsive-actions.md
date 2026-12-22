# Responsive turns and journal follow-ups

## User experience and trust boundary

A keyboard submit shows Enviando immediately, including attachment upload time. Existing message.committed acknowledges acceptance. The composer shows one temporary status and contextual buttons after the latest response. Markdown tables remain ordinary ChatMessage output. No agent markup runs as code. Keyboard text and existing drafts remain independent of offers. Submitting, streaming, files and a nonempty composer hide the actions.

The financial pilot offers **Llista totes les categories** after a nonempty query_journal_entries table with a selection ID. It invokes the existing list_categories contract for the whole category catalog, including inactive categories. It never categorizes transactions or filters categories to the displayed rows.

## Local sign-in

Compose uses one local account. The default username is `ermes` (override ERMES_LOGIN_USER consistently on both services). Stack initialization generates a random password and a separate bridge credential once outside Git. To view the password locally with the default data directory, run `cat ~/.local/share/ermes/auth/password`. Never enter the bridge secret in the UI. Use the same hostname for the UI and backend, normally http://localhost:5173 and http://localhost:8091. Use HTTPS and WSS beyond local development.

POST /v1/auth/login accepts JSON username and password. A successful response sets an HttpOnly SameSite=Strict cookie for /v1/ and adds Secure over HTTPS. GET /v1/auth/session checks the session. POST /v1/auth/logout revokes it and disconnects its sockets. A single backend worker holds up to 32 random sessions for eight hours. Restarting it signs everyone out. Browser origins are checked for login, file uploads and WebSockets. The backend forwards only a separate credential to the internal socket. The orchestrator verifies it before sync and derives the single configured principal locally. Frames cannot choose the owner. Standalone processes without auth configuration retain local mode and editable hints.

For the CLI or evaluation client, use a temporary session token on the same trusted backend. This example reads the default password file without placing its contents in command arguments. Unset the variable after use. This example does not run an evaluation.

```bash
export ERMES_BEARER_TOKEN="$(python3 - <<'PY'
from pathlib import Path
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor
import json
jar = CookieJar()
client = build_opener(HTTPCookieProcessor(jar))
body = dict(username="ermes", password=(Path.home()/".local/share/ermes/auth/password").read_text().strip())
client.addheaders = [("Content-Type", "application/json")]
client.open("http://localhost:8091/v1/auth/login", json.dumps(body).encode()).close()
print(next(c.value for c in jar if c.name == "ermes_session"))
PY
)"
```

Finish existing anonymous tasks before switching. The new owner authenticated:ermes cannot resume local receipts, confirmations or tasks. No automatic migration. This single-account development setup has no multi-user isolation or login throttling. Keep services private. For password rotation, replace the password file with mode 0600 and recreate only the backend. For a bridge change recreate both backend and orchestrator. Roll out or revert frontend, backend and orchestrator together after approval. No model rebuild is required.

## Optional protocol

The server advertises feedback_v1 in session.synced.payload. The client opts in per message.commit by setting feedback_v1 to true only after that advertisement. Old clients receive no progress controls. Old servers get unchanged ordinary commits. Use a unique command ID per submission. Below are example payloads inside the existing v1 envelopes.

```json
{"source":"keyboard","text":"Mostra els assentaments","feedback_v1":true}
```

generation.progress is connection-local and correlated by command ID. It has no sequence, receipt, transcript entry or replay. Stages are planning_started, plan_validated, execution_started, result_available and execution_failed. Skipped stages are omitted. execution_started.direct and plan_validated.bypass indicate the explicit path. A handled failure can still return a normal explanation. Only existing generation events own completion, cancellation or failure. The optional writer drops controls under pressure (12 queued, skip a busy lock, 100 ms send deadline). A missing hint cannot authorize an action. Fatal connection loss still requires normal sync. The UI retires controls on disconnect, cancellation, failure or completion. This release does not implement remote generation cancellation.

Example A2A table DataPart fragment, alongside existing columns and rows.

```json
{
  "format": "table",
  "selection_id": "result-example",
  "urn:ermes:offers:v1": [{
    "version": 1, "locale": "ca", "label": "Llista totes les categories",
    "agent": "financial", "skill": "list_categories", "contract_version": "1.0.0",
    "arguments": {}, "requires": [], "result_ref": "result-example", "row": null,
    "policy": "read", "confirmation": false, "ttl_s": 60,
    "invalidate_on": ["turn", "result", "contract"]
  }]
}
```

The orchestrator issues a fresh opaque ID and sends stage offer with plain label, locale, zero-based row or null, required field names, confirmation, TTL and direct flag. No internal selection handle goes to the button. Public scalar arguments and unresolved fields are for editable text only. Row hints display a one-based row number. They confer no programmatic row binding. Confirmation in the component is an extra UI check only. The existing server confirmation flow remains authoritative. Writes are ignored.

Example authenticated acceptance, without client-provided arguments or policies.

```json
{"source":"keyboard","text":"Llista totes les categories","feedback_v1":true,"offer_id":"opaque-example"}
```

The conversation lock and durable command receipt precede redemption. At most four direct choices are held in owner/session memory for one originating turn. A new claimed turn consumes or invalidates the batch. TTL is checked with a monotonic clock (maximum 120 s). Result history, exact label, originating agent, enabled domain, endpoint, skill definition and version must still match. Only declared idempotent reads with explicit empty input contracts and no permission requirements, effects, preconditions, operational tags or confirmation qualify. Evaluation sessions, attachments, task references, active tasks, pending plans and drafts cannot redeem. Invalid IDs never fall through to inference. Lookup uses the remembered result for provenance only. No operation requiring a live selected snapshot qualifies.

A valid choice runs shared schema, candidate and protected-key checks, then enters the existing executor, A2A and persistence path. No model or lexical pass is needed. Normal plans retain verbatim checks and confirmation handling. Observed outcomes include invalidated and rejected controls. Receipt replay does not repeat dispatch.

## Measurements and checks

The frontend exports interactionMetrics from src/realtime/feedback.ts for local diagnostics. The last 100 samples hold milliseconds from performance.now at submission to local DOM commit, accepted event receipt, first nonblank assistant delta committed by React and terminal DOM commit. These are rendering proxies, not pixel-paint or semantic quality measurements. An error explanation can contain text. Progress never qualifies. Counters track offered hints, clicks including prefills, direct starts, bypasses, invalidations and rejections. Optional controls can be lost. Missing observations stay missing. No new Phoenix metric, text logging or persistent store.

An offline replay used the in-process financial A2A server, real discovery, receipt checks, schema validation and executor from tests/test_selection_integration.py. Mocked Planner output, selection data and conversation persistence. After one warmup pair, 25 pairs alternated order. Each path began with a fresh journal result outside the timer. Timed router.route on the same category request.

| Path | Mean ms | Median ms | Max ms | Mock Planner calls |
|---|---:|---:|---:|---:|
| Text | 2.406 | 2.269 | 3.897 | 25 |
| Authenticated offer | 1.617 | 1.524 | 2.408 | 0 |

Mean local difference was 0.789 ms. No real inference, network, GPU, browser paint or end-to-end speedup was measured. Do not subtract these times from historical Phoenix measurements. With separate approval, compare the same reads through authenticated WebSockets and collect client timings, failure rate, response equivalence and physical provider counts.

Offline checks passed for orchestrator (183), financial agent (32) and backend realtime (5). They include in-process A2A, replay, owner and session mismatch, expiration, changed policy, evicted references, active workflow protection, cancellation, slow sends, reconnect and terminal delivery. Frontend application TypeScript passed. A temporary Node harness simulated negotiated and legacy sockets, hook state, cancellation, late controls and timing. No interactive browser session was exercised.

## Further work and rollback

Before direct transaction categorization, require current authenticated record ownership and write permission, agent resolution of an opaque row reference against the complete untruncated result and current Delta version, verified category and record provenance, server-side preview and explicit confirmation bound to the exact mutation. Recheck at commit, preserve task precedence, use durable agent idempotency across new command IDs and reconnects, and reconcile uncertain outcomes before retry. Test conflicts, stale permissions, duplicate submissions and crash recovery. No write eligibility changes here.

Future agents can prepare bounded, version-checked read aggregates. Rank already authorized offers only after measuring acceptance. Keep autocomplete local by default. Optional draft lexical hints need revision checks, consent, cancellation and no unsent-text persistence. Defer speculative prefix work until foreground priority, memory headroom and provider cancellation are proven.

For rollback after a future deployment, restore the previous frontend bundle first and reconnect clients, then restore the previous financial agent and orchestrator releases. Old clients ignore the optional extension. Restarting the orchestrator discards ephemeral IDs. No database migration, Phoenix rollback or llama.cpp lifecycle change is needed.
