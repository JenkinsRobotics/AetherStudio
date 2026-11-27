"""Launcher regression checks run without opening apps or changing registration."""

import importlib.util
import json
import plistlib
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

spec = importlib.util.spec_from_file_location(
    "browser_launcher", Path(__file__).parents[1] / "build-browser-launcher.py"
)
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def bundle_at(root, app="cad", identifier=None, url="http://localhost:8780/cad/"):
    bundle = root / (launcher.NAMES[app] + ".app")
    (bundle / "Contents").mkdir(parents=True)
    (bundle / "Contents/Info.plist").write_bytes(
        plistlib.dumps(
            {
                "CFBundleIdentifier": identifier or "com.apple.Safari.WebApp.existing",
                "Manifest": {"start_url": url},
            }
        )
    )
    return bundle


def test_existing_safari_app_is_never_rebuilt_or_backed_up(tmp_path):
    bundle = bundle_at(tmp_path)
    before = (bundle / "Contents/Info.plist").read_bytes()
    with patch.object(launcher.subprocess, "run") as run:
        result = launcher.build("cad", "http://localhost:8780", tmp_path)
    assert result["action"] == "preserved Safari web app"
    assert (bundle / "Contents/Info.plist").read_bytes() == before
    run.assert_called_once_with(
        [str(launcher.LSREGISTER), "-f", str(bundle)], check=True
    )


@pytest.mark.parametrize(
    "identifier,url",
    [
        ("other.application", "http://localhost:8780/cad/"),
        ("com.apple.Safari.WebApp.existing", "http://other-server/cad/"),
    ],
)
def test_refuses_to_replace_unrelated_or_differently_connected_apps(
    tmp_path, identifier, url
):
    bundle = bundle_at(tmp_path, identifier=identifier, url=url)
    before = (bundle / "Contents/Info.plist").read_bytes()
    with patch.object(launcher.subprocess, "run") as run, pytest.raises(ValueError):
        launcher.build("cad", "http://localhost:8780", tmp_path)
    run.assert_not_called()
    assert (bundle / "Contents/Info.plist").read_bytes() == before


def test_archive_keeps_bundle_bytes_and_removes_searchable_app_suffix(tmp_path):
    bundle = bundle_at(tmp_path, identifier="studio.aether.browser.cad")
    before = (bundle / "Contents/Info.plist").read_bytes()
    with patch.object(launcher.subprocess, "run") as run:
        backup = launcher.archive_bundle(bundle, tmp_path / "backup.noindex")
    assert not bundle.exists()
    assert backup.suffix == ".disabled"
    assert (backup / "Contents/Info.plist").read_bytes() == before
    run.assert_called_once_with(
        [str(launcher.LSREGISTER), "-u", str(bundle)], check=True
    )


def test_build_failure_keeps_existing_launcher(tmp_path):
    bundle = bundle_at(tmp_path, identifier="studio.aether.browser.cad")
    exe = bundle / "Contents/MacOS/Aether CAD"
    exe.parent.mkdir()
    exe.write_text("old launcher")
    with (
        patch.object(
            launcher.subprocess,
            "run",
            side_effect=subprocess.CalledProcessError(1, "sips"),
        ),
        pytest.raises(subprocess.CalledProcessError),
    ):
        launcher.build("cad", "http://localhost:8780", tmp_path)
    assert exe.read_text() == "old launcher"


def test_native_origin_and_all_nine_routes(tmp_path):
    marker = tmp_path / "installation.json"
    marker.write_text(json.dumps({"origin": "http://localhost:8780/"}))
    origin = launcher.native_origin(marker)
    assert origin == "http://localhost:8780"
    for app in launcher.NAMES:
        url = launcher.launch_url(app, origin)
        assert url == origin + ("/" if app == "studio" else f"/{app}/")
        script = launcher.launcher_script(url)
        assert "exec /usr/bin/open " + url in script
        assert (
            "python" not in script
            and "launchctl" not in script
            and "GITHUB" not in script
        )


