"""Each application has a durable independent alpha sequence; packages are immutable."""
from argparse import Namespace
import json
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
import pytest
from app_update import stage


def fixture(tmp_path, app='cad'):
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    def git(*args):
        return subprocess.run(['git', *args], cwd=repo, check=True, capture_output=True)
    git('init', '-b', 'alpha-0.1')
    git('config', 'user.name', 'Release Test')
    git('config', 'user.email', 'release-test@example.invalid')
    (repo / '.gitignore').write_text('dist/\n')
    (repo / 'source.txt').write_text('first')
    (repo / 'aether-release.json').write_text(json.dumps({'schema': 1, 'app': app, 'source_branch': 'alpha-0.1', 'frontend': 'dist', 'worker': 'worker/native-worker.json', 'downloads': None}))
    git('add', 'source.txt', '.gitignore', 'aether-release.json')
    git('commit', '-m', 'Fixture')
    frontend = repo / 'dist'
    frontend.mkdir()
    (frontend / 'index.html').write_text('<html>first</html>')
    root = tmp_path / 'updates'
    root.mkdir(mode=0o700)
    args = Namespace(app=app, repo=repo, frontend=frontend, worker=None, downloads=None, backward_compatible=True)
    return root, args, git


def test_independent_indices_and_simultaneous_publishers(tmp_path):
    root, args, _ = fixture(tmp_path)
    with ThreadPoolExecutor() as pool:
        releases = list(pool.map(lambda _: stage(root, args)['release'], range(3)))
    assert set(releases) == {'alpha-0.1.1', 'alpha-0.1.2', 'alpha-0.1.3'}
    _, map_args, _ = fixture(tmp_path / 'map', 'map')
    assert stage(root, map_args)['release'] == 'alpha-0.1.1'
    assert json.loads((root / 'indices.json').read_text()) == {'cad': 3, 'map': 1}
    assert not (root / 'active.json').exists()


def test_source_branch_cleanliness_immutable_bytes_and_failed_index(tmp_path):
    root, args, git = fixture(tmp_path)
    first = stage(root, args)
    package = root / 'packages/cad' / first['release']
    original = (package / 'frontend/index.html').read_bytes()
    (args.frontend / 'index.html').write_text('second')
    (args.repo / 'source.txt').write_text('changed')
    with pytest.raises(RuntimeError, match='Commit'):
        stage(root, args)
    git('add', 'source.txt'); git('commit', '-m', 'Next source')
    link = args.frontend / 'leak.js'
    link.symlink_to(args.repo / 'source.txt')
    with pytest.raises(RuntimeError, match='symlinks'):
        stage(root, args)
    link.unlink()
    assert stage(root, args)['release'] == 'alpha-0.1.3'
    assert (package / 'frontend/index.html').read_bytes() == original
    git('switch', '-c', 'other')
    with pytest.raises(RuntimeError, match='alpha-0.1 branch'):
        stage(root, args)


def test_cannot_label_another_apps_source_or_worker_as_a_release(tmp_path):
    root, args, _ = fixture(tmp_path)
    args.app = 'map'
    with pytest.raises(RuntimeError, match='repository app'):
        stage(root, args)
    args.app = 'cad'
    args.worker = tmp_path / 'other-app/native-worker.json'
    with pytest.raises(RuntimeError, match='owning app repository'):
        stage(root, args)
    assert not (root / 'indices.json').exists()


def test_source_root_and_frontend_contract_are_checked_before_reserving(tmp_path):
    root, args, _ = fixture(tmp_path)
    args.repo = args.frontend
    with pytest.raises(RuntimeError, match='repository root'):
        stage(root, args)
    args.repo = args.frontend.parent
    other = args.repo / 'other-dist'
    other.mkdir(); (other / 'index.html').write_text('another app')
    args.frontend = other
    with pytest.raises(RuntimeError, match='Frontend does not match'):
        stage(root, args)
    assert not (root / 'indices.json').exists()
