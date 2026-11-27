"""Install browser shortcuts for the current native Studio, preserving Safari apps.

Shortcuts live in ~/Applications, never in source checkouts, and never start the
retired Python host. Existing Safari web apps keep their identity and storage.
"""
# ruff: noqa: N999 -- Keep the existing command-line entry point.

import argparse
import filecmp
import json
import plistlib
import shlex
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parents[2]
NAMES = {
    "studio": "Aether Studio",
    "cad": "Aether CAD",
    "animation": "Aether Animation",
    "ui": "Aether UI",
    "map": "Aether Map",
    "sketch": "Aether Sketch",
    "io": "Aether IO",
    "drive": "Aether Drive",
}
NATIVE_HOME = Path.home() / "Library/Application Support/Aether Studio Native"
LSREGISTER = Path(
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
)


def validate_origin(value):
    url = urlsplit(value)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or url.path not in ("", "/")
        or url.query
        or url.fragment
        or any(c.isspace() or ord(c) < 32 for c in value)
    ):
        raise ValueError(
            "Studio origin must be an HTTP(S) address without a path or credentials."
        )
    _ = url.port  # Reject malformed/out-of-range ports too.
    return value.rstrip("/")


def native_origin(marker=None):
    marker = marker or NATIVE_HOME / "current-installation.json"
    return validate_origin(json.loads(marker.read_text())["origin"])


def launch_url(app, origin):
    if app not in NAMES:
        raise ValueError("Unknown Aether application.")
    return validate_origin(origin) + ("/" if app == "studio" else f"/{app}/")


def launcher_script(url):
    return "#!/bin/zsh\nset -eu\nexec /usr/bin/open " + shlex.quote(url) + "\n"


def existing_kind(bundle, app, url):
    if bundle.is_symlink():
        raise ValueError(f"Refusing a linked application: {bundle}")
    if not bundle.exists():
        return "missing"
    info = plistlib.loads((bundle / "Contents/Info.plist").read_bytes())
    identifier = info.get("CFBundleIdentifier", "")
    if identifier.startswith("com.apple.Safari.WebApp."):
        if info.get("Manifest", {}).get("start_url") != url:
            raise ValueError(
                f"Existing Safari app points elsewhere; retained unchanged: {bundle}"
            )
        return "safari"
    if identifier != f"studio.aether.browser.{app}":
        raise ValueError(f"Refusing to replace an unrelated application: {bundle}")
    return "generated"


def archive_bundle(bundle, backup_root):
    """Preserve the complete bundle outside app discovery before replacement."""
    backup_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    target = backup_root / f"{stamp}-{bundle.name}.disabled"
    subprocess.run([str(LSREGISTER), "-u", str(bundle)], check=True)
    shutil.move(str(bundle), str(target))
    return target


def server_icon(app, destination, temporary):
    """Render a server-client badge without changing canonical product branding."""
    source = REPO / f"core/assets/branding/apps/{app}.png"
    badged = temporary / "server-client.png"
    subprocess.run(["/usr/bin/swift", str(REPO / "core/host/ServerClientIcon.swift"), str(source), str(badged)], check=True)
    iconset = temporary / "ServerClient.iconset"
    iconset.mkdir()
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            target = iconset / f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
            subprocess.run(["/usr/bin/sips", "-z", str(size*scale), str(size*scale), str(badged), "--out", str(target)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["/usr/bin/iconutil", "--convert", "icns", "--output", str(destination), str(iconset)], check=True)


def reconnect_safari(bundle, app, origin, backup_root):
    """Explicit migration of an existing Aether Safari shortcut; retain its UUID.

    Never touches its browser container, cookies or local files. A different
    origin has its own sign-in/storage under Safari's normal origin isolation.
    """
    path = bundle / "Contents/Info.plist"
    original = path.read_bytes()
    info = plistlib.loads(original)
    if not info.get("CFBundleIdentifier", "").startswith("com.apple.Safari.WebApp."):
        raise ValueError("Only existing Safari web apps can use this migration.")
    old = urlsplit(info.get("Manifest", {}).get("start_url", ""))
    if old.hostname not in ("localhost", "127.0.0.1", "aetherstudio.local") or old.path != f"/{app}/":
        raise ValueError("This Safari web app belongs to a different server or product.")
    url = launch_url(app, origin)
    backup_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    backup = backup_root / f"{stamp}-{bundle.name}.disabled"
    shutil.copytree(bundle, backup)
    manifest = dict(info.get("Manifest", {}))
    manifest.update(start_url=url, name=NAMES[app]+" (Studio)", short_name=NAMES[app]+" (Studio)", id=f"/{app}/", scope="/")
    manifest["icons"] = [{"src": f"/icons/{app}-studio.png", "sizes": "1024x1024", "type": "image/png"}]
    info["Manifest"] = manifest
    info["CFBundleDisplayName"] = NAMES[app]+" (Studio)"
    info["CFBundleName"] = NAMES[app]+" (Studio)"
    info["AetherServerIconVersion"] = 1
    info["WKManifestURL"] = origin + f"/{app}/manifest.webmanifest"
    info["WKPushBundleMetadata"] = {**info.get("WKPushBundleMetadata", {}), "manifestId": url}
    info["AetherLaunchURL"] = url
    info["AetherLaunchMode"] = "studio-web"
    temporary = path.with_suffix(".plist.pending")
    try:
        with tempfile.TemporaryDirectory(prefix="aether-client-icon-") as directory:
            icon = bundle / "Contents/Resources" / (info.get("CFBundleIconFile", "ApplicationIcon").removesuffix(".icns") + ".icns")
            prepared_icon = Path(directory) / "ApplicationIcon.icns"
            server_icon(app, prepared_icon, Path(directory))
            shutil.copyfile(prepared_icon, icon)
        temporary.write_bytes(plistlib.dumps(info))
        temporary.replace(path)
        subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(bundle)], check=True)
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(bundle)], check=True)
        subprocess.run([str(LSREGISTER), "-f", str(bundle)], check=True)
    except Exception as error:
        # An App Management denial usually changes nothing. Do not mask that
        # error with a second denial trying to overwrite every unchanged file.
        try:
            original_files = {p.relative_to(backup) for p in backup.rglob("*") if p.is_file()}
            for relative in original_files:
                source, target = backup / relative, bundle / relative
                if not target.is_file() or not filecmp.cmp(source, target, shallow=False):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
            for target in bundle.rglob("*"):
                if target.is_file() and target.relative_to(bundle) not in original_files:
                    target.unlink()
        except Exception as restore_error:
            raise RuntimeError(
                f"Safari update failed ({error}); restoration also failed "
                f"({restore_error}). Original bundle is preserved at {backup}"
            ) from error
        raise
    return {"app": app, "path": str(bundle), "url": url, "action": "updated Safari server connection", "backup": str(backup)}


