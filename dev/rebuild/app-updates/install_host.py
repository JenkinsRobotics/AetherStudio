"""Install the approved Studio alpha-0.1.1 stage; never migrate/restore PostgreSQL.

Without --install this only verifies the stage and live preservation baseline.
The captured installation must still match exactly immediately before stopping.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import ssl
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'dev/rebuild/cad-r66'), str(ROOT / 'dev/rebuild')]
import database_checks as audit
from preservation import preserved, http_checks, tree
from app_update import atomic, control

BASE = Path.home() / 'Library/Application Support/Aether Studio Native'
GEN = BASE / 'studio-alpha-0.1.1'
EV = ROOT / '.verification/app-updates-2026-10-24'
MARKER = BASE / 'current-installation.json'
AGENT = Path.home() / 'Library/LaunchAgents/com.aether.studio.native.server.plist'
HOST = '37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378'
DOMAIN = f'gui/{os.getuid()}'
JOB = DOMAIN + '/com.aether.studio.native.server'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2) + '\n').encode()


def keep(config):
    # Extend the earlier CAD-only verifier to protect CAD too, while allowing
    # this explicitly approved Studio frontend replacement.
    result = preserved(config)
    del result['frontends']['studio']
    env = config['environment']
    front = json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    root = front['apps']['cad']
    result['frontends']['app:cad'] = {'path': root, 'files': tree(Path(root))}
    products = json.loads(Path(env['AETHER_NATIVE_PRODUCTS']).read_text())
    for name in products['manifests']:
        path = Path(name)
        manifest = json.loads(path.read_text())
        result['workers'][str(path)] = sha(path.read_bytes())
        entry = path.parent / manifest['entry']
        result['workers'][str(entry)] = sha(entry.read_bytes())
    return result


def schemas(config):
    assert audit.sql(config, 'SELECT version,checksum FROM aether_access.schema_state;').strip() == f'26|{audit.access_checksum(26)}'
    actual = set(audit.sql(config, "SELECT 'identity',version FROM aether_identity.schema_state UNION ALL SELECT 'store',version FROM aether_store.schema_state UNION ALL SELECT 'settings',version FROM aether_settings.schema_state;").splitlines())
    assert actual == {'identity|5', 'store|3', 'settings|4'}


def launch(*args):
    return subprocess.run(['launchctl', *args], capture_output=True, timeout=15)


def start():
    for _ in range(60):
        if launch('bootstrap', DOMAIN, str(AGENT)).returncode == 0:
            return
        time.sleep(.5)
    raise RuntimeError('Server registration failed')


def ready(config):
    env = config['environment']
    origin = env['AETHER_NATIVE_PUBLIC_ORIGIN'].rstrip('/')
    tls = ssl.create_default_context(cafile=str(Path(env['AETHER_NATIVE_TLS_ROOT']) / 'aether-ca.pem')) if origin.startswith('https:') else None
    for _ in range(60):
        try:
            with urllib.request.urlopen(origin + '/api/status', timeout=3, context=tls) as response:
                ok = json.load(response).get('ready')
            with urllib.request.urlopen(origin + '/healthz', timeout=3, context=tls) as response:
                ok = ok and response.status == 200
            if ok:
                return
        except (OSError, ValueError):
            pass
        time.sleep(.5)
    raise RuntimeError('Server not ready')


def preflight():
    report = json.loads((GEN / 'stage-report.json').read_text())
    raw, prior = MARKER.read_bytes(), AGENT.read_bytes()
    assert sha(raw) == report['parent_marker_sha256'], 'Installation changed since staging: restage; do not bypass this guard'
    assert sha(prior) == report['parent_plist_sha256']
    assert raw == (GEN / 'previous-installation.json').read_bytes()
    assert prior == (GEN / 'previous-server.plist').read_bytes()
    old = json.loads(raw)
    config_bytes = Path(old['config']).read_bytes()
    assert sha(config_bytes) == report['parent_config_sha256']
    assert sha(Path(old['binary']).read_bytes()) == old['binary_sha256']
    config = json.loads(config_bytes)
    new = json.loads((GEN / 'installation.json').read_text())
    assert sha((GEN / 'installation.json').read_bytes()) == report['configuration_sha256']
    assert sha((GEN / 'frontends.json').read_bytes()) == report['frontends_sha256']
    assert report['release'] == 'alpha-0.1.1' and report['host_sha256'] == HOST
    assert sha((GEN / 'bin/aether-native-host').read_bytes()) == HOST
    qualification = (EV / 'qualification.json').read_bytes()
    assert sha(qualification) == report['qualified_source_sha256']
    gate = json.loads(qualification)
    assert gate['host_sha256'] == HOST and gate['parent_marker_sha256'] == sha(raw)
    for name, expected in gate['sources'].items():
        assert sha((ROOT / name).read_bytes()) == expected, f'Qualified source changed: {name}'
    for name, expected in gate['logs'].items():
        data = (EV / name).read_bytes()
        if name == 'qualification-progress.log':
            # qualify.py hashes its stdout before printing this final record.
            # Accept only that exact completion line after the hashed prefix.
            trailer = (json.dumps({key: value for key, value in gate.items() if key not in ('sources', 'logs')}) + '\n').encode()
            assert data.endswith(trailer)
            data = data[:-len(trailer)]
        assert sha(data) == expected, f'Qualification log changed: {name}'
    expected = json.loads(config_bytes)
    expected['environment']['AETHER_NATIVE_FRONTENDS'] = str(GEN / 'frontends.json')
    updates = BASE / 'app-updates'
    expected['environment']['AETHER_NATIVE_APP_UPDATES'] = str(updates)
    assert new == expected, 'Unexpected configuration change'
    assert updates.is_dir() and not updates.is_symlink() and not updates.stat().st_mode & 0o077
    assert not list(updates.iterdir()), 'The initial app update directory must be unused'
    front = json.loads(Path(config['environment']['AETHER_NATIVE_FRONTENDS']).read_text())
    expected_front = dict(front, studio=str(GEN / 'studio'))
    assert expected_front == json.loads((GEN / 'frontends.json').read_text())
    assert tree(GEN / 'studio') == report['studio_files']
    assert {app: tree(Path(path)) for app, path in front['apps'].items()} == report['preserved_apps']
    assert {key: tree(Path(front[key])) for key in report['preserved_shared']} == report['preserved_shared']
    assert {key: sha(Path(config['environment'][key]).read_bytes()) for key in report['preserved_adapter_manifests']} == report['preserved_adapter_manifests']
    plist = plistlib.loads(prior)
    assert plist['ProgramArguments'] == [old['binary'], 'serve', '--config', old['config']]
    plist['ProgramArguments'] = [str(GEN / 'bin/aether-native-host'), 'serve', '--config', str(GEN / 'installation.json')]
    assert plist == plistlib.loads((GEN / 'server.plist').read_bytes())
    candidate = dict(old, generation=str(GEN), binary=str(GEN / 'bin/aether-native-host'), binary_sha256=HOST, config=str(GEN / 'installation.json'))
    assert candidate == json.loads((GEN / 'candidate-installation.json').read_text())
    retained = keep(config)
    assert keep(new) == retained
    schemas(config)
    ready(config)
    baseline = http_checks(config)
    assert MARKER.read_bytes() == raw and AGENT.read_bytes() == prior
    return raw, prior, old, config, new, retained, baseline


def install():
    raw, prior, old, config, new, retained, baseline = preflight()
    shape = audit.columns(config)
    pid_path = Path(old['data']) / 'postgres/postmaster.pid'
    postgres_identity = pid_path.read_text().splitlines()[:3]
    staged_plist = (GEN / 'server.plist').read_bytes()
    candidate = (GEN / 'candidate-installation.json').read_bytes()
    assert MARKER.read_bytes() == raw and AGENT.read_bytes() == prior
    assert launch('bootout', JOB).returncode == 0, 'Could not stop the approved host'
    try:
        before = audit.snapshot(config, shape)
        settings_shape = {table: cols for table, cols in shape.items() if table.startswith('aether_settings.')}
        settings_before = {table: before[table] for table in settings_shape}
        assert MARKER.read_bytes() == raw and AGENT.read_bytes() == prior
        atomic(AGENT, staged_plist)
        assert audit.snapshot(new, shape) == before, 'Database changed during stopped-host swap'
        start()
        ready(new)
        assert pid_path.read_text().splitlines()[:3] == postgres_identity
        checked = http_checks(new)
        assert checked == baseline, 'Map, CAD, player download or network boundary changed'
        assert keep(new) == retained, 'Another application, worker, player or certificate changed'
        assert audit.snapshot(new, settings_shape) == settings_before, 'Portal settings changed'
        schemas(new)
        updates = Path(new['environment']['AETHER_NATIVE_APP_UPDATES'])
        status = control(updates, {'action': 'status'})
        assert status['enabled'] is True and status['sequence'] == 0
        assert not (updates / 'active.json').exists(), 'No app activation is part of this host release'
        assert (updates / 'control.sock').stat().st_mode & 0o777 == 0o600
        ready(new)
        assert MARKER.read_bytes() == raw and AGENT.read_bytes() == staged_plist, 'Concurrent promotion'
        atomic(MARKER, candidate)
        result = {'installed': True, 'generation': GEN.name, 'host_sha256': HOST,
                  'parent_generation': Path(old['generation']).name,
                  'map_frontend': retained['frontends']['app:map']['path'],
                  'map_files_unchanged': len(retained['frontends']['app:map']['files']),
                  'map_downloads_unchanged': len(retained['map_downloads']) - 1,
                  'map_downloads_setting_unchanged': True, 'other_apps_workers_unchanged': True,
                  'http_checks': checked, 'ready': True, 'app_updates_enabled': True,
                  'update_registry_sequence': status['sequence'], 'app_status': status['apps'],
                  'unchanged_tables_during_swap': len(before), 'portal_settings_unchanged': True,
                  'schemas': {'access': 26, 'identity': 5, 'store': 3, 'settings': 4},
                  'database_restarted': False, 'database_migrated': False, 'database_rolled_back': False,
                  'network_settings_unchanged': True, 'remote_pushed': False}
        atomic(GEN / 'deployment-report.json', encode(result))
        atomic(EV / 'installation-report.json', encode(result))
        print(json.dumps({key: value for key, value in result.items() if key not in ('http_checks', 'app_status')}, indent=2))
    except BaseException as error:
        # Never overwrite a third-party promotion while recovering our own swap.
        if AGENT.read_bytes() not in (prior, staged_plist) or MARKER.read_bytes() not in (raw, candidate):
            raise RuntimeError('Concurrent installer changed the installation during recovery') from error
        launch('bootout', JOB)
        atomic(AGENT, prior)
        if MARKER.read_bytes() == candidate:
            atomic(MARKER, raw)
        start()
        ready(config)
        atomic(EV / 'installation-rollback.json', encode({'restored': old['generation'], 'ready': True, 'database_rollback': False, 'failure_type': type(error).__name__}))
        raise


if __name__ == '__main__':
    os.umask(0o077)
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    with (BASE / 'studio-release.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.install:
            install()
        else:
            preflight()
            print('Preflight passed: current installation and all app artifacts match the qualified stage.')
