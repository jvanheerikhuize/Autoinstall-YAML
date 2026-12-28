"""Run the enable-wifi helper from Autoinstall-server.yaml against stubbed system commands."""

import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
NETPLAN_FILE = "/etc/netplan/60-wifi.yaml"


def helper_source():
    data = yaml.safe_load((ROOT / "Autoinstall-server.yaml").read_text())
    marker = "cat >/usr/local/sbin/enable-wifi <<\\EOF\n"
    (command,) = [c for c in data["autoinstall"]["late-commands"] if marker in c]
    return command.split(marker)[1].split("\nEOF\n")[0] + "\n"


class EnableWifi(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        self.netplan_file = self.dir / "60-wifi.yaml"
        self.argv_log = self.dir / "python-argv"
        for name in ("modprobe", "rfkill", "iw", "netplan", "sleep"):
            self.stub(name, "exit 0")
        self.stub("python3", f'echo "$@" >"{self.argv_log}"\nexec "{sys.executable}" "$@"')

    def stub(self, name, body):
        path = self.dir / name
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)

    def run_helper(self, *args, interface="wlp2s0", stdin="", source=None):
        self.stub("ip", f'echo "1: lo: <LOOPBACK>"\necho "2: {interface}: <BROADCAST>"')
        # The test is not root and must not write to /etc.
        script = (source or helper_source()).replace('"$EUID" -eq 0', "0 -eq 0")
        script = script.replace(NETPLAN_FILE, str(self.netplan_file))
        return subprocess.run(
            ["bash", "-c", script, "enable-wifi", *args],
            input=stdin,
            text=True,
            capture_output=True,
            env={**os.environ, "PATH": f"{self.dir}:{os.environ['PATH']}"},
            preexec_fn=lambda: os.umask(0o022),
        )

    def test_no_wifi_interface_is_reported(self):
        result = self.run_helper("home", "secret-pw", interface="enp1s0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No wl* Wi-Fi interface found", result.stderr)
        self.assertIn("wl driver", result.stderr)

    def assert_configured(self, result, password):
        self.assertEqual(result.returncode, 0, result.stderr)
        config = yaml.safe_load(self.netplan_file.read_text())
        access_points = config["network"]["wifis"]["wlp2s0"]["access-points"]
        self.assertEqual(access_points, {"home": {"password": password}})
        self.assertNotIn(password, self.argv_log.read_text())

    def test_password_argument(self):
        self.assert_configured(self.run_helper("home", "secret-pw"), "secret-pw")

    def test_password_prompt(self):
        password = ' spaced \\ "quoted" pw '
        self.assert_configured(self.run_helper("home", stdin=password + "\n"), password)

    def test_file_is_private_from_creation(self):
        # Without the later chmod, the mode is the one the file was created with.
        source = helper_source().replace("os.chmod(p, 0o600)\n", "")
        result = self.run_helper("home", "secret-pw", source=source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stat.S_IMODE(self.netplan_file.stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
