"""Guarded installation of the qualified company-directory host and frontends.

Preserves LAN/TLS, selected editor releases and database. The separate reconciler
runs only after this host is ready, so its workspace permission guard is active.
"""
import argparse
import copy
import difflib
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import ssl
import socket
from contextlib import contextmanager
from urllib.parse import urlsplit
import struct
import sys
import tempfile
import time
import traceback
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / '.verification/company-directory-2026-10-27'
BASE = Path.home() / 'Library/Application Support/Aether Studio Native'
MARKER = BASE / 'current-installation.json'
AGENT = Path.home() / 'Library/LaunchAgents/com.aether.studio.native.server.plist'
sys.path[:0] = [str(ROOT / 'dev/rebuild'), str(ROOT / 'dev/rebuild/cad-r66')]
from app_update import atomic, control
from preservation import tree, http_checks
import database_checks as audit
spec = importlib.util.spec_from_file_location('host_helpers', ROOT / 'dev/rebuild/app-updates/install_host.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2) + '\n').encode()


def drive_version(root):
    # Match Frontends::load/inject/register_initial, verified against the current
    # installed baseline before staging. Unsupported files are not served.
    digest = hashlib.sha256()
    extensions = set('html js mjs css json wasm svg png jpg jpeg webp gif ico woff woff2 ttf otf onnx task bin txt md'.split())
    for path in sorted(root.rglob('*')):
        assert not path.is_symlink()
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part.startswith('.') or not re.fullmatch(r'[a-zA-Z0-9_ .@()-]+', part) for part in relative.parts):
            continue
        if path.suffix[1:] not in extensions and path.name not in ('LICENSE', 'NOTICE'):
            continue
        data = path.read_bytes()
        if path.suffix == '.html':
            source = data.decode()
            tags = '<meta name="aether-app" content="drive"><link rel="stylesheet" href="/suite/account.css"><script type="module" src="/suite/account.js"></script></head>'
            data = (source.replace('</head>', tags, 1) if '</head>' in source else '<head>' + tags + source).encode()
        digest.update(('/drive/' + relative.as_posix()).encode() + b'\0' + struct.pack('<Q', len(data)) + data)
    return 'bundled-' + digest.hexdigest()[:16]


def sources():
    files = []
    for module in ('studio', 'drive'):
        files.extend(path for path in (ROOT / module / 'src').rglob('*') if path.is_file())
        files.extend(path for path in (ROOT / module).iterdir() if path.is_file())
    files.extend(path for path in (ROOT / 'crates').rglob('*') if path.is_file() and path.suffix in ('.rs', '.toml', '.sql'))
    files.extend([ROOT / 'Cargo.toml', ROOT / 'Cargo.lock'])
    return {str(path.relative_to(ROOT)): sha(path.read_bytes()) for path in sorted(files)}


def ready(config, seconds=1200):
    env = config['environment']
    origin = env['AETHER_NATIVE_PUBLIC_ORIGIN'].rstrip('/')
    context = ssl.create_default_context(cafile=str(Path(env['AETHER_NATIVE_TLS_ROOT']) / 'aether-ca.pem'))
    deadline = time.monotonic() + seconds
    last = 0
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(origin + '/api/status', context=context, timeout=3) as response:
                ok = json.load(response).get('ready')
            with urllib.request.urlopen(origin + '/healthz', context=context, timeout=3) as response:
                if ok and response.status == 200:
                    return
        except (OSError, ValueError):
            pass
        if time.monotonic() - last >= 30:
            print('Waiting for the existing host to load retained app releases…', flush=True)
            last = time.monotonic()
        time.sleep(2)
    raise RuntimeError('Host did not become ready within its retained-release startup window')


