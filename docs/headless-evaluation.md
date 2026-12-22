# Optional infrastructure and headless evaluation

## Service boundaries

Normal startup excludes the semantic-tools profile. Existing running containers are unaffected by editing Compose. Explicitly targeting a profiled service can still activate it. Keep the existing docs profile independent. No required service depends on standalone, etcd or minio. ConfigAgent's indexa and train jobs, the MCP subject resource and intent collection administration still need the group. Domain discovery, lexical retrieval, time and weather do not. Existing collections, mounts, images and lazy model loaders remain in place.

From ermes-stack use `task semantic:up` to start existing local storage first, wait for both health checks, then start and wait for Milvus. Missing local images cause an error. Inspect `task semantic:status`. After work drains, `task semantic:stop` stops Milvus before storage. These commands do not prune or build. For an existing installation use the original config.yaml data paths. A fresh installation needs its existing images and initialized directories.

The ConfigAgent and MCP source changes check Milvus health only on legacy paths. Unavailability prevents queueing and suggests `task semantic:up`. Legacy subject lookup returns the existing degraded milvus_unavailable result before loading the encoder. This check cannot guarantee availability after enqueue. No request starts infrastructure. Existing running images require a separately scheduled release of these source changes. Until then keep legacy jobs disabled while the profile is off.

## Exclusive window

1. Confirm no other users, queued indexing or training, direct storage clients or in-flight writes. Save frontend work. Run the four measurements below and retain their output under distinct before/after names.
2. Run `task evaluation:prepare`. Check `task semantic:status` and backend and Phoenix health. The helper records exact running container IDs under ERMES_DATA_ROOT/headless-window.json before stopping anything. If Milvus has an established connection on 19530 or its socket table cannot be read, it leaves the group alone. This is a conservative signal. It cannot detect queued jobs or every external client.
3. Repeat the measurements. The Phoenix client in ermes_evaluation/chat.py connects directly to ws://127.0.0.1:8091/v1/ws in production-read-only mode. Phoenix UI/API uses port 6006. Neither path depends on Vite or docs. No evaluation task invokes the window automatically.
4. Only with approval and improved Windows and WSL reserves, quiet swap, stable PSI and no new kills, run the separate bounded probe below. Stop on any guard. Do not retry under pressure.
5. Always run `task evaluation:restore` after the window, even following preparation failure. It starts saved IDs in storage, Milvus and UI order, checking health where configured. Running-only services such as Vite can still be installing packages, so check HTTP readiness separately. Repeating prepare cannot overwrite a record. If a saved container was replaced, reconcile the record manually before retrying. Do not run competing lifecycle operations during a window.

```bash
task memory:report
task memory:pressure
task llama:memory
task llama:status
# Only during the approved window
../ermes-orchestrator/.venv/bin/python -B -m tools.llama_probe --run
```

## Rollback and separate releases

