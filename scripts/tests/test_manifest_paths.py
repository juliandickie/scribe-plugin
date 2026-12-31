"""
The three paths in the plugin manifest must resolve on Windows, where HOME is not set.

Claude Code passes `${HOME}` through as literal text when HOME does not exist, so the server
looked for a folder named "${HOME}" (issue 5). A leading "~" needs no variable from Claude Code,
because the server expands it itself, from USERPROFILE on Windows.

These tests call the pinned server's own path functions. The Windows ones swap in Python's
Windows path rules (ntpath), so they prove the rules and not a real Windows machine.
"""

import json
import ntpath
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from auth.client_secrets import get_client_secrets_path
from auth.google_auth import get_default_credentials_dir
from core.utils import _get_allowed_file_dirs

MANIFEST = Path(__file__).resolve().parents[2] / ".claude-plugin" / "plugin.json"
ENV = json.loads(MANIFEST.read_text(encoding="utf-8"))["mcpServers"]["scribe"]["env"]


class ManifestPaths(unittest.TestCase):
    def test_no_path_depends_on_a_variable(self):
        for name, value in ENV.items():
            self.assertIsNone(re.search(r"\$|%", value), f"{name} is {value}")

    def test_windows_without_home(self):
        environ = {**ENV, "USERPROFILE": r"C:\Users\Someone"}
        with mock.patch.dict(os.environ, environ, clear=True), \
                mock.patch("os.path.expanduser", ntpath.expanduser):
            client = ntpath.normpath(get_client_secrets_path())
            credentials = ntpath.normpath(get_default_credentials_dir())
        self.assertEqual(client, r"C:\Users\Someone\.workspace-mcp\oauth_client.json")
        self.assertEqual(credentials, r"C:\Users\Someone\.workspace-mcp\credentials")

    def test_windows_attachments_is_one_folder_under_home(self):
        # The server splits this value on ";" on Windows, then calls Path.expanduser on each part.
        self.assertEqual(ENV["ALLOWED_FILE_DIRS"].split(ntpath.pathsep), ["~/.workspace-mcp/attachments"])

    def test_this_machine_without_home(self):
        environ = {k: v for k, v in os.environ.items() if k != "HOME"} | ENV
        with mock.patch.dict(os.environ, environ, clear=True):
            home = Path.home()
            self.assertEqual(Path(get_client_secrets_path()), home / ".workspace-mcp" / "oauth_client.json")
            self.assertEqual(Path(get_default_credentials_dir()), home / ".workspace-mcp" / "credentials")
            allowed = _get_allowed_file_dirs()
        # The attachments folder is always allowed, so a wrong value shows up as an extra entry.
        self.assertEqual([d for d in allowed if "$" in str(d)], [])


if __name__ == "__main__":
    unittest.main()
