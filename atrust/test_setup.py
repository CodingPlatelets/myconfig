import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import setup


class InstallerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = patch.dict(os.environ, HOME=temp.name)
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(os.umask, os.umask(0o077))
        self.cert = self.home / "sample cert.crt"
        self.key = self.home / "sample.key"
        subprocess.run(["openssl", "req", "-x509", "-nodes", "-newkey", "rsa:2048",
                        "-subj", "/CN=proxy.example.org", "-days", "1",
                        "-keyout", str(self.key), "-out", str(self.cert)],
                       check=True, stderr=subprocess.DEVNULL)
        self.config = self.home / ".ssh/config"
        self.config.parent.mkdir()
        self.original = b"ServerAliveCountMax 8\nHost old\n    User previous\n"
        self.config.write_bytes(self.original)

    def run_setup(self, alias="", cert=None):
        answers = ["alice", "192.0.2.8", "", "proxy.example.org", "54443",
                   "example", str(cert or self.cert), alias]
        with patch("sys.stdin.isatty", return_value=True), patch(
                "builtins.input", side_effect=answers), patch(
                "getpass.getpass", return_value="dummy: /$'!"):
            setup.install()

    def effective(self, host):
        return subprocess.check_output(
            ["ssh", "-G", "-T", "-F", str(self.config), host])

    def test_defaults_private_files_and_old_host(self):
        before = self.effective("old")
        self.run_setup()
        self.assertEqual(before, self.effective("old"))
        self.assertTrue(self.config.read_bytes().endswith(self.original))
        self.assertNotIn("dummy", self.config.read_text())
        self.assertIn(b"proxycommand python3", self.effective("192.0.2.8"))
        profile, = (self.config.parent / "atrust-proxy").iterdir()
        self.assertEqual((profile / "server.crt").read_bytes(), self.cert.read_bytes())
        self.assertEqual(json.loads((profile / "proxy.json").read_text())["password"], "dummy: /$'!")
        for path in [self.config, *profile.iterdir()]:
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(profile.stat().st_mode & 0o777, 0o700)

    def test_alias_conflict(self):
        self.run_setup("gpu")
        saved = self.config.read_bytes()
        with self.assertRaises(ValueError):
            self.run_setup("GPU")
        self.assertEqual(self.config.read_bytes(), saved)
        self.assertIn(b"hostname 192.0.2.8", self.effective("gpu"))

    def test_reject_private_key_and_invalid_alias(self):
        with self.assertRaises(ValueError):
            self.run_setup(cert=self.key)
        with self.assertRaises(ValueError):
            self.run_setup("bad *")
        self.assertEqual(self.config.read_bytes(), self.original)
