"""Comprehensive unit & integration tests for check-garment (CLI, PNG renderer, Baker, Skill)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from check_garment.baker import bake_standalone_html, inject_into_lite_viewer
from check_garment.catalog import ALL_ALIASES, STRUCTURES, evaluate_candidate, resolve_slug, run_sweep
from check_garment.cli import main as cli_main
from check_garment.renderer import render_single_png, render_sweep_png


class TestCheckGarment(unittest.TestCase):
    def test_all_19_structures_and_aliases_evaluate_and_render_png(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for slug, meta in STRUCTURES.items():
                out = Path(td) / f"{slug}.png"
                path, ev = render_single_png(slug, meta["default"], out)
                self.assertTrue(path.exists())
                raw = path.read_bytes()
                self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))
                self.assertGreater(len(raw), 4000)
                if slug == "elastic-cuff":
                    self.assertEqual(ev["verdict"], "ESCALATE_5MM_PHYSICS")
                    self.assertTrue(ev["requires_5mm_physics"])
                else:
                    self.assertIn(ev["verdict"], ("RECOMMENDED", "VALID", "WARN_EXTREME"))

            for alias, canonical in ALL_ALIASES.items():
                self.assertEqual(resolve_slug(alias), canonical)

    def test_arc_length_conservation_and_distortion_pruning(self) -> None:
        ev_good = evaluate_candidate("flare-sleeve", 2.2)
        self.assertEqual(ev_good["verdict"], "RECOMMENDED")
        self.assertLessEqual(ev_good["arc_length_error_pct"], 1.5)

        ev_bad = evaluate_candidate("flare-sleeve", 3.2)
        self.assertEqual(ev_bad["verdict"], "REJECT_DISTORTED")

        ev_pleat_bad = evaluate_candidate("local-pleat", 3.4)
        self.assertEqual(ev_pleat_bad["verdict"], "REJECT_DISTORTED")

        ev_crotch = evaluate_candidate("trouser-crotch", 5.0)
        self.assertEqual(ev_crotch["verdict"], "RECOMMENDED")

        ev_elastic = evaluate_candidate("elastic-cuff", 2.0)
        self.assertEqual(ev_elastic["verdict"], "ESCALATE_5MM_PHYSICS")
        self.assertTrue(ev_elastic["requires_5mm_physics"])

    def test_sweep_png_and_cli_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_sweep = Path(td) / "sweep.png"
            path, evals = render_sweep_png("flare-sleeve", [1.5, 1.8, 2.2, 3.0], out_sweep)
            self.assertTrue(path.exists())
            self.assertEqual(len(evals), 4)
            self.assertTrue(path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

            out_cli = Path(td) / "cli.png"
            rc = cli_main(["--name", "evening-qipao", "--args", "28", "--out", str(out_cli), "--json"])
            self.assertEqual(rc, 0)
            self.assertTrue(out_cli.exists())

    def test_bake_standalone_and_idempotent_injection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_html = Path(td) / "standalone.html"
            size = bake_standalone_html(out_html, structure="trouser-crotch")
            self.assertGreater(size, 15000)
            html = out_html.read_text(encoding="utf-8")
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)
            self.assertIn("trouser-crotch", html)

            host = Path(td) / "host.html"
            host.write_text("<!doctype html><html><body><header class='bc-right'></header></body></html>", encoding="utf-8")
            out1 = Path(td) / "inj1.html"
            out2 = Path(td) / "inj2.html"
            inject_into_lite_viewer(host, out1)
            inject_into_lite_viewer(out1, out2)
            self.assertEqual(out1.read_text(encoding="utf-8"), out2.read_text(encoding="utf-8"))

    def test_ui_js_syntax_and_zero_dev_jargon(self) -> None:
        js_path = ROOT / "src" / "check_garment" / "assets" / "lite_pattern_checker_ui.js"
        res = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        probe = (
            f"const m = require({json.dumps(str(js_path))});"
            "console.log(JSON.stringify({count: Object.keys(m.STRUCTURES).length,"
            "qipao: m.buildLocalMesh('evening-qipao', 28, 'non_stretch').quads.length,"
            "crotch: m.evaluateCandidate('trouser-crotch', 5.0, 'non_stretch').verdict}));"
        )
        res2 = subprocess.run(["node", "-e", probe], capture_output=True, text=True)
        self.assertEqual(res2.returncode, 0, res2.stderr)
        data = json.loads(res2.stdout)
        self.assertEqual(data["count"], 19)
        self.assertGreater(data["qipao"], 500)
        self.assertEqual(data["crotch"], "RECOMMENDED")


if __name__ == "__main__":
    unittest.main()
