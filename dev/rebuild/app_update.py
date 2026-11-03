#!/usr/bin/env python3
"""Stage and activate one immutable alpha app release through Studio's local control socket."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile

os.umask(0o077)
VERSION = re.compile(r'alpha-0\.1\.([1-9][0-9]*)$')


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    sync_directory(path.parent)


def control(root, command):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(120)
        client.connect(str(root / 'control.sock'))
        client.sendall(encode(command).replace(b'\n', b'') + b'\n')
        with client.makefile('rb') as stream:
            data = stream.readline(8 * 1024 * 1024 + 1)
        if len(data) > 8 * 1024 * 1024:
            raise RuntimeError('Control response exceeds the supported bound')
    response = json.loads(data)
    if not response.get('ok'):
        raise RuntimeError(response.get('error', 'App update failed'))
    return response['result']


def stage(root, args):
    repo = args.repo.resolve()
    def git(*options):
        return subprocess.check_output(['git', *options], cwd=repo, text=True).strip()
    if git('branch', '--show-current') != 'alpha-0.1':
        raise RuntimeError('Build alpha app releases from the alpha-0.1 branch')
    if Path(git('rev-parse', '--show-toplevel')).resolve() != repo:
        raise RuntimeError('Use the owning app repository root, not a directory inside another repository')
    contract_path = repo / 'aether-release.json'
    if not contract_path.is_file():
        raise RuntimeError('The app repository needs its tracked aether-release.json source contract')
    contract = json.loads(contract_path.read_text())
    if contract.get('schema') != 1 or contract.get('app') != args.app or contract.get('source_branch') != 'alpha-0.1':
        raise RuntimeError('The release must match this repository app and alpha-0.1 source contract')
    if git('ls-files', '--error-unmatch', 'aether-release.json') != 'aether-release.json':
        raise RuntimeError('Commit the app release contract before staging')
    if git('status', '--porcelain', '--untracked-files=no'):
        raise RuntimeError('Commit the app source locally before staging its release')
    commit = git('rev-parse', 'HEAD')
    frontend = args.frontend.resolve()
    if not frontend.is_relative_to(repo) or not (frontend / 'index.html').is_file():
        raise RuntimeError('The frontend must be a built app directory inside its repository')
    if frontend != (repo / contract['frontend']).resolve():
        raise RuntimeError('Frontend does not match the owning app release contract')
    for option in ('worker', 'downloads'):
        value = getattr(args, option)
        if value and (not value.resolve().is_relative_to(repo) or not contract.get(option)
                      or value.resolve() != (repo / contract[option]).resolve()):
            raise RuntimeError(f'{option} must match an artifact in the owning app repository')
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,31}', args.app):
        raise RuntimeError('Invalid app ID')
    if args.downloads and args.app != 'map':
        raise RuntimeError('Player downloads belong to Map')
    folder = root / 'packages' / args.app
    folder.mkdir(parents=True, exist_ok=True)
    with (root / '.stage.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        counter_path = root / 'indices.json'
        counters = json.loads(counter_path.read_text()) if counter_path.exists() else {}
        previous = [int(match[1]) for p in folder.iterdir() if (match := VERSION.fullmatch(p.name))]
        number = max([counters.get(args.app, 0), *previous]) + 1
        if number > 18446744073709551615:
            raise RuntimeError('Alpha version index is exhausted')
        release = f'alpha-0.1.{number}'
        counters[args.app] = number
        # Reserve before copying: a failed stage never reuses a published index.
        atomic(counter_path, encode(counters))
        with tempfile.TemporaryDirectory(dir=folder, prefix='.staging-') as directory:
            target = Path(directory)
            files = {}
            def copy(source, destination):
                if source.is_symlink() or not source.is_file():
                    raise RuntimeError(f'Only regular package files are allowed: {source.name}')
                data = source.read_bytes()
                if len(data) > 512 * 1024 * 1024:
                    raise RuntimeError('Package file is too large')
                destination.parent.mkdir(parents=True, exist_ok=True)
                with destination.open('xb') as output:
                    output.write(data)
                    output.flush()
                    os.fsync(output.fileno())
                files[destination.relative_to(target).as_posix()] = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
            for path in sorted(frontend.rglob('*')):
                if any(part.startswith('.') for part in path.relative_to(frontend).parts):
                    continue
                if path.is_symlink():
                    raise RuntimeError('Frontend symlinks are not allowed')
                if path.is_file():
                    copy(path, target / 'frontend' / path.relative_to(frontend))
            if args.worker:
                path = args.worker.resolve()
                worker = json.loads(path.read_text())
                if worker['app'] != args.app or worker['entry'] not in ('runner.mjs', 'runner.pyz'):
                    raise RuntimeError('Worker must belong to this app')
                copy(path, target / 'worker/native-worker.json')
                copy(path.parent / worker['entry'], target / 'worker' / worker['entry'])
            if args.downloads:
                path = args.downloads.resolve()
                downloads = json.loads(path.read_text())
                if downloads['app'] != 'map':
                    raise RuntimeError('Expected the Map download distribution')
                copy(path, target / 'downloads/map-downloads.json')
                for name in downloads['files']:
                    if Path(name).name != name:
                        raise RuntimeError('Invalid download filename')
                    copy(path.parent / name, target / 'downloads' / name)
            if sum(file['size'] for file in files.values()) > 1024 ** 3 or len(files) > 100_000:
                raise RuntimeError('Package exceeds the supported bounds')
            manifest = {'schema': 1, 'host_api': 1, 'app': args.app, 'release': release,
                        'source': {'branch': 'alpha-0.1', 'commit': commit},
                        'backward_compatible': True, 'worker': bool(args.worker),
                        'downloads': bool(args.downloads), 'files': files}
            data = encode(manifest)
            atomic(target / 'release.json', data)
            for directory in sorted((p for p in target.rglob('*') if p.is_dir()), reverse=True):
                sync_directory(directory)
            sync_directory(target)
            if git('rev-parse', 'HEAD') != commit or git('status', '--porcelain', '--untracked-files=no'):
                raise RuntimeError('Source changed while staging; build and stage again')
            destination = folder / release
            if destination.exists():
                raise RuntimeError('Release ID already exists; never overwrite it')
            os.rename(target, destination)
            sync_directory(folder)
            return {'app': args.app, 'release': release, 'sha256': hashlib.sha256(data).hexdigest(), 'source_commit': commit, 'files': len(files), 'activated': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--updates-root', type=Path, help='Private operator update directory; defaults to the installed Studio configuration')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('status')
    package = sub.add_parser('stage')
    package.add_argument('--app', required=True)
    package.add_argument('--repo', type=Path, required=True)
    package.add_argument('--frontend', type=Path, required=True)
    package.add_argument('--worker', type=Path)
    package.add_argument('--downloads', type=Path)
    package.add_argument('--backward-compatible', action='store_true', required=True, help='Attest that the app keeps its saved-format/client contracts compatible')
    activate = sub.add_parser('activate')
    activate.add_argument('--app', required=True)
    activate.add_argument('--release', required=True)
    activate.add_argument('--expected-current', required=True)
    activate.add_argument('--sha256', required=True)
    activate.add_argument('--contract-change', action='store_true', help='Attest that this release intentionally changes the app wire contract (stored documents converted first); rollback across it is refused')
    rollback = sub.add_parser('rollback')
    rollback.add_argument('--app', required=True)
    rollback.add_argument('--release', required=True)
    rollback.add_argument('--expected-current', required=True)
    args = parser.parse_args()
    root = args.updates_root
    if root is None:
        marker = json.loads((Path.home() / 'Library/Application Support/Aether Studio Native/current-installation.json').read_text())
        configuration = json.loads(Path(marker['config']).read_text())['environment']
        if 'AETHER_NATIVE_APP_UPDATES' not in configuration:
            raise RuntimeError('This host does not support independent app updates yet')
        root = Path(configuration['AETHER_NATIVE_APP_UPDATES'])
    root = root.absolute()
    meta = root.lstat()
    if root.is_symlink() or not root.is_dir() or meta.st_uid != os.getuid() or meta.st_mode & 0o077:
        raise RuntimeError('Use an existing private update directory owned by the operator')
    if args.command == 'stage':
        result = stage(root, args)
    elif args.command == 'status':
        result = control(root, {'action': 'status'})
    elif args.command == 'rollback':
        result = control(root, {'action': 'rollback', 'app': args.app, 'release': args.release, 'expected_current': args.expected_current})
    else:
        command = {'action': 'activate', 'app': args.app, 'release': args.release, 'expected_current': args.expected_current, 'sha256': args.sha256}
        if args.contract_change:
            command['contract_change'] = True
        result = control(root, command)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError, ValueError, KeyError) as error:
        raise SystemExit(str(error)) from error