@contextmanager
def resolved_origin(origin):
    # Cache one successful DNS resolution for this request batch, as a browser
    # connection pool does. TLS still verifies the original hostname; there is
    # no /etc/hosts change, insecure SSL context or replacement public URL.
    address = urlsplit(origin)
    resolve = socket.getaddrinfo
    records = None
    for attempt in range(30):
        try:
            records = resolve(address.hostname, address.port or 443, 0, socket.SOCK_STREAM)
            break
        except socket.gaierror:
            time.sleep(2)
    if records is None:
        raise RuntimeError('Public hostname could not be resolved')
    def cached(host, port, family=0, type=0, proto=0, flags=0):
        if host == address.hostname and port == (address.port or 443):
            return [record for record in records if not family or family == record[0]]
        return resolve(host, port, family, type, proto, flags)
    socket.getaddrinfo = cached
    try:
        yield
    finally:
        socket.getaddrinfo = resolve


def selected_http_checks(config, status):
    # The preservation helper predates app releases. Its asset checks must use
    # the selected indexes: obsolete unversioned asset URLs correctly return 404.
    env = config['environment']
    front = json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    for app in status['apps']:
        if not app['current'].startswith('bundled-'):
            front['apps'][app['app']] = str(Path(env['AETHER_NATIVE_APP_UPDATES']) / 'packages' / app['app'] / app['current'] / 'frontend')
    with tempfile.TemporaryDirectory(prefix='aether-sidebar-http-check-') as directory:
        manifest = Path(directory) / 'frontends.json'
        manifest.write_bytes(encode(front))
        with resolved_origin(env['AETHER_NATIVE_PUBLIC_ORIGIN']):
            return http_checks(dict(config, environment=dict(env, AETHER_NATIVE_FRONTENDS=str(manifest))))


def stage():
    assert json.loads((EV / 'company-browser/result.json').read_text())['passed']
    recovery = BASE / 'recovery/company-directory-20261027/rehearsal.json'
    rehearsal = json.loads(recovery.read_text())
    assert rehearsal['native_permission_checks'] == 86 and rehearsal['hidden_workspace_creation_denied']
    prior = json.loads((ROOT / '.verification/stable-app-urls-2026-10-26/qualification.json').read_text())
    changed = {name for name, digest in prior['sources'].items() if sha((ROOT/name).read_bytes()) != digest}
    assert changed == {'crates/server/src/documents/repository.rs', 'crates/server/tests/native_documents/drive_create.rs'}
    assert json.loads((EV / 'browser/result.json').read_text())['passed'] is True
    assert 'Hosted storage acceptance passed' in (EV / 'qualification.log').read_text()
    raw, plist_bytes = MARKER.read_bytes(), AGENT.read_bytes()
    old = json.loads(raw)
    config = json.loads(Path(old['config']).read_text())
    front = json.loads(Path(config['environment']['AETHER_NATIVE_FRONTENDS']).read_text())
    updates = Path(config['environment']['AETHER_NATIVE_APP_UPDATES'])
    registry_bytes = (updates / 'active.json').read_bytes()
    registry = json.loads(registry_bytes)
    assert 'drive' not in registry['active'], 'Drive has a selected release: do not replace it with a baseline'
    assert drive_version(Path(front['apps']['drive'])) == registry['baseline']['drive']
    assert sha(Path(old['binary']).read_bytes()) == old['binary_sha256']
    gen = BASE / 'company-directory-20261027-r2'
    gen.mkdir(mode=0o700)
    (gen / 'bin').mkdir()
    binary = ROOT / 'target/release/aether-native-host'
    shutil.copy2(binary, gen / 'bin/aether-native-host')
    binary_sha = sha(binary.read_bytes())
    for module in ('studio', 'drive'):
        shutil.copytree(ROOT / module / 'dist', gen / module)
        assert tree(gen / module) == tree(ROOT / module / 'dist')
    # Preserve the exact local source, including pre-existing work, without
    # staging another contributor's files in the repository index.
    for name in sources():
        destination = gen / 'qualified-source' / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    new_front = copy.deepcopy(front)
    new_front['studio'] = str(gen / 'studio')
    new_front['apps']['drive'] = str(gen / 'drive')
    new_config = copy.deepcopy(config)
    new_config['environment']['AETHER_NATIVE_FRONTENDS'] = str(gen / 'frontends.json')
    new_registry = copy.deepcopy(registry)
    new_registry['baseline']['drive'] = drive_version(gen / 'drive')
    new_marker = dict(old, generation=str(gen), config=str(gen / 'installation.json'), binary=str(gen / 'bin/aether-native-host'), binary_sha256=binary_sha)
    new_plist = plistlib.loads(plist_bytes)
    assert new_plist['ProgramArguments'] == [old['binary'], 'serve', '--config', old['config']]
    new_plist['ProgramArguments'] = [new_marker['binary'], 'serve', '--config', new_marker['config']]
    for name, value in [('frontends.json', new_front), ('installation.json', new_config), ('candidate-installation.json', new_marker), ('candidate-registry.json', new_registry)]:
        (gen / name).write_bytes(encode(value))
    (gen / 'server.plist').write_bytes(plistlib.dumps(new_plist))
    (gen / 'previous-installation.json').write_bytes(raw)
    (gen / 'previous-server.plist').write_bytes(plist_bytes)
    (gen / 'previous-registry.json').write_bytes(registry_bytes)
    status = control(updates, {'action': 'status'})
    report = {'binary_sha256': binary_sha, 'generation': str(gen), 'parent_marker': sha(raw), 'parent_plist': sha(plist_bytes),
              'parent_config': sha(Path(old['config']).read_bytes()), 'parent_registry': sha(registry_bytes),
              'sources': sources(), 'studio': tree(gen / 'studio'), 'drive': tree(gen / 'drive'),
              'preserved': helpers.keep(config), 'apps': status['apps'],
              'browser_result': sha((EV / 'browser/result.json').read_bytes()),
              'qualified_log': sha((EV / 'qualification.log').read_bytes())}
    (gen / 'stage-report.json').write_bytes(encode(report))
    (EV / 'stage.json').write_bytes(encode({'generation': str(gen)}))
    patch = ''
    for path in sorted((EV / 'before').rglob('*')):
        if path.is_file():
            relative = path.relative_to(EV / 'before')
            patch += ''.join(difflib.unified_diff(path.read_text().splitlines(True), (ROOT / relative).read_text().splitlines(True), fromfile='before/' + str(relative), tofile='after/' + str(relative)))
    (EV / 'studio-drive-owned-changes.patch').write_text(patch)
    assert MARKER.read_bytes() == raw and AGENT.read_bytes() == plist_bytes and (updates / 'active.json').read_bytes() == registry_bytes
    print(json.dumps({'staged': gen.name, 'drive': new_registry['baseline']['drive'], 'installed': False}), flush=True)


