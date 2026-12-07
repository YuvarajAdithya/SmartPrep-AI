import sys
import unittest
from unittest.mock import Mock, patch

from scripts.judge_runner.__main__ import TrustedRunc
from scripts.judge_runner.catalog import WARMING
from scripts.judge_runner.engine import Execution, Job, evaluate, matches_integer
from scripts.judge_runner.sandbox import DockerSandbox, limited_process


class JudgeTest(unittest.TestCase):
    def test_samples_and_full_use_distinct_verdicts(self):
        runner = Mock()
        runner.execute.side_effect = [Execution("ok", b"2\n"), Execution("ok", b"0\n")]
        job = Job(WARMING.version_id, "python", "# exercise", True)
        self.assertEqual(evaluate(job, runner).status, "samples_passed")
        self.assertEqual(runner.execute.call_count, 2)

        runner.reset_mock()
        runner.execute.side_effect = [
            Execution("ok", b"2\n"),
            Execution("ok", b"0\n"),
            Execution("ok", b"7\n"),
        ]
        full = evaluate(Job(WARMING.version_id, "python", "# exercise", False), runner)
        self.assertEqual((full.status, full.passed, full.failed_sample), ("wrong_answer", 2, None))

    def test_explicit_cases_and_infrastructure_status(self):
        runner = Mock()
        runner.execute.return_value = Execution("infrastructure_error")
        job = Job(WARMING.version_id, "cpp", "// exercise", True)
        self.assertEqual(evaluate(job, runner).status, "infrastructure_error")
        runner.reset_mock()
        self.assertEqual(evaluate(job, runner, lambda: True).status, "cancelled")
        runner.execute.assert_not_called()
        with self.assertRaises(ValueError):
            Job(WARMING.version_id, "shell", "text", True)
        with self.assertRaises(ValueError):
            Job(WARMING.version_id, "python", "x" * 8193, True)

    def test_integer_checker_and_bounded_collector(self):
        self.assertTrue(matches_integer(b"2\n", 2))
        self.assertFalse(matches_integer(b"2 2\n", 2))
        self.assertFalse(matches_integer(b"02\n", 2))
        if sys.platform != "linux":
            self.skipTest("Collector uses Linux pipe selectors")
        status, _, _, _ = limited_process(
            [sys.executable, "-c", "print('x' * 50000)"],
            b"",
            4,
            lambda: False,
        )
        self.assertEqual(status, "output_limit")
        status, _, _, _ = limited_process(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            b"",
            0.15,
            lambda: False,
        )
        self.assertEqual(status, "time_limit")

    def test_student_backend_refuses_stock_runtime_and_trusted_source_override(self):
        with patch("scripts.judge_runner.sandbox.runtime_available", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "runsc"):
                DockerSandbox()
        job = Job(WARMING.version_id, "python", "# non-fixture", True)
        with self.assertRaisesRegex(ValueError, "bundled"):
            TrustedRunc().execute(job, WARMING, b"", lambda: False)


if __name__ == "__main__":
    unittest.main()
