"""Read-only audit of app source ownership and the immutable installed release paths."""
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[3]


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def audit():
    manifest = json.loads((Path(__file__).with_name('repositories.json')).read_text())
    repositories = []
    for entry in manifest['repositories']:
        repo = ROOT.parent / entry['repository']
        def git(*args):
            return subprocess.check_output(['git', *args], cwd=repo, text=True).strip()
        assert Path(git('rev-parse', '--show-toplevel')).resolve() == repo.resolve()
        assert git('branch', '--show-current') == 'alpha-0.1'
        contract = json.loads((repo / 'aether-release.json').read_text())
        assert contract['app'] == entry['app'] and contract['source_branch'] == 'alpha-0.1'
        assert contract['frontend'] == entry['frontend']
        git('ls-files', '--error-unmatch', 'aether-release.json', contract['package'])
        package = repo / contract['package']
        dependencies = json.loads(package.read_text())
        pins = {item['path']: item for item in json.loads((repo / 'vendor-manifest.json').read_text())['packages']}
        required = set()
        for section in ('dependencies', 'devDependencies'):
            for value in dependencies.get(section, {}).values():
                if not value.startswith('file:'):
                    continue
                path = (package.parent / value[5:]).resolve()
                assert path.is_relative_to(repo.resolve()), 'Cross-repository source dependency'
                if path.is_dir():
                    git('ls-files', '--error-unmatch', str(path.relative_to(repo) / 'package.json'))
                    continue
                relative = str(path.relative_to(repo)); required.add(relative)
                assert relative in pins and sha(path) == pins[relative]['sha256']
        assert required == set(pins), 'Dependency manifest does not match package.json'
        remotes = git('remote').splitlines()
        repositories.append({**entry, 'source_commit': git('rev-parse', 'HEAD'),
                             'origin': git('remote', 'get-url', 'origin') if 'origin' in remotes else None,
                             'tracked_files': len(git('ls-files').splitlines()),
                             'working_changes': git('status', '--porcelain', '--untracked-files=no').splitlines(),
                             'pinned_archives': len(pins)})
    base = Path.home() / 'Library/Application Support/Aether Studio Native'
    marker_path = base / 'current-installation.json'; marker_bytes = marker_path.read_bytes()
    marker = json.loads(marker_bytes)
    config = json.loads(Path(marker['config']).read_text())['environment']
    front = json.loads(Path(config['AETHER_NATIVE_FRONTENDS']).read_text())
    def installed(path):
        path = Path(path)
        assert path.resolve().is_relative_to(base.resolve()), f'Installed app points outside the release store: {path}'
        assert not path.is_symlink()
        return str(path)
    apps = {app: installed(path) for app, path in front['apps'].items()}
    workers = {}
    for name in json.loads(Path(config['AETHER_NATIVE_PRODUCTS']).read_text())['manifests']:
        path = Path(installed(name)); worker = json.loads(path.read_text())
        executable = Path(installed(path.parent / worker['entry']))
        assert sha(executable) == worker['sha256']
        workers[worker['app']] = {'manifest': str(path), 'entry': str(executable), 'sha256': worker['sha256']}
    animation = json.loads(Path(config['AETHER_NATIVE_ANIMATION']).read_text())
    archive = Path(installed(animation['archive'])); assert sha(archive) == animation['sha256']
    download_manifest = Path(installed(config['AETHER_NATIVE_MAP_DOWNLOADS']))
    downloads = json.loads(download_manifest.read_text())
    for name, expected in downloads['files'].items():
        path = Path(installed(download_manifest.parent / name))
        assert path.stat().st_size == expected['size'] and sha(path) == expected['sha256']
    assert marker_path.read_bytes() == marker_bytes, 'Installation changed during audit'
    return {'repositories': repositories, 'generation': Path(marker['generation']).name,
            'installed_apps': apps, 'installed_workers': workers,
            'animation_archive': str(archive), 'map_downloads': str(download_manifest),
            'development_sources_used_by_installed_apps': False,
            'ui_compatibility_link': str((ROOT / 'core/ui').resolve())}


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
