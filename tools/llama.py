"""Local llama-server lifecycle and resource sampling. No builds or pulls."""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from .compose import build_environment, load_config

URL = "http://127.0.0.1:8081"


def run(*args, **kwargs):
    return subprocess.check_output(args, text=True, timeout=10, **kwargs).strip()


def container():
    cid = run("docker", "compose", "ps", "-aq", "llama-server", env=build_environment(load_config()))
    if not cid or "\n" in cid:
        raise RuntimeError("Expected exactly one existing llama-server")
    return cid


def inspect(cid):
    return json.loads(run("docker", "inspect", cid))[0]


def emit(**data):
    print(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(), **data)), flush=True)


def sample(cid):
    status = run("docker", "exec", cid, "cat", "/proc/1/stat", "/sys/fs/cgroup/memory.current",
                 "/proc/1/status").splitlines()
    proc = status[0].split()
    rss = {line.split(":")[0]: int(line.split()[1]) for line in status[2:]
           if line.startswith(("VmRSS:", "RssAnon:"))}
    mem = {l.split(":")[0]: int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines()}
    vm = dict(l.split() for l in Path("/proc/vmstat").read_text().splitlines())
    cpu = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    gpu = run("nvidia-smi", "-i", "0", "--format=csv,noheader,nounits",
              "--query-gpu=memory.used,memory.free,utilization.gpu,clocks.sm,temperature.gpu")
    psi = Path("/proc/pressure/memory").read_text().splitlines()
    return dict(rss_kib=rss["VmRSS"], anon_kib=rss["RssAnon"], cgroup_bytes=int(status[1]),
                start_ticks=int(proc[21]), major=int(proc[11]), cpu_ticks=int(proc[13])+int(proc[14]),
                host_ticks=sum(cpu), idle_ticks=sum(cpu[3:5]), available_kib=mem["MemAvailable"],
                swap_free_kib=mem["SwapFree"], full_avg10=float(psi[1].split()[1].split("=")[1]),
                **{k: int(vm[k]) for k in ("pswpin", "pswpout", "pgmajfault", "oom_kill")},
                **dict(zip(("gpu_used_mib", "gpu_free_mib", "gpu_pct", "sm_mhz", "temp_c"),
                           map(int, gpu.split(",")), strict=True)))


def recreate():
    env = build_environment(load_config())
    old = inspect(container())
    service = json.loads(run("docker", "compose", "config", "--format", "json", env=env))["services"]["llama-server"]
    image = run("docker", "image", "inspect", "--format", "{{.Id}}", service["image"])
    if old["Image"] != image:
        raise RuntimeError("Local image tag differs from current container")
    emit(before=image, args=old["Args"], desired=service["command"])
    start = time.monotonic()
    subprocess.run(["docker", "compose", "up", "-d", "--no-build", "--pull", "never",
                    "--no-deps", "--force-recreate", "llama-server"], env=env, check=True)
    elapsed = time.monotonic() - start
    cid = container()
    new = inspect(cid)
    emit(after=new["Image"], recreate_s=elapsed, args=new["Args"])
    if new["Image"] != image or new["Args"] != service["command"]:
        raise RuntimeError("Unexpected image or arguments")
    while time.monotonic() - start < 150:
        if inspect(cid)["RestartCount"]:
            raise RuntimeError("Unexpected restart")
        try:
            with urlopen(URL + "/health", timeout=1) as response:
                if json.load(response).get("status") == "ok":
                    break
        except (URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(.5)
    else:
        raise TimeoutError("llama-server did not become ready")
    ready = time.monotonic() - start
    logs = run("docker", "logs", "-t", cid, stderr=subprocess.STDOUT)
    def stamp(marker):
        return next((datetime.fromisoformat(l.split()[0]) for l in logs.splitlines() if marker in l), None)
    a, b = stamp("load_model: loading model"), stamp("llama_server: model loaded")
    emit(ready_s=ready, load_s=(b-a).total_seconds() if a and b else None, **sample(cid))


if __name__ == "__main__":
    if sys.argv[1:] == ["recreate"]:
        recreate()
    elif sys.argv[1:] == ["memory"]:
        cid = container()
        emit(restarts=inspect(cid)["RestartCount"], **sample(cid))
    else:
        sys.exit("Specify memory or recreate")
