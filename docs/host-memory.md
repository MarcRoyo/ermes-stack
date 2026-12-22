# Ermes host memory inventory · 2026-12-22

**Keep the current WSL limit and llama-server arguments.** Windows had only 1,558 MiB available. The first proposed reduction for an exclusive headless diagnostic window is the browser development server and docs, then the Milvus group if nobody needs legacy tools. Their combined observed working set was 913 MiB. No savings have been realized or benchmarked. No services were stopped and no inference was run.

## Reproduce from ermes-stack

| Command | Scope |
|---|---|
| `task memory:report` | All four snapshots and five one-second pressure intervals |
| `task memory:windows` | Windows maintenance repository's `task memory`, including Windows GPU clients |
| `task memory:wsl` | Linux memory, top RSS, compiler names, OOM victims and five pressure intervals |
| `task memory:docker` | All local running containers ranked by working set, including non-Ermes workloads |
| `task memory:gpu` | NVIDIA device and visible compute clients |
| `task memory:pressure` | 60 one-second samples of pages in/out, major faults, OOM kills per second and memory PSI |
| `task llama:memory` and `task llama:status` | Existing per-process counters, GPU and container state |

Use a normal host WSL terminal with Docker access, local cgroup v2, Windows interop and NVIDIA utilities. The Windows task path lives in config.yaml. Output contains process names and IDs, without command lines or window titles. Measurements below were sequential at 09:36:30–09:37:39 UTC during normal development with no diagnostic inference. Sizes are MiB. Do not add process working sets, cgroup totals, Windows VM accounting and GPU counters together. They overlap.

## Windows

Physical 16,230 (15.85 GiB), available 1,558, approximately 14,672 unavailable. Commit 30,517 / 33,495 (91.1%), leaving 2,978. Pagefile allocated 17,265, current 1,120, peak 3,524. Commit is backed virtual memory, distinct from pagefile occupancy or resident bytes. No user .wslconfig existed.

| Largest working sets, PID | Resident | Private commit |
|---|---:|---:|
|Memory Compression 3648|5409.3|15.6|
|vmmemWSL 35124|1833.2|10983.9|
|chrome 25000|373.9|797.1|
|Code 17884|345.7|502.4|
|Code 21124|321.5|456.5|
|Code 6180|268.8|364|
|Code 34556|186.3|316.7|
|chrome 33472|186|159.5|
|Code 34704|168|309.6|
|chrome 3488|166.2|237.6|
|MsMpEng 17364|157.3|332.7|
|Code 23324|145.5|293.7|

The compression store is system-managed. Its size signals prior demand and is not an application to terminate. The 24 Code processes had 1,941 MiB summed working sets before deduplication. Windows WSL helpers included wslservice (7.4), wslhost (1–3.9 each), wslrelay (2.7) and six wsl processes (14.9 summed). No separate Windows Docker or compilation process surfaced in the filters. Linux dockerd was resident. vmmemWSL accounting can differ substantially from guest counters.

## WSL and pressure

RAM 7,863.2, available 3,298.3, immediately free 224.8. Anonymous pages 3,711.1, cached 3,061.7 including shared memory 147.3, buffers 93.7, reclaimable slab 257.3, unreclaimable slab 132.8. Swap 2,048 / 2,048 used with 67.4 swap-cached. Available memory already estimates reclaimable capacity. Reclaiming hot model files can force costly rereads.

Over 60 seconds roughly 94 pages came in (1.57/s mean, 66.9/s peak), zero went out, and about 164 major faults occurred (2.73/s mean, 32/s peak). Major faults can include file reads. Full memory pressure avg10 stayed at 0.00% to displayed precision, with about 5.7 ms cumulative full stalls. Full swap indicates low reserve even though sustained thrashing was absent during this idle sample.

At snapshot time Linux reported 22,143,677 cumulative major faults and five global OOM kills. All five retained victims were llama-server at kernel uptime 991, 4594, 18757, 19139 and 19493 seconds. The last three correspond to the earlier benchmark. No new kill occurred during monitoring. The earlier [guarded trial](llama-serving.md) stopped under paging, so idle numbers cannot establish inference safety.

