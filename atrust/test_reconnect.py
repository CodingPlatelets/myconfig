import subprocess
import unittest
from unittest.mock import patch

import reconnect as r


class RecoveryTests(unittest.TestCase):
    def test_only_starts_stopped_container(self):
        with patch.object(r, "remote", side_effect=["running", "exited", "", "running"]) as run:
            r.containers("gw", ("app", "tls"), True)
            starts = [c.args for c in run.call_args_list if c.args[2] == "start"]
            self.assertEqual(starts, [("gw", "docker", "start", "tls")])

    def test_check_never_starts(self):
        with patch.object(r, "remote", return_value="exited") as run:
            with self.assertRaises(ValueError):
                r.containers("gw", ("app", "tls"), False)
            self.assertEqual(run.call_count, 1)

    def test_ports(self):
        data = "5901/tcp -> 127.0.0.1:15901\n54631/tcp -> 127.0.0.1:54631\n"
        with patch.object(r, "remote", return_value=data) as run:
            self.assertEqual(r.ports("gw", "app"), [15901, 54631])
            run.return_value = data.replace("127.0.0.1", "0.0.0.0")
            with self.assertRaises(ValueError):
                r.ports("gw", "app")

    def test_login_url(self):
        self.assertEqual(r.login_url("https://login.example.org/cas?a=1"), "login.example.org")
        for url in ["file:///etc/hosts", "http://example.org", "https://ok@bad.example",
                    "https://example.org/\n", "https://bad.example\\@example.org"]:
            with self.assertRaises(ValueError):
                r.login_url(url)

    def test_compose_discovery(self):
        with patch.object(r, "remote", side_effect=["vpn-atrust-1", "vpn-tls-1"]):
            self.assertEqual(r.discover("gw", "vpn"), ("vpn-atrust-1", "vpn-tls-1"))

    @patch.object(r, "discover", return_value=("app", "tls"))
    @patch.object(r, "containers")
    @patch.object(r, "ports", return_value=(15901, 54631))
    @patch.object(r, "tunnel")
    @patch.object(r, "remote", side_effect=["100\nhttps://old.example/", "100\nhttps://old.example/",
                                           "200\nhttps://new.example/"])
    @patch("builtins.input", side_effect=["", "", "", "v"])
    @patch("sys.argv", ["reconnect.py"])
    def test_only_new_link(self, *mocks):
        with patch.object(subprocess, "run") as run:
            r.main()
            self.assertEqual(run.call_count, 3)
            self.assertEqual(run.call_args_list[1].args[0][-1], "https://new.example/")
            self.assertEqual(run.call_args_list[2].args[0][0], "ssh")
