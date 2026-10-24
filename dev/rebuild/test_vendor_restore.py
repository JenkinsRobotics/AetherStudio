"""Clean app checkouts restore exact released dependency bytes, never a live source tree."""
import hashlib
import importlib.util
import json
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location('vendor_restore', Path(__file__).with_name('app-repositories') / 'fetch-vendor.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def fixture(tmp_path, path='vendor/ui.tgz'):
    root = tmp_path / 'app'; root.mkdir()
    cache = tmp_path / 'cache'; cache.mkdir()
    data = b'qualified immutable dependency'
    digest = hashlib.sha256(data).hexdigest()
    (root / 'vendor-manifest.json').write_text(json.dumps({'packages': [{'path': path, 'sha256': digest, 'bytes': len(data), 'url': None}]}))
    return root, cache, data, digest


def test_verified_cache_restores_a_clean_checkout(tmp_path):
    root, cache, data, digest = fixture(tmp_path)
    (cache / (digest + '.tgz')).write_bytes(data)
    module.restore(root, cache)
    assert (root / 'vendor/ui.tgz').read_bytes() == data
    (cache / (digest + '.tgz')).unlink()
    module.restore(root, cache)  # Verified existing archive needs no network/cache.


def test_corrupt_cache_preserves_existing_dependency(tmp_path):
    root, cache, _, digest = fixture(tmp_path)
    (root / 'vendor').mkdir(); (root / 'vendor/ui.tgz').write_bytes(b'previous')
    (cache / (digest + '.tgz')).write_bytes(b'corrupt')
    with pytest.raises(RuntimeError, match='checksum or size'):
        module.restore(root, cache)
    assert (root / 'vendor/ui.tgz').read_bytes() == b'previous'
    assert list((root / 'vendor').iterdir()) == [root / 'vendor/ui.tgz']


def test_missing_unpublished_archive_is_reported_without_guessing_a_url(tmp_path):
    root, cache, _, _ = fixture(tmp_path)
    with pytest.raises(RuntimeError, match='not remotely published'):
        module.restore(root, cache)


def test_dependency_cannot_write_outside_repository(tmp_path):
    root, cache, _, _ = fixture(tmp_path, '../outside.tgz')
    with pytest.raises(ValueError, match='escapes'):
        module.restore(root, cache)
