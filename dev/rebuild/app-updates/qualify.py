"""Qualify independent updates using disposable databases, never live credentials."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / '.verification/app-updates-2026-10-24'
EVIDENCE.mkdir(parents=True, exist_ok=True)
marker = Path.home() / 'Library/Application Support/Aether Studio Native/current-installation.json'
marker_bytes = marker.read_bytes()
current = json.loads(marker_bytes)
environment = json.loads(Path(current['config']).read_text())['environment']
env = dict(os.environ, AETHER_TEST_RELEASE='1', AETHER_TEST_NODE='/usr/local/bin/node',
           AETHER_TEST_UPDATES_STUDIO=str(ROOT / 'studio/dist'),
           AETHER_TEST_UPDATES_ASSETS=environment['AETHER_NATIVE_FRONTENDS'],
           LC_ALL='en_US.UTF-8', LANG='en_US.UTF-8')
def run(log, command, cwd=ROOT, environment=env):
    print(log, flush=True)
    with (EVIDENCE / log).open('w') as stream:
        subprocess.run(command, cwd=cwd, env=environment, stdout=stream, stderr=subprocess.STDOUT, check=True)
run('studio-build.log', ['npm', 'run', 'build'], ROOT / 'studio')
run('unit.log', ['cargo', 'test', '--locked', '-p', 'aether-server', '--lib'])
run('release-build.log', ['cargo', 'build', '--locked', '--release', '-p', 'aether-server', '--bin', 'aether-native-host'])
run('http-browser.log', [str(ROOT / '.venv/bin/python'), 'dev/rebuild/postgres_check.py', '--app-updates-only'])
run('frontends-regression.log', [str(ROOT / '.venv/bin/python'), 'dev/rebuild/postgres_check.py', '--frontends-only'])
mapenv = dict(env, AETHER_TEST_HOT_APP_UPDATES='1',
    AETHER_TEST_FRONTEND_MANIFEST=environment['AETHER_NATIVE_FRONTENDS'],
    AETHER_TEST_ANIMATION=environment['AETHER_NATIVE_ANIMATION'],
    AETHER_TEST_MAP_DOWNLOADS=environment['AETHER_NATIVE_MAP_DOWNLOADS'],
    AETHER_FRONTEND_EVIDENCE=str(EVIDENCE / 'map'),
    AETHER_TEST_CAD_AGENT_BROWSER=str(ROOT / 'dev/rebuild/cad-r66/browser-check.mjs'))
for path in json.loads(Path(environment['AETHER_NATIVE_PRODUCTS']).read_text())['manifests']:
    app = json.loads(Path(path).read_text())['app']
    mapenv['AETHER_TEST_' + app.upper() + '_WORKER'] = path
run('map-regression.log', [str(ROOT / '.venv/bin/python'), 'dev/rebuild/postgres_check.py', '--cad-agents-browser'], environment=mapenv)
assert marker.read_bytes() == marker_bytes, 'The live installation changed during qualification; qualify its new baseline before staging'
sha = lambda data: hashlib.sha256(data).hexdigest()
sources = sorted({p for base in ['crates','studio/src'] for p in (ROOT / base).rglob('*') if p.is_file() and p.suffix in {'.rs','.toml','.tsx','.ts','.css'}} | {ROOT/'Cargo.lock',ROOT/'Cargo.toml'})
record = {'host_sha256': sha((ROOT/'target/release/aether-native-host').read_bytes()),
          'parent_marker_sha256': sha(marker_bytes), 'parent_generation': current['generation'],
          'sources': {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in sources},
          'logs': {p.name: sha(p.read_bytes()) for p in EVIDENCE.glob('*.log')},
          'installed': False}
(EVIDENCE/'qualification.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['sources','logs']}))
