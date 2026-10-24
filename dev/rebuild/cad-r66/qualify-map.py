"""Authenticate only against a disposable database using the exact staged app packages."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

root = Path.cwd()
generation = Path.home() / 'Library/Application Support/Aether Studio Native/cad-aether-engine-20261020-r66'
evidence = root / '.verification/cad-functional-audit-2026-10-23'
config = json.loads((generation / 'installation.json').read_text())['environment']
stage_bytes = (generation / 'stage-report.json').read_bytes()
stage = json.loads(stage_bytes)
gates = json.loads((evidence / 'release-gates.json').read_text())
sha = lambda data: hashlib.sha256(data).hexdigest()
assert sha((generation / 'bin/aether-native-host').read_bytes()) == gates['host_sha256']
for path, expected in gates['host_sources'].items():
    assert sha((root / path).read_bytes()) == expected, path
assert sha((root / 'target/release/aether-native-host').read_bytes()) == gates['host_sha256']
env = dict(os.environ, LC_ALL='en_US.UTF-8', LANG='en_US.UTF-8')
env.update(AETHER_TEST_RELEASE='1',
           AETHER_TEST_FRONTEND_MANIFEST=str(generation / 'frontends.json'),
           AETHER_TEST_ANIMATION=config['AETHER_NATIVE_ANIMATION'],
           AETHER_TEST_MAP_DOWNLOADS=config['AETHER_NATIVE_MAP_DOWNLOADS'],
           AETHER_FRONTEND_EVIDENCE=str(evidence / 'r66-map-qualification'),
           AETHER_TEST_CAD_AGENT_BROWSER=str(Path(__file__).with_name('browser-check.mjs').resolve()))
for path in json.loads((generation / 'products.json').read_text())['manifests']:
    app = json.loads(Path(path).read_text())['app']
    env['AETHER_TEST_' + app.upper() + '_WORKER'] = path
log = evidence / 'r66-map-qualification.log'
with log.open('w') as stream:
    subprocess.run([str(root / '.venv/bin/python'), 'dev/rebuild/postgres_check.py', '--cad-agents-browser'], env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
for path, expected in gates['host_sources'].items():
    assert sha((root / path).read_bytes()) == expected
assert sha((root / 'target/release/aether-native-host').read_bytes()) == gates['host_sha256']
assert (generation / 'stage-report.json').read_bytes() == stage_bytes
browser = json.loads((evidence / 'r66-map-qualification/map-browser-check.json').read_text())
assert browser['passed'] is True and 'test result: ok' in log.read_text()
record = {'host_sha256': stage['host_sha256'], 'stage_report_sha256': sha(stage_bytes),
          'log_sha256': sha(log.read_bytes()), 'browser': browser}
(generation / 'map-qualification.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(browser))