@pytest.mark.parametrize(
    "origin",
    [
        "file:///private",
        "https://user:password@host",
        "https://host/path",
        "https://host?token=x",
        "http://host:99999",
        "https://host\n",
    ],
)
def test_invalid_origin_rejected(origin):
    with pytest.raises(ValueError):
        launcher.validate_origin(origin)


def test_explicit_server_migration_retains_safari_identity_and_backup(tmp_path):
    bundle = bundle_at(tmp_path)
    (bundle / 'Contents/Resources').mkdir()
    original = (bundle / 'Contents/Info.plist').read_bytes()
    with patch.object(launcher.subprocess, 'run'), patch.object(launcher, 'server_icon', side_effect=lambda app, output, temporary: output.write_bytes(b'icon')):
        result = launcher.build('cad', 'https://aetherstudio.local:8780', tmp_path, tmp_path/'backups', reconnect=True)
    info = plistlib.loads((bundle/'Contents/Info.plist').read_bytes())
    assert info['CFBundleIdentifier'] == 'com.apple.Safari.WebApp.existing'
    assert info['Manifest']['start_url'] == 'https://aetherstudio.local:8780/cad/'
    assert info['CFBundleDisplayName'] == 'Aether CAD (Studio)'
    assert info['AetherLaunchMode'] == 'studio-web'
    assert (Path(result['backup'])/'Contents/Info.plist').read_bytes() == original


def test_explicit_migration_still_refuses_other_server(tmp_path):
    bundle = bundle_at(tmp_path, url='https://another-company/cad/')
    with patch.object(launcher.subprocess,'run') as run, pytest.raises(ValueError):
        launcher.build('cad','https://aetherstudio.local:8780',tmp_path,reconnect=True)
    run.assert_not_called()


def test_safari_permission_denial_preserves_original_error_and_unchanged_bundle(tmp_path):
    bundle = bundle_at(tmp_path)
    (bundle / 'Contents/Resources').mkdir()
    icon = bundle / 'Contents/Resources/ApplicationIcon.icns'
    icon.write_bytes(b'original icon')
    before = {p.relative_to(bundle): p.read_bytes() for p in bundle.rglob('*') if p.is_file()}
    copyfile = launcher.shutil.copyfile

    def deny_live_icon(source, target, **kwargs):
        if Path(target) == icon:
            raise PermissionError('App Management denied')
        return copyfile(source, target, **kwargs)

    with (
        patch.object(launcher, 'server_icon', side_effect=lambda app, output, temporary: output.write_bytes(b'new icon')),
        patch.object(launcher.shutil, 'copyfile', side_effect=deny_live_icon),
        patch.object(launcher.shutil, 'copy2') as restore,
        pytest.raises(PermissionError, match='App Management denied'),
    ):
        launcher.build('cad', 'https://aetherstudio.local:8780', tmp_path, tmp_path/'backups', reconnect=True)
    restore.assert_not_called()
    assert {p.relative_to(bundle): p.read_bytes() for p in bundle.rglob('*') if p.is_file()} == before


def test_safari_signing_failure_restores_changed_files(tmp_path):
    bundle = bundle_at(tmp_path)
    (bundle / 'Contents/Resources').mkdir()
    (bundle / 'Contents/Resources/ApplicationIcon.icns').write_bytes(b'original icon')
    before = {p.relative_to(bundle): p.read_bytes() for p in bundle.rglob('*') if p.is_file()}
    with (
        patch.object(launcher, 'server_icon', side_effect=lambda app, output, temporary: output.write_bytes(b'new icon')),
        patch.object(launcher.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'codesign')),
        pytest.raises(subprocess.CalledProcessError),
    ):
        launcher.build('cad', 'https://aetherstudio.local:8780', tmp_path, tmp_path/'backups', reconnect=True)
    assert {p.relative_to(bundle): p.read_bytes() for p in bundle.rglob('*') if p.is_file()} == before
