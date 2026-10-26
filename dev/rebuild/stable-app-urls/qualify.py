"""Qualify stable URLs on disposable databases with the installed shared shell."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / '.verification/stable-app-urls-2026-10-26'
EV.mkdir(parents=True, exist_ok=True)
marker_path = Path.home() / 'Library/Application Support/Aether Studio Native/current-installation.json'
marker = marker_path.read_bytes()
configuration = json.loads(Path(json.loads(marker)['config']).read_text())['environment']
frontends = json.loads(Path(configuration['AETHER_NATIVE_FRONTENDS']).read_text())
env = dict(os.environ, AETHER_TEST_RELEASE='1', AETHER_TEST_NODE='/usr/local/bin/node',
           AETHER_TEST_UPDATES_STUDIO=frontends['studio'],
           AETHER_TEST_UPDATES_ASSETS=configuration['AETHER_NATIVE_FRONTENDS'],
           AETHER_UPDATES_EVIDENCE=str(EV), LC_ALL='en_US.UTF-8', LANG='en_US.UTF-8')
for name, flag in [('http-browser.log', '--app-updates-only'), ('frontends.log', '--frontends-only')]:
    print(name, flush=True)
    with (EV / name).open('w') as stream:
        subprocess.run([str(ROOT / '.venv/bin/python'), 'dev/rebuild/postgres_check.py', flag],
                       cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
assert marker_path.read_bytes() == marker, 'Host changed during qualification'
print('Disposable HTTP/browser checks passed.', flush=True)
