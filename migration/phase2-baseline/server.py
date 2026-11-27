"""Authenticated same-origin host for the bundled Aether applications."""

from __future__ import annotations

import base64
import hashlib
import io
import ipaddress
import json
import queue
import re
import mimetypes
import os
import secrets
import shutil
import ssl
import socket
import sys
import threading
import time
import sqlite3
import tempfile
import zipfile
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, unquote, urlencode, urlsplit
from urllib.request import Request as UrlRequest, urlopen

from aether_animation.bridge import Session, handle_request
from core.host.state import Problem, Store, password_matches
from core.host.agents import Agents
from core.host.library import Library
from core.host.mail import Mailer, identity
from core.host.branding import favicon_metadata, icon_metadata, icon_route, without_icon_links
from core.host import map_provisioning
from core.host.map_cast import MapCast
from core.host.projects import project_path

REPO = Path(__file__).resolve().parents[2]
SUITE_ICON_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PACKAGES = {
    "drive": ("Aether Drive", "Files, projects and shared workspaces", project_path("drive") / "dist"),
    "io": ("Aether IO", "Electronics design workspace — UI preview", project_path("io") / "dist"),
    "cad": ("Aether CAD", "Design parts and assemblies", project_path("cad") / "dist"),
    "animation": (
        "Aether Animation",
        "Rig, pose and animate characters",
        project_path("animation") / "web/dist",
    ),
    "ui": ("Aether UI", "Shared components and design review", REPO / "core/ui/dist"),
    "map": ("Aether Map", "Projection mapping and show control", project_path("map") / "dist"),
    "sketch": ("Aether Sketch", "Drawing and visual ideation", project_path("sketch") / "dist"),
    "vector": ("Aether Vector", "Vector illustration and graphic design", project_path("vector") / "dist"),
}

COMING_SOON_APPS = {"sketch", "vector"}

#: Applications whose bare "/<app>/" path opens the Studio library home rather
#: than the application bundle. Aether UI has no document library.
LIBRARY_HOME_APPS = ("cad", "animation", "map")

#: Aether Map media. Show documents are JSON in the library; the pixels are not
#: — /api/library/ caps bodies at 9 MB and requires JSON, and a projection show
#: is video. These stream to disk instead, addressed by "<id>.<ext>".
MEDIA_EXTENSIONS = {
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif",
    ".mp4", ".webm", ".mov", ".m4v",
}
MEDIA_MAX_BYTES = 512 * 1024 * 1024

#: Device announcements allowed per address per throttle window. A device
#: announces every 15s, so this is roughly four devices sharing one address.
ANNOUNCE_LIMIT = 240
MEDIA_CHUNK = 1024 * 1024


def safe_folder_header(name):
    """A filename for Content-Disposition: ASCII, no quotes, no newlines."""
    from core.host.map_project import safe_folder

    cleaned = safe_folder(name).encode("ascii", "ignore").decode()
    return cleaned.replace('"', "") or "aether-map-project"


def media_in_use(host, name):
    """Is this media referenced by any saved show?

    Show documents are small JSON blobs and a local install has few of them, so
    a scan is honest and exact. If that ever stops being true, store the
    references rather than making this cleverer.
    """
    needle = json.dumps(name).encode()  # quoted: a whole JSON string, not a substring
    for row in host.store.db.execute(
        "SELECT content FROM library WHERE app='map' AND kind='file' AND trashed=0"
    ):
        if row["content"] and needle in row["content"]:
            return True
    return False


def media_target(directory, name):
    """Resolve "<id>.<ext>" inside the media store, rejecting anything else."""
    stem, _, extension = name.rpartition(".")
    extension = "." + extension.lower()
    if (
        not stem
        or len(stem) > 64
        or not all(c.isalnum() or c in "-_" for c in stem)
        or extension not in MEDIA_EXTENSIONS
    ):
        raise Problem(400, "Unsupported media name or format.")
    store = directory / "map-media"
    store.mkdir(exist_ok=True, mode=0o700)
    return store / (stem + extension)


def freecad_engine_module():
    """Put Aether CAD's FreeCAD engine boundary on the path and return it.

    The module is not installed — it lives with the product it serves — so
    every entry point that touches it goes through here rather than each
    repeating the sys.path dance.
    """
    module = project_path("cad") / "freecad-engine"
    if str(module) not in sys.path:
        sys.path.insert(0, str(module))
    import aether_freecad

    return aether_freecad


def safe_path(root, relative):
    target = (root / relative).resolve()
    if not target.is_relative_to(root.resolve()):
        raise Problem(403, "Path is outside your workspace.")
    return target


def validate_settings(settings):
    if set(settings) - {"theme"} != {
        "name",
        "bind_address",
        "port",
        "public_url",
        "tls_cert",
        "tls_key",
    }:
        raise Problem(400, "Invalid server settings.")
    if (
        not isinstance(settings["name"], str)
        or not 1 <= len(settings["name"].strip()) <= 80
    ):
        raise Problem(400, "Server name must be 1–80 characters.")
    try:
        address = ipaddress.IPv4Address(settings["bind_address"])
        if type(settings["port"]) is not int or not 1024 <= settings["port"] <= 65535:
            raise ValueError()
        url = urlsplit(settings["public_url"])
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username
            or url.password
            or url.path not in ("", "/")
            or url.query
            or url.fragment
        ):
            raise ValueError()
        if (url.port or (443 if url.scheme == "https" else 80)) != settings["port"]:
            raise Problem(400, "Public URL port must match the listening port.")
        if address.is_loopback and not (
            url.hostname == "localhost"
            or ipaddress.ip_address(url.hostname).is_loopback
        ):
            raise Problem(400, "A local-only server needs a localhost public URL.")
    except (ValueError, TypeError):
        raise Problem(
            400, "Enter a valid IPv4 bind address, port and public URL."
        ) from None
    if not address.is_loopback and url.scheme != "https":
        raise Problem(
            400, "Network access requires HTTPS and a certificate/key on this host."
        )
    if url.scheme == "https":
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(settings["tls_cert"], settings["tls_key"])
        except (OSError, ssl.SSLError, TypeError):
            raise Problem(
                400, "The TLS certificate and private key could not be loaded."
            ) from None
    elif settings["tls_cert"] or settings["tls_key"]:
        raise Problem(400, "Use an HTTPS public URL with TLS certificate settings.")


