"""Finish development entry points in the separated local projects."""
from pathlib import Path
import json
import sys

root = Path(sys.argv[1]).resolve()
platform = root / "aether-platform"
projects = json.loads((platform / "projects.json").read_text())["projects"]

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)

write(platform / "suite.py", '''"""Local multi-repository development checks. No live deployment changes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, json, os, subprocess, sys

ROOT = Path(__file__).resolve().parent

def projects():
    manifest = Path(os.environ.get("AETHER_PROJECTS_FILE", ROOT / "projects.json")).resolve()
    data = json.loads(manifest.read_text())
    if data.get("schema") != 1:
        raise ValueError("Unsupported project manifest")
    return {name: (manifest.parent / path).resolve() for name, path in data["projects"].items()}

def packages():
    result = [("sketch-core", ROOT / "core/sketch"), ("session", ROOT / "core/session"),
              ("ui", ROOT / "core/ui"), ("studio", ROOT / "studio")]
    return result + [(name, path / "web" if name == "animation" else path) for name, path in projects().items()]

def doctor():
    for name, path in packages():
        for file in ("package.json", "package-lock.json"):
            if not (path / file).is_file():
                raise ValueError(f"Missing {name} {file}: {path}")
        package = json.loads((path / "package.json").read_text())
        lock = json.loads((path / "package-lock.json").read_text())["packages"][""]
        for section in ("dependencies", "devDependencies"):
            if package.get(section, {}) != lock.get(section, {}):
                raise ValueError(f"Stale {name} lockfile: {section}")
            for dependency, value in package.get(section, {}).items():
                if value.startswith("file:"):
                    target = (path / value[5:]).resolve()
                    if not target.is_relative_to(path) or not target.exists():
                        raise ValueError(f"{name}: invalid local dependency {dependency} = {value}")
        print(f"{name}: {path}")
    subprocess.run(["node", str(ROOT / "dev/check-project-boundaries.mjs")], check=True)

def jobs(mode):
    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    for name, folder in packages():
        scripts = json.loads((folder / "package.json").read_text()).get("scripts", {})
        commands = ["test", "typecheck"] if mode == "test" else ["build:package", "build:library", "build"]
        for command in commands:
            if command in scripts:
                yield name + "-" + command.replace(":", "-"), folder, [npm, "run", command]
    if mode == "test":
        python = ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        paths = projects()
        yield "platform-python", ROOT, [str(python), "-m", "pytest", "core/host/tests", "-q"]
        yield "animation-python", paths["animation"], [str(python), "-m", "pytest", "aether_animation/tests", "-q"]
        yield "cad-service", paths["cad"], [str(python), "-m", "pytest", "service/tests", "-q"]
        yield "map-player", paths["map"], [str(python), "-m", "pytest", "player/tests", "-q"]

def checks(mode, workers):
    directory = ROOT / ".verification" / mode
    directory.mkdir(parents=True, exist_ok=True)
    def run(job):
        name, folder, command = job
        with (directory / (name + ".log")).open("w") as log:
            result = subprocess.run(command, cwd=folder, stdout=log, stderr=subprocess.STDOUT)
        print(f"{name}: {'PASS' if result.returncode == 0 else 'FAIL'}", flush=True)
        return name, {"exitCode": result.returncode, "log": str(directory / (name + ".log"))}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        result = dict(executor.map(run, jobs(mode)))
    (directory / "results.json").write_text(json.dumps(result, indent=2) + "\\n")
    return any(value["exitCode"] != 0 for value in result.values())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["doctor", "setup", "build", "test", "check"])
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    doctor()
    if args.action == "setup":
        return subprocess.call([sys.executable, str(ROOT / "bootstrap.py")])
    failed = False
    if args.action in ("test", "check"):
        failed |= checks("test", args.workers)
    if args.action in ("build", "check"):
        failed |= checks("build", args.workers)
    return int(failed)

if __name__ == "__main__":
    raise SystemExit(main())
''')

