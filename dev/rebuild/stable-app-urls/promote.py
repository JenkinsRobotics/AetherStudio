"""Stage/install a qualified host-only URL fix; preserve every app and data store."""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / '.verification/stable-app-urls-2026-10-26'
BASE = Path.home() / 'Library/Application Support/Aether Studio Native'
MARKER = BASE / 'current-installation.json'
AGENT = Path.home() / 'Library/LaunchAgents/com.aether.studio.native.server.plist'
sys.path[:0] = [str(ROOT / 'dev/rebuild/cad-r66'), str(ROOT / 'dev/rebuild')]
from app_update import atomic, control
from preservation import tree, http_checks
import database_checks as audit
spec = importlib.util.spec_from_file_location('host_install_helpers', ROOT / 'dev/rebuild/app-updates/install_host.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2) + '\n').encode()


def sources():
    paths = {p for p in (ROOT / 'crates').rglob('*') if p.is_file() and p.suffix in ('.rs', '.toml', '.sql')}
    paths |= {ROOT / 'Cargo.toml', ROOT / 'Cargo.lock'}
    return {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in sorted(paths)}


def retained(config):
    result = helpers.keep(config)
    front = json.loads(Path(config['environment']['AETHER_NATIVE_FRONTENDS']).read_text())
    result['frontends']['studio'] = {'path': front['studio'], 'files': tree(Path(front['studio']))}
    return result


def current_http_checks(config):
    # The original verifier predates hot app updates. Read the selected app
    # indexes, not the baseline indexes whose hashed assets may no longer be at
    # the unversioned path. This changes verification inputs, never host config.
    env = config['environment']
    front = json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    updates = Path(env['AETHER_NATIVE_APP_UPDATES'])
    for app in control(updates, {'action': 'status'})['apps']:
        if not app['current'].startswith('bundled-'):
            front['apps'][app['app']] = str(updates / 'packages' / app['app'] / app['current'] / 'frontend')
    with tempfile.TemporaryDirectory(prefix='aether-current-frontends-') as folder:
        path = Path(folder) / 'frontends.json'
        path.write_bytes(encode(front))
        check_config = dict(config, environment=dict(env, AETHER_NATIVE_FRONTENDS=str(path)))
        return http_checks(check_config)


def stage():
    gate = json.loads((EV / 'qualification.json').read_text())
    assert gate['sources'] == sources(), 'Source changed after qualification'
    binary = ROOT / 'target/release/aether-native-host'
    assert sha(binary.read_bytes()) == gate['binary_sha256']
    raw, prior = MARKER.read_bytes(), AGENT.read_bytes()
    assert sha(raw) == gate['parent_marker_sha256'], 'Host changed: requalify'
    old = json.loads(raw)
    assert sha(Path(old['binary']).read_bytes()) == old['binary_sha256']
    config = Path(old['config']).read_bytes()
    configuration = json.loads(config)
    updates = Path(configuration['environment']['AETHER_NATIVE_APP_UPDATES'])
    status = control(updates, {'action': 'status'})
    keep = retained(configuration)
    releases = [int(m[1]) for p in BASE.iterdir() if (m := re.fullmatch(r'studio-alpha-0\.1\.([1-9][0-9]*)', p.name))]
    gen = BASE / f'studio-alpha-0.1.{max([0, *releases]) + 1}'
    gen.mkdir(mode=0o700)
    (gen / 'bin').mkdir(mode=0o700)
    copied = gen / 'bin/aether-native-host'
    shutil.copyfile(binary, copied)
    copied.chmod(0o700)
    (gen / 'installation.json').write_bytes(config)  # All configuration is unchanged.
    (gen / 'previous-installation.json').write_bytes(raw)
    (gen / 'previous-server.plist').write_bytes(prior)
    plist = plistlib.loads(prior)
    assert plist['ProgramArguments'] == [old['binary'], 'serve', '--config', old['config']]
    plist['ProgramArguments'] = [str(copied), 'serve', '--config', str(gen / 'installation.json')]
    (gen / 'server.plist').write_bytes(plistlib.dumps(plist))
    candidate = dict(old, generation=str(gen), binary=str(copied), config=str(gen / 'installation.json'), binary_sha256=gate['binary_sha256'])
    (gen / 'candidate-installation.json').write_bytes(encode(candidate))
    report = {'generation': str(gen), 'parent_marker_sha256': sha(raw), 'parent_plist_sha256': sha(prior),
              'config_sha256': sha(config), 'binary_sha256': gate['binary_sha256'], 'preserved': keep,
              'registry_sha256': sha((updates / 'active.json').read_bytes()), 'apps': status['apps'],
              'qualification_sha256': sha((EV / 'qualification.json').read_bytes())}
    (gen / 'stage-report.json').write_bytes(encode(report))
    assert MARKER.read_bytes() == raw and AGENT.read_bytes() == prior
    (EV / 'stage.json').write_bytes(encode({'generation': str(gen)}))
    print(json.dumps({'staged': gen.name, 'installed': False}))


def install():
    gen = Path(json.loads((EV / 'stage.json').read_text())['generation'])
    report = json.loads((gen / 'stage-report.json').read_text())
    gate = json.loads((EV / 'qualification.json').read_text())
    assert sha((EV / 'qualification.json').read_bytes()) == report['qualification_sha256']
    assert sources() == gate['sources'], 'Qualified sources changed'
    for name, expected in gate['logs'].items():
        assert sha((EV / name).read_bytes()) == expected, f'Qualification log changed: {name}'
    raw, prior = MARKER.read_bytes(), AGENT.read_bytes()
    assert sha(raw) == report['parent_marker_sha256'], 'Host changed: restage'
    assert sha(prior) == report['parent_plist_sha256']
    old = json.loads(raw)
    config_bytes = Path(old['config']).read_bytes()
    assert sha(config_bytes) == report['config_sha256']
    assert (gen / 'installation.json').read_bytes() == config_bytes
    assert sha((gen / 'bin/aether-native-host').read_bytes()) == report['binary_sha256']
    config = json.loads(config_bytes)
    updates = Path(config['environment']['AETHER_NATIVE_APP_UPDATES'])
    assert sha((updates / 'active.json').read_bytes()) == report['registry_sha256'], 'App activation changed: restage'
    assert retained(config) == report['preserved']
    helpers.schemas(config)
    helpers.ready(config)
    baseline = current_http_checks(config)
    shape = audit.columns(config)
    pg_pid = Path(old['data']) / 'postgres/postmaster.pid'
    pg_identity = pg_pid.read_text().splitlines()[:3]
    new_plist = (gen / 'server.plist').read_bytes()
    candidate = (gen / 'candidate-installation.json').read_bytes()
    expected = dict(old, generation=str(gen), binary=str(gen / 'bin/aether-native-host'), config=str(gen / 'installation.json'), binary_sha256=report['binary_sha256'])
    assert json.loads(candidate) == expected
    expected_plist = plistlib.loads(prior)
    expected_plist['ProgramArguments'] = [expected['binary'], 'serve', '--config', expected['config']]
    assert plistlib.loads(new_plist) == expected_plist
    assert MARKER.read_bytes() == raw and AGENT.read_bytes() == prior
    assert helpers.launch('bootout', helpers.JOB).returncode == 0, 'Could not stop host'
    try:
        assert sha((updates / 'active.json').read_bytes()) == report['registry_sha256'], 'Concurrent activation: restage'
        before = audit.snapshot(config, shape)
        atomic(AGENT, new_plist)
        assert audit.snapshot(config, shape) == before
        helpers.start()
        helpers.ready(config)
        assert pg_pid.read_text().splitlines()[:3] == pg_identity
        assert current_http_checks(config) == baseline
        assert retained(config) == report['preserved']
        assert sha((updates / 'active.json').read_bytes()) == report['registry_sha256']
        status = control(updates, {'action': 'status'})
        assert status['apps'] == report['apps'], 'Active app versions changed'
        helpers.schemas(config)
        assert MARKER.read_bytes() == raw and AGENT.read_bytes() == new_plist
        atomic(MARKER, candidate)
        result = {'installed': True, 'generation': gen.name, 'binary_sha256': report['binary_sha256'],
                  'apps': {a['app']: a['current'] for a in status['apps']}, 'app_registry_unchanged': True,
                  'database_restarted': False, 'database_migrated': False, 'database_rolled_back': False,
                  'unchanged_tables_during_swap': len(before), 'shared_frontends_workers_preserved': True,
                  'live_health_and_auth_boundaries': True, 'remote_pushed': False}
        atomic(EV / 'installation.json', encode(result))
        atomic(gen / 'deployment-report.json', encode(result))
        print(json.dumps(result, indent=2))
    except BaseException:
        if AGENT.read_bytes() not in (prior, new_plist) or MARKER.read_bytes() not in (raw, candidate):
            raise RuntimeError('Concurrent installer: recovery must not overwrite its change')
        helpers.launch('bootout', helpers.JOB)
        atomic(AGENT, prior)
        if MARKER.read_bytes() == candidate:
            atomic(MARKER, raw)
        helpers.start()
        helpers.ready(config)
        raise


if __name__ == '__main__':
    os.umask(0o077)
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    with (BASE / 'studio-release.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        install() if args.install else stage()
