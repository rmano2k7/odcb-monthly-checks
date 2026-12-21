import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monthly_checks import evaluate, load_records, render_text


ROOT = Path(__file__).resolve().parents[1]


def record(route, a_number, b_number, description="ALLOW"):
    return {
        "oncdnc": route,
        "a_number": a_number,
        "b_number": b_number,
        "description": description,
    }


class MonthlyChecksTests(unittest.TestCase):
    def setUp(self):
        self.blacklist = [
            record("ROUTE_A", "", "4000"),
            record("ROUTE_B", "", "4000"),
        ]

    def test_missing_blacklist_and_empty_exceptions(self):
        report = evaluate(self.blacklist[:1], [])
        self.assertFalse(report["passed"])
        self.assertFalse(report["checks"][1]["passed"])
        self.assertEqual(len(report["notes"]), 2)
        self.assertTrue(all(check["passed"] for check in report["checks"][2:]))

    def test_all_exception_rules_and_violation_rows(self):
        exceptions = [
            record("ROUTE_B", "20", "4000"),
            record("ROUTE_B", "20", "5000"),
            record("ROUTE_A", "10", "4000", "bad"),
            record("ROUTE_A", "10", "5000", "bad"),
            record("ROUTE_A", "20", "400012", "bad"),
            record("ROUTE_A", "20", "500012", "bad"),
        ]
        report = evaluate(self.blacklist, exceptions)
        self.assertFalse(report["passed"])
        self.assertTrue(all(not check["passed"] for check in report["checks"][2:]))
        self.assertEqual(report["checks"][-1]["violation_count"], 2)
        self.assertIn("500012", render_text(report))

    def test_route_a_other_a_number_does_not_trigger_exact_match_rule(self):
        report = evaluate(self.blacklist, [record("ROUTE_A", "20", "4000")])
        self.assertTrue(report["passed"])

    def test_invalid_records_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.jsonl"
            for content in ('not json\n', '{"oncdnc": 3}\n'):
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_records(path)

    def test_cli_writes_sample_reports_and_returns_failure_on_deviation(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            command = [
                sys.executable, str(ROOT / "monthly_checks.py"),
                "--blacklist", str(ROOT / "samples" / "blacklist.jsonl"),
                "--exceptions", str(ROOT / "samples" / "exceptions.jsonl"),
                "--output-dir", str(output),
            ]
            passed = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(passed.returncode, 0, passed.stderr)
            self.assertTrue(json.loads((output / "summary.json").read_text())["passed"])
            self.assertIn("Overall: PASS", (output / "summary.txt").read_text())

            missing = Path(directory) / "empty.jsonl"
            missing.write_text("", encoding="utf-8")
            command[command.index("--blacklist") + 1] = str(missing)
            failed = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(failed.returncode, 1, failed.stderr)
            self.assertFalse(json.loads((output / "summary.json").read_text())["passed"])


if __name__ == "__main__":
    unittest.main()
