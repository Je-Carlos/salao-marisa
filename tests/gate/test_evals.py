import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "eval_runner", Path(__file__).parents[2] / "tools/evals/run.py"
)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class EvalTests(unittest.TestCase):
    def test_empty_fails(self):
        self.assertFalse(runner.summarize([])["passed"])

    def test_errors_fail_closed(self):
        self.assertFalse(runner.summarize([{"expected": "PASS", "error": "timeout"}])["passed"])

    def test_critical_false_accept_fails(self):
        rows = [{"expected": "PASS", "actual": "PASS"}] * 19
        rows += [{"expected": "FAIL", "actual": "PASS", "critical": True}]
        self.assertFalse(runner.summarize(rows)["passed"])

    def test_correct_passes(self):
        self.assertTrue(runner.summarize([{"expected": "FAIL", "actual": "FAIL"}])["passed"])

    @patch.object(runner.subprocess, "run", side_effect=FileNotFoundError("codex unavailable"))
    def test_unavailable_codex_is_error(self, mock):
        result = runner.evaluate(
            {"id": "a", "expected": "PASS", "critical": True, "requirement": "r", "behavior": "b"}
        )
        self.assertIn("error", result)

    def test_source_suffixes_cover_design_assets_and_stay_local(self):
        self.assertIn(".css", runner.SAFE_SUFFIXES)
        self.assertIn(".js", runner.SAFE_SUFFIXES)
        self.assertIn(".html", runner.SAFE_SUFFIXES)
        self.assertNotIn(".exe", runner.SAFE_SUFFIXES)
        self.assertNotIn(".env", runner.SAFE_SUFFIXES)