def build(app, origin, destination=None, backup_root=None, reconnect=False):
    destination = destination or Path.home() / "Applications"
    backup_root = backup_root or NATIVE_HOME / "launcher-backups.noindex"
    name, url = NAMES[app], launch_url(app, origin)
    bundle = destination / f"{name}.app"
    if reconnect and bundle.exists() and not bundle.is_symlink():
        info = plistlib.loads((bundle / "Contents/Info.plist").read_bytes())
        if info.get("CFBundleIdentifier", "").startswith("com.apple.Safari.WebApp."):
            return reconnect_safari(bundle, app, origin, backup_root)
    kind = existing_kind(bundle, app, url)
    script = launcher_script(url)
    if kind == "safari":
        subprocess.run([str(LSREGISTER), "-f", str(bundle)], check=True)
        return {
            "app": app,
            "path": str(bundle),
            "url": url,
            "action": "preserved Safari web app",
        }
    if kind == "generated" and (bundle / "Contents/MacOS" / name).read_text() == script and plistlib.loads((bundle / "Contents/Info.plist").read_bytes()).get("AetherServerIconVersion") == 1:
        subprocess.run([str(LSREGISTER), "-f", str(bundle)], check=True)
        return {
            "app": app,
            "path": str(bundle),
            "url": url,
            "action": "already current",
        }
    destination.mkdir(parents=True, exist_ok=True)
    # Hidden staging on the destination volume permits an atomic final rename.
    with tempfile.TemporaryDirectory(
        prefix=".aether-launcher-", dir=destination
    ) as directory:
        staging = Path(directory) / bundle.name
        executable = staging / "Contents/MacOS" / name
        executable.parent.mkdir(parents=True)
        executable.write_text(script)
        executable.chmod(0o755)
        resources = staging / "Contents/Resources"
        resources.mkdir()
        server_icon(app, resources / "AppIcon.icns", Path(directory))
        with (staging / "Contents/Info.plist").open("wb") as file:
            plistlib.dump(
                {
                    "CFBundleName": name,
                    "CFBundleDisplayName": name + " (Studio)",
                    "AetherServerIconVersion": 1,
                    "CFBundleIdentifier": f"studio.aether.browser.{app}",
                    "CFBundleExecutable": name,
                    "CFBundlePackageType": "APPL",
                    "CFBundleIconFile": "AppIcon",
                    "CFBundleShortVersionString": "0.3.0",
                    "CFBundleVersion": "3",
                    "LSUIElement": True,
                    "AetherLaunchURL": url,
                    "AetherLaunchMode": "studio-web",
                },
                file,
            )
        subprocess.run(
            ["/usr/bin/codesign", "--force", "--sign", "-", str(staging)], check=True
        )
        subprocess.run(
            ["/usr/bin/codesign", "--verify", "--strict", str(staging)], check=True
        )
        backup = archive_bundle(bundle, backup_root) if kind == "generated" else None
        staging.rename(bundle)
    subprocess.run([str(LSREGISTER), "-f", str(bundle)], check=True)
    return {
        "app": app,
        "path": str(bundle),
        "url": url,
        "action": "installed",
        "backup": str(backup) if backup else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", choices=[*NAMES, "all"])
    parser.add_argument(
        "--origin", help="Studio origin; defaults to the current native installation"
    )
    parser.add_argument("--destination", type=Path, help="Defaults to ~/Applications")
    parser.add_argument("--reconnect-safari", action="store_true", help="Update existing Aether Safari web apps from the old local Studio address; retain their UUID and browser storage")
    args = parser.parse_args()
    origin = validate_origin(args.origin) if args.origin else native_origin()
    for app in NAMES if args.app == "all" else [args.app]:
        print(json.dumps(build(app, origin, args.destination, reconnect=args.reconnect_safari)))


if __name__ == "__main__":
    main()
