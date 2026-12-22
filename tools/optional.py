"""Explicit, single-host lifecycle for optional services in the existing Compose project."""
import fcntl
import json
import sys
import time
from pathlib import Path

from .compose import build_environment, load_config, run_command, run_compose

STORAGE = ("etcd", "minio")
SEMANTIC = (*STORAGE, "standalone")
UI = ("docs", "frontend")
PROFILES = ["--profile", "docs", "--profile", "semantic-tools"]


def read(env, *args):
    result = run_command(list(args), env)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Docker command failed")
    return result.stdout.strip()


def compose(env, *args):
    if run_compose([*PROFILES, *args], env):
        raise RuntimeError("Optional service operation failed")


def running(env):
    names = read(env, "docker", "compose", *PROFILES, "ps", "--services", "--status", "running")
    return set(names.splitlines())


def containers(env, services):
    if not services:
        return {}
    ids = read(env, "docker", "compose", *PROFILES, "ps", "-aq", *sorted(services)).split()
    if not ids:
        return {}
    fmt = '{{index .Config.Labels "com.docker.compose.service"}} {{.Id}}'
    rows = read(env, "docker", "inspect", "-f", fmt, *ids)
    result = dict(line.split() for line in rows.splitlines())
    if len(result) != len(ids) or not result.keys() <= set(services):
        raise RuntimeError("Expected one container per optional service")
    return result


def semantic_idle(env):
    # The exclusive window also requires an operator check for queued jobs.
    try:
        table = read(env, "docker", "exec", "milvus-standalone", "cat",
                     "/proc/net/tcp", "/proc/net/tcp6")
        if "local_address" not in table:
            return False
        return not any(cols[1].endswith(":4C4A") and cols[3] == "01"
                       for cols in map(str.split, table.splitlines()) if len(cols) > 3)
    except RuntimeError:
        return False


def stop_semantic(env, services):
    if "standalone" in services:
        compose(env, "stop", "--timeout", "120", "standalone")
    storage = [s for s in STORAGE if s in services]
    if storage:
        compose(env, "stop", *storage)


def prepare(env, state):
    if state.exists():
        raise RuntimeError("Window already recorded. Run task evaluation:restore first.")
    active = running(env) & set(UI + SEMANTIC)
    if "standalone" in active and not semantic_idle(env):
        print("Keeping semantic services running because Milvus is busy or activity is unknown.")
        active.difference_update(SEMANTIC)
    saved = containers(env, active)
    if saved.keys() != active:
        raise RuntimeError("Optional service state changed during preparation")
    with state.open("x") as stream:
        json.dump(saved, stream)
    print("Recorded", sorted(saved), "in", state)
    if active.intersection(UI):
        compose(env, "stop", *sorted(active.intersection(UI)))
    stop_semantic(env, active)


def wait_ready(env, ids):
    deadline = time.monotonic() + 180
    while True:
        states = read(env, "docker", "inspect", "-f",
                      "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}",
                      *ids).splitlines()
        if states and all(s in ("healthy", "running") for s in states):
            return
        if time.monotonic() >= deadline or any(s in ("dead", "exited") for s in states):
            raise RuntimeError("Readiness failed. Window record retained for retry.")
        time.sleep(2)


def restore(env, state):
    saved = json.loads(state.read_text())
    if not set(saved) <= set(UI + SEMANTIC) or containers(env, saved) != saved:
        raise RuntimeError("Optional containers changed. Check the window record before restoring.")
    for group in (STORAGE, ("standalone",), UI):
        ids = [saved[s] for s in group if s in saved]
        if ids:
            # Start exact IDs so Compose cannot start unsaved dependencies.
            read(env, "docker", "start", *ids)
            wait_ready(env, ids)
    state.unlink()


def main(action):
    env = build_environment(load_config())
    state = Path(env["ERMES_DATA_ROOT"]) / "headless-window.json"
    if action == "status":
        compose(env, "ps", "-a", *SEMANTIC)
        return
    with state.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "restore":
            restore(env, state)
        elif action == "prepare":
            prepare(env, state)
        elif state.exists():
            raise RuntimeError("Restore the headless window first")
        elif action == "up":
            for group in (STORAGE, ("standalone",)):
                compose(env, "up", "-d", "--no-build", "--pull", "never", "--no-deps",
                        "--no-recreate", "--wait", "--wait-timeout", "180", *group)
        elif action == "stop":
            stop_semantic(env, running(env))
        else:
            raise ValueError(action)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(str(error))