Largest Linux RSS values included llama-server 2524.3 (about 862 anonymous and 1567 file-backed on a separate check, zero process swap), TTS Python 468, Node 395.7, Phoenix Python 394.9, VS Code extension host 341.3, Milvus 174.3, Codex 137.9, MinIO 130.7, MCP Python 127.8, orchestrator Uvicorn 121.4 and dockerd 113.2. Seven additional remote editor processes ranged from 43.7 to 73.6 each. No compiler, buildx or buildkitd appeared in the process sample. This cannot exclude intermittent builds.

## Docker inventory

All 16 Ermes containers inherited the host limit (7.679 GiB shared). Every Docker memory limit was zero, restart count zero and cgroup OOM kill count zero for the current containers, including the unrelated development site. Working set approximates memory.current less inactive_file. File pages include inactive pages. Anonymous and kernel memory are separate charges. Swap is outside current. Faults are cumulative per cgroup lifetime. Ermes totals were 3,607.2 working, 4,235.4 current, 2,822.3 anonymous, 1,256.7 file, 627.7 inactive file, 114.4 kernel and 1,154.4 swap.

| Container | Working | Current | Anon | File | Inactive file | Kernel | Swap | Major faults | Role |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
|ermes-stack-llama-server-1|1254.5|1799.9|862.4|926.2|545.4|11.3|0.0|2956|Normal|
|ermes-stack-tts-1|481.7|483.4|464.9|9.7|1.6|6.3|269.6|34341|Voice, startup dependency|
|ermes-stack-frontend-1|426.0|429.3|388.3|6.3|3.3|11.6|436.5|4171|Development UI|
|ermes-stack-evaluation-1|406.4|411.6|386.9|11.7|5.2|9.3|102.2|57172|Evaluation|
|milvus-minio|236.6|253.9|119.2|116.3|17.3|17.9|13.4|50493|Legacy storage|
|milvus-standalone|183.0|201.0|139.2|54.1|18.0|6.4|24.5|455773|Legacy search|
|ermes-stack-mcp-server-1|140.0|150.4|106.4|21.9|10.4|19.7|79.4|49032|Normal|
|ermes-stack-orchestrator-1|138.2|141.8|114.0|14.9|3.5|12.1|16.8|35261|Normal|
|ermes-stack-financial-agent-1|79.8|80.9|65.6|8.7|1.1|5.3|31.0|38142|Financial capability, startup dependency|
|ermes-stack-config-agent-1|51.8|52.6|37.0|8.2|0.8|4.7|74.4|30588|Time, weather and admin|
|ermes-stack-backend-1|48.5|51.4|30.1|19.0|2.9|1.9|10.7|35660|Normal|
|milvus-etcd|47.9|56.0|26.1|28.1|8.1|1.1|1.9|191114|Legacy metadata|
|ermes-stack-music-agent-1|47.3|49.3|28.5|17.5|1.9|1.6|44.8|64231|Music, startup dependency|
|ermes-stack-telemetry-1|37.2|44.5|31.2|11.2|7.2|2.0|2.6|22069|Observability, startup dependency|
|ermes-stack-docs-1|19.8|20.4|16.9|1.6|0.6|1.3|43.4|4699|Development|
|ermes-stack-evaluation-ui-1|8.5|9.0|5.6|1.3|0.4|1.9|3.2|471|Evaluation proxy|
|organitzador-material-web-1|1.4|1.6|0.5|0.5|0.3|0.5|2.6|414|Unknown, outside Ermes|

### Dependency findings

- Normal chat needs backend, orchestrator, llama-server and MCP. Compose also requires healthy TTS, financial and music agents at orchestrator startup. ConfigAgent provides time/weather and legacy admin skills. Keep these shared services during normal use.
- Semantic classification and skill retrieval are no longer required by lexical routing. No independent semantic model service or periodic classifier was found. ConfigAgent.py lines 51–58 and 153–175 defer its client and encoder until queued work. The queue checks every 0.5 s while idle. Explicit indexa and train jobs use Milvus. MCPCustomServer.py lines 390–475 and 1081–1475 retain lazy clients for create/drop/list/load intents and the legacy subject resource. Orchestrator maintenance scripts still expose those operations. Domain files and normal MCP calls do not require a live vector database.
- No established Milvus TCP connection on 19530 was visible at inspection. No recent embedding initialization or training markers or mapped ONNX/Torch model libraries were observed for MCP, ConfigAgent or orchestrator. External clients, heap-only allocations and short-lived jobs remain unknown. No measured embedding-model savings to claim. Milvus, MinIO and etcd are optional together for a lexical-only window. Their volumes must remain intact.
- TTS infer_onnx.py lines 66–68 constructs Matcha and Vocos CPU sessions at import. ONNX and Torch libraries were mapped. The 481.7 working set includes the server and libraries, so the model-only share is unknown. Phoenix and evaluation-ui support tracing and evaluation. MCP depends on telemetry which depends on evaluation. Pausing the collector chain can lose traces or cause exporter retries. An idle process alone does not establish that a service is unused.

