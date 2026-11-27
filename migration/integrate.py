"""Connect separated applications to the existing server through explicit paths."""
from pathlib import Path
import argparse,json,re

def write(path,text): path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
def integrate(root):
    platform=root/'aether-platform'
    paths={name:str(Path('..')/('aether-'+name)) for name in ['cad','map','animation','sketch','vector','io','drive']}
    write(platform/'projects.json',json.dumps({'schema':1,'projects':paths},indent=2)+'\n')
    write(platform/'core/host/projects.py','''"""Explicit installation paths for independently released Aether products.

Configuration is operator-owned, never supplied by an HTTP request.
"""
import json
import os
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[2]

def project_path(name):
    manifest = Path(os.environ.get("AETHER_PROJECTS_FILE", PLATFORM / "projects.json")).resolve()
    data = json.loads(manifest.read_text())
    if data.get("schema") != 1:
        raise ValueError("Unsupported Aether project manifest")
    value = data["projects"][name]
    return (manifest.parent / value).resolve()
''')
    p=platform/'core/host/server.py';s=p.read_text()
    s=s.replace('from core.host.map_cast import MapCast','from core.host.map_cast import MapCast\nfrom core.host.projects import project_path')
    s=s.replace('"drive": ("Aether Drive", "Files, projects and shared workspaces", REPO / "studio/dist")','"drive": ("Aether Drive", "Files, projects and shared workspaces", project_path("drive") / "dist")')
    for app,old in [('cad','Aether CAD'),('map','aether-map'),('animation','aether-animation'),('sketch','aether-sketch'),('vector','aether-vector'),('io','aether-io')]:
        s=s.replace(f'REPO / "{old}/dist"',f'project_path("{app}") / "dist"')
    s=s.replace('REPO / "aether-animation/web/dist"','project_path("animation") / "web/dist"')
    s=s.replace('REPO / "Aether CAD" / "freecad-engine"','project_path("cad") / "freecad-engine"')
    s=s.replace('REPO / "examples/', 'project_path("animation") / "examples/')
    s=s.replace('REPO / "aether-player"','project_path("map") / "player"')
    s=s.replace('LIBRARY_HOME_APPS = ("cad", "animation", "map", "drive")','LIBRARY_HOME_APPS = ("cad", "animation", "map")')
    write(p,s)
    write(platform/'pyproject.toml','''[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.build_meta"

[project]
name = "aether-platform"
version = "0.2.0a1"
requires-python = ">=3.11,<3.13"
dependencies = ["aether_animation>=0.1.0", "pillow>=10"]

[project.optional-dependencies]
dev = ["pytest>=7", "ruff"]

[tool.setuptools.packages.find]
where = ["."]
include = ["core", "core.host*"]

[tool.pytest.ini_options]
testpaths = ["core/host/tests"]
''')
    # Only Drive's reachable component tree is retained; authentication remains
    # platform-owned and is enforced by the existing /drive route before serving it.
    drive=root/'aether-drive';entry=drive/'src/main.tsx'
    write(entry,'''import { createRoot } from "react-dom/client";
import { DriveHome } from "./DriveHome";
import "@aether/ui/tokens.css";
import "@aether/ui/widgets.css";
import "./studio.css";
createRoot(document.getElementById("root")!).render(<DriveHome/>);
''')
    reachable=set()
    def visit(path):
        if path in reachable or not path.exists(): return
        reachable.add(path)
        if path.suffix not in {'.ts','.tsx','.js','.jsx','.css'}: return
        for spec in re.findall(r'(?:from\s*|import\s*|import\(\s*)[\'\"](\.[^\'\"]+)',path.read_text()):
            base=path.parent/spec
            for target in [base,*[Path(str(base)+ext) for ext in ['.ts','.tsx','.js','.css']],base/'index.ts',base/'index.tsx']:
                if target.is_file(): visit(target.resolve());break
    visit(entry.resolve())
    for file in (drive/'src').rglob('*'):
        if file.is_file() and file.resolve() not in reachable and not '.test.' in file.name and file.suffix not in {'.d.ts'}:
            # Tests whose subjects are not Drive's no longer belong here either.
            if file.name=='vite-env.d.ts': continue
            file.unlink()
    for test in (drive/'src').glob('*.test.*'):
        if not any((test.parent/(test.name.split('.test.')[0]+ext)).exists() for ext in ['.ts','.tsx']):test.unlink()
    # Map's browser harness now starts the separated platform, never the old checkout.
    p=root/'aether-map/e2e/host.py';s=p.read_text().replace('REPO = Path(__file__).resolve().parents[2]','REPO = Path(__file__).resolve().parents[2] / "aether-platform"');write(p,s)
    p=root/'aether-map/playwright.config.ts';write(p,p.read_text().replace('../.venv/bin/python','../aether-platform/.venv/bin/python'))
    manifest=root/'MIGRATION.json';data=json.loads(manifest.read_text());data['integration']={'projectManifest':'aether-platform/projects.json','drive':'Dedicated authenticated entry and reachable source subset','remainingCoupling':['Platform still hosts product HTTP routes and depends on Animation protocol','Some file-library presentation helpers still have Studio and Drive copies; extract their shared contract before cutover']};write(manifest,json.dumps(data,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);integrate(p.parse_args().root.resolve())