write(platform / "dev/check-project-boundaries.mjs", '''// Reject relative source imports crossing independently owned packages.
import {readFileSync, readdirSync} from "node:fs";
import {resolve, dirname, relative, extname} from "node:path";
import {fileURLToPath} from "node:url";
const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const manifestPath = resolve(process.env.AETHER_PROJECTS_FILE || resolve(root,"projects.json"));
const manifest = JSON.parse(readFileSync(manifestPath,"utf8"));
const roots = ["core/ui", "core/session", "core/sketch", "core/assets", "studio"].map(p=>resolve(root,p));
for (const p of Object.values(manifest.projects)) roots.push(resolve(dirname(manifestPath),p));
const ignored = new Set(["node_modules",".git","dist","dist-lib","dist-library",".venv","migration","test-results",".verification","dev","public","vendor"," REFERENCE CAD"]);
const errors=[];
function walk(dir, owner) {
  for (const entry of readdirSync(dir,{withFileTypes:true})) {
    if (entry.isSymbolicLink()) continue;
    const path=resolve(dir,entry.name);
    if (entry.isDirectory()) {if(!ignored.has(entry.name)&&!entry.name.startsWith("."))walk(path,owner);continue;}
    if(![".ts",".tsx",".js",".jsx",".mjs",".css"].includes(extname(path)))continue;
    const text=readFileSync(path,"utf8");
    const pattern=/(?:from\\s*|import\\s*\\(\\s*|require\\(\\s*|(?:@import|import)\\s*)["'](\\.\\.?\\/[^"']+)["']/g;
    for(const match of text.matchAll(pattern)) {
      const target=resolve(dirname(path),match[1].split("?")[0]);
      const rel=relative(owner,target);
      if(rel===".."||rel.startsWith("../"))errors.push(`${relative(root,path)}: ${match[1]}`);
    }
  }
}
for (const owner of roots) walk(owner,owner);
if(errors.length){console.error(errors.join("\\n"));process.exit(1);}
console.log(`Package boundaries: ${roots.length} roots, zero relative source crossings.`);
''')

workspace = {"folders": [{"name": "Aether Studio platform", "path": "."}] + [{"name": "Aether " + name.title(), "path": path} for name, path in projects.items()],
             "settings": {"files.exclude": {"**/node_modules": True, "**/.venv": True, "**/.verification": True}, "search.exclude": {"**/dist": True, "**/dist-lib": True, "**/migration/phase2-baseline": True}},
             "extensions": {"recommendations": ["dbaeumer.vscode-eslint", "ms-python.python"]}}
write(platform / "Aether.code-workspace", json.dumps(workspace, indent=2) + "\n")

for name in ["aether-platform", *["aether-" + name for name in projects]]:
    project = root / name
    ignore = project / ".gitignore"
    additions = "\n# Local verification, generated packages and preserved reference checkouts\n.verification/\ndist-library/\nbuild/\n*.egg-info/\n REFERENCE CAD/\n"
    write(ignore, ignore.read_text() + additions)
    # CI uses only each repository's own vendored package archives.
    web = "studio" if name == "aether-platform" else "web" if name == "aether-animation" else "."
    workflow = f'''name: Independent application checks
on: [push, pull_request]
jobs:
  frontend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: {web}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: npm ci
      - run: npm test -- --passWithNoTests
      - run: npm run build
'''
    if name == "aether-platform":
        workflow += '''  shared-packages:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: node dev/projects.mjs install
      - run: node dev/projects.mjs test
      - run: node dev/projects.mjs build
'''
    write(project / ".github/workflows/frontend.yml", workflow)
    # A clean local repository is the development home; deployment is separate.
    p = project / "AGENTS.md"
    text = p.read_text()
    start = text.index("This is a migration candidate")
    end = text.index("\n- This product", start)
    text = text[:start] + '''This is the product's new local development home. The previous monorepo is
retained for historical reference and the currently running deployment. Make new
changes here; do not edit both copies. Local migration evidence and suite setup
are in `../aether-platform/migration/` and `../aether-platform/suite.py`.
Read `SOURCE_HISTORY.json` for preserved ancestry. No remote is configured yet.
''' + text[end:]
    write(p, text)

print("Created suite checks, multi-project workspace and independent CI.")