def install(retry_restored=False):
    gen = Path(json.loads((EV / 'stage.json').read_text())['generation'])
    report = json.loads((gen / 'stage-report.json').read_text())
    raw, prior = MARKER.read_bytes(), AGENT.read_bytes()
    assert sha(raw) == report['parent_marker'] and sha(prior) == report['parent_plist'], 'Installation changed: restage'
    old = json.loads(raw)
    config = json.loads(Path(old['config']).read_text())
    new = json.loads((gen / 'installation.json').read_text())
    updates = Path(config['environment']['AETHER_NATIVE_APP_UPDATES'])
    registry_path = updates / 'active.json'
    old_registry = registry_path.read_bytes()
    candidate_registry = (gen / 'candidate-registry.json').read_bytes()
    candidate = (gen / 'candidate-installation.json').read_bytes()
    new_plist = (gen / 'server.plist').read_bytes()
    assert sha(Path(old['config']).read_bytes()) == report['parent_config']
    assert sha(Path(old['binary']).read_bytes()) == old['binary_sha256']
    assert sha(old_registry) == report['parent_registry'], 'App selection changed: restage'
    assert sources() == report['sources'], 'Qualified source changed'
    assert sha((gen / 'bin/aether-native-host').read_bytes()) == report['binary_sha256']
    helpers.schemas(config)
    assert tree(gen / 'studio') == report['studio'] and tree(gen / 'drive') == report['drive']
    assert sha((EV / 'browser/result.json').read_bytes()) == report['browser_result']
    assert sha((EV / 'qualification.log').read_bytes()) == report['qualified_log']
    expected = copy.deepcopy(config)
    expected['environment']['AETHER_NATIVE_FRONTENDS'] = str(gen / 'frontends.json')
    assert new == expected
    expected_registry = json.loads(old_registry)
    expected_registry['baseline']['drive'] = drive_version(gen / 'drive')
    assert json.loads(candidate_registry) == expected_registry
    keep = helpers.keep(config)
    assert keep == report['preserved']
    expected_keep = copy.deepcopy(keep)
    expected_keep['frontends']['app:drive'] = {'path': str(gen / 'drive'), 'files': report['drive']}
    assert helpers.keep(new) == expected_keep
    if retry_restored:
        failure = (EV / 'host-install.log').read_text()
        assert 'socket.gaierror' in failure and 'selected_http_checks' in failure
        assert raw == (gen / 'previous-installation.json').read_bytes()
        assert prior == (gen / 'previous-server.plist').read_bytes()
        assert old_registry == (gen / 'previous-registry.json').read_bytes()
    else:
        ready(config, 15)
    shape = audit.columns(config)
    pg_pid = Path(old['data']) / 'postgres/postmaster.pid'
    pg_identity = pg_pid.read_text().splitlines()[:3]
    assert MARKER.read_bytes() == raw and AGENT.read_bytes() == prior
    assert helpers.launch('bootout', helpers.JOB).returncode == 0
    try:
        assert registry_path.read_bytes() == old_registry, 'Concurrent app activation'
        before = audit.snapshot(config, shape)
        atomic(registry_path, candidate_registry)
        atomic(AGENT, new_plist)
        assert audit.snapshot(config, shape) == before
        helpers.start()
        ready(new)
        assert pg_pid.read_text().splitlines()[:3] == pg_identity
        status = control(updates, {'action': 'status'})
        expected_apps = copy.deepcopy(report['apps'])
        for app in expected_apps:
            if app['app'] == 'drive':
                prior_version = app['current']
                app['current'] = app['baseline'] = expected_registry['baseline']['drive']
                app['available'] = [app['current'] if value == prior_version else value for value in app['available']]
        assert status['apps'] == expected_apps, 'Unexpected app release change'
        assert registry_path.read_bytes() == candidate_registry
        assert helpers.keep(new) == expected_keep
        # Authenticated UI behavior is qualified in the disposable native host;
        # production checks never create an account/session or alter user data.
        live = selected_http_checks(new, status)
        assert MARKER.read_bytes() == raw and AGENT.read_bytes() == new_plist
        atomic(MARKER, candidate)
        result = {'installed': True, 'origin': live['origin'], 'generation': gen.name,
                  'apps': {app['app']: app['current'] for app in status['apps']},
                  'same_binary': False, 'binary_sha256': report['binary_sha256'], 'database_restarted': False, 'database_migrated': False,
                  'unchanged_tables_during_swap': len(before), 'workers_network_tls_preserved': True,
                  'frontend_files_verified': len(report['studio']) + len(report['drive']), 'remote_pushed': False}
        atomic(EV / 'installation.json', encode(result))
        atomic(gen / 'deployment-report.json', encode(result))
        print(json.dumps(result, indent=2), flush=True)
    except BaseException:
        traceback.print_exc()
        sys.stderr.flush()
        if MARKER.read_bytes() not in (raw, candidate) or AGENT.read_bytes() not in (prior, new_plist) or registry_path.read_bytes() not in (old_registry, candidate_registry):
            raise RuntimeError('Concurrent installer: recovery must not overwrite its change')
        helpers.launch('bootout', helpers.JOB)
        atomic(AGENT, prior)
        atomic(registry_path, old_registry)
        if MARKER.read_bytes() == candidate:
            atomic(MARKER, raw)
        helpers.start()
        ready(config)
        raise


if __name__ == '__main__':
    os.umask(0o077)
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true')
    parser.add_argument('--retry-restored', action='store_true')
    args = parser.parse_args()
    with (BASE / 'studio-release.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        install(args.retry_restored) if args.install else stage()
