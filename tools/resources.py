"""Read-only WSL2 inventory for the local Docker engine. All sizes in MiB."""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .windows_task import capture_windows_task


def counters(path):
    return {k.rstrip(":"): int(value) for k, value, *_ in
            (line.split() for line in Path(path).read_text().splitlines())}


def pressure(seconds):
    previous = counters("/proc/vmstat")
    start = time.monotonic()
    for _ in range(seconds):
        time.sleep(1)
        now = counters("/proc/vmstat")
        end = time.monotonic()
        rates = {k: round((now[k]-previous[k])/(end-start), 1)
                 for k in ("pswpin", "pswpout", "pgmajfault", "oom_kill")}
        print(datetime.now(timezone.utc).isoformat(), rates,
              Path("/proc/pressure/memory").read_text().strip().replace("\n", " "), flush=True)
        previous, start = now, end


def wsl():
    mem = counters("/proc/meminfo")
    print({k: round(mem[k]/1024, 1) for k in (
        "MemTotal", "MemAvailable", "MemFree", "AnonPages", "Cached", "Shmem", "Buffers",
        "SReclaimable", "SUnreclaim", "SwapTotal", "SwapFree", "SwapCached")})
    print("Cumulative faults and kills", {k: v for k, v in counters("/proc/vmstat").items()
                                          if k in ("pgmajfault", "oom_kill")})
    procs = []
    for p in Path("/proc").glob("[0-9]*"):
        try:
            status = (p / "status").read_text().splitlines()
            rss = next(int(l.split()[1]) for l in status if l.startswith("VmRSS:"))
            name = (p / "comm").read_text().strip()
            cmd = (p / "cmdline").read_bytes()
            if b".vscode-server" in cmd:
                name += "/VSCode" + ("/extensions" if b"extensionHost" in cmd else "")
            if name in {"cc1", "cc1plus", "nvcc", "cmake", "ninja", "buildkitd", "gcc", "clang"}:
                print("Build process", p.name, name)
            procs.append((rss, p.name, name))
        except (OSError, StopIteration):
            continue
    for rss, pid, name in sorted(procs, reverse=True)[:20]:
        print(pid, name, round(rss/1024, 1))
    result = subprocess.run(["dmesg"], capture_output=True, text=True, errors="replace")
    if result.returncode:
        print("Kernel log unavailable")
    for line in [l for l in result.stdout.splitlines() if "Killed process" in l][-5:]:
        print(line[:120])
    pressure(5)


def docker():
    ids = subprocess.check_output(["docker", "ps", "-q"], text=True).split()
    if not ids:
        return
    fmt = "{{.Name}} {{.State.Pid}} {{.RestartCount}} {{.HostConfig.Memory}} {{.Id}}"
    rows = subprocess.check_output(["docker", "inspect", "-f", fmt, *ids], text=True)
    print("Container working current anon file inactive_file kernel swap limit restarts major oom_kill")
    records = []
    for line in rows.splitlines():
        name, pid, restarts, limit, cid = line.split()
        try:
            path = Path(f"/proc/{pid}/cgroup").read_text().strip().removeprefix("0::")
            if cid not in path:
                raise ValueError("Expected local Docker cgroup v2")
            base = Path("/sys/fs/cgroup") / path.lstrip("/")
            stats = counters(base / "memory.stat")
            current = int((base / "memory.current").read_text())
            swap = int((base / "memory.swap.current").read_text())
            kills = counters(base / "memory.events")["oom_kill"]
            sizes = [current - stats["inactive_file"], current, stats["anon"], stats["file"],
                     stats["inactive_file"], stats["kernel"], swap]
            records.append(([round(n/2**20, 1) for n in sizes], name.lstrip("/"),
                            int(limit)/2**20 or "inherit", restarts, stats["pgmajfault"], kills))
        except (OSError, ValueError, KeyError) as error:
            print(name, "cgroup unavailable", error)
    for sizes, name, limit, restarts, faults, kills in sorted(records, reverse=True):
        print(name, *sizes, limit, restarts, faults, kills)


def gpu():
    for query in ("gpu=name,memory.total,memory.used,memory.free,utilization.gpu,clocks.sm,temperature.gpu",
                  "compute-apps=pid,process_name,used_gpu_memory"):
        subprocess.run(["nvidia-smi", "--format=csv", "--query-" + query], check=True)


def windows():
    result = capture_windows_task("maintenance", ["memory"])
    result.check_returncode()
    print(json.dumps(json.loads(result.stdout), indent=2))


if __name__ == "__main__":
    sections = {"wsl": wsl, "docker": docker, "gpu": gpu, "windows": windows}
    target = sys.argv[1]
    if target == "pressure":
        pressure(60)
    else:
        failed = False
        for key in sections if target == "report" else [target]:
            print(datetime.now(timezone.utc).isoformat(), key, flush=True)
            try:
                sections[key]()
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                print(key, "unavailable", error, file=sys.stderr)
                failed = True
        sys.exit(int(failed))