Restore the window first. For persistent legacy use, explicitly run `task semantic:up` after normal startup. To revert profile behavior remove only the three semantic-tools profile declarations. No data migration is needed. The [provider deployment and rollback](host-memory.md#separate-orchestrator-release) remain a separate maintenance operation. Preserve the running orchestrator image under a rollback tag, build only orchestrator, apply with --no-deps --no-build --pull never, verify health and unchanged llama ID, and retag the previous image and repeat the scoped recreation if necessary. No provider deployment is included here.

## TTS investigation only

infer_onnx.py creates the Matcha and Vocos CPU sessions at module import. Compose checks TCP port 8000 and the orchestrator waits for TTS health. The HTTP /health handler returns ok. Lazy initialization could make the socket ready sooner but defer model loading and possible failures to the first synthesis. Keep concurrent requests behind a single per-process initialization lock, publish both sessions together, allow recovery after a failed load and keep blocking initialization off the event loop. Multiple workers would each allocate their own sessions. Measure cold synthesis, subsequent latency, concurrency and memory before adopting this. The earlier 481.7 MiB working set includes libraries and server overhead. Only part might be avoided before first use. No TTS changes were made.

## Approved window · 2026-12-22 UTC

Compared sequential snapshots with the same four tasks before preparation and after the five stops. Each pressure sample covers 60 seconds. Configuration stayed at Gemma 3 4B Q4_K_M with --cache-ram 0 and the previous runtime flags. No host configuration, cache clearing, swap changes, image work or Phoenix experiment.

| Measurement | Before | Headless |
|---|---:|---:|
| Windows available MiB | 1101 | 1392 |
| Windows committed MiB of 33495 | 30883 | 30548 |
| WSL available MiB | 3279.3 | 4054.7 |
| WSL swap used MiB of 2048 | 2048 | 1516.4 |
| WSL anonymous MiB | 3722.2 | 3007.1 |
| Swap-in pages/s mean (peak) | 0.30 (13) | 5.15 (200.9) |
| Swap-out pages/s | 0 | 0 |
| Major faults/s mean | 42.54 | 1.82 |
| Full PSI avg10 maximum % | 0.00 | 0.00 |
| Ermes working set MiB | 3640.0 | 2712.8 |
| GPU used / free MiB | 3362 / 643 | 3303 / 702 |
| llama-server restart count | 0 | 0 |
| Cumulative WSL OOM kills | 5 | 5 |

The five observed working sets were frontend 425.5, docs 19.8, standalone 184.0, MinIO 242.6 and etcd 49.3 MiB. Together they accounted for 921.2 MiB. Other workloads also changed. WSL available increased by 775.4 MiB and Windows available by 291 MiB. These overlapping measurements cannot be added or attributed exclusively to container stops. Major faults include file reads. The earlier [inventory](host-memory.md) is a separate observation.

Only these five container IDs disappeared from the running list. Backend health and Phoenix UI responded and the collector stayed running. Milvus exited 137 during the original stop. Docker reported OOMKilled=false and the host kill count stayed constant. A forced stop after the default timeout is possible. Future stops allow 120 seconds for Milvus before storage shutdown. That timeout change was tested offline only.

## Guarded replay

Windows had 2,024,876 KiB free on the final preflight. The existing probe ran all 12 requests sequentially on slot 0 with original prompts and structured output, no dispatch. The first call started with reusable tokens from an existing process. This was a warm single-server run. The server's RAM prompt cache remained disabled. Slot KV reuse still occurs.

| Request | Input / cached / output | Prefill s | Decode s | Prefill tokens/s | Decode tokens/s | Wall s | Anonymous MiB at end |
|---|---|---:|---:|---:|---:|---:|---:|
|1-budgets-en|891 / 378 / 22|5.626|2.470|91.18|8.50|8.25|886.9|
|2-goals-ca|1182 / 378 / 39|4.403|3.853|182.61|9.86|8.29|978.5|
|3-ambiguous-ca|2056 / 1 / 44|11.120|4.637|184.80|9.27|15.78|976.1|
|4-ambiguous-es|2034 / 1 / 44|11.280|4.713|180.24|9.12|16.11|976.0|
|5-budgets-en|891 / 1 / 22|4.395|2.112|202.50|9.94|6.53|887.4|
|6-goals-ca|1182 / 378 / 39|4.270|3.892|188.30|9.76|8.17|978.9|
|7-ambiguous-ca|2056 / 1 / 44|10.853|4.666|189.35|9.22|15.53|976.1|
|8-ambiguous-es|2034 / 1 / 44|10.436|4.625|194.81|9.30|15.07|976.2|
|9-budgets-en|891 / 1 / 22|4.394|2.155|202.57|9.75|6.56|887.6|
|10-goals-ca|1182 / 378 / 39|4.301|3.873|186.95|9.81|8.18|979.0|
|11-ambiguous-ca|2056 / 1 / 44|10.706|4.644|191.94|9.26|15.36|976.1|
|12-ambiguous-es|2034 / 1 / 44|10.302|4.757|197.33|9.04|15.08|976.1|

Median wall time was 11.68 s. Across 162 samples including preflight, WSL available stayed above 3,888 MiB, free swap above 533 MiB, full PSI avg10 remained 0.00%, 22 pages came in and none went out. GPU use ranged from 3289 to 3310 MiB and peak temperature was 66 °C. Process start ticks and kernel OOM count stayed fixed. Calls 8–12 sustained 9.04–9.81 decode tokens/s. The earlier order-of-magnitude collapse did not recur. This supports a headless maintenance window for focused tests. Different host activity, prior KV state and the absence of a matched loaded control prevent attributing the result to one component or predicting full-experiment latency.

## Restoration and verification

All five original IDs returned. The full running container name/ID list matched the pre-window list. etcd, MinIO and Milvus reported healthy, and the Milvus health endpoint answered. Backend, Phoenix and docs responded. Vite initially reset a connection while npm ci ran, then returned HTTP success after its installation completed. No collection writes or legacy jobs were requested. Readiness does not independently verify every stored record. The original llama image 32ca77fcca96 remained healthy with zero restarts. No required service was recreated.

Offline checks passed for stack (9), ConfigAgent (6), MCP (8), evaluation (24), and orchestrator routing, continuity and realtime (163). ConfigAgent and MCP checks used the installed container dependencies with workspace sources in separate Python processes, without updating the running applications. The standalone semantic:up command was checked with mocks and rendered Compose configuration. The live return path used evaluation:restore to retain the original IDs.
