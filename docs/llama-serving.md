# llama-server maintenance and bounded replay

Run from ermes-stack. The checked-in trial setting LLAMA_CACHE_RAM="0" applies on recreation, including a future general stack deployment. Keep other clients idle throughout an approved exclusive window. Never start a second instance. Confirm Windows and WSL headroom before either pass. Stop on contention or pressure. Use the existing local image only.

1. Inspect with `task llama:status`, `task llama:memory` and `task llama:logs`. Check /health and /slots at http://127.0.0.1:8081. The memory task targets the deployed WSL, cgroup v2 and NVIDIA GPU 0. Check Windows free memory separately. No-argument replay only builds the four payloads offline.
2. With approval, run the baseline on the unchanged server. Save stdout with the command below. Hold concurrency at one and do not send other traffic. The probe checks the dataset fingerprint, rebuilds actual ranked prompts and schemas and posts directly to local chat completions. No tools, dispatch, Phoenix writes or response logging.
3. With approval, run `task llama:recreate`. Verify before/after image SHA, arguments, recreation, model-load and health times. Repeat the command with a different output filename. Compare matched request positions and note cold-start differences. Check slot IDs against timestamped server launch logs. Do not retry an aborted workload until the cause is understood.
4. For rollback set LLAMA_CACHE_RAM to an empty string in config.yaml and use the same approved recreate task. Verify that --cache-ram is absent. `task llama:restart` retains the current container arguments. Neither lifecycle task builds or pulls.

```bash
../ermes-orchestrator/.venv/bin/python -m tools.llama_probe --run > /tmp/llama-baseline.jsonl
```

The probe cycles budgets-en, goals-ca, ambiguous-ca and ambiguous-es three times. It samples at roughly one second and at request boundaries. Difference cumulative swap pages, faults and CPU ticks between samples. Stop conditions include busy slots, changed process or OOM count, under 1536 MiB available, full PSI avg10 at least 1%, 85 °C, 1024 swap pages in one interval or consecutive intervals with writes or at least 64 pages transferred, 30 seconds elapsed, decode below 4 tokens/s or prefill below 80. Rates become available at completion. Cancellation closes the HTTP request. Verify the slot is idle afterward.

## Maintenance window on 2026-12-22 UTC

**Decision.** Leave the verified local image running with only `--cache-ram 0` added. This is provisional. The guards ended both passes before seven completions. No configuration has demonstrated sustained stability. Do not start a full evaluation yet.

- Both image IDs were `sha256:32ca77fcca960c551fd442bcbed7d9406d7f1fcbc9f15fbd58d30248ea92e96e` (ermes-llamacpp:cuda12.9-sm61, b11718-547208dca). Docker changed only llama-server from f33ee7d0b6ed to bf673cc0be7a. Compose took 4.52 s, log markers for model loading were 14.89 s apart, first observed HTTP readiness was 20.80 s from command start. No rebuild, pull, parallel model, replacement weights or WSL changes.
- Gemma 3 4B IT Q4_K_M with f16 projector, automatic GPU layers, context 8192, Jinja and embeddings with CLS pooling remained in place. Four slots, unified KV and six threads were confirmed after recreation. Original effective batch and microbatch were 512 with embeddings. K/V default to f16. Realized GPU layer count and flash kernel selection were unavailable. The binary supports the 8192 MiB default host cache ceiling. Allocation was unmeasured. Startup confirmed automatic disabling of idle-slot RAM caching with the zero limit. KV prefix reuse is separate. No per-request checkpoint data.
- Windows reported 17,018,486,784 physical bytes, 16,619,616 KiB OS-visible and 1,076,060 KiB free initially. Free memory varied up to 2,845,724 KiB in checks. No user .wslconfig was present. WSL exposed 7863 MiB RAM and 2048 MiB swap, initially 3372 MiB available and 62 MiB swap free. Docker stats reported 1.719 GiB, 0.05% CPU and a 7.679 GiB limit matching WSL. Raw cgroup memory includes file cache. The GPU is a 4096 MiB Quadro P1000. GPU figures are device-wide.
- At readiness RSS was 2,424,820 KiB, anonymous RSS 727,856 KiB, available RAM 3,342,340 KiB and VRAM use 2823 MiB. Swap was full and full memory PSI avg10 reached 1.36%. Waited for paging to settle. After replay at 09:22:43 RSS was 2,585,644 KiB, anonymous RSS 882,536 KiB, raw cgroup 1,999,945,728 bytes, available 3,300,676 KiB and swap free 116 KiB. GPU used 3270 MiB at 14%, 151 MHz and 51 °C. Kernel oom_kill remained five system-wide throughout. Three historical llama kills and old restart count three belong to the baseline. The new container reported healthy with zero restarts.

### Observations

[UTC samples](llama-samples.csv) contain resource counters only. The first cold GPU query delayed one sample by about six seconds. Other samples target one second with extra readings at boundaries. Rows below show first and last samples through completion or cancellation, memory in KiB except GPU MiB. Swap columns count host 4 KiB pages. Faults are process/host major faults. CPU is host busy time excluding idle and I/O wait. GPU is peak sampled utilization.

