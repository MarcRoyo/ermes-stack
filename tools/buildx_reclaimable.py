"""List reclaimable Docker Buildx cache records."""

import json
import subprocess


def main() -> int:
    result = subprocess.run(
        ["docker", "buildx", "du", "--format=json"], stdout=subprocess.PIPE, text=True
    )
    if result.returncode:
        return result.returncode

    print(f"{'ID':<30} {'SIZE':<12} LAST USED")
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if record.get("Reclaimable") is True:
            size = record.get("Size")
            last_used = record.get("LastUsedAt") or ""
            print(f"{record['ID']:<30} {str(size) if size is not None else '':<12} {last_used}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
