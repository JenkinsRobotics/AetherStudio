"""Record the candidate delta while retaining the initial delivery hashes."""
from pathlib import Path
import hashlib
import json
import os
import sys

root = Path(sys.argv[1]).resolve()
folder = root / "aether-platform/migration"
original = json.loads((folder / "delivery.json").read_text())
excluded = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache",
            ".ruff_cache", "test-results", "playwright-report", ".vite", "build"}
current = {}
for project in original["projects"]:
    for directory, dirs, names in os.walk(root / project):
        dirs[:] = [d for d in dirs if d not in excluded and not d.endswith(".egg-info")]
        for name in names:
            path = Path(directory) / name
            if path.is_symlink() or path.suffix in {".pyc", ".tsbuildinfo"} or name == ".DS_Store":
                continue
            relative = path.relative_to(root).as_posix()
            if relative == "aether-platform/migration/phase2-changes.json":
                continue
            current[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
before = original["fileHashes"]
report = {
    "baseline": "delivery.json",
    "note": "Local candidate delta; includes rebuilt distribution files and evidence. Not a production cutover.",
    "modified": {p: h for p, h in current.items() if p in before and before[p] != h},
    "added": {p: h for p, h in current.items() if p not in before},
    "removed": sorted(set(before) - set(current)),
}
(folder / "phase2-changes.json").write_text(json.dumps(report, indent=2) + "\n")
print({key: len(report[key]) for key in ("modified", "added", "removed")})