|Pass and example|RSS|Anonymous|GPU|Available|Swap in/out|Faults|CPU / GPU|Outcome|
|---|---|---|---|---|---|---|---|---|
|Default budgets-en|2529140→2530640|730932→731372|495→3280|3264224→3248172|366/0|11/138|15% / 43%|Canceled|
|Default goals-ca|2495312→2510544|731372→731884|3262→3267|3254836→3256944|55/0|185/189|22% / 96%|Canceled|
|Default ambiguous-ca|2469072→2550224|731884→851564|3273→3271|3238644→3132608|6/1416|92/102|20% / 100%|Hard stop|
|Disabled budgets-en|2425076→2610600|727984→907492|2828→3270|3443332→3257652|0/124|118/130|28% / 93%|Completed|
|Disabled goals-ca|2610600→2587052|907492→882536|3270→3270|3274628→3295432|500/0|25/173|18% / 87%|Stopped|

The first two baseline attempts individually stopped on any consecutive swap activity. After confirming idle page-ins and no full PSI or swap-out in those attempts, resumed at the next example with the documented 64-page threshold for reads. The third hit the unchanged hard limit. No further baseline inference. The disabled pass stopped during its second request on repeated page-ins. Both trial tasks used slot 0 and released it. Aborted calls lack final usage and rates. Baseline budgets-en used slot 0. Other baseline slots were not captured before replacement. ambiguous-es was prepared but never sent. All four reconstructed prompt hashes matched the original Phoenix inputs. Generated schema lengths matched, but historical schema bytes were unavailable.

Trial budgets-en took 7.087 s with 891 input, 0 cached and 22 output tokens. Prefill took 4.863 s at 183.23 tokens/s and generation 2.183 s at 9.62 tokens/s. Historical RXhwZXJpbWVudDo2 budgets-en reported 206.19 and 10.15 tokens/s with one cache hit. The historical comparison includes a different server lifetime. No matched completed control, speedup estimate or causal attribution is possible. The new server still paged with host caching disabled. Low swap headroom and the earlier global kills warrant caution. These samples do not establish cache growth, a leak, or a link between paging and slow decoding.

### Next steps

Restore host headroom before another exclusive comparison. Check Windows free RAM, WSL swap activity, PSI and competing workloads. Repeat both passes from equivalent starting conditions with the same guards. Require repeated completions beyond the historical slowdown point, stable memory, no sustained paging, no failures or restarts and no throughput collapse. Avoid another recreation just to collect missing counters under pressure.

Keep remaining config.yaml settings unchanged. Test one variable at a time only after the cache comparison. LLAMA_PARALLEL=1 limits concurrency and may reduce slot overhead, though KV is shared. LLAMA_CONTEXT_SIZE=4096 reduces KV capacity and risks longer workflows. LLAMA_GPU_LAYERS needs actual layer placement and VRAM headroom before pinning. LLAMA_BATCH_SIZE and LLAMA_UBATCH_SIZE trade scratch space for prefill throughput. LLAMA_CACHE_TYPE_K and LLAMA_CACHE_TYPE_V support q8_0 in binary help but require backend compatibility and quality tests. Never assume support for a combined setting.

Compose supplies LLAMA_BASE_URL to the orchestrator and financial agent. RouterAgent and legacy utils use chat. Journal SQL and financial entry extraction also call the shared model. ConfigAgent uses a separate encoder. No direct shared embedding or image request was identified in the checked-in consumers. External clients are unknown. Retain the projector and embeddings until usage is confirmed. Clearing LLAMA_MMPROJ_FILE removes vision and clearing LLAMA_EMBEDDINGS removes embeddings and pooling, potentially changing effective batch size.

The orchestrator source fix is separate from the live server. It propagates exhausted provider errors to the existing generation.failed publisher, restores pending confirmation, and records provider.operation, failure_reason and per-attempt status class and zero-based ordinal. The frontend already handles that event. Explicit empty-object abstention still enters ordinary chat. After approval in a separate window deploy only that component with `task build:orchestrator` followed by `poetry run python -m tools.compose up -d --no-build --pull never --no-deps --force-recreate orchestrator`. Verify one failure event and no completion or dispatch on a simulated outage.

Only after stability and a separate evaluation decision, verify fingerprint `5bae6422686cf58740ab684492f45511753802734068c21bf97c9c89adf4da24` and use a fresh experiment name. The following full run was not executed.

```bash
ERMES_BENCHMARK_ENV=production-read-only ERMES_WS_URL=ws://127.0.0.1:8091/v1/ws \
ERMES_PLANNER_LABEL=unified-lexical-v1 task evaluation:experiment:run \
  DATASET=financial-read-only-v1 DATASET_VERSION=RGF0YXNldFZlcnNpb246MQ== \
  EXPERIMENT="lexical-serving-$(date -u +%Y%m%dT%H%M%SZ)" \
  CONCURRENCY=1 REPETITIONS=1 WARMUP=0 TIMEOUT=150
```
