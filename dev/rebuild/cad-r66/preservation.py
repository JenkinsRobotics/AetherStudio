"""Read-only preservation and HTTP checks for the one-time r66 host release."""
import base64
import hashlib
import json
import ssl
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tree(root):
    result = {}
    for path in sorted(root.rglob('*')):
        assert not path.is_symlink(), f'Unexpected symlink: {path}'
        if path.is_file():
            result[str(path.relative_to(root))] = digest(path.read_bytes())
    return result


def preserved(config):
    env = config['environment']
    front = json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    roots = {key: value for key, value in front.items() if key not in ('schema', 'apps')}
    roots.update({f'app:{key}': value for key, value in front['apps'].items() if key != 'cad'})
    result = {'frontends': {key: {'path': value, 'files': tree(Path(value))} for key, value in roots.items()}}
    products = json.loads(Path(env['AETHER_NATIVE_PRODUCTS']).read_text())
    workers = {}
    for name in products['manifests']:
        path = Path(name)
        manifest = json.loads(path.read_text())
        if manifest['app'] != 'cad':
            workers[str(path)] = digest(path.read_bytes())
            entry = path.parent / manifest['entry']
            workers[str(entry)] = digest(entry.read_bytes())
    result['workers'] = workers
    manifest_path = Path(env['AETHER_NATIVE_MAP_DOWNLOADS'])
    manifest = json.loads(manifest_path.read_text())
    assert manifest['app'] == 'map'
    downloads = {str(manifest_path): digest(manifest_path.read_bytes())}
    for name, expected in manifest['files'].items():
        path = manifest_path.parent / name
        data = path.read_bytes()
        assert len(data) == expected['size'] and digest(data) == expected['sha256'], f'Invalid installed Map download {name}'
        downloads[str(path)] = digest(data)
    result['map_downloads_setting'] = str(manifest_path)
    result['map_downloads'] = downloads
    # Certificates and keys are hashed locally, never copied or printed.
    tls = Path(env['AETHER_NATIVE_TLS_ROOT'])
    result['tls_files'] = tree(tls)
    return result


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        value = attrs.get('src') if tag == 'script' else attrs.get('href') if tag == 'link' else None
        if value:
            self.urls.append(value)


def http_checks(config):
    env = config['environment']
    origin = env['AETHER_NATIVE_PUBLIC_ORIGIN'].rstrip('/')
    tls = Path(env['AETHER_NATIVE_TLS_ROOT'])
    context = ssl.create_default_context(cafile=str(tls / 'aether-ca.pem')) if origin.startswith('https:') else None

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=context))

    def get(path):
        try:
            with opener.open(origin + path, timeout=15) as response:
                return response.status, response.read(), dict(response.headers)
        except urllib.error.HTTPError as error:
            return error.code, error.read(), dict(error.headers)

    report = {'origin': origin, 'frontends': {}, 'pi_downloads': {}}
    front = json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    for app in ('map', 'cad'):
        # App HTML and assets require an existing user session. Check the live
        # sign-in boundary without creating a session in the production DB.
        entries = {}
        for route in (f'/{app}/', f'/{app}/index.html'):
            code, _, headers = get(route)
            assert code in (302, 303, 307), f'{route} expected sign-in redirect, got {code}'
            location = headers.get('location', headers.get('Location'))
            assert location and location.startswith('/?next='), location
            entries[route] = {'status': code, 'location': location}
        root = Path(front['apps'][app])
        data = (root / 'index.html').read_bytes()
        parser = Assets()
        parser.feed(data.decode())
        checked = {}
        for url in parser.urls:
            path = urlsplit(urljoin(f'/{app}/', url)).path
            assert path.startswith(f'/{app}/'), path
            code, _, _ = get(path)
            assert code == 401, f'Asset auth boundary changed: {path} ({code})'
            checked[path] = {'anonymous_status': code, 'disk_sha256': digest((root / path[len(app) + 2:]).read_bytes())}
        assert checked
        report['frontends'][app] = {'entries': entries, 'disk_index_sha256': digest(data), 'assets': checked}
    code, data, _ = get('/api/map/ping')
    assert code == 200 and json.loads(data)['ok'] is True
    report['map_ping'] = True
    manifest = Path(env['AETHER_NATIVE_MAP_DOWNLOADS'])
    distribution = json.loads(manifest.read_text())
    authority = base64.b64encode((tls / 'aether-ca.pem').read_bytes()).decode() if origin.startswith('https:') else ''
    escaped = origin.replace('\\', '\\\\').replace('"', '\\"').replace('$', '\\$').replace('`', '\\`')
    for name, expected in distribution['files'].items():
        if name == 'app.zip':
            # No production login or token creation. Verify the immutable archive and its auth boundary.
            data = (manifest.parent / name).read_bytes()
            assert len(data) == expected['size'] and digest(data) == expected['sha256']
            code, _, _ = get('/api/map/app.zip')
            assert code == 401, f'Expected protected app.zip, got {code}'
            report['pi_downloads'][name] = {'disk_sha256': digest(data), 'size': len(data), 'anonymous_http_status': code}
            continue
        expected_body = (manifest.parent / name).read_bytes()
        if name in ('install.sh', 'aether-projector-setup.sh'):
            expected_body = expected_body.decode().replace('@@AETHER_CA_PEM@@', authority)
            if name == 'install.sh':
                expected_body = expected_body.replace('@@AETHER_SERVER_URL@@', escaped)
            expected_body = expected_body.encode()
        code, data, headers = get('/api/map/' + name)
        assert code == 200 and data == expected_body, f'Player download mismatch: {name} ({code})'
        assert int(headers.get('Content-Length', headers.get('content-length'))) == len(data)
        report['pi_downloads'][name] = {'http_status': code, 'sha256': digest(data), 'size': len(data)}
    code, data, _ = get('/api/network/ca.pem')
    assert code == 200 and data == (tls / 'aether-ca.pem').read_bytes(), 'Local CA endpoint changed'
    report['network_ca_sha256'] = digest(data)
    return report
