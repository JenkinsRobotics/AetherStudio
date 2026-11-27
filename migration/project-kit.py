"""Add portable developer entry points to the extracted local candidates."""
from pathlib import Path
import argparse,json,shutil

HERE=Path(__file__).resolve().parent
PROJECTS=['aether-platform','aether-cad','aether-map','aether-animation','aether-sketch','aether-vector','aether-io','aether-drive']

def write(path,text):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)

def kit(root):
    platform=root/'aether-platform'
    for name in PROJECTS:
        project=root/name
        shutil.copy2(HERE.parents[1]/'LICENSE',project/'LICENSE')
        readme=project/'README.md'
        if readme.exists() and not (project/'README.pre-split.md').exists():shutil.copy2(readme,project/'README.pre-split.md')
        directory='web' if name=='aether-animation' else 'studio' if name=='aether-platform' else '.'
        write(readme,f'''# {name}

Local migration candidate for Aether. Extracted from the current working source,
including uncommitted changes. **Production still uses the original Aether Studio
checkout.** Read `MIGRATION.md` before switching development to this folder.

## Build

Use Node 22.12+ and npm. From `{directory}`:

```sh
npm ci
npm run build
```

Shared Aether packages are versioned archives under `vendor/`, with lockfile
integrity checks. No frontend imports source from the original checkout. Archives
are temporary local distribution until the package registry is configured.
The platform serves these builds using `aether-platform/projects.json`.

The existing product README is retained as `README.pre-split.md` where present.
Some older paths in historical documentation refer to the former monorepo.
''')
        if name=='aether-cad':
            with readme.open('a') as f:f.write('\nThe FreeCAD adapter remains the default engine (`freecad-engine/`); the parked\nTypeScript/WASM engine stays product-owned in `aether-engine/`. Before running\nengine tests, run `npm ci` inside `aether-engine/`. Native tests additionally need\nFreeCAD and `AETHER_PYTHON` set to a Python 3.11 interpreter.\n')
        if name=='aether-animation':
            p=project/'pyproject.toml';p.write_text(p.read_text().replace('testpaths = ["aether_animation/tests", "core/host/tests"]','testpaths = ["aether_animation/tests"]'))
        write(project/'AGENTS.md',f'''# {name} contributor contract

This is a migration candidate, not yet the production source of truth. Coordinate
cutover through `../aether-platform/MIGRATION.md`; do not independently edit both
the old and new copies. Preserve local changes and read git status before edits.

- This product owns its domain engine, document meaning, UI, and runtime adapters.
- Consume shared UI/artwork/session/sketch as versioned packages; do not import a
  sibling project's source or copy shared icon geometry.
- CAD's parked `@aether/core` belongs exclusively to CAD. New parametric features
  use its FreeCAD adapter; read its ATTRIBUTION.md before changing it.
- Animation semantics belong to `aether_animation`, not the UI or renderer.
- Shared UI must not import a product engine or implement network transport.
- Keep original artwork and third-party attribution. Never overwrite branding/originals.
- Test changes in the owning project and record remaining limitations honestly.

Original architecture contracts are preserved in the original Aether Studio
checkout. Web frontends remain React/TypeScript. Native desktop packaging is
planned; this extraction does not add Tauri or replace engines with Rust.
''')
        write(project/'MIGRATION.md',f'''# {name} migration status

Candidate snapshot: 2026-10-09. The original installation remains active.
This folder is ready for independent frontend development/build verification,
but is **not a completed production cutover**. No remote was created or pushed.

The authoritative inventory, validation report, and remaining gates are in
`{'./' if name=='aether-platform' else '../aether-platform/'}migration/`.
Shared release: 0.2.0-alpha.4, distributed as local archives.

Before switching the source of truth, reconcile source drift from the original
checkout, resolve the recorded browser/test failures, finish platform/product
service boundaries, choose history retention, and validate deployment. Desktop
packaging and new command/runtime contracts are a following implementation stage.
''')
        ignore=project/'.gitignore'
        ignore.write_text(ignore.read_text()+'dist-lib/\n.pytest_cache/\n.ruff_cache/\n*.egg-info/\n')
        workflow=project/'.github/workflows/frontend.yml'
        # Production builds form the first independent CI gate. Full test suites
        # are documented separately until all source snapshot failures are triaged.
        write(workflow,f'''name: Independent frontend build
on: [push, pull_request]
jobs:
  frontend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: {directory}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: npm ci
      - run: npm run build
''')
    # Preserve former suite workflows outside the active GitHub directory: their
    # paths belong to the old monorepo, not this extracted platform checkout.
    workflows=platform/'.github/workflows'
    for p in workflows.glob('*'):
        if p.name!='frontend.yml':
            dest=platform/'migration/legacy-workflows'/p.name;dest.parent.mkdir(parents=True,exist_ok=True);p.rename(dest)
    write(platform/'package.json',json.dumps({'name':'aether-platform','version':'0.2.0-alpha.4','private':True,'scripts':{'setup:web':'node dev/projects.mjs install','build':'node dev/projects.mjs build','test':'node dev/projects.mjs test'},'engines':{'node':'>=22.12.0'}},indent=2)+'\n')
    write(platform/'dev/projects.mjs','''import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
const mode=process.argv[2];
if(!['install','build','test'].includes(mode))throw Error('Expected install, build or test');
for(const cwd of ['core/sketch','core/session','core/ui','studio']){
 const pkg=JSON.parse(readFileSync(`${cwd}/package.json`,'utf8'));
 const args=mode==='install'?['ci']:pkg.scripts?.[mode]?['run',mode]:null;
 if(!args)continue;
 const result=spawnSync(process.platform==='win32'?'npm.cmd':'npm',args,{cwd,stdio:'inherit',shell:process.platform==='win32'});
 if(result.error||result.status!==0)process.exit(result.status||1);
}
''')
    write(platform/'bootstrap.py','''"""Install separated local apps without touching the existing installation."""
from pathlib import Path
import argparse,json,subprocess,sys,venv
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--python-only',action='store_true');args=p.parse_args()
if not (3,11)<=sys.version_info[:2]<(3,13):raise SystemExit('Use Python 3.11 or 3.12')
projects={name:(root/path).resolve() for name,path in json.loads((root/'projects.json').read_text())['projects'].items()}
if not (root/'.venv').exists():venv.create(root/'.venv',with_pip=True)
python=root/'.venv'/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')
subprocess.run([str(python),'-m','pip','install','-e',str(projects['animation'])+'[dev,media]','-e',str(root)+'[dev]'],check=True)
if not args.python_only:
 for folder in [root/'core/sketch',root/'core/session',root/'core/ui',root/'studio',*[path/('web' if name=='animation' else '') for name,path in projects.items()]]:
  subprocess.run(['npm.cmd' if sys.platform=='win32' else 'npm','ci'],cwd=folder,check=True)
  package=json.loads((folder/'package.json').read_text())
  if 'build' in package.get('scripts',{}):subprocess.run(['npm.cmd' if sys.platform=='win32' else 'npm','run','build'],cwd=folder,check=True)
print('Prepared. Start with .venv/bin/python -m core.host serve --data /an/explicit/separate/data-directory')
''')
    with (platform/'README.md').open('a') as f:f.write('''
## Local installation

Keep the sibling app folders alongside this folder, or edit `projects.json`.
Run `python3.11 bootstrap.py` to install Python and web dependencies and build the
suite. This uses only the new projects. The bootstrap does not start a server or
change login items, launch agents, or existing installation data.

Use an explicit separate data directory when trying the candidate server:
`.venv/bin/python -m core.host serve --data /path/to/aether-candidate-data`.
Choose a free server port during candidate setup if the existing server is running.
Do not point the candidate at your production data until cutover is approved.

Remaining architecture work is recorded in `migration/IMPLEMENTATION.md`.
''')
    write(platform/'migration/IMPLEMENTATION.md','''# ArtCraft-inspired implementation status

## Implemented in the candidates

- Product folders: CAD, Map (including player), Animation (Python engine plus web),
  Sketch, Vector, IO, Drive, and a platform/server folder.
- Versioned local archives for UI, assets, session, and shared sketch. Apps have
  their own lockfiles and consume package APIs, not sibling frontend source.
- UI emits JavaScript plus declarations; no CAD engine dependency in shared UI.
  CAD-backed gallery examples are owned by CAD.
- Drive has a dedicated entry and build; Studio registers sibling build locations
  via an explicit operator-owned `projects.json` manifest.
- Original installation, working changes, archived branding and product engines
  retained. No ArtCraft source was copied and no remote publishing performed.

## Next implementation gates

1. Complete ownership: product HTTP routes remain in the platform server, and
   the server still imports Animation's protocol. Move those behind registered
   product adapters, with authentication/storage contracts kept platform-owned.
2. Resolve duplicated Studio/Drive library helpers through a platform contract.
   Audit shared UI's feature-shaped widgets before declaring it fully neutral.
3. Reconcile original-source drift, remaining tests, licenses and repository
   history before switching development or production to the extracted projects.
4. Add a typed command/transaction interface to each product incrementally,
   using existing product commands. Do not create a second document truth.
5. Add one thin desktop shell around the same web UI, with explicit filesystem,
   native engine and device adapters. Tauri is the proposed shell, not installed
   by this extraction. Keep FreeCAD and Animation Python engines; evaluate Rust
   and WebGPU only against a concrete workload and measurable benefit.
6. Complete desktop, browser and headless-player acceptance. Registry publishing,
   remote repositories and release signing follow separately.

## Reference

VectorCraft documents reusing its application UI in native and web hosts:
https://github.com/storytold/vectorcraft/blob/main/apps/vectorcraft-web/src/main.rs
EffectCraft browser architecture:
https://github.com/storytold/effectcraft/blob/main/docs/web.md
These inform boundaries and host adapters. Aether retains its React interface
and product engines; it is not a source or stack transplant.
''')
    # Retain the precise migration implementation alongside its output.
    for p in HERE.glob('*'):
        if p.is_file():shutil.copy2(p,platform/'migration'/p.name)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);kit(p.parse_args().root.resolve())
