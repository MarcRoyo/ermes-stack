import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.compose import init_data


class BackupConfigTests(unittest.TestCase):
    def test_private_secret_and_scoped_directory(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, ERMES_BACKUP_DIRECTORY=""):
            root = Path(tmp) / "data"
            env = dict(ERMES_DATA_ROOT=str(root), DOCKER_VOLUME_DIRECTORY=tmp)
            init_data({"env": env})
            self.assertTrue((root / "backups").is_dir())
            token = root / "auth/backups"
            first = token.read_bytes()
            self.assertGreater(len(first), 32)
            self.assertEqual(token.stat().st_mode & 0o777, 0o600)
            external = Path(tmp) / "external"
            env["ERMES_BACKUP_DIRECTORY"] = str(external)
            init_data({"env": env})
            self.assertTrue(external.is_dir())
            self.assertEqual(token.read_bytes(), first)
            env["ERMES_BACKUP_DIRECTORY"] = str(root / "financial-agent/data")
            with self.assertRaises(RuntimeError):
                init_data({"env": env})
