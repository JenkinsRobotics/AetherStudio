import hashlib
import json
import os
import plistlib
import shutil
import socket
import ssl
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import company_network as network


class CompanyNetworkTests(unittest.TestCase):
    def test_native_activation_preserves_services_and_rolls_back_failed_readiness(self):
        for healthy in (True, False):
            with self.subTest(healthy=healthy), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                agents = root / "Library/LaunchAgents"
                agents.mkdir(parents=True)
                binary = root / "native-host"
                binary.write_bytes(b"unchanged executable")
                source = root / "old.json"
                env = {"AETHER_NATIVE_FRONTENDS": "/same/frontends", "AETHER_NATIVE_PG": "same database",
                       "AETHER_NATIVE_INSTANCE": "fixture", "AETHER_NATIVE_PUBLIC_ORIGIN": "http://localhost:8780"}
                source.write_text(json.dumps({"schema": 1, "environment": env}))
                current = {"config": str(source), "binary": str(binary),
                           "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest()}
                marker = root / "marker.json"
                marker.write_text(json.dumps(current))
                candidate = root / "candidate"
                candidate.mkdir()
                (candidate / "previous-marker.json").write_text(json.dumps(current))
                changed = {**env, "AETHER_NATIVE_PUBLIC_ORIGIN": "https://aetherstudio.local:8780",
                           "AETHER_NATIVE_LISTEN": "0.0.0.0:8780", "AETHER_NATIVE_TLS_CERT": "/tls/server.pem"}
                (candidate / "installation.json").write_text(json.dumps({"schema": 1, "environment": changed}))
                (candidate / "discovery.json").write_text(json.dumps({"hostname": "aetherstudio.local",
                    "port": 8780, "interface": "en0", "native": True, "authority": "/tls/aether-ca.pem"}))
                server = agents / "com.aether.studio.native.server.plist"
                original = plistlib.dumps({"Label": "com.aether.studio.native.server", "KeepAlive": True,
                    "ProgramArguments": [str(binary), "serve", "--config", str(source)]})
                server.write_bytes(original)
                calls = []
                def command(args, calls=calls, **kwargs):
                    calls.append(args)
                    output = json.dumps({"documents": 10, "revisions": 100}) if args[1] == "verify-store" else ""
                    return subprocess.CompletedProcess(args, 0, stdout=output, stderr="")
                def get(url, healthy=healthy, changed=changed, **kwargs):
                    if not healthy:
                        raise network.urllib.error.URLError("readiness failed")
                    payload = {"identity_ready": True, "documents_ready": True} if url.endswith("/readyz") else {
                        "resource": changed["AETHER_NATIVE_PUBLIC_ORIGIN"] + "/mcp"}
                    response = MagicMock()
                    response.__enter__.return_value.read.return_value = json.dumps(payload)
                    return response
                with patch.object(Path, "home", return_value=root), \
                     patch.object(subprocess, "run", side_effect=command), \
                     patch.object(network, "interface_address", return_value="10.25.0.243"), \
                     patch.object(socket, "getaddrinfo", return_value=[(0, 0, 0, "", ("10.25.0.243", 8780))]), \
                     patch.object(ssl, "create_default_context") as tls, \
                     patch.object(network.urllib.request, "urlopen", side_effect=get), \
                     patch.object(network.time, "sleep"):
                    if healthy:
                        report = network.activate(marker, candidate)
                        self.assertTrue(report["apps_and_workers_preserved"])
                        self.assertEqual(json.loads(marker.read_text())["origin"], changed["AETHER_NATIVE_PUBLIC_ORIGIN"])
                        self.assertEqual(plistlib.loads(server.read_bytes())["ProgramArguments"][-1], str(candidate / "installation.json"))
                    else:
                        with self.assertRaisesRegex(RuntimeError, "did not become ready"):
                            network.activate(marker, candidate)
                        self.assertEqual(json.loads(marker.read_text()), current)
                        self.assertEqual(server.read_bytes(), original)
                    tls.assert_called_once_with(cafile="/tls/aether-ca.pem")
                self.assertFalse((agents / "com.aether.studio.native.discovery.plist").exists())
                self.assertFalse(any("com.aether.studio.native.discovery" in str(args) for args in calls))
                self.assertEqual(json.loads(source.read_text())["environment"], env)

    def test_reuses_native_authority_for_discovery_and_pi_installers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            os.chmod(root, 0o700)
            tls = root / "tls"
            tls.mkdir(mode=0o700)
            ca, ca_key = tls / "aether-ca.pem", tls / "aether-ca.key"
            cert, key = tls / "server.pem", tls / "server.key"
            openssl = shutil.which("openssl")
            def run(*args):
                subprocess.run([openssl, *map(str, args)], check=True, capture_output=True)
            run("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                "-noenc", "-days", "1", "-subj", "/CN=Test Aether CA", "-keyout", ca_key,
                "-out", ca, "-addext", "basicConstraints=critical,CA:TRUE")
            run("req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                "-noenc", "-subj", "/CN=aetherstudio.local", "-keyout", key, "-out", tls / "server.csr")
            (tls / "server.ext").write_text("subjectAltName=DNS:aetherstudio.local\nextendedKeyUsage=serverAuth\n")
            run("x509", "-req", "-in", tls / "server.csr", "-CA", ca, "-CAkey", ca_key,
                "-CAcreateserial", "-days", "1", "-extfile", tls / "server.ext", "-out", cert)
            os.chmod(key, 0o600)
            config = {"schema": 1, "environment": {
                "AETHER_NATIVE_INSTANCE": "fixture", "AETHER_NATIVE_TLS_ROOT": str(tls),
                "AETHER_NATIVE_FRONTENDS": "/unchanged/frontends.json",
                "AETHER_NATIVE_APP_UPDATES": "/unchanged/releases",
                "AETHER_NATIVE_PG": "private database",
            }}
            source = root / "current.json"
            source.write_text(json.dumps(config)); os.chmod(source, 0o600)
            marker = root / "marker.json"
            marker.write_text(json.dumps({"config": str(source)}))
            before = {p.name: p.read_bytes() for p in tls.iterdir()}
            with patch.object(network, "interface_address", return_value="10.25.0.243"), \
                 patch.object(socket, "getaddrinfo", side_effect=socket.gaierror):
                report = network.stage(marker, root / "candidate", "aetherstudio.local", "en0", 8780,
                                       openssl, certificate=cert, private_key=key, authority=ca,
                                       native_discovery=True)
                with self.assertRaises(subprocess.CalledProcessError):
                    network.stage(marker, root / "wrong-name", "wrong.local", "en0", 8780,
                                  openssl, certificate=cert, private_key=key, authority=ca)
                os.chmod(key, 0o644)
                with self.assertRaisesRegex(ValueError, "owner-only"):
                    network.stage(marker, root / "exposed-key", "aetherstudio.local", "en0", 8780,
                                  openssl, certificate=cert, private_key=key, authority=ca)
            self.assertEqual(before, {p.name: p.read_bytes() for p in tls.iterdir()})
            candidate = root / "candidate"
            self.assertFalse(report["activated"])
            self.assertEqual((candidate / "workstation/Aether-Studio.crt").read_bytes(), ca.read_bytes())
            self.assertEqual((candidate / "workstation/Aether-Studio-server.crt").read_bytes(), cert.read_bytes())
            instructions = (candidate / "workstation/CONNECT.txt").read_text()
            self.assertIn("-r trustAsRoot -p ssl", instructions)
            self.assertNotIn("-s aetherstudio.local", instructions)
            discovery = json.loads((candidate / "discovery.json").read_text())
            self.assertTrue(discovery["native"])
            self.assertEqual(discovery["authority"], str(ca))
            changed = json.loads((candidate / "installation.json").read_text())["environment"]
            for name, value in config["environment"].items():
                self.assertEqual(changed[name], value)
            self.assertEqual(changed["AETHER_NATIVE_TLS_CERT"], str(cert))
            self.assertEqual(changed["AETHER_NATIVE_LISTEN"], "0.0.0.0:8780")
            self.assertFalse((root / "wrong-name").exists())
            self.assertFalse((root / "exposed-key").exists())

    def test_lan_discovery_refuses_other_networks_and_injected_names(self):
        for value in ["127.0.0.1", "169.254.1.2", "8.8.8.8", "0.0.0.0", "::1", "bad"]:
            self.assertIsNone(network.private_ipv4(value))
        for value in ["10.25.0.243", "172.16.1.2", "192.168.10.3"]:
            self.assertEqual(network.private_ipv4(value), value)
        for name in ["https://aether.local", "-aether.local", "aether.local/", "a.local\n", "a.example.com"]:
            with self.assertRaises(ValueError):
                network.validate(name, "en0", 8780)
        config = {"hostname": "aether-studio.local", "interface": "en0", "port": 8780}
        self.assertEqual(network.command(config, "10.25.0.243")[-3:],
                         ["aether-studio.local", "10.25.0.243", "path=/"])
        with self.assertRaises(ValueError):
            network.command(config, "8.8.8.8")

    def test_stage_retains_app_data_and_produces_only_public_client_material(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            os.chmod(root, 0o700)
            source = root / "existing.json"
            environment = {
                "AETHER_NATIVE_PG": "host=/private/socket dbname=company user=operator",
                "AETHER_NATIVE_TENANT": "test",
                "AETHER_NATIVE_OBJECTS": "/private/existing-objects",
                "AETHER_NATIVE_FRONTENDS": "/private/existing-frontends.json",
                "AETHER_NATIVE_LISTEN": "127.0.0.1:8780",
                "AETHER_NATIVE_PUBLIC_ORIGIN": "http://localhost:8780",
            }
            source.write_text(json.dumps({"schema": 1, "environment": environment}))
            os.chmod(source, 0o600)
            marker = root / "marker.json"
            marker.write_text(json.dumps({"config": str(source), "binary": "/same/binary"}))
            destination = root / "candidate"
            with patch.object(network, "interface_address", return_value="10.25.0.243"), \
                 patch.object(socket, "getaddrinfo", side_effect=socket.gaierror):
                report = network.stage(marker, destination, "aether-studio.local", "en0", 8780,
                                       shutil.which("openssl"))
            self.assertFalse(report["activated"])
            changed = json.loads((destination / "installation.json").read_text())["environment"]
            for name in ["PG", "TENANT", "OBJECTS", "FRONTENDS"]:
                self.assertEqual(changed["AETHER_NATIVE_" + name], environment["AETHER_NATIVE_" + name])
            self.assertEqual(changed["AETHER_NATIVE_PUBLIC_ORIGIN"], "https://aether-studio.local:8780")
            self.assertEqual(json.loads(source.read_text())["environment"], environment)
            for name in ["installation.json", "tls/aether-studio.key"]:
                self.assertEqual((destination / name).stat().st_mode & 0o077, 0)
            public_files = sorted(p.name for p in (destination / "workstation").iterdir())
            self.assertEqual(public_files, ["Aether-Studio.crt", "CONNECT.txt"])
            cert = destination / "workstation/Aether-Studio.crt"
            text = subprocess.check_output([shutil.which("openssl"), "x509", "-in", str(cert),
                                            "-text", "-noout"], text=True)
            self.assertIn("CA:FALSE", text)
            self.assertIn("DNS:aether-studio.local", text)
            ssl.create_default_context(cafile=str(cert))
            spec = plistlib.loads((destination / "discovery.plist").read_bytes())
            self.assertTrue(spec["RunAtLoad"])
            self.assertNotIn("8780", spec["ProgramArguments"])

    def test_existing_name_is_not_hijacked(self):
        with (
            patch.object(network, "interface_address", return_value="10.25.0.243"),
            patch.object(socket, "getaddrinfo", return_value=[object()]),
            self.assertRaisesRegex(ValueError, "already resolves"),
        ):
            network.stage(Path("unused"), Path("unused"), "aether-studio.local", "en0", 8780,
                          shutil.which("openssl"))

    def test_activation_refuses_untrusted_certificate_without_changing_service(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            environment = {"AETHER_NATIVE_PG": "same database", "AETHER_NATIVE_TLS_CERT": "/public/cert"}
            source = root / "source.json"
            source.write_text(json.dumps({"environment": environment}))
            marker = root / "marker.json"
            marker.write_text(json.dumps({"config": str(source)}))
            (root / "previous-marker.json").write_bytes(marker.read_bytes())
            (root / "installation.json").write_bytes(source.read_bytes())
            (root / "discovery.json").write_text(json.dumps({"hostname": "aether-studio.local"}))
            with (
                patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1)) as run,
                self.assertRaisesRegex(ValueError, "Approve the server certificate"),
            ):
                network.activate(marker, root)
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0][:2], ["/usr/bin/security", "verify-cert"])
            self.assertEqual(json.loads(marker.read_text()), {"config": str(source)})
            (root / "previous-marker.json").write_text("{}")
            with (
                patch.object(subprocess, "run") as run,
                self.assertRaisesRegex(ValueError, "Another installation changed"),
            ):
                network.activate(marker, root)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
