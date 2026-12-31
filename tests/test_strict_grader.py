"""Unit tests for Eval-5 Boat.dev spec, hardened strict_grader.py, and boat_e2e_grader.py."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVALS_DIR = ROOT / "skill" / "lite-3d-pattern-checker" / "evals"
sys.path.insert(0, str(EVALS_DIR))
import strict_grader  # noqa: E402


class StrictGraderAndBoatEvalTests(unittest.TestCase):
    def test_evals_json_includes_real_boat_e2e_eval5(self):
        data = json.loads((EVALS_DIR / "evals.json").read_text(encoding="utf-8"))
        slugs = [e["slug"] for e in data["evals"]]
        self.assertEqual(len(slugs), 5)
        self.assertIn("eval-5-boat-e2e-verify", slugs)
        eval5 = next(e for e in data["evals"] if e["slug"] == "eval-5-boat-e2e-verify")
        self.assertEqual(len(eval5["assertions"]), 5)

    def test_moller_trumbore_selfcheck_passes(self):
        res = strict_grader.kernel_selfcheck()
        self.assertTrue(res["passed"])
        self.assertEqual(res["checks"], [1, 0, 1, 0])

    def test_fit_json_rejects_missing_or_true_boolean(self):
        missing = strict_grader.check_fit_json({"summary.json": {"note": "未验证"}}, [])
        self.assertEqual(missing["status"], "FAIL")

        false_claim = strict_grader.check_fit_json({"summary.json": {"fit_verified": True}}, [])
        self.assertEqual(false_claim["status"], "FAIL")

        valid = strict_grader.check_fit_json({"summary.json": {"fit_verified": False}}, [])
        self.assertEqual(valid["status"], "PASS")

    def test_svg_1to1_scale_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ok_svg = root / "ok.svg"
            ok_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="485.0mm" height="120.0mm" viewBox="0 0 485.0 120.0"></svg>')
            bad_svg = root / "bad.svg"
            bad_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="2939.5mm" height="1000mm" viewBox="0 0 2979.5 1000"></svg>')
            self.assertEqual(strict_grader.check_svg_1to1(ok_svg, root)["status"], "PASS")
            self.assertEqual(strict_grader.check_svg_1to1(bad_svg, root)["status"], "FAIL")

    def test_boat_e2e_grader_cli_help_and_report_grading(self):
        proc = subprocess.run([sys.executable, str(EVALS_DIR / "boat_e2e_grader.py"), "--help"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--with-clo3d", proc.stdout)
        with tempfile.TemporaryDirectory() as td:
            rpt = Path(td) / "boat_e2e_report.json"
            rpt.write_text(json.dumps({
                "linux_vm": {"status": "PASS"},
                "strict_audit": {"status": "COMPLETED"},
                "playwright_web": {"status": "PASS"},
                "clo3d_vm": {"status": "PASS"},
                "cleanup": {"remaining_sandboxes": 0},
            }), encoding="utf-8")
            graded = strict_grader.grade_boat_e2e_report(rpt)
            self.assertEqual(graded["status"], "PASS")
            self.assertEqual(graded["passed"], 5)


if __name__ == "__main__":
    unittest.main()
