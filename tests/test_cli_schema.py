"""Contract tests for agent-native CLI help, output schemas, and sloper primitive."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from check_garment.cli import main


def _run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    return code, out.getvalue(), err.getvalue()


class CliSchemaTests(unittest.TestCase):
    def test_top_help_declares_workflows_and_output_schemas(self):
        code, stdout, stderr = _run_cli(["-h"])
        self.assertEqual(code, 0, stderr)
        for token in (
            "Designer (rough estimate)",
            "Patternmaker (piece check)",
            "Output Schema (stdout JSON)",
            "check_garment.sloper.v1",
            "check_garment.pieces.v1",
            "check_garment.measure.v1",
            "fit_verified",
        ):
            self.assertIn(token, stdout)

    def test_subcommand_help_declares_output_schemas(self):
        for cmd, contract in (
            ("impact", "check_garment.impact.v1"),
            ("sloper", "check_garment.sloper.v1"),
            ("pieces", "check_garment.pieces.v1"),
            ("measure", "check_garment.measure.v1"),
        ):
            code, stdout, stderr = _run_cli([cmd, "-h"])
            self.assertEqual(code, 0, stderr)
            self.assertIn("Output Schema (stdout JSON)", stdout)
            self.assertIn(contract, stdout)

    def test_impact_list_and_piece_evaluation(self):
        code, stdout, stderr = _run_cli(["impact", "--list"])
        self.assertEqual(code, 0, stderr)
        listing = json.loads(stdout)
        self.assertEqual(listing["contract"], "check_garment.impact.list.v1")
        self.assertEqual(listing["count"], 80)
        self.assertEqual(len(listing["operators"]), 12)

        for arg_val, exp_state in ((0.0, "lo"), (0.6, "ok"), (1.0, "hi")):
            code, stdout, stderr = _run_cli(["impact", "--piece", "#36", "--arg", str(arg_val)])
            self.assertEqual(code, 0, stderr)
            res = json.loads(stdout)
            self.assertEqual(res["contract"], "check_garment.impact.v1")
            self.assertEqual(res["name"], "袖口")
            self.assertEqual(res["operator"], "trim_ruffle")
            self.assertEqual(res["state"], exp_state)
            self.assertFalse(res["fit_verified"])
            for forbidden in ("action", "decision", "target_mm", "delta_mm", "ranking", "verdict"):
                self.assertNotIn(f'"{forbidden}"', stdout)

    def test_sloper_list_and_roundtrip_into_pieces(self):
        code, stdout, stderr = _run_cli(["sloper", "--list", "--group", "pants"])
        self.assertEqual(code, 0, stderr)
        listing = json.loads(stdout)
        self.assertEqual(listing["contract"], "check_garment.sloper.list.v1")
        self.assertEqual(listing["unit"], "mm")
        self.assertEqual(listing["count"], 12)

        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "pants.json"
            code, stdout, stderr = _run_cli(
                ["sloper", "--name", "阔腿裤", "--value-mm", "800", "--pattern-out", str(out_json)]
            )
            self.assertEqual(code, 0, stderr)
            res = json.loads(stdout)
            self.assertEqual(res["contract"], "check_garment.sloper.v1")
            self.assertEqual(res["unit"], "mm")
            self.assertEqual(res["sloper"], "wide-leg-pants")
            self.assertEqual(res["dimension"]["value_mm"], 800.0)
            self.assertFalse(res["fit_verified"])
            self.assertEqual(Path(res["outline_path"]).resolve(), out_json.resolve())
            for forbidden in ("action", "decision", "target_mm", "delta_mm", "ranking", "verdict"):
                self.assertNotIn(f'"{forbidden}"', stdout)

            code, p_out, p_err = _run_cli(["pieces", "--input", str(out_json)])
            self.assertEqual(code, 0, p_err)
            pieces_res = json.loads(p_out)
            self.assertEqual(pieces_res["contract"], "check_garment.pieces.v1")
            self.assertEqual(len(pieces_res["pieces"]), len(res["pieces"]))


if __name__ == "__main__":
    unittest.main()
