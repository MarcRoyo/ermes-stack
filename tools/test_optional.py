import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import optional as op


class OptionalTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state = Path(folder.name) / "headless-window.json"
        self.env = {"ERMES_DATA_ROOT": folder.name}
        for name in ("running", "semantic_idle", "containers", "compose", "read", "wait_ready"):
            mocked = patch.object(op, name)
            setattr(self, name, mocked.start())
            self.addCleanup(mocked.stop)
        self.containers.side_effect = lambda _, names: {s: "id-" + s for s in names}
        self.running.return_value = set(op.UI + op.SEMANTIC) | {"backend", "llama-server"}

    def test_roundtrip(self):
        op.prepare(self.env, self.state)
        self.assertEqual([c.args[2:] for c in self.compose.call_args_list],
                         [("docs", "frontend"), ("--timeout", "120", "standalone"), op.STORAGE])
        with self.assertRaises(RuntimeError):
            op.prepare(self.env, self.state)
        op.restore(self.env, self.state)
        self.assertEqual([c.args[3:] for c in self.read.call_args_list],
                         [("id-etcd", "id-minio"), ("id-standalone",), ("id-docs", "id-frontend")])
        self.assertFalse(self.state.exists())

    def test_busy_or_unverified_preserves_semantics(self):
        self.semantic_idle.return_value = False
        self.running.return_value.remove("docs")
        op.prepare(self.env, self.state)
        self.compose.assert_called_once_with(self.env, "stop", "frontend")
        self.assertEqual(json.loads(self.state.read_text()), {"frontend": "id-frontend"})

    def test_partial_failure_is_recoverable(self):
        self.running.return_value = {"backend", "minio"}
        self.compose.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            op.prepare(self.env, self.state)
        self.assertTrue(self.state.exists())
        op.restore(self.env, self.state)
        self.read.assert_called_once_with(self.env, "docker", "start", "id-minio")

    def test_replacement_is_never_started(self):
        self.state.write_text('{"frontend":"old-id"}')
        with self.assertRaises(RuntimeError):
            op.restore(self.env, self.state)
        self.read.assert_not_called()
        self.assertTrue(self.state.exists())

    def test_storage_health_before_milvus(self):
        with patch.object(op, "build_environment", return_value=self.env):
            op.main("up")
        first, second = self.compose.call_args_list
        self.assertEqual(first.args[-2:], op.STORAGE)
        self.assertEqual(second.args[-1], "standalone")
        for call in (first, second):
            for flag in ("--wait", "--no-build", "--no-recreate", "--no-deps", "--pull", "never"):
                self.assertIn(flag, call.args)


class ProfileTests(unittest.TestCase):
    def test_optional_dependencies_and_fixed_model_arguments(self):
        env = op.build_environment(op.load_config())
        def services(*profiles):
            return json.loads(op.read(env, "docker", "compose", *profiles,
                                      "config", "--format", "json"))["services"]
        normal = services()
        optional = services("--profile", "semantic-tools")
        self.assertEqual(set(optional) - set(normal), set(op.SEMANTIC))
        self.assertFalse(set(normal).intersection(op.SEMANTIC))
        self.assertEqual(normal["llama-server"], optional["llama-server"])
        for service in normal.values():
            self.assertFalse(set(service.get("depends_on", {})).intersection(op.SEMANTIC))
        for service in op.STORAGE:
            self.assertEqual(optional["standalone"]["depends_on"][service]["condition"], "service_healthy")

    def test_idle_check_fails_closed(self):
        with patch.object(op, "read") as read:
            read.return_value = "sl local_address rem_address st\n0: 00000000:4C4A 00000000:0000 01"
            self.assertFalse(op.semantic_idle({}))
            read.return_value = "sl local_address rem_address st\n0: 00000000:4C4A 00000000:0000 0A"
            self.assertTrue(op.semantic_idle({}))
            read.side_effect = RuntimeError()
            self.assertFalse(op.semantic_idle({}))
