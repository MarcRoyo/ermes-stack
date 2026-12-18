"""Mirror sibling Ermes documentation into the Zensical project."""

from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import quote


def collect(workspace: Path) -> None:
    portal = workspace / "ermes-docs"
    output = portal / "docs" / "repositories"
    manifest = portal / "collected.json"
    if not (portal / "zensical.toml").is_file():
        raise ValueError(f"Missing portal at {portal}")
    if output.is_symlink() or manifest.is_symlink():
        raise ValueError("Expected local portal paths")

    previous = json.loads(manifest.read_text()) if manifest.exists() else {}
    files = {}
    index = ["# Repository guides", ""]
    for repo in sorted(workspace.glob("ermes-*")):
        source = repo / "docs"
        if repo == portal or not (repo / ".git").exists() or not source.is_dir():
            continue
        if source.is_symlink() or repo.resolve() == portal.resolve():
            raise ValueError(f"Unexpected source: {source}")
        links = []
        for path in sorted(source.rglob("*")):
            relative = path.relative_to(source)
            if any(part.startswith(".") for part in relative.parts):
                continue
            if path.is_symlink():
                raise ValueError(f"Cannot publish symlink: {path}")
            if not path.is_file():
                continue
            key = (Path(repo.name) / relative).as_posix()
            files[key] = path.read_bytes()
            if path.suffix.lower() in {".md", ".markdown"}:
                links.append(f"- [{relative.as_posix()}]({quote(key)})")
        if links:
            index.extend([f"## {repo.name}", "", *links, ""])

    # A partial checkout must not silently erase another repository's guides.
    for name in previous:
        repo = workspace / name.split("/")[0]
        if "/" in name and not (repo / ".git").exists():
            raise ValueError(f"Missing checkout: {repo}")

    files["index.md"] = "\n".join(index).encode()
    current = {name: sha256(data).hexdigest() for name, data in files.items()}
    changed = []
    removed = []
    for name in sorted(previous.keys() | current.keys()):
        path = output / name
        if ".." in Path(name).parts or path.resolve() != path or not path.is_relative_to(output):
            raise ValueError(f"Unsafe destination: {path}")
        if path.exists():
            digest = sha256(path.read_bytes()).hexdigest()
            if digest == current.get(name):
                continue
            if digest != previous.get(name):
                raise ValueError(f"Preserve local changes before collecting: {path}")
            if name not in current:
                removed.append(path)
        if name in current:
            changed.append(name)

    for name in changed:
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(files[name])
    for path in removed:
        path.unlink()
    if current != previous:
        manifest.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
    print(f"{len(files) - 1} source files, {len(changed)} updated, {len(removed)} removed")


if __name__ == "__main__":
    collect(Path(__file__).resolve().parents[2])
