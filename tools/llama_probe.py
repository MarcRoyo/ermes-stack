"""Bounded local Planner replay. Only --run sends requests. Never instantiate an agent."""
import asyncio
import sys
import time
from pathlib import Path

import httpx

from .llama import URL, container, emit, inspect, sample

CASES = ("budgets-en", "goals-ca", "ambiguous-ca", "ambiguous-es")
FINGERPRINT = "5bae6422686cf58740ab684492f45511753802734068c21bf97c9c89adf4da24"


def workload():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ermes-evaluation"))
    from ermes_evaluation import datasets, retrieval
    rows = datasets.load(datasets.catalog()["financial-read-only-v1"])
    if datasets.fingerprint(rows) != FINGERPRINT:
        raise ValueError("Unexpected dataset")
    manager = retrieval.catalog()
    requests = {}
    for key, _, _, message, *_ in retrieval.cases(manager, rows):
        if key not in CASES:
            continue
        ranked = manager.rank(message)
        scores = manager.evidence(ranked)
        candidates, _ = manager.select(ranked, scores)
        domains = list(dict.fromkeys(manager.skills[c["agent"], c["id"]].domain for c in candidates))
        prompt, schema, sizes = manager.planner_request(dict(
            domains=domains, domain_evidence={d: round(scores[d], 3) for d in domains},
            catalog=candidates, attachment_count=0, draft=None, last_skill=None,
            pending=None, message=message))
        emit(example=key, **sizes)
        requests[key] = dict(model="gemma-3-4b-it-GGUF", temperature=0, max_tokens=384,
                             messages=[dict(role="user", content=prompt)],
                             response_format=dict(type="json_schema", json_schema=dict(
                                 name="routing_plan", schema=schema)))
    return requests


def guard(prev, now, swapping):
    if now["available_kib"] < 1536 * 1024 or now["full_avg10"] >= 1 or now["temp_c"] >= 85:
        raise RuntimeError("Resource headroom lost")
    if prev:
        if any(now[k] != prev[k] for k in ("start_ticks", "oom_kill")):
            raise RuntimeError("Restart or OOM")
        pages = sum(now[k] - prev[k] for k in ("pswpin", "pswpout"))
        # Small swap-ins also occur while idle. Count repeated 256 KiB/s
        # reads or any repeated writes, and stop on a single 4 MiB burst.
        active = pages >= 64 or now["pswpout"] > prev["pswpout"]
        if pages >= 1024 or (active and swapping):
            raise RuntimeError("Swap pressure")
        return active
    return False


async def replay(requests, offset=0):
    cid = container()
    info = inspect(cid)
    emit(image=info["Image"], args=info["Args"], restarts=info["RestartCount"])
    prev, swapping = None, False
    for _ in range(3):
        now = await asyncio.to_thread(sample, cid)
        emit(request="preflight", **now)
        swapping = guard(prev, now, swapping)
        prev = now
        await asyncio.sleep(1)
    async with httpx.AsyncClient(base_url=URL, timeout=30, trust_env=False) as client:
        for i, key in enumerate((CASES * 3)[offset:], start=offset):
            uid = f"{i+1}-{key}"
            slots = (await client.get("/slots", timeout=1)).raise_for_status().json()
            if any(s["is_processing"] for s in slots):
                raise RuntimeError("Busy server")
            task = slot = None
            try:
                while True:
                    tick = time.monotonic()
                    now = await asyncio.to_thread(sample, cid)
                    emit(request=uid, slot=slot, **now)
                    swapping = guard(prev, now, swapping)
                    prev = now
                    if task is None:
                        start = time.monotonic()
                        task = asyncio.create_task(client.post("/v1/chat/completions", json=requests[key]))
                    if time.monotonic() - start > 30:
                        raise TimeoutError("Inference exceeded 30 seconds")
                    done, _ = await asyncio.wait([task], timeout=max(0, tick + 1 - time.monotonic()))
                    if done:
                        break
                    if slot is None:
                        active = [s["id"] for s in (await client.get("/slots", timeout=1)).raise_for_status().json()
                                  if s["is_processing"]]
                        if len(active) > 1:
                            raise RuntimeError("Concurrent traffic")
                        if active:
                            slot = active[0]
                duration = time.monotonic() - start
                body = task.result().raise_for_status().json()
                timings = body["timings"]
                usage = body["usage"]
                now = await asyncio.to_thread(sample, cid)
                emit(request=uid, duration_s=duration, slot=body.get("id_slot", slot),
                     input=usage["prompt_tokens"], output=usage["completion_tokens"],
                     cached=usage.get("prompt_tokens_details", {}).get("cached_tokens"),
                     **{k: timings[k] for k in ("prompt_ms", "predicted_ms", "prompt_per_second",
                                               "predicted_per_second")}, **now)
                swapping = guard(prev, now, swapping)
                prev = now
                if timings["predicted_per_second"] < 4 or timings["prompt_per_second"] < 80:
                    raise RuntimeError("Throughput degraded")
            finally:
                if task is not None:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    requests = workload()
    if sys.argv[1:] == ["--run"]:
        asyncio.run(replay(requests))
