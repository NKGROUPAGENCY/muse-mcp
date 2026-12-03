import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import cli  # noqa: E402
from muse import AuthError  # noqa: E402


class MissingCookiesTests(unittest.TestCase):
    def test_connect_without_a_cookies_file_gives_an_actionable_auth_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cookies.txt")
            with self.assertRaises(AuthError) as ctx:
                cli.connect({"cookies_file": path})
        self.assertIn("auth export", str(ctx.exception))
        self.assertIn(path, str(ctx.exception))

    def test_connect_with_an_empty_cookies_file_is_an_auth_error_not_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cookies.txt")
            open(path, "w").close()
            with self.assertRaises(AuthError):
                cli.connect({"cookies_file": path})

    def test_doctor_without_cookies_exits_2_with_a_message_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, MUSE_CONFIG_DIR=tmp)
            res = subprocess.run([sys.executable, "-m", "muse_mcp.cli", "doctor"], cwd=ROOT, env=env,
                                 capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 2)
        self.assertIn("auth error", res.stderr)
        self.assertNotIn("Traceback", res.stderr)


if __name__ == "__main__":
    unittest.main()