## GPU and llama.cpp

Quadro P1000 reported 4096 total, 3322 used, 683 free, 34% utilization, 139 MHz and 47 °C. NVIDIA exposed no compute-process rows under WSL. Windows GPU counters gave these separate dedicated/shared readings. They can span adapters and share allocations. vmwp represents the VM worker, not a measured llama-only allocation.

| Windows client PID | Dedicated | Shared |
|---|---:|---:|
|vmwp 21348|2794.4|96|
|dwm 2992|384.4|2.8|
|Code 17540|143.7|11.2|
|chrome 20464|93.2|26.7|
|explorer 31620|49.9|1.5|
|Spotify 10592|21.3|0.2|
|nearby_share 10532|18.5|0.2|
|csrss 17724|14.1|8|
|iCloudHome 32280|13.3|0.5|
|StartMenuExperienceHost 15504|11.4|0.1|
|ShellExperienceHost 17760|11.2|0|
|LockApp 28356|7.8|0|
|PSExpressCore 25240|4|0.4|
|WhatsApp.Root 35452|4|0.3|
|explorer 34680|4|0.3|

The same image 32ca77fcca96 is running b11718-547208dca, Gemma 3 4B IT Q4_K_M, f16 projector, Jinja, six CPU threads, four slots, 8192 context and unified KV. The slots share capacity. Do not multiply 8192 by four. K/V default to f16, flash attention auto. Embeddings with CLS clamp batch 2048 to 512 matching microbatch 512. Host cache remains zero and startup confirmed idle-slot RAM caching disabled. Exact KV bytes, per-layer device placement, GPU tensor residency and realized flash attention were absent from /props and retained startup logs. Offload is auto. GPU memory alone cannot resolve the layer count.

The router Planner and chat, legacy streaming utility, financial SQL and entry extraction share this endpoint. RouterAgent.py line 590 still defines retrieve_with_gemma using embeddings.create, correcting the earlier inventory. No checked-in invocation was found. ConfigAgent and MCP use separate encoders. The deployed endpoint advertises vision and video. No direct image client was identified in the checked-in consumers. External clients and attachment integrations must be verified before disabling modalities.

## Smallest reversible sequence

These are proposals for an approved quiet window. Stop at the first adequate improvement. Measurements are working sets and anonymous pages before any change, never guaranteed freed RAM. Swapped pages released by a process do not add another equal amount of resident headroom.

1. Save work and close unused browser tabs, secondary editor windows or unneeded extensions. The three largest Chrome processes alone showed 726 MiB combined gross RSS. Closing an unused window may release tens to hundreds of MiB, depending on sharing. No Ermes interruption. Reopen or re-enable to restore editor features. Avoid terminating the active workspace, compression store or security services.
2. For a headless client, pause docs and frontend only. Observed 445.8 working, 405.2 anonymous, 479.9 swapped. Browser UI and docs become unavailable. Restarting frontend runs npm ci and Vite, so allow startup load and network access. Restore only services previously running. For UI work skip frontend.
3. If legacy jobs and external users are absent, pause standalone, then etcd and MinIO. Observed 467.5 working, 284.5 anonymous, 39.8 swapped. This disables legacy indexing, training, subject lookup and collection management. Avoid these commands and tools while paused. Restore storage first, wait for health, then standalone. Recheck connectivity before any admin job. Cold data and index loading may cost time. Keep lazy encoders lazy. No additional idle saving was demonstrated by removing code.
4. Only for a standalone diagnostic without tracing, consider pausing evaluation-ui and Phoenix (414.9 working, 392.5 anonymous). Keep them for Phoenix experiments. Account for telemetry retry backlog and startup dependencies. Resume evaluation before its UI and verify collector delivery. For text-only operation, prefer testing deferred TTS initialization separately over stopping a required health dependency. Potential saving unknown, bounded by the service working set around 482. This would require a TTS deployment, introduce first-utterance latency and need rollback to the prior image. No such change is proposed for normal voice sessions.
5. Keep llama.cpp unchanged for now. If the preceding changes still leave pressure, first investigate omitting the projector after confirming text-only consumers. Its 812 MiB file size does not establish RAM or VRAM savings. Then independently test 4096 context only after checking worst-case chat, attachments and financial requests. A fixed per-token full-attention cache could halve its context-dependent portion, with smaller savings for sliding windows. Shorter context can truncate valid work. One slot may save per-slot state but reduce concurrency, with little unified KV benefit. Smaller batches may reduce scratch at slower prefill. q8_0 K/V can roughly halve the f16 payload before overhead, subject to backend support and quality. Disabling embeddings alone has unknown savings and could increase batch allocation. Keep automatic layers because moving tensors to CPU could worsen host pressure. All such trials require a separate approved llama-only recreation, one setting at a time, rollback by restoring config.yaml and repeating `task llama:recreate`. Never build or pull a replacement.
6. If normal simultaneous development and repeated controlled measurements still exhaust physical capacity, consider 32 GiB host RAM if supported. That adds about 16 GiB physical capacity, requires hardware downtime and may not fix throughput. Retain the old modules for rollback. More swap cannot restore resident inference speed.

