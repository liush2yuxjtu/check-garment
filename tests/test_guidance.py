"""Regression tests use small synthetic net panels and no native results."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from check_garment.cli import main
from check_garment.guidance import opening_guidance, armhole_guidance, choose_pattern
from check_garment.importers import _normalize_piece

BACKEND = "wasm" if shutil.which("node") else "cpu"


def panel(name, w, h, top=None):
    return _normalize_piece(name, [(0, 0), (w, 0), (top or w, h), (0, h)], "json", "")


class GuidanceTests(unittest.TestCase):
    def test_hem_does_not_use_narrow_inner_ring(self):
        r = opening_guidance(panel("sleeve", 32, 19, 14), 326, backend=BACKEND)
        self.assertEqual(r["flat_mm"], 320)
        self.assertGreater(r["flare_mm"], 10)
        self.assertGreaterEqual(r["observed_mm"], 320)
        self.assertEqual(r["reason"], "flare_uncertain")
        self.assertEqual(r["delta_mm"], 0)

    def test_contact_guard_precedes_small_score_gain(self):
        r = opening_guidance(panel("sleeve", 23, 25), 260, arm_mm=235, backend=BACKEND)
        self.assertAlmostEqual(r["contact_mm"], 260.133, 2)
        self.assertEqual(r["reason"], "contact_limited")
        other = dict(r, margin_mm=0.)
        self.assertEqual(choose_pattern([r, other]), 0)

    def test_band_and_body_are_distinct(self):
        shell, band = panel("sleeve", 25, 40), panel("band", 19, 10)
        r = opening_guidance(shell, 250, band=band, stretch="mid_stretch", backend=BACKEND)
        self.assertEqual(r["edge"], "cuff_outer")
        self.assertEqual(r["flat_mm"], 190)
        self.assertEqual(r["transfer_mm"], 40)
        self.assertTrue(0 < r["delta_mm"] < 30)
        self.assertEqual(choose_pattern([r, dict(r, margin_mm=1)]), 1)
        with self.assertRaises(ValueError):
            choose_pattern([r, dict(r, target_mm=175)])
        with self.assertRaises(ValueError):
            choose_pattern([r, dict(r, physics={"converged": False})])

    def test_armhole_requires_support(self):
        front = _normalize_piece("front", [(0,0), (21,0), (21,30), (16,46), (7,50), (0,44)], "json", "")
        r = armhole_guidance(front, 195, [70,500,210,300], backend=BACKEND)
        self.assertEqual(r["flat_mm"], 200)
        self.assertEqual(r["reason"], "missing_shoulder_support")
        self.assertEqual(r["delta_mm"], 0)
        with self.assertRaises(ValueError):
            armhole_guidance(front, 195, [35,500,210,300])

    def test_ambiguous_and_invalid(self):
        with self.assertRaises(ValueError):
            opening_guidance(panel("sleeve", 21, 20), float("nan"))
        pc = _normalize_piece("broken", [(0,0),(9,0),(11,3),(15,0),(22,0),(22,12),(0,12)], "json", "")
        with self.assertRaises(ValueError):
            opening_guidance(pc, 230)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--arm-mm", "244", "--input", "missing.dxf"]), 2)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            panels = [panel("sleeve", 25, 40), panel("band", 19, 10)]
            (d/"pieces.json").write_text(json.dumps(dict(unit="cm",pieces=panels)))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = main(["--input", str(d/"pieces.json"), "--piece", "sleeve", "--band-piece", "band",
                             "--stretch", "mid_stretch", "--backend", BACKEND,
                             "--guide-mm", "250", "--out", str(d/"sample.png"), "--json"])
            self.assertEqual(code, 0)
            r = json.loads(buf.getvalue())
            self.assertEqual(r["guidance"]["piece"], "band")
            self.assertTrue(Path(r["image_path"]).read_bytes().startswith(b"\x89PNG"))
