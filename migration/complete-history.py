"""Prepare product-filtered history without writing to the source repository.

Only creates .git in previously non-repository project folders. Working files
are never checked out or overwritten. Current snapshots are committed separately.
"""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile

def run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def histories(source, parent, filter_repo):
    maps = {
        "aether-platform": [("core/", "core/"), ("studio/", "studio/"), ("dev/", "dev/"), ("LICENSE", "LICENSE")],
        "aether-cad": [("Aether CAD/", ""), ("core/engine/", "aether-engine/"), ("LICENSE", "LICENSE")],
        "aether-map": [("aether-map/", ""), ("aether-player/", "player/"), ("LICENSE", "LICENSE")],
        "aether-animation": [("aether-animation/", ""), ("aether_animation/", "aether_animation/"), ("animacore/", "aether_animation/"), ("examples/", "examples/"), ("firmware/", "firmware/"), ("pyproject.toml", "pyproject.toml"), ("LICENSE", "LICENSE")],
        "aether-sketch": [("aether-sketch/", ""), ("LICENSE", "LICENSE")],
        "aether-vector": [("aether-vector/", ""), ("LICENSE", "LICENSE")],
        "aether-io": [("aether-io/", ""), ("LICENSE", "LICENSE")],
        "aether-drive": [("studio/", ""), ("LICENSE", "LICENSE")],
    }
    revision = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    # Preflight every destination before adding any repository.
    for name in maps:
        target = parent / name
        if not target.is_dir() or (target / ".git").exists():
            raise ValueError(f"Refusing missing/already-versioned destination: {target}")
    for name, paths in maps.items():
        with tempfile.TemporaryDirectory(prefix="aether-history-") as directory:
            bare = Path(directory) / "history.git"
            run(["git", "clone", "--no-local", "--bare", "--single-branch", "--no-tags", str(source), str(bare)], stdout=subprocess.DEVNULL)
            args = [str(filter_repo), "--force"]
            for old, new in paths:
                args += ["--path", old]
                if old != new:
                    args += ["--path-rename", old + ":" + new]
            run(args, cwd=bare, stdout=subprocess.DEVNULL)
            run(["git", "branch", "-m", "codex/project-split"], cwd=bare)
            run(["git", "config", "core.bare", "false"], cwd=bare)
            # Keep historical engines under CAD, never the current platform tree.
            target = parent / name
            shutil.move(str(bare), str(target / ".git"))
            run(["git", "read-tree", "HEAD"], cwd=target)
            count = subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=target, text=True).strip()
            metadata = {"source": str(source), "sourceRevision": revision, "filteredCommits": int(count), "paths": paths,
                        "note": "Filtered current-branch history; current uncommitted source snapshot is preserved in the migration commit. Drive retains Studio ancestry because it was developed there. All original branches/tags remain in the original repository."}
            (target / "SOURCE_HISTORY.json").write_text(json.dumps(metadata, indent=2) + "\n")
            print(f"{name}: retained {count} commits; original and working files untouched", flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("filter_repo", type=Path)
    args = parser.parse_args()
    histories(args.source.resolve(), args.parent.resolve(), args.filter_repo.resolve())