### Optional maintenance commands, not executed

From ermes-stack use the existing wrapper. The docs profile needs explicit activation. Run only the appropriate phase. Do not run a stack-wide up or down. Starting existing containers preserves their arguments.

```bash
poetry run python -m tools.compose --profile docs stop docs frontend
poetry run python -m tools.compose stop standalone
poetry run python -m tools.compose stop etcd minio
task memory:report
task memory:pressure

# Restore if previously running
poetry run python -m tools.compose start etcd minio
poetry run python -m tools.compose ps etcd minio
# After both are healthy
poetry run python -m tools.compose start standalone
poetry run python -m tools.compose --profile docs start frontend docs
```

Compare Windows available and committed memory, WSL MemAvailable, swap free, PSI, process faults and cgroup anonymous bytes before and after each step. Repeat at normal editor load. A quiet minute with full swap does not prove capacity for seven consecutive completions. Require a clear increase in both host and guest reserve, quiet paging and no new kills before seeking a new guarded test window. No inference is part of this inventory.

### WSL decision

Do not raise WSL to 10 GiB now. The extra possible guest footprint of roughly 2 GiB exceeds 1.52 GiB currently available on Windows. The ceiling is not a reservation, but growth would compete with active development, compressed memory and shared GPU allocations. Only reconsider after repeated host measurements show room for the increment plus normal workload variation. No .wslconfig edit is justified.

If a future limit change is separately approved, save work across all distributions, record running containers and back up the existing user configuration if present. Apply the reviewed setting in Windows, close WSL terminals and run `wsl --shutdown` from Windows PowerShell. This interrupts every WSL distribution and its Docker workloads. Reopen the distro, verify `free -m`, wait for Docker, check `task status` and start only missing previously active containers with the wrapper's start command. Verify health before use. To revert, restore the original file or undo only the new setting, then repeat shutdown and verification.

## Separate orchestrator release

Workspace revision 4ed76f0 includes provider errors propagating to the existing generation.failed publisher, no ordinary chat retry on a failed plan, bounded SDK retries, pending confirmation restoration and operation-specific telemetry. The running image's planner_metrics.py lacked the provider.operation marker. Source tests passed (163, 33 warnings). No release occurred.

After gaining build headroom and draining active sessions, preserve the current image under a fresh local rollback tag. Keep the existing execution-state volume and review any Poetry lock changes during preparation. From ermes-stack in a separate approved window:

```bash
previous="ermes-orchestrator:before-provider-$(date -u +%Y%m%dT%H%M%SZ)"
docker image tag "$(docker inspect -f '{{.Image}}' ermes-stack-orchestrator-1)" "$previous"
task build:orchestrator
poetry run python -m tools.compose up -d --no-deps --force-recreate --no-build --pull never orchestrator
poetry run python -m tools.compose ps orchestrator llama-server
```

Check orchestrator health, unchanged llama container ID and the existing mocked outage tests. Validate one failure, zero completions and no dispatch on exhaustion, preserved receipts and active state, and successful recovery on a transient 503. If necessary retag with `docker image tag "$previous" ermes-orchestrator:latest` and repeat only the orchestrator up and health checks. Avoid `task up:orchestrator` here because it includes dependencies.
