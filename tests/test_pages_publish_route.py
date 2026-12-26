import importlib.util
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "scripts/pages_publish_route.py"
spec = importlib.util.spec_from_file_location("pages_publish_route", path)
route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(route)


class PagesRouteTests(unittest.TestCase):
    def test_workflow_source(self):
        self.assertEqual(route.publishing_mode({"build_type": "workflow"}), "workflow")

    def test_legacy_source(self):
        self.assertEqual(route.publishing_mode({"build_type": "legacy", "source": {"branch": "main", "path": "/"}}), "legacy")

    def test_reject_wrong_source(self):
        with self.assertRaises(ValueError):
            route.publishing_mode({"build_type": "legacy", "source": {"branch": "main", "path": "/docs"}})

    def test_reject_unknown_source(self):
        with self.assertRaises(ValueError):
            route.publishing_mode({"build_type": "unknown"})

    def test_skip_current_build(self):
        for status in ("built", "building", "queued"):
            self.assertFalse(route.branch_build_needed({"status": status, "commit": "a"}, "a"))

    def test_request_new_or_failed_build(self):
        self.assertTrue(route.branch_build_needed({"status": "built", "commit": "a"}, "b"))
        self.assertTrue(route.branch_build_needed({"status": "errored", "commit": "a"}, "a"))

    def test_unknown_build_status_fails_closed(self):
        with self.assertRaises(ValueError):
            route.branch_build_needed({"status": "unexpected"}, "a")