class StudioHost:
    def __init__(self, directory: Path, packages=None):
        self.map_cast = MapCast()
        self.store = Store(directory)
        self.library = Library(self.store)
        from core.host.drive import Drive
        self.drive = Drive(self)
        self.agents = Agents(directory)
        self.mailer = Mailer(directory)
        self.mail_queue = queue.Queue(maxsize=32)
        self.mail_worker_started = False
        self.packages = packages or PACKAGES
        self.store.seed_applications(self.packages)
        self.running_settings = self.store.settings()
        self.lock = threading.RLock()
        self.engines = {}
        self.started = time.time()
        self.server = None
        self.restart_requested = False
        from core.host.host_storage import HostStorage
        self.storage = HostStorage(self)

    def enqueue_mail(self, recipient, subject, body, kind):
        if not self.mail_worker_started:
            self.mail_worker_started = True

            def worker():
                while True:
                    job = self.mail_queue.get()
                    try:
                        to, title, text, category = job
                        self.mailer.send(to, title, text)
                        with self.lock:
                            self.store.audit("mail", "email_sent", category)
                    except Exception:
                        with self.lock:
                            self.store.audit(
                                "mail",
                                "email_delivery_failed",
                                "Check SMTP settings and retry",
                            )
                    finally:
                        self.mail_queue.task_done()

            threading.Thread(target=worker, daemon=True).start()
        try:
            self.mail_queue.put_nowait((recipient, subject, body, kind))
            return True
        except queue.Full:
            self.store.audit("mail", "email_queue_full", kind)
            return False

    def app_allowed(self, app, user):
        if user["role"] == "admin":
            return True
        if app == "ui":
            return False
        if user["role"] == "service":
            return app in user["apps"]
        restricted = self.store.db.execute(
            "SELECT restricted FROM app_access WHERE id=?", (app,)
        ).fetchone()[0]
        return not restricted or any(
            user["id"] in json.loads(row["members"]) and app in json.loads(row["apps"])
            for row in self.store.db.execute("SELECT * FROM teams")
        )

    def backup(self):
        directory = self.store.directory / "backups"
        directory.mkdir(exist_ok=True, mode=0o700)
        name = f"studio-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}.zip"
        with tempfile.TemporaryDirectory(dir=directory, prefix=".backup-") as temporary:
            snapshot = Path(temporary) / "studio.sqlite3"
            connection = sqlite3.connect(snapshot)
            self.store.db.backup(connection)
            connection.execute("DELETE FROM sessions")
            connection.execute("DELETE FROM recovery_tokens")
            connection.execute("DELETE FROM setup_sessions")
            connection.execute("DELETE FROM attempts")
            connection.execute("UPDATE services SET token='', active=0")
            connection.commit()
            connection.close()
            with zipfile.ZipFile(
                Path(temporary) / name, "w", zipfile.ZIP_DEFLATED
            ) as archive:
                archive.write(snapshot, "studio.sqlite3")
                archive.writestr(
                    "backup.json", json.dumps({"version": 1, "created": time.time()})
                )
                blobs = self.store.directory / "drive/blobs"
                if blobs.exists():
                    for blob in blobs.iterdir():
                        if blob.is_file() and not blob.is_symlink() and re.fullmatch(r"[0-9a-f]{64}", blob.name):
                            archive.write(blob, "drive/blobs/" + blob.name)
                workspace = self.store.directory / "workspaces"
                if workspace.exists():
                    for item in workspace.rglob("*"):
                        if (
                            item.is_file()
                            and not item.is_symlink()
                            and item.resolve().is_relative_to(workspace.resolve())
                        ):
                            archive.write(
                                item, str(item.relative_to(self.store.directory))
                            )
            completed = Path(temporary) / name
            completed.chmod(0o600)
            with completed.open("rb") as stream:
                os.fsync(stream.fileno())
            os.replace(completed, directory / name)
        self.storage.completed(name)
        return name

    def apps(self, user):
        enabled = dict(self.store.db.execute("SELECT id,enabled FROM applications"))
        return [
            {
                "id": key,
                "name": value[0],
                "description": value[1],
                "enabled": bool(enabled[key]),
                "installed": (value[2] / "index.html").is_file(),
                "url": f"/{key}/",
                "admin_only": key == "ui",
                "coming_soon": key in COMING_SOON_APPS,
            }
            for key, value in self.packages.items()
            if self.app_allowed(key, user)
        ]

    def root_for(self, uid):
        root = self.store.directory / "workspaces" / uid
        if not root.exists():
            root.mkdir(parents=True, mode=0o700)
            examples = root / "examples"
            examples.mkdir()
            # Seed only the working animation sample, never the repository or host config.
            source = project_path("animation") / "examples/pan_tilt_head.character.anima"
            if source.is_file():
                shutil.copy2(source, examples / source.name)
                for name in ("base.stl", "yoke.stl", "head.usdz"):
                    asset = project_path("animation") / "examples/assets" / name
                    if asset.is_file():
                        (examples / "assets").mkdir(exist_ok=True)
                        shutil.copy2(asset, examples / "assets" / name)
        return root

    def geometry_engine(self):
        """The CAD geometry engine, started on first use.

        FreeCAD is the default engine (Jonathan, 2026-09-12). It lives behind
        `Aether CAD/freecad-engine`'s JSON boundary, so nothing here imports
        FreeCAD and the engine can be replaced centrally.

        ponytail: one worker, created on demand and reused. The worker is
        stateless per job, so a pool can replace this without callers changing
        when request volume justifies it.
        """
        engine = self.engines.get("cad-geometry")
        if engine is None:
            engine = freecad_engine_module().FreeCADEngine()
            self.engines["cad-geometry"] = engine
        return engine

    def require_user(self, token, admin=False, allow_change=False):
        user = self.store.user_for(token)
        if not user:
            raise Problem(401, "Sign in to Aether Studio.")
        if user["must_change"] and not allow_change:
            raise Problem(
                403, "Change your temporary password before opening applications."
            )
        if admin and user["role"] != "admin":
            raise Problem(403, "Administrator access is required.")
        return user

    def dispatch(self, path, data, token, address, setup_token=""):
        store = self.store
        if path.startswith("/api/agent/"):
            user = self.require_user(token)
            if user["role"] == "service":
                raise Problem(403, "Sign in with a user account to manage agents.")
            action = path.removeprefix("/api/agent/")
            if action == "chat":
                app = data.get("app")
                self.require_app(app, user)
            return self.agents.dispatch(user["id"], user["role"] == "admin", action, data)
        if path == "/api/setup/authorize":
            return {
                "ok": True,
                "_setup_cookie": store.authorize_setup(data.get("token", "")),
            }
        if path == "/api/recovery/request":
            account = str(data.get("account", "")).strip().lower()[:254]
            allowed_ip = store.throttle_recovery("recovery-ip:" + address, 20)
            allowed_account = store.throttle_recovery(
                "recovery-account:" + store.token_hash(account), 3
            )
            user = store.db.execute(
                "SELECT * FROM users WHERE (username=? OR (email<>'' AND email=?)) AND active=1",
                (account, account),
            ).fetchone()
            if (
                allowed_ip
                and allowed_account
                and user
                and user["email"]
                and self.mailer.config()["enabled"]
            ):
                secret = store.recovery_token(user["id"])
                url = (
                    self.running_settings["public_url"].rstrip("/")
                    + "/#reset="
                    + secret
                )
                self.enqueue_mail(
                    user["email"],
                    "Aether Studio account recovery",
                    f"Hello {user['full_name'] or user['username']},\n\nYour Aether Studio username is {user['username']}.\n\nTo choose a new password, open this link within 30 minutes:\n{url}\n\nThis link works once. If you did not request it, you can ignore this email. Your password has not changed.\n",
                    "account_recovery",
                )
            return {
                "ok": True,
                "message": "If that account has an email address and delivery is configured, a recovery link will be sent. Check your inbox and spam folder.",
            }
        if path == "/api/recovery/reset":
            if not store.throttle_recovery("reset-ip:" + address, 20):
                raise Problem(429, "Too many attempts. Try again in 15 minutes.")
            user = store.recover_password(data.get("token", ""), data.get("password"))
            if self.mailer.config()["enabled"]:
                self.enqueue_mail(
                    user["email"],
                    "Your Aether Studio password changed",
                    "Your password was changed using a recovery link. All existing sign-ins have been revoked. If this was not you, contact your server administrator.",
                    "password_changed",
                )
            return {"ok": True, "_cookie": ""}
        if path == "/api/setup":
            if store.ready():
                raise Problem(409, "This server is already configured.")
            if not store.setup_authorized(setup_token) and not secrets.compare_digest(
                str(data.get("token", "")), store.setup_path.read_text().strip()
            ):
                raise Problem(
                    403, "Open the local setup link to claim this installation."
                )
            full_name, email = identity(data.get("full_name"), data.get("email"))
            name = data.get("name", "Aether Studio")
            selected = data.get(
                "apps",
                [
                    key
                    for key, package in self.packages.items()
                    if (package[2] / "index.html").is_file()
                ],
            )
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
                raise Problem(400, "Workspace name must be 1–80 characters.")
            if not isinstance(selected, list) or any(
                not isinstance(app, str)
                or app not in self.packages
                or not (self.packages[app][2] / "index.html").is_file()
                for app in selected
            ):
                raise Problem(400, "Choose only installed applications.")
            with store.db:
                store.create_user(
                    data.get("username"),
                    data.get("password"),
                    "admin",
                    False,
                    commit=False,
                    full_name=full_name,
                    email=email,
                )
                store.db.execute(
                    "UPDATE settings SET value=? WHERE key='name'",
                    (json.dumps(name.strip()),),
                )
                for app in self.packages:
                    store.db.execute(
                        "UPDATE applications SET enabled=? WHERE id=?",
                        (int(app in selected), app),
                    )
            self.running_settings["name"] = name.strip()
            store.audit(data["username"], "server_setup")
            store.setup_path.unlink(missing_ok=True)
            store.db.execute("DELETE FROM setup_sessions")
            store.db.commit()
            return {"ok": True, "_setup_cookie": ""}
        if path == "/api/login":
            new_token = store.sign_in(
                data.get("username", ""), data.get("password", ""), address
            )
            return {"ok": True, "_cookie": new_token}
        user = self.require_user(
            token, allow_change=path in ("/api/logout", "/api/password")
        )
        uid = user["id"]
        if user["role"] == "service" and path.startswith("/api/"):
            raise Problem(
                403, "Service tokens can only call their scoped application APIs."
            )
        if path == "/api/logout":
            self.agents.cancel_user(uid)
            store.db.execute(
                "DELETE FROM sessions WHERE token=?", (store.token_hash(token),)
            )
            store.audit(user["username"], "sign_out")
            return {"ok": True, "_cookie": ""}
        if path.startswith("/api/map/devices/"):
            if user["role"] == "service":
                raise Problem(403, "Sign in with a user account to manage devices.")
            self.require_app("map", user)
            action = path.rsplit("/", 1)[-1]
            if action.startswith("cast-"):
                device = store.own_device(uid, data.get("device_id"))
                return self.map_cast.owner(device, action, data)
            return store.map_device_action(action, user, data)
        if path.startswith("/api/drive/"):
            if user["role"] == "service":
                raise Problem(403, "Sign in with a user account to open Drive.")
            self.require_app("drive", user)
            return self.drive.dispatch(path.rsplit("/", 1)[-1], user, data)
        if path.startswith("/api/library/"):
            if user["role"] == "service":
                raise Problem(403, "Sign in with a user account to open the library.")
            self.require_app(data.get("app"), user)
            return self.library.dispatch(path.rsplit("/", 1)[-1], user, data)
        if path in ("/api/cad/geometry", "/api/cad/export", "/api/cad/analysis"):
            if user["role"] == "service":
                raise Problem(403, "User account required.")
            engine_module = freecad_engine_module()
            BuildJob = engine_module.BuildJob
            Feature = engine_module.Feature
            FreeCADUnavailable = engine_module.FreeCADUnavailable
            PROTOCOL_VERSION = engine_module.PROTOCOL_VERSION

            features = data.get("features")
            if not isinstance(features, list):
                raise Problem(400, "Expected a list of features.")
            if len(features) > 512:
                raise Problem(413, "A part supports up to 512 features.")
            try:
                job = BuildJob(
                    features=[
                        Feature(
                            id=str(item["id"]),
                            kind=str(item["kind"]),
                            parameters=dict(item.get("parameters") or {}),
                        )
                        for item in features
                    ],
                    rollback=data.get("rollback"),
                    tessellation_tolerance_mm=min(
                        5.0, max(0.001, float(data.get("tolerance_mm") or 0.1))
                    ),
                )
            except (KeyError, TypeError, ValueError) as error:
                raise Problem(400, f"Malformed feature list: {error}") from None
            try:
                if path == "/api/cad/analysis":
                    options = data.get("analysis")
                    if not isinstance(options, dict):
                        raise Problem(400, "Expected analysis options.")
                    return self.geometry_engine().analyze(job, options)
                if path == "/api/cad/export":
                    if data.get("format") not in ("step", "stl"):
                        raise Problem(400, "Choose STEP or STL.")
                    return self.geometry_engine().export(job, {
                        "format": data["format"], "body_ids": data.get("body_ids"),
                        "tolerance_mm": data.get("tolerance_mm", 0.1),
                    })
                result = self.geometry_engine().build(job)
            except FreeCADUnavailable as error:
                # An operator-fixable condition, not a bug: say what to do.
                raise Problem(503, str(error)) from None
            return {
                "protocol": PROTOCOL_VERSION,
                "status": result.status,
                "engine": result.engine,
                "message": result.message,
                "build_seconds": result.build_seconds,
                "body_outputs": result.body_outputs,
                "sketch_frames": result.sketch_frames,
                "diagnostics": result.diagnostics,
                "bodies": [
                    {
                        "id": body.id,
                        "volume_mm3": body.volume_mm3,
                        "face_count": body.face_count,
                        "edge_count": body.edge_count,
                        "vertices": body.vertices,
                        "normals": body.normals,
                        "triangles": body.triangles,
                        "edge_lines": body.edge_lines,
                        "face_ranges": body.face_ranges,
                        "topology": body.topology,
                        "face_names": body.face_names,
                    }
                    for body in result.bodies
                ],
            }
        if path == "/api/cad/assembly":
            if user["role"] == "service":
                raise Problem(403, "User account required.")
            engine_module = freecad_engine_module()
            unavailable = engine_module.FreeCADUnavailable
            try:
                job = engine_module.assembly_job_from_json(data)
            except (KeyError, TypeError, ValueError) as error:
                raise Problem(400, f"Malformed assembly: {error}") from None
            if len(job.instances) > 512:
                raise Problem(413, "An assembly supports up to 512 instances.")
            try:
                result = self.geometry_engine().solve_assembly(job)
            except unavailable as error:
                # Operator-fixable, like the geometry path: say what to do.
                raise Problem(503, str(error)) from None
            return {
                "protocol": engine_module.PROTOCOL_VERSION,
                "status": result.status,
                "engine": result.engine,
                "message": result.message,
                "solve_seconds": result.solve_seconds,
                "diagnostics": result.diagnostics,
                "instances": [
                    {
                        "id": instance.id,
                        "placement_mm": list(instance.placement_mm),
                        "rotation": list(instance.rotation),
                    }
                    for instance in result.instances
                ],
            }
        if path == "/api/cad/mate-kinds":
            # What the engine can actually mate, so the UI never offers a kind
            # the solver would refuse — the lesson from Shell and Sweep.
            return {"ok": True, "kinds": sorted(freecad_engine_module().JOINT_KINDS)}
        if path == "/api/cad/engine":
            unavailable = freecad_engine_module().FreeCADUnavailable
            try:
                return {"ok": True, **self.geometry_engine().describe()}
            except unavailable as error:
                # Operator-fixable, so report it as data rather than a failure:
                # the UI shows which engine is live, or why none is.
                return {"ok": False, "error": str(error)}
        if path == "/api/preferences":
            if user["role"] == "service":
                raise Problem(403, "User account required.")
            theme = data.get("theme", user["theme"])
            avatar = data.get("avatar", user["avatar"])
            theme_id = data.get("theme_id", user.get("theme_id", ""))
            if theme not in ("dark", "light", "system"):
                raise Problem(400, "Choose dark, light or system appearance.")
            if not isinstance(theme_id, str) or len(theme_id) > 64:
                raise Problem(400, "Choose a valid theme.")
            if not isinstance(avatar, str) or len(avatar) > 350000:
                raise Problem(400, "Choose a profile picture smaller than 256 KB.")
            if avatar:
                import base64
                import binascii

                try:
                    prefix, content = avatar.split(",", 1)
                    raw = base64.b64decode(content, validate=True)
                    valid = (
                        prefix == "data:image/png;base64"
                        and raw.startswith(b"\x89PNG\r\n\x1a\n")
                    ) or (
                        prefix == "data:image/jpeg;base64"
                        and raw.startswith(b"\xff\xd8\xff")
                    )
                    if not valid or len(raw) > 262144:
                        raise ValueError()
                except (ValueError, binascii.Error):
                    raise Problem(
                        400, "Choose a PNG or JPEG profile picture under 256 KB."
                    ) from None
            store.db.execute(
                "UPDATE users SET theme=?,avatar=?,theme_id=? WHERE id=?",
                (theme, avatar, theme_id.strip(), uid),
            )
            store.audit(user["username"], "preferences_updated")
            return {"ok": True}
        if path == "/api/profile":
            full_name, email = identity(data.get("full_name"), data.get("email"))
            row = store.db.execute(
                "SELECT password FROM users WHERE id=?", (uid,)
            ).fetchone()
            if not password_matches(data.get("current_password", ""), row[0]):
                raise Problem(
                    400, "Enter your current password to update account details."
                )
            store.update_identity(uid, full_name, email)
            store.audit(user["username"], "profile_updated")
            return {"ok": True}
        if path == "/api/password":
            row = store.db.execute(
                "SELECT password FROM users WHERE id=?", (uid,)
            ).fetchone()
            if not password_matches(data.get("current_password", ""), row[0]):
                raise Problem(400, "Current password is incorrect.")
            store.reset_password(uid, data.get("password"), False)
            store.audit(user["username"], "password_changed")
            return {"ok": True, "_cookie": ""}
        if path.startswith("/api/admin/"):
            self.require_user(token, admin=True)
            if path == "/api/admin/mail":
                self.mailer.save(data)
                store.audit(user["username"], "email_settings_saved")
                return {"ok": True}
            if path == "/api/admin/mail/test":
                if not user["email"]:
                    raise Problem(400, "Add your email address in My account first.")
                if not self.mailer.config()["enabled"]:
                    raise Problem(400, "Save and enable email delivery first.")
                if not store.throttle_recovery("mail-test:" + uid, 3):
                    raise Problem(429, "Please wait before sending another test email.")
                if not self.enqueue_mail(
                    user["email"],
                    "Aether Studio email test",
                    "This is a test message from your Aether Studio host. Email delivery is working.",
                    "admin_test",
                ):
                    raise Problem(503, "The email queue is full. Try again shortly.")
                return {"ok": True}
            if path == "/api/admin/storage":
                result = self.storage.configure(data)
                store.audit(user["username"], "backup_policy_saved")
                return result
            if path == "/api/admin/backup":
                name = self.backup()
                store.audit(user["username"], "backup_created", name)
                return {"ok": True, "name": name, "warning": self.storage.read()["error"]}
            if path == "/api/admin/team":
                team_id = data.get("id") or secrets.token_hex(16)
                if data.get("action") == "delete":
                    store.db.execute("DELETE FROM teams WHERE id=?", (team_id,))
                else:
                    name, members, apps = (
                        data.get("name"),
                        data.get("members"),
                        data.get("apps"),
                    )
                    known_users = {u["id"] for u in store.users()}
                    if (
                        not isinstance(name, str)
                        or not 1 <= len(name.strip()) <= 80
                        or not isinstance(members, list)
                        or not isinstance(apps, list)
                        or any(
                            not isinstance(i, str) or i not in known_users
                            for i in members
                        )
                        or any(i not in self.packages or i == "ui" for i in apps)
                    ):
                        raise Problem(
                            400, "Choose a team name, valid members and applications."
                        )
                    try:
                        store.db.execute(
                            "INSERT INTO teams VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,members=excluded.members,apps=excluded.apps",
                            (
                                team_id,
                                name.strip(),
                                json.dumps(members),
                                json.dumps(apps),
                            ),
                        )
                    except sqlite3.IntegrityError:
                        store.db.rollback()
                        raise Problem(409, "That team name already exists.") from None
                store.audit(
                    user["username"],
                    "team_"
                    + ("deleted" if data.get("action") == "delete" else "saved"),
                    team_id,
                )
                return {"ok": True}
            if path == "/api/admin/access":
                if (
                    data.get("id") not in self.packages
                    or data.get("id") == "ui"
                    or type(data.get("restricted")) is not bool
                ):
                    raise Problem(400, "Invalid application access policy.")
                store.db.execute(
                    "UPDATE app_access SET restricted=? WHERE id=?",
                    (int(data["restricted"]), data["id"]),
                )
                store.audit(user["username"], "app_access_changed", data["id"])
                return {"ok": True}
            if path == "/api/admin/theme":
                base = data.get("base")
                apps = data.get("apps", {})
                if not isinstance(base, str) or not base.strip() or len(base) > 64:
                    raise Problem(400, "Choose a base theme id.")
                if not isinstance(apps, dict) or any(
                    key not in ("studio", *self.packages)
                    or not isinstance(value, str)
                    or len(value) > 64
                    for key, value in apps.items()
                ):
                    raise Problem(400, "Invalid per-application theme overrides.")
                store.db.execute(
                    "UPDATE settings SET value=? WHERE key='theme'",
                    (
                        json.dumps(
                            {
                                "base": base.strip(),
                                "apps": {
                                    key: value.strip()
                                    for key, value in apps.items()
                                    if value.strip()
                                },
                            }
                        ),
                    ),
                )
                store.audit(user["username"], "theme_changed", base.strip())
                return {"ok": True}
            if path == "/api/admin/service":
                if data.get("action") == "revoke":
                    store.db.execute(
                        "UPDATE services SET active=0,token='' WHERE id=?",
                        (data.get("id"),),
                    )
                    store.audit(
                        user["username"], "service_revoked", str(data.get("id"))
                    )
                    return {"ok": True}
                name, apps, days = data.get("name"), data.get("apps"), data.get("days")
                if (
                    not isinstance(name, str)
                    or not 1 <= len(name.strip()) <= 80
                    or not isinstance(apps, list)
                    or not apps
                    or any(i not in self.packages or i == "ui" for i in apps)
                    or type(days) is not int
                    or not 1 <= days <= 365
                ):
                    raise Problem(
                        400,
                        "Choose a name, application scopes and expiration of 1–365 days.",
                    )
                secret = "aether_sa_" + secrets.token_urlsafe(32)
                try:
                    store.db.execute(
                        "INSERT INTO services VALUES (?,?,?,?,?,1)",
                        (
                            secrets.token_hex(16),
                            name.strip(),
                            store.token_hash(secret),
                            json.dumps(apps),
                            time.time() + days * 86400,
                        ),
                    )
                except sqlite3.IntegrityError:
                    store.db.rollback()
                    raise Problem(
                        409, "That service account name already exists."
                    ) from None
                store.audit(user["username"], "service_created", name)
                return {"ok": True, "token": secret}
            if path == "/api/admin/users":
                full_name, email = identity(data.get("full_name"), data.get("email"))
                target = store.create_user(
                    data.get("username"),
                    data.get("password"),
                    data.get("role", "member"),
                    full_name=full_name,
                    email=email,
                )
                store.audit(user["username"], "user_created", target)
                return {"ok": True}
            if path == "/api/admin/user":
                target = store.db.execute(
                    "SELECT * FROM users WHERE id=?", (data.get("id"),)
                ).fetchone()
                if not target:
                    raise Problem(404, "User was not found.")
                action = data.get("action")
                if action == "identity":
                    full_name, email = identity(
                        data.get("full_name"), data.get("email")
                    )
                    store.update_identity(target["id"], full_name, email)
                elif action == "update":
                    role, active = data.get("role"), data.get("active")
                    if role not in ("admin", "member") or type(active) is not bool:
                        raise Problem(400, "Invalid role or account state.")
                    if target["id"] == uid and (role != "admin" or not active):
                        raise Problem(
                            409,
                            "You cannot disable or demote your own administrator account.",
                        )
                    count = store.db.execute(
                        "SELECT count(*) FROM users WHERE active=1 AND role='admin'"
                    ).fetchone()[0]
                    if (
                        target["role"] == "admin"
                        and target["active"]
                        and count <= 1
                        and (not active or role != "admin")
                    ):
                        raise Problem(409, "Keep at least one active administrator.")
                    store.db.execute(
                        "UPDATE users SET role=?,active=? WHERE id=?",
                        (role, int(active), target["id"]),
                    )
                    store.revoke(target["id"])
                elif action == "reset_password":
                    if target["id"] == uid:
                        raise Problem(
                            400, "Use your Account page to change your own password."
                        )
                    store.reset_password(target["id"], data.get("password"))
                elif action == "revoke_sessions":
                    store.revoke(target["id"])
                else:
                    raise Problem(400, "Unknown user action.")
                if action in ("update", "reset_password", "revoke_sessions"):
                    self.agents.cancel_user(target["id"])
                store.audit(user["username"], action, target["username"])
                return {"ok": True}
            if path == "/api/admin/apps":
                if (
                    data.get("id") not in self.packages
                    or type(data.get("enabled")) is not bool
                ):
                    raise Problem(400, "Invalid application setting.")
                store.db.execute(
                    "UPDATE applications SET enabled=? WHERE id=?",
                    (int(data["enabled"]), data["id"]),
                )
                store.audit(
                    user["username"],
                    "app_enabled" if data["enabled"] else "app_disabled",
                    data["id"],
                )
                return {"ok": True}
            if path == "/api/admin/settings":
                validate_settings(data)
                if (data["bind_address"], data["port"]) != (
                    self.running_settings["bind_address"],
                    self.running_settings["port"],
                ):
                    try:
                        with socket.socket() as probe:
                            probe.bind(
                                (
                                    data["bind_address"],
                                    data["port"]
                                    if data["port"] != self.running_settings["port"]
                                    else 0,
                                )
                            )
                    except OSError:
                        raise Problem(
                            409,
                            "The requested address or port is unavailable on this host.",
                        ) from None
                for key, value in data.items():
                    store.db.execute(
                        "UPDATE settings SET value=? WHERE key=?",
                        (json.dumps(value), key),
                    )
                store.audit(user["username"], "server_settings_saved")
                return {"ok": True, "restart_required": data != self.running_settings}
            if path == "/api/admin/restart":
                validate_settings(store.settings())
                store.audit(user["username"], "server_restart")
                self.restart_requested = True
                if self.server:
                    threading.Timer(0.5, self.server.shutdown).start()
                return {"ok": True, "url": store.settings()["public_url"]}
        app, _, route = path.lstrip("/").partition("/")
        self.require_app(app, user)
        root = self.root_for(uid)
        if route == "rpc":
            if data.get("method") == "shutdown":
                raise Problem(403, "Engine shutdown is managed by the host.")
            # A login owns its engine handles; users and application packages cannot collide.
            key = (store.token_hash(token), app)
            if key not in self.engines:
                live = {
                    r[0]
                    for r in store.db.execute(
                        "SELECT token FROM sessions WHERE expires>? UNION SELECT token FROM services WHERE expires>? AND active=1",
                        (time.time(), time.time()),
                    )
                }
                self.engines = {k: v for k, v in self.engines.items() if k[0] in live}
                self.engines[key] = Session(workspace_root=root)
            return handle_request(self.engines[key], data)
        if route == "files/save":
            if not isinstance(data.get("path"), str) or not isinstance(
                data.get("text"), str
            ):
                raise Problem(400, "A workspace path and text are required.")
            target = safe_path(root, data["path"])
            previous = (
                hashlib.sha256(target.read_bytes()).hexdigest()
                if target.is_file()
                else None
            )
            if data.get("expected_revision") != previous:
                raise Problem(409, "This file changed. Reopen it before saving.")
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(
                target.name + "." + secrets.token_hex(8) + ".tmp"
            )
            try:
                temporary.write_text(data["text"])
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
            return {
                "ok": True,
                "revision": hashlib.sha256(target.read_bytes()).hexdigest(),
            }
        raise Problem(404, "Unknown endpoint.")

    def require_app(self, app, user):
        if app not in self.packages:
            raise Problem(404, "Application not found.")
        if not self.app_allowed(app, user):
            raise Problem(403, "Your account does not have access to this application.")
        if not self.store.db.execute(
            "SELECT enabled FROM applications WHERE id=?", (app,)
        ).fetchone()[0]:
            raise Problem(403, "This application is disabled by an administrator.")


