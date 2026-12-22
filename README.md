# Ermes Stack

`ermes-stack` is the orchestration repository for the Ermes services.

It uses:

- Docker Compose
- Task
- Poetry
- Python tooling for configuration and Docker Compose execution
- Optional Milvus standalone, etcd and MinIO via the `semantic-tools` profile

The goal of this repository is to provide a single entry point to build, configure, start, stop and inspect the complete Ermes stack.

## Table of contents

- [Documentation](#documentation)
- [Repository structure](#repository-structure)
- [Requirements and prerequisites](#requirements-and-prerequisites)
  - [Poetry](#poetry)
  - [Python dependencies](#python-dependencies)
- [Configuration](#configuration)
- [Persistent data](#persistent-data)
- [Services](#services)
- [Common commands](#common-commands)
- [Development workflow](#development-workflow)
  - [Use the web frontend](#use-the-web-frontend)
  - [Trace WebSocket traffic](#trace-websocket-traffic)
  - [Inspect live voice transcripts](#inspect-live-voice-transcripts)
  - [View logs and stop the stack](#view-logs-and-stop-the-stack)
- [Local files](#local-files)

## Documentation

Apart from the current README you can find more specific documentation here:
- [Project Tracking](docs/PROJECT_TRACKING.md)
- [Delta data model](docs/DELTA_DATA_MODEL.md)
- [WebSocket implementation](docs/WEBSOCKET_IMPLEMENTATION.md)
- [WebSocket protocol](docs/WEBSOCKET_PROTOCOL.md)
- [Docker Compose wrapper](docs/DOCKER_COMPOSE_WRAPPER.md)
- [Milvus](docs/MILVUS.md)

## Repository structure

```text
ermes-stack/
├── compose.yaml
├── config.yaml
├── Taskfile.yml
├── pyproject.toml
├── poetry.lock
└── tools/
    ├── __init__.py
    └── compose.py
```

The application source code itself lives in separate repositories.

The Docker Compose file currently expects repositories such as:

```text
../ermes-frontend/
../ermes-backend/
../ermes-agents/
../ermes-mcp/
```

For example:

```text
github.com/MarcRoyo/
├── ermes-stack/
├── ermes-frontend/
├── ermes-backend/
├── ermes-agents/
└── ermes-mcp/
```

## Requirements and prerequisites

The following tools must be installed:

- Docker
- Docker Compose
- Poetry
- Task
- Python

The stack is currently intended to run under Linux / WSL2.

### Poetry
Install poetry

```bash
sudo apt update
sudo apt install -y pipx
pipx ensurepath
exec $SHELL
pipx install poetry

```

### Python dependencies

From the repository root:

```bash
poetry install
```

## Configuration

Local configuration is stored in:

```text
config.yaml
```

This file should not be committed to Git.

Example:

```yaml
env:
  ERMES_DATA_ROOT: /home/user/.local/share/ermes
  DOCKER_VOLUME_DIRECTORY: /home/user/.local/share/ermes/milvus
```

`tools/compose.py` reads this file and injects the configured values as environment variables when Docker Compose is executed.

This means that variables such as:

```yaml
${ERMES_DATA_ROOT}
${DOCKER_VOLUME_DIRECTORY}
```

can be used normally inside `compose.yaml` without requiring a `.env` file or permanently exported shell variables.

## Persistent data

Persistent application data is stored below `ERMES_DATA_ROOT`.

Example:

```text
~/.local/share/ermes/
├── music-agent/
│   └── data/
├── config-agent/
│   ├── data/
│   └── training/
├── mcp/
│   └── mcp-delta-data/
└── milvus/
    └── volumes/
        ├── etcd/
        ├── minio/
        └── milvus/
```

The required directories can be created with:

```bash
task init:data
```

They are also created automatically before starting the stack.

## Services

The stack currently contains the following services:

| Service | Description | Port |
|---|---|---:|
| `frontend` | Vite chat frontend | `5173` |
| `backend` | HTTP API and WebSocket gateway | `8091` |
| `music-agent` | Music agent | `9999` |
| `config-agent` | Configuration agent | `9998` |
| `financial-agent` | Sample accounting entries agent | `127.0.0.1:9997` |
| `mcp-server` | Ermes MCP server | `8182` |
| `etcd` | Milvus metadata storage | internal |
| `minio` | Milvus object storage | `9000`, `9001` |
| `standalone` | Milvus standalone server | `19530`, `9091` |

All services share the Docker network:

```text
ermes
```

This allows containers to communicate using their Compose service names.

Examples:

```text
standalone -> etcd:2379
standalone -> minio:9000
config-agent -> standalone:19530
```

## Optional services and headless evaluation

Normal `task up` and `task run` omit the semantic-tools profile. Existing running
containers stay running until explicitly stopped. Use `task semantic:up` before
legacy indexing, training, collection administration or subject lookup.
Check `task semantic:status` and run `task semantic:stop` after clients finish.
These tasks reuse local images and preserve data. Stop optional services before
a full stack teardown so their network is no longer in use.

Use `task evaluation:prepare` only during an exclusive window with no queued
jobs or external clients. Finish with `task evaluation:restore`, including
after an interrupted run. Neither command starts an experiment.
See the [headless runbook and measurements](docs/headless-evaluation.md).

## Common commands

### Build the stack

```bash
task build
```

Task asks for confirmation before building all services, including AudioServer,
Phoenix and llama-server. The full build can take a long time. For a single
service, use `task build:orchestrator` or `task build:evaluation`.

### Run Arize Phoenix on its own

```bash
task build:evaluation
task up:evaluation
task status
```

Open [Phoenix](http://127.0.0.1:6006) once the service starts. The full
`task up` also starts Phoenix. The collector forwards new traces when it
is running. Recreating Phoenix preserves data in `${ERMES_DATA_ROOT}/evaluation`.

Use `task build:telemetry` and `task up:telemetry` for the collector alone.
The Compose service is `telemetry`. The old DNS alias `telemetry-collector`
keeps existing clients working during migration. Stop the old container
before starting its replacement so only one collector writes the JSONL file.
The UI proxy configuration lives in `../ermes-evaluation/phoenix.conf`.

In Phoenix, select **ermes-orchestrator → Sessions** and open a conversation.
Each new turn has a `conversation.turn` root with the message and final reply.
Inspect `continuation.resolve`. A resumed A2A task skips retrieval and planning.
For new requests inspect `retrieval.lexical`, its domain and selection children,
then `routing.plan`, `llm.routing_plan`, `plan.validate` and `a2a.send`.
The standard flow has no Milvus lookup or LLM intent fallback. Historical traces
keep their original names. Config Agent and MCP only need Milvus when explicitly
using legacy indexing or classifier functions. Their startup no longer waits
for it. Existing services, volumes and stored models remain in place.

After deployment approval, build the changed services from this checkout.
Recreate providers and MCP first. Wait for healthy agent cards before replacing
the orchestrator so its discovery cache includes all three providers.

```bash
poetry run python -m tools.compose build mcp-server config-agent music-agent financial-agent orchestrator
poetry run python -m tools.compose up -d --no-deps --wait mcp-server config-agent music-agent financial-agent
poetry run python -m tools.compose up -d --no-deps --wait orchestrator
task evaluation:candidate:eval DATASET=financial-read-only-v1
```

Verify 27 registered skills on a new turn with the current cards. The offline
command reads sibling source. Check the deployed count independently in Phoenix.
The previous Planner limit and compact variables have been retired.

The local stack enables `ERMES_TRACE_CONVERSATIONS` on the orchestrator.
Inputs, financial data, prompts and replies are stored in plaintext in Phoenix
and in rotating files under `${ERMES_DATA_ROOT}/telemetry`. To stop collecting
content, set the flag to `"false"` in Compose and recreate the orchestrator.
This does not delete prior traces. Protect both directories and their backups.

Phoenix has no internet route. Its own telemetry and external resources are
disabled. The collector sends OTLP directly to Phoenix on an internal network.
The `evaluation-ui` proxy publishes the unauthenticated UI and API on
`127.0.0.1:6006`. Keep that binding local. `task up:evaluation` starts both
Phoenix and its proxy. Recreate the collector when upgrading from a stack
without the internal network.

### Start the stack

```bash
task up
```

Before Docker Compose starts, the Python helper:

1. reads `config.yaml`
2. creates the required persistent directories
3. injects the configured environment variables
4. runs Docker Compose

### Stop the stack

```bash
task down
```

### Show logs

```bash
task logs
```

### Show service status

```bash
task status
```

This displays a simplified view of the complete stack.

Example:

```text
SERVICE       STATUS     DETAIL
------------  ---------  ------------------------
minio         ✓ HEALTHY  running
etcd          ✓ HEALTHY  running
standalone    ✓ HEALTHY  running
config-agent  ● RUNNING  no health check
mcp-server    ✗ STOPPED  exit code 1
music-agent   ● RUNNING  no health check

5/6 services are running correctly.
```

Possible states include:

```text
✓ HEALTHY
● RUNNING
… STARTING
✗ UNHEALTHY
✗ STOPPED
✗ MISSING
? UNKNOWN
```

`task status` is informational and does not fail even if one or more services are stopped.

## Development workflow

A typical workflow is:

```bash
poetry install
task build
task up
task status
```

### Use the web frontend

After starting the stack with `task up`, open [Ermes Chat](http://localhost:5173/) in your browser. Enter a message and press **Enter** or click **Send**. Use **Shift+Enter** to add a line break. The reply appears as it streams from the backend.

Chat commands and events use the backend WebSocket at `ws://localhost:8091/v1/ws`.

On first startup, the frontend container installs its npm dependencies before serving the page. Check `task logs:frontend` for the Vite startup message. If the page loads but chat reports that the realtime connection is unavailable, check `task logs:backend` as well.

### Trace WebSocket traffic

1. Open [http://localhost:5173/?debugWs=1](http://localhost:5173/?debugWs=1) to enable WebSocket debugging.
2. In the browser's **Console**, make sure **Info** messages are visible and filter for `[Ermes WS]`.
3. Send a message. Look for `[Ermes WS] sent` with a `message.commit` payload and `[Ermes WS] received` with `assistant.message.delta` events. Expand each logged object to inspect its fields.

The trace includes message text and is available in the Vite development build. Remove `?debugWs=1` and reload to turn it off.

To check the backend WebSocket from a terminal, run the smoke test from `ermes-backend` with the stack up and the backend's Poetry dependencies installed.

```bash
cd ../ermes-backend
task test:ws-smoke
```

The test connects to `ws://localhost:8091/v1/ws`, synchronizes a session, sends a sample message, and prints events as they arrive.

### Inspect live voice transcripts

AudioServer sends microphone audio as RTP over UDP port `5004`. To direct the recognized speech to one browser session, open [Ermes Chat with tracing](http://localhost:5173/?debugWs=1) and copy the `session_id` from its outgoing `session.sync` event in the Console.

From `ermes-stack`, build and start the orchestrator with that session ID.

```bash
task build:orchestrator
ERMES_VOICE_SESSION_ID=ses_your_session_id task up:orchestrator
```

Keep AudioServer running. Compose publishes UDP port `5004` on `127.0.0.1` by default. In WSL NAT mode, Windows AudioServer sends to the Windows loopback interface. Recreate the orchestrator on the WSL interface and leave the Windows UDP relay running in a terminal.

```bash
export ERMES_VOICE_RTP_BIND="$(ip -4 -o addr show dev eth0 | awk '{split($4, address, "/"); print address[1]; exit}')"
ERMES_VOICE_SESSION_ID=ses_your_session_id task up:orchestrator
task voice:relay
```

Use `task logs:orchestrator` to check for `Listening for RTP audio` and `New RTP stream`. The first start may download the Whisper model and Silero voice activity detector. Once audio arrives, **Transcripción de voz** shows partial text and updates it when the utterance ends. The Console trace shows the corresponding `voice.transcript.partial` and `voice.transcript.final` events. Speech that appears in this panel does not submit a chat message.

To disable capture, stop the relay with **Ctrl+C** if you started it, then recreate the orchestrator with `ERMES_VOICE_SESSION_ID` unset.

### View logs and stop the stack

During development:

```bash
task logs
```
or filtered by service

```bash
task logs -- mcp-server
```

When finished:

```bash
task down
```

## Local files

The following local configuration or generated files should normally be ignored by Git:

```gitignore
config.yaml
```

Persistent service data should also live outside the repository, under `ERMES_DATA_ROOT`.

This keeps source code and runtime data separated.

## Phoenix evaluation tasks

The optional sibling [ermes-evaluation](../ermes-evaluation/README.md) Taskfile runs in its own checkout. Install its Poetry environment there first. Existing build:evaluation and up:evaluation remain independent. No benchmark task starts services.

```bash
task evaluation:test
task evaluation:dataset:list
task evaluation:dataset:validate
task evaluation:dataset:list REMOTE=true
task evaluation:dataset:sync DATASET=financial-read-only-v1 DRY_RUN=true
task evaluation:dataset:sync DATASET=financial-read-only-v1
```

For local production, deploy the orchestrator with the [evaluation guard](../ermes-evaluation/README.md#safety-prerequisite) first. The runner restricts production to the reviewed dataset and one request at a time. Production chat history and telemetry can retain financial replies. Use the experiment ID printed by Phoenix for reporting.

```bash
export ERMES_BENCHMARK_ENV=production-read-only
export ERMES_WS_URL=ws://127.0.0.1:8091/v1/ws
task evaluation:run DATASET=financial-read-only-v1 EXPERIMENT=baseline-v1 REPETITIONS=3 CONCURRENCY=1 WARMUP=1 TIMEOUT=150

task evaluation:experiment:run \
  DATASET=financial-read-only-v1 \
  DATASET_VERSION=RGF0YXNldFZlcnNpb246MQ== \
  EXPERIMENT=unified-lexical-v1-baseline \
  CONCURRENCY=1 \
  REPETITIONS=1 \
  WARMUP=0 \
  TIMEOUT=150

task evaluation:experiment:list DATASET=financial-read-only-v1
task evaluation:report EXPERIMENT='<Phoenix experiment ID>'
```

Set DATASET_VERSION to pin repeat runs to a Phoenix version with matching Git definitions. Reports default to ermes-evaluation/reports. Open the Phoenix experiment link to compare runs.