def make_handler(host):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(15)

        def log_message(self, *_args):
            pass  # Never log credentials, setup URLs, or tokens.

        def reply(self, status, data, mime="application/json", headers=None):
            body = json.dumps(data).encode() if isinstance(data, dict) else data
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def base_url(self):
            """The address this client actually reached us on.

            The Host header wins over the configured public_url on purpose: a
            Pi fetching the installer reached us at an address that is, by
            definition, routable from where that Pi sits. public_url defaults
            to a loopback address, which on a Pi would mean the Pi itself.
            The header only ever shapes the script handed back to the same
            requester, so it carries no cross-user effect.
            """
            authority = self.headers.get("Host", "")
            if authority:
                scheme = "https" if host.running_settings.get("tls_cert") else "http"
                return f"{scheme}://{authority}"
            return host.running_settings.get("public_url", "").rstrip("/")

        def map_provisioning(self, path):
            if path == "/api/map/ping":
                self.reply(200, {"ok": True, "app": "map"})
                return
            # The daemon and its setup wizard are separate modules so the
            # wizard can be tested without the daemon; both are fetched by
            # install.sh and both are served the same way.
            if path in ("/api/map/aether_player.py", "/api/map/aether_setup.py", "/api/map/aether_receiver.py"):
                self.reply(
                    200,
                    (project_path("map") / "player" / path.rsplit("/", 1)[1]).read_bytes(),
                    "text/x-python",
                )
                return
            source = project_path("map") / "player"
            if path == "/api/map/" + map_provisioning.BUNDLE_NAME:
                # Downloaded on a laptop and carried to a Pi that has no
                # network yet, so it embeds the modules rather than fetching
                # them, and leaves the host address for the setup wizard.
                self.reply(
                    200,
                    map_provisioning.bundled_installer(source),
                    "text/x-shellscript",
                    headers={
                        "Content-Disposition":
                            f'attachment; filename="{map_provisioning.BUNDLE_NAME}"'
                    },
                )
                return
            self.reply(
                200,
                map_provisioning.installer(source, self.base_url()),
                "text/x-shellscript",
            )

        def map_device_cast(self, write=False):
            token = self.headers.get("Authorization", "").removeprefix("Bearer ")
            try:
                data = None
                if write:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 70000:
                        raise Problem(413, "Invalid signalling size.")
                    data = json.loads(self.rfile.read(length))
                    if not isinstance(data, dict):
                        raise Problem(400, "Expected an object.")
                with host.lock:
                    device = host.store.device_for_token(token)
                    if device is None:
                        raise Problem(401, "Unknown device.")
                    result = host.map_cast.player(device, data)
                self.reply(200, result)
            except Problem as error:
                self.reply(error.status, {"error": str(error)})
            except (ValueError, UnicodeDecodeError):
                self.reply(400, {"error": "Invalid signalling request."})

        def map_device_show(self):
            """A claimed device asks what it should be projecting.

            Authenticated by the device token issued at claim time, so a
            projector never holds a person's session and can be revoked by
            forgetting the device.
            """
            token = self.headers.get("Authorization", "")
            token = token[len("Bearer ") :] if token.startswith("Bearer ") else ""
            with host.lock:
                device = host.store.device_for_token(token)
                if device is None:
                    self.reply(401, {"error": "Unknown device."})
                    return
                host.store.db.execute(
                    "UPDATE map_devices SET seen=? WHERE id=?",
                    (time.time(), device["id"]),
                )
                host.store.db.commit()
                if not device["document"]:
                    self.reply(200, {"device": device["id"], "show": None})
                    return
                # Authorization is re-read on every pull, not trusted from
                # assignment time: if the owner's access to the show is
                # withdrawn, the next pull withholds it and the projector
                # stops rather than serving what it cached at deploy.
                row = host.store.db.execute(
                    "SELECT id,name,revision,content FROM library"
                    " WHERE id=? AND app='map' AND trashed=0"
                    " AND (owner=? OR scope='workspace')",
                    (device["document"], device["owner"]),
                ).fetchone()
                if row is None:
                    self.reply(200, {"device": device["id"], "show": None})
                    return
                payload = {
                    "device": device["id"],
                    "show": {
                        "id": row["id"],
                        "name": row["name"],
                        "revision": row["revision"],
                        "layout_base64": base64.b64encode(row["content"]).decode(),
                    },
                }
            self.reply(200, payload)

        def bearer(self):
            value = self.headers.get("Authorization", "")
            return value[len("Bearer ") :] if value.startswith("Bearer ") else ""

        def map_user(self, allow_device=False):
            """Authenticate briefly under the lock, then stream without it —
            a multi-hundred-megabyte video must not serialize every other
            request for the duration of its transfer."""
            with host.lock:
                if allow_device:
                    device = host.store.device_for_token(self.bearer())
                    if device is not None:
                        return {"id": device["owner"], "role": "device"}
                _, token = self.context()
                return host.require_user(token)

        def map_project_bundle(self, name):
            """Everything a show is, in one archive: document, layout, assets
            and a wireframe of the mapping. The same route serves the wireframe
            on its own, so there is one generator rather than two that drift."""
            from core.host.map_project import build_bundle, wireframe_svg

            wireframe_only = name.endswith(".svg")
            try:
                user = self.map_user()
                document_id = name.removesuffix(".zip").removesuffix(".svg")
                with host.lock:
                    row = host.store.db.execute(
                        "SELECT id,owner,scope,name,content FROM library"
                        " WHERE id=? AND app='map' AND kind='file' AND trashed=0",
                        (document_id,),
                    ).fetchone()
                    if row is None:
                        raise Problem(404, "Show not found.")
                    if row["owner"] != user["id"] and row["scope"] != "workspace":
                        raise Problem(403, "That show belongs to someone else.")
                    document_name, content = row["name"], row["content"]
                if wireframe_only:
                    import json as _json

                    try:
                        show = _json.loads(content or b"{}")
                    except (ValueError, UnicodeDecodeError):
                        raise Problem(400, "This show could not be read.") from None
                    if not isinstance(show, dict):
                        raise Problem(400, "This show could not be read.")
                    body = wireframe_svg(
                        show, safe_folder_header(document_name)
                    ).encode()
                else:
                    body = build_bundle(
                        document_name,
                        content or b"{}",
                        host.store.directory / "map-media",
                    )
            except Problem as error:
                self.reply(error.status, {"error": error.message})
                return

            extension = "svg" if wireframe_only else "zip"
            self.reply(
                200,
                body,
                "image/svg+xml" if wireframe_only else "application/zip",
                {
                    "Content-Disposition":
                        f'attachment; filename="{safe_folder_header(document_name)}'
                        f'{"-wireframe" if wireframe_only else ""}.{extension}"'
                },
            )

        def map_app_bundle(self):
            """The built editor, so a device runs the show offline.

            Pulling this is also how a device updates: the same archive, newer
            bytes, no login on the projector and no card to re-image.
            """
            try:
                self.map_user(allow_device=True)
            except Problem as error:
                self.reply(error.status, {"error": error.message})
                return
            dist = project_path("map") / "dist"
            if not (dist / "index.html").is_file():
                self.reply(503, {"error": "Build Aether Map before deploying it."})
                return
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
                for item in sorted(dist.rglob("*")):
                    if item.is_file():
                        archive.write(item, item.relative_to(dist).as_posix())
            self.reply(200, buffer.getvalue(), "application/zip")

        def map_media_get(self, name):
            try:
                self.map_user(allow_device=True)
                target = media_target(host.store.directory, name)
                if not target.is_file():
                    raise Problem(404, "Media not found.")
            except Problem as error:
                self.reply(error.status, {"error": error.message})
                return

            size = target.stat().st_size
            mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            start, end = 0, size - 1
            partial = False
            # <video> cannot seek without Range, and Safari will not play at all
            # without a 206 on its first probe.
            header = self.headers.get("Range", "")
            if header.startswith("bytes="):
                first, _, last = header[len("bytes=") :].partition("-")
                try:
                    if first:
                        start = int(first)
                        end = int(last) if last else size - 1
                    elif last:
                        start = max(size - int(last), 0)
                    partial = True
                except ValueError:
                    partial = False
                if partial and (start >= size or start > end):
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
            end = min(end, size - 1)
            length = end - start + 1

            self.send_response(206 if partial else 200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("X-Content-Type-Options", "nosniff")
            if partial:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            with target.open("rb") as handle:
                handle.seek(start)
                remaining = length
                while remaining > 0:
                    block = handle.read(min(MEDIA_CHUNK, remaining))
                    if not block:
                        break
                    self.wfile.write(block)
                    remaining -= len(block)

        def do_DELETE(self):  # noqa: N802
            path = unquote(urlsplit(self.path).path)
            if not path.startswith("/api/map/media/"):
                self.reply(404, {"error": "Not found."})
                return
            try:
                self.map_user()
                name = path[len("/api/map/media/") :]
                target = media_target(host.store.directory, name)
                with host.lock:
                    if media_in_use(host, name):
                        raise Problem(
                            409,
                            "A saved show still uses this media. Remove it from the "
                            "show first.",
                        )
                    target.unlink(missing_ok=True)
            except Problem as error:
                self.reply(error.status, {"error": error.message})
                return
            self.reply(200, {"name": name, "deleted": True})

        def do_PUT(self):  # noqa: N802
            path = unquote(urlsplit(self.path).path)
            if not path.startswith("/api/map/media/"):
                self.reply(404, {"error": "Not found."})
                return
            try:
                self.map_user()
                target = media_target(
                    host.store.directory, path[len("/api/map/media/") :]
                )
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    raise Problem(400, "Invalid content length.") from None
                if not 0 < length <= MEDIA_MAX_BYTES:
                    raise Problem(
                        413,
                        f"Media must be between 1 byte and {MEDIA_MAX_BYTES // (1024 * 1024)} MB.",
                    )
            except Problem as error:
                self.reply(error.status, {"error": error.message})
                return

            # Write beside the target and rename, so an interrupted upload
            # never leaves a half-file that a show would try to project.
            staging = target.with_name(target.name + ".part")
            remaining = length
            try:
                with staging.open("wb") as handle:
                    while remaining > 0:
                        block = self.rfile.read(min(MEDIA_CHUNK, remaining))
                        if not block:
                            raise OSError("The upload ended early.")
                        handle.write(block)
                        remaining -= len(block)
                staging.replace(target)
            except OSError:
                staging.unlink(missing_ok=True)
                self.reply(400, {"error": "The upload did not complete."})
                return
            self.reply(200, {"name": target.name, "bytes": length})

        def map_announce(self):
            """Device heartbeat: bootstrap secret or existing bearer-token proof."""
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                raise Problem(400, "Invalid content length.") from None
            if not 0 < length <= 4096:
                raise Problem(413, "A device announcement is a small JSON object.")
            try:
                data = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeDecodeError):
                raise Problem(400, "Invalid JSON.") from None
            if not isinstance(data, dict):
                raise Problem(400, "Expected a JSON object.")
            with host.lock:
                # The only unauthenticated write in the system. A real device
                # announces every 15s — 60 per window — so this leaves room for
                # several behind one address while refusing a flood.
                if not host.store.throttle_recovery(
                    "map-announce:" + self.client_address[0], ANNOUNCE_LIMIT
                ):
                    raise Problem(429, "Too many device announcements. Try again later.")
                authorization = self.headers.get("Authorization", "")
                token = authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else ""
                self.reply(200, host.store.announce_device(data, token=token))

        def context(self):
            public = urlsplit(host.running_settings["public_url"])
            authority = self.headers.get("Host", "")
            parsed = urlsplit("//" + authority)
            if (
                parsed.hostname not in {"localhost", "127.0.0.1", public.hostname}
                or parsed.username
                or parsed.password
            ):
                raise Problem(403, "Unrecognized host name.")
            origin = f"{public.scheme}://{authority}"
            cookie = SimpleCookie()
            try:
                cookie.load(self.headers.get("Cookie", ""))
            except Exception:
                pass
            token = cookie["aether_session"].value if "aether_session" in cookie else ""
            authorization = self.headers.get("Authorization", "")
            if authorization.startswith("Bearer "):
                token = authorization[7:]
                if not token.startswith("aether_sa_"):
                    raise Problem(
                        401,
                        "Only service-account tokens support Bearer authentication.",
                    )
            return origin, token

        def setup_cookie(self):
            cookie = SimpleCookie()
            try:
                cookie.load(self.headers.get("Cookie", ""))
                return cookie["aether_setup"].value if "aether_setup" in cookie else ""
            except Exception:
                return ""

        def do_POST(self):  # noqa: N802
            # Header checks and the body read stay OUTSIDE host.lock: they
            # touch the network, and a client dribbling its body would hold
            # the lock and serialize every other user's writes. Only
            # dispatch, which mutates shared state, is mutually exclusive.
            try:
                if urlsplit(self.path).path == "/api/map/device/cast":
                    self.map_device_cast(write=True)
                    return
                if urlsplit(self.path).path == "/api/map/devices/announce":
                    self.map_announce()
                    return
                origin, token = self.context()
                if (
                    self.headers.get("Origin") != origin
                    and not self.headers.get("Authorization", "").startswith(
                        "Bearer aether_sa_"
                    )
                ) or self.headers.get_content_type() != "application/json":
                    raise Problem(403, "A same-origin JSON request is required.")
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    raise Problem(400, "Invalid content length.") from None
                limit_mb = (
                    9 if urlsplit(self.path).path.startswith("/api/library/") else 8
                )
                if not 0 < length <= limit_mb * 1024 * 1024:
                    raise Problem(
                        413, f"Request must be between 1 byte and {limit_mb} MB."
                    )
                try:
                    data = json.loads(self.rfile.read(length))
                except (ValueError, UnicodeDecodeError):
                    raise Problem(400, "Invalid JSON.") from None
                if not isinstance(data, dict):
                    raise Problem(400, "Expected a JSON object.")
                with host.lock:
                    result = host.dispatch(
                        urlsplit(self.path).path,
                        data,
                        token,
                        self.client_address[0],
                        self.setup_cookie(),
                    )
                headers = {}
                if "_setup_cookie" in result:
                    value = result.pop("_setup_cookie")
                    secure = "; Secure" if origin.startswith("https:") else ""
                    headers["Set-Cookie"] = (
                        f"aether_setup={value}; Path=/; HttpOnly; SameSite=Strict; Max-Age={3600 if value else 0}{secure}"
                    )
                if "_cookie" in result:
                    value = result.pop("_cookie")
                    secure = "; Secure" if origin.startswith("https:") else ""
                    headers["Set-Cookie"] = (
                        f"aether_session={value}; Path=/; HttpOnly; SameSite=Strict; Max-Age={43200 if value else 0}{secure}"
                    )
                self.reply(200, result, headers=headers)
            except Problem as error:
                # A refusal with structure behind it — a merge conflict names
                # both heads and what differs — hands that structure over, so
                # the client can offer a resolution instead of a dead end.
                body = {"error": error.message}
                if error.detail is not None:
                    body["detail"] = error.detail
                self.reply(error.status, body)
            except Exception:
                # The store is one shared connection, so a rollback must hold
                # the same lock dispatch does — otherwise it discards whatever
                # transaction another thread has in flight.
                with host.lock:
                    host.store.db.rollback()
                self.reply(
                    500,
                    {
                        "error": "The request failed. No credentials are included in host logs."
                    },
                )

        def drive_download(self):
            _, token = self.context()
            query = parse_qs(urlsplit(self.path).query)
            with host.lock:
                user = host.require_user(token)
                host.require_app("drive", user)
                row = host.drive.row(user["id"], query.get("id", [""])[0])
                if query.get("revision"):
                    try:
                        revision = int(query["revision"][0])
                    except ValueError:
                        raise Problem(400, "Choose a saved revision.") from None
                    saved = host.library.history.revision(row["id"], revision)
                    row = {**dict(row), "content": saved["content"], "name": saved["name"]}
                temporary_archive = row["kind"] == "folder"
                if temporary_archive:
                    from core.host.drive_download import archive, snapshot
                    archive_entries = snapshot(host.drive, user["id"], row)
                    blob = None
                else:
                    blob = host.drive.storage.blob(row)
                content = row["content"] or b""
                length = blob.stat().st_size if blob else len(content)
                name = row["name"] + (".zip" if temporary_archive else "")
            if temporary_archive:
                blob = archive(archive_entries)
                length = blob.stat().st_size
            try:
                start, end, status = 0, max(0, length - 1), 200
                range_header = self.headers.get("Range")
                if range_header:
                    match = re.fullmatch(r"bytes=(\d+)-(\d*)", range_header)
                    if not match:
                        raise Problem(416, "Unsupported byte range.")
                    start, end = int(match[1]), min(int(match[2]) if match[2] else end, end)
                    if start >= length or end < start:
                        raise Problem(416, "Byte range is outside this file.")
                    status = 206
                mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
                safe_preview = mime in ("image/png", "image/jpeg", "image/gif", "image/webp", "application/pdf", "video/mp4", "video/webm", "audio/mpeg", "audio/wav")
                self.send_response(status)
                self.send_header("Content-Type", mime if safe_preview else "application/octet-stream")
                self.send_header("Content-Disposition", ("inline" if safe_preview and query.get("preview") else "attachment") + "; filename*=UTF-8''" + quote(name))
                self.send_header("Content-Length", str(end-start+1 if length else 0))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Cache-Control", "private, no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                if status == 206:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{length}")
                self.end_headers()
                stream = blob.open("rb") if blob else io.BytesIO(content)
                with stream:
                    stream.seek(start)
                    remaining = end-start+1 if length else 0
                    while remaining:
                        chunk = stream.read(min(1024*1024, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                if temporary_archive:
                    blob.unlink(missing_ok=True)

        def do_GET(self):  # noqa: N802
            fast_path = unquote(urlsplit(self.path).path)
            if fast_path == "/api/drive/download":
                try:
                    self.drive_download()
                except Problem as error:
                    self.reply(error.status, {"error": error.message})
                return
            # Public suite assets stream without the host lock: they are hot,
            # auth-free, and must not queue behind API handlers.
            if fast_path in ("/suite/account.js", "/suite/account.css"):
                asset = REPO / "core/session" / fast_path.rsplit("/", 1)[-1]
                self.reply(
                    200,
                    asset.read_bytes(),
                    "text/javascript" if fast_path.endswith(".js") else "text/css",
                )
                return
            # Shared interface icons, so vanilla suite chrome inlines the same
            # artwork React gets from AetherIcon instead of copying geometry.
            if fast_path.startswith("/suite/icons/") and fast_path.endswith(".svg"):
                name = fast_path[len("/suite/icons/") : -len(".svg")]
                icon = REPO / "core/assets/icons" / (name + ".svg")
                if not SUITE_ICON_NAME.fullmatch(name) or not icon.is_file():
                    self.reply(404, {"error": "No such icon."})
                    return
                self.reply(200, icon.read_bytes(), "image/svg+xml")
                return
            browser_icon = icon_route(REPO / "core/assets/branding/apps", fast_path, host.packages)
            if browser_icon is not None:
                asset, redirect = browser_icon
                if asset is None or not asset.is_file():
                    self.reply(404, {"error": "Icon not found."})
                elif redirect:
                    self.reply(302, b"", headers={"Location": redirect})
                else:
                    self.reply(
                        200,
                        asset.read_bytes(),
                        "image/x-icon" if asset.suffix == ".ico" else "image/png",
                    )
                return
            # Raspberry Pi provisioning. Auth-free by necessity: a device being
            # imaged has no credentials yet. Every response is a repository
            # file, never user data, and the installer is stamped with the URL
            # the device actually reached us on.
            if fast_path in (
                "/api/map/ping",
                "/api/map/install.sh",
                "/api/map/aether_setup.py", "/api/map/aether_receiver.py",
                "/api/map/aether_player.py",
                "/api/map/" + map_provisioning.BUNDLE_NAME,
            ):
                self.map_provisioning(fast_path)
                return
            # Openly-licensed asset search, proxied.
            #
            # The browser cannot call Openverse itself: the same request that
            # succeeds from a server is answered 401 from a page. Proxying also
            # settles the question for the providers that come next — Pexels and
            # Pixabay both need an API key, and a key in a browser bundle is a
            # published key, so it has to be the host that holds it either way.
            #
            # Only the query reaches the upstream URL, so this cannot be pointed
            # at an arbitrary host.
            if fast_path == "/api/map/assets/search":
                self.map_user()
                query = parse_qs(urlsplit(self.path).query).get("q", [""])[0].strip()
                if not query:
                    self.reply(200, {"results": [], "result_count": 0, "page": 1, "page_count": 0})
                    return
                try:
                    page = max(1, min(50, int(parse_qs(urlsplit(self.path).query).get("page", ["1"])[0])))
                except ValueError:
                    page = 1
                upstream = "https://api.openverse.org/v1/images/?" + urlencode({
                    "q": query,
                    "page": page,
                    # 20 is the anonymous ceiling. Asking for more is answered
                    # 401, not 400, which reads as an auth problem and is not.
                    "page_size": 20,
                    "license_type": "all-cc",
                })
                request = UrlRequest(upstream, headers={
                    "Accept": "application/json",
                    "User-Agent": "AetherMap/1.0 (+https://github.com/aether-studio)",
                })
                try:
                    with urlopen(request, timeout=15) as response:
                        payload = json.loads(response.read().decode("utf-8"))
                except HTTPError as problem:
                    # Pass the upstream's own words through: Openverse explains
                    # its refusals in the body, and swallowing that turns a
                    # one-line fix into a hunt.
                    detail = ""
                    try:
                        detail = str(json.loads(problem.read().decode("utf-8")).get("detail", ""))[:200]
                    except Exception:  # noqa: BLE001 - a body we cannot read is not the error
                        detail = ""
                    self.reply(502, {"error": (
                        "Openverse is rate limiting searches. Wait a moment and try again."
                        if problem.code == 429 else
                        f"Openverse refused the search ({problem.code})."
                        + (f" {detail}" if detail else "")
                    )})
                    return
                except (URLError, TimeoutError, socket.timeout):
                    self.reply(504, {"error": "Could not reach Openverse. Check this machine's connection."})
                    return
                except (ValueError, json.JSONDecodeError):
                    self.reply(502, {"error": "Openverse returned something unreadable."})
                    return
                self.reply(200, payload)
                return
            if fast_path.startswith("/api/map/project/"):
                self.map_project_bundle(fast_path[len("/api/map/project/") :])
                return
            if fast_path == "/api/map/app.zip":
                self.map_app_bundle()
                return
            if fast_path == "/api/map/device/cast":
                self.map_device_cast()
                return
            if fast_path == "/api/map/device/show":
                self.map_device_show()
                return
            if fast_path.startswith("/api/map/media/"):
                self.map_media_get(fast_path[len("/api/map/media/") :])
                return
            static_response = None
            with host.lock:
                try:
                    _, token = self.context()
                    path = unquote(urlsplit(self.path).path)
                    if path == "/api/map/devices":
                        user = host.require_user(token)
                        self.reply(200, {"devices": host.store.map_devices(user["id"])})
                        return
                    if path == "/api/status":
                        user = host.store.user_for(token)
                        self.reply(
                            200,
                            {
                                "ready": host.store.ready(),
                                "name": host.store.settings()["name"],
                                "theme": host.store.settings().get(
                                    "theme", {"base": "aether-default", "apps": {}}
                                ),
                                "user": user,
                                "email_recovery_available": host.mailer.config()[
                                    "enabled"
                                ],
                                "installation": {
                                    "data_directory": str(host.store.directory.resolve()) if host.store.setup_authorized(self.setup_cookie()) else None,
                                    "host_ready": True,
                                    "setup_authorized": host.store.setup_authorized(
                                        self.setup_cookie()
                                    ),
                                    "storage_ready": os.access(
                                        host.store.directory, os.W_OK
                                    ),
                                    "packages": [
                                        {
                                            "id": key,
                                            "name": package[0],
                                            "description": package[1],
                                            "installed": (
                                                package[2] / "index.html"
                                            ).is_file(),
                                        }
                                        for key, package in host.packages.items()
                                    ],
                                }
                                if not host.store.ready()
                                else None,
                                "apps": host.apps(user)
                                if user and not user["must_change"]
                                else [
                                    app
                                    for app in host.apps({"role": "admin"})
                                    if app["id"] != "ui" and app["enabled"]
                                ]
                                if user is None and host.store.ready()
                                else [],
                            },
                        )
                        return
                    if path.startswith("/api/admin/backups/"):
                        user = host.require_user(token, admin=True)
                        target = safe_path(
                            host.store.directory / "backups", path.rsplit("/", 1)[-1]
                        )
                        if not target.is_file() or target.suffix != ".zip":
                            raise Problem(404, "Backup not found.")
                        self.reply(
                            200,
                            target.read_bytes(),
                            "application/zip",
                            {
                                "Content-Disposition": f'attachment; filename="{target.name}"'
                            },
                        )
                        return
                    if path == "/api/admin/maintenance":
                        host.require_user(token, admin=True)
                        from core.host.maintenance import diagnostics
                        self.reply(200, diagnostics(host))
                        return
                    if path == "/api/admin/state":
                        host.require_user(token, admin=True)
                        self.reply(
                            200,
                            {
                                "storage": host.storage.state(),
                                "users": host.store.users(),
                                "mail": host.mailer.public_config(),
                                "settings": host.store.settings(),
                                "running_settings": host.running_settings,
                                "restart_required": host.running_settings
                                != host.store.settings(),
                                "uptime_s": int(time.time() - host.started),
                                "teams": [
                                    {
                                        **dict(r),
                                        "members": json.loads(r["members"]),
                                        "apps": json.loads(r["apps"]),
                                    }
                                    for r in host.store.db.execute(
                                        "SELECT * FROM teams ORDER BY name"
                                    )
                                ],
                                "access": dict(
                                    host.store.db.execute(
                                        "SELECT id,restricted FROM app_access"
                                    )
                                ),
                                "services": [
                                    {**dict(r), "apps": json.loads(r["apps"])}
                                    for r in host.store.db.execute(
                                        "SELECT id,name,apps,expires,active FROM services ORDER BY name"
                                    )
                                ],
                                "backups": [
                                    {
                                        "name": p.name,
                                        "size": p.stat().st_size,
                                        "created": p.stat().st_mtime,
                                    }
                                    for p in sorted(
                                        (host.store.directory / "backups").glob(
                                            "*.zip"
                                        ),
                                        reverse=True,
                                    )
                                ],
                                "sessions": [
                                    dict(r)
                                    for r in host.store.db.execute(
                                        "SELECT u.username,count(*) AS count FROM sessions s JOIN users u ON u.id=s.user_id WHERE expires>? GROUP BY user_id",
                                        (time.time(),),
                                    )
                                ],
                                "audit": [
                                    dict(r)
                                    for r in host.store.db.execute(
                                        "SELECT * FROM audit ORDER BY id DESC LIMIT 100"
                                    )
                                ],
                            },
                        )
                        return
                    if path in ("/suite/account.js", "/suite/account.css"):
                        target = REPO / "core/session" / path.rsplit("/", 1)[-1]
                        self.reply(
                            200,
                            target.read_bytes(),
                            "text/javascript" if path.endswith(".js") else "text/css",
                        )
                        return
                    if (
                        path.endswith("/manifest.webmanifest")
                        or path == "/manifest.webmanifest"
                    ):
                        app = path.strip("/").split("/")[0]
                        name = (
                            host.packages[app][0]
                            if app in host.packages
                            else "Aether Studio"
                        )
                        start = f"/{app}/" if app in host.packages else "/"
                        icon = app if app in host.packages else "studio"
                        icon_url, icon_sizes = icon_metadata(REPO / "core/assets/branding/apps", icon)
                        self.reply(
                            200,
                            {
                                "id": start,
                                "name": name,
                                "short_name": name,
                                "start_url": start,
                                "scope": "/",
                                "display": "standalone",
                                "background_color": "#0e1013",
                                "theme_color": "#171a20",
                                "icons": [
                                    {
                                        "src": icon_url,
                                        "sizes": icon_sizes,
                                        "type": "image/png",
                                    }
                                ],
                            },
                            "application/manifest+json",
                        )
                        return
                    app, _, route = path.lstrip("/").partition("/")
                    if app in host.packages:
                        if path == f"/{app}":
                            query = urlsplit(self.path).query
                            self.reply(
                                302,
                                b"",
                                headers={
                                    "Location": f"/{app}/"
                                    + ("?" + query if query else "")
                                },
                            )
                            return
                        user = host.store.user_for(token)
                        if not user or user["must_change"]:
                            self.reply(
                                302,
                                b"",
                                headers={
                                    "Location": "/?next=" + quote(self.path, safe="")
                                },
                            )
                            return
                        host.require_app(app, user)
                        if not route and app not in LIBRARY_HOME_APPS:
                            self.reply(
                                302, b"", headers={"Location": f"/{app}/index.html"}
                            )
                            return
                        if route.startswith("workspace/"):
                            target = safe_path(
                                host.root_for(user["id"]), route[len("workspace/") :]
                            )
                            if not target.is_file():
                                raise Problem(404, "Workspace file not found.")
                            body = target.read_bytes()
                            self.reply(
                                200,
                                body,
                                "application/octet-stream",
                                {
                                    "X-Aether-Revision": hashlib.sha256(
                                        body
                                    ).hexdigest(),
                                    "Content-Disposition": "attachment",
                                },
                            )
                            return
                        else:
                            target = (
                                (REPO / "studio/dist/index.html")
                                if app in LIBRARY_HOME_APPS and not route
                                else safe_path(host.packages[app][2], route)
                            )
                    else:
                        target = safe_path(
                            REPO / "studio/dist", path.lstrip("/") or "index.html"
                        )
                    if not target.is_file():
                        raise Problem(
                            404,
                            "File not found. Build the application before enabling it.",
                        )
                    static_response = (target, app, route)
                except Problem as error:
                    self.reply(error.status, {"error": error.message})
                    return
                except Exception:
                    self.reply(500, {"error": "Unable to load this resource."})
                    return
            # App files stream OUTSIDE the host lock: multi-megabyte bundles
            # must not serialize every other request (200-user readiness).
            # Routing and auth above are unchanged.
            if static_response is None:
                return
            target, app, route = static_response
            try:
                body = target.read_bytes()
                if target.name == "index.html":
                    icon = app if app in host.packages else "studio"
                    icon_url, icon_sizes = icon_metadata(REPO / "core/assets/branding/apps", icon)
                    tab_url, tab_sizes, tab_type = favicon_metadata(REPO / "core/assets/branding/apps", icon)
                    body = without_icon_links(body)
                    metadata = f'<meta name="aether-app" content="{icon}"><link rel="manifest" href="manifest.webmanifest"><link rel="icon" type="{tab_type}" sizes="{tab_sizes}" href="{tab_url}"><link rel="apple-touch-icon" sizes="{icon_sizes}" href="{icon_url}"><meta name="theme-color" content="#171a20"></head>'
                    metadata = metadata.replace(
                        "</head>",
                        '<link rel="stylesheet" href="/suite/account.css"><script type="module" src="/suite/account.js"></script></head>',
                    )
                    if app in LIBRARY_HOME_APPS and not route:
                        # The library home is the Studio bundle; name it for the
                        # application whose library it is showing.
                        body = body.replace(
                            b"<title>Aether Studio</title>",
                            f"<title>{host.packages[app][0]}</title>".encode(),
                        )
                    body = body.replace(b"</head>", metadata.encode())
                self.reply(
                    200,
                    body,
                    mimetypes.guess_type(target)[0] or "application/octet-stream",
                    {"X-Aether-Revision": hashlib.sha256(body).hexdigest()},
                )
            except Exception:
                self.reply(500, {"error": "Unable to load this resource."})

    return Handler


def serve(directory):
    from core.host.installation import local_directory, server_lease

    directory = local_directory(directory)
    with server_lease(directory):
        _serve(directory)


def _serve(directory):
    previous = None
    while True:
        host = StudioHost(directory)
        settings = host.running_settings

        def bind(config):
            validate_settings(config)
            server = ThreadingHTTPServer(
                (config["bind_address"], config["port"]), make_handler(host)
            )
            server.daemon_threads = True
            try:
                if config["tls_cert"]:
                    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                    context.load_cert_chain(config["tls_cert"], config["tls_key"])
                    server.socket = context.wrap_socket(server.socket, server_side=True)
            except Exception:
                server.server_close()
                raise
            return server

        try:
            server = bind(settings)
        except (OSError, Problem):
            if previous is None:
                raise
            # Keep the previous reachable listener when applying settings fails.
            host.running_settings = previous
            settings = previous
            server = bind(previous)
            host.store.audit(
                "host", "network_apply_failed", "Previous connection restored"
            )
        host.server = server
        backup_stop, backup_thread = host.storage.start()
        try:
            server.serve_forever()
        finally:
            backup_stop.set()
            backup_thread.join()
            server.server_close()
        if not host.restart_requested:
            break
        previous = settings
