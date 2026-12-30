"""Contract tests with synthetic net panels. No CLO or benchmark data required."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from check_garment.cli import main
from check_garment.measurement import measure_opening, measure_armhole
from check_garment.importers import _normalize_piece

BACKEND = "wasm" if shutil.which("node") else "cpu"


def panel(name, w, h, top=None):
    return _normalize_piece(name, [(0, 0), (w, 0), (top or w, h), (0, h)], "json", "")


class MeasurementTests(unittest.TestCase):
    def test_hem_does_not_use_narrow_inner_ring(self):
        result = measure_opening(panel("sleeve", 32, 19, 14), backend=BACKEND)
        self.assertEqual(result["flat_mm"], 320)
        self.assertGreater(result["flare_mm"], 10)
        self.assertGreaterEqual(result["observed_mm"], 320)

    def test_contact_is_an_estimate(self):
        result = measure_opening(panel("sleeve", 23, 25), arm_mm=235, backend=BACKEND)
        self.assertAlmostEqual(result["contact_mm"], 260.133, 2)
        self.assertIn("estimated_contact", result["limitations"])
        self.assertGreater(result["observed_mm"], result["free_mm"])

    def test_band_and_body_are_distinct(self):
        shell, band = panel("sleeve", 25, 40), panel("band", 19, 10)
        result = measure_opening(shell, band=band, stretch="mid_stretch", backend=BACKEND)
        self.assertEqual(result["edge"], "cuff_outer")
        self.assertEqual(result["flat_mm"], 190)
        self.assertEqual(result["transfer_mm"], 40)
        self.assertEqual(result["sleeve_join_mm"], 250)
        with self.assertRaises(ValueError):
            measure_opening(shell, band=shell)

    def test_armhole_reports_missing_support(self):
        front = _normalize_piece("front", [(0,0), (21,0), (21,30), (16,46), (7,50), (0,44)], "json", "")
        result = measure_armhole(front, [70, 500, 210, 300], backend=BACKEND)
        self.assertEqual(result["flat_mm"], 200)
        self.assertIn("missing_shoulder_support", result["limitations"])
        with self.assertRaises(ValueError):
            measure_armhole(front, [35, 500, 210, 300])

    def test_ambiguous_and_invalid(self):
        with self.assertRaises(ValueError):
            measure_opening(panel("sleeve", 21, 20), arm_mm=float("nan"), backend=BACKEND)
        pc = _normalize_piece("broken", [(0,0),(9,0),(11,3),(15,0),(22,0),(22,12),(0,12)], "json", "")
        with self.assertRaises(ValueError):
            measure_opening(pc)
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            path = Path(tmp) / "sleeves.json"
            path.write_text(json.dumps(dict(unit="cm", pieces=[panel("arm", 21, 20)] * 2)))
            for selector in ("arm", "ar", "missing"):
                self.assertEqual(main(["measure", "--input", str(path), "--piece", selector]), 2)
            self.assertEqual(main(["--guide-mm", "230"]), 2)

    def test_agent_works_without_gallery_or_drafting_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src = Path(__file__).resolve().parents[1] / "src" / "check_garment"
            dst = d / "check_garment"
            (dst / "assets").mkdir(parents=True)
            for name in ("__init__", "cli", "measurement", "importers", "geometry", "physics_5mm", "cloth", "renderer"):
                shutil.copy(src / (name + ".py"), dst)
            shutil.copy(src / "assets/cloth_xpbd_5mm.wasm", dst / "assets")
            file = d / "pieces.json"
            file.write_text(json.dumps(dict(unit="cm", pieces=[panel("sleeve", 25, 40), panel("band", 19, 10)])))

            def call(command, *flags):
                proc = subprocess.run([sys.executable, "-S", "-m", "check_garment.cli", command,
                                       "--input", str(file), *flags], cwd=d, text=True, capture_output=True,
                                      check=False, timeout=60)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return json.loads(proc.stdout)

            listing = call("pieces")
            self.assertEqual(listing["pieces"][0]["width_mm"], 250)
            args = ("--piece", "sleeve", "--band-piece", "band", "--stretch", "mid_stretch", "--backend", BACKEND)
            r = call("measure", *args)
            self.assertEqual(r["contract"], "check_garment.measure.v1")
            self.assertEqual(r["unit"], "mm")
            self.assertEqual(r["input_sha256"], hashlib.sha256(file.read_bytes()).hexdigest())
            self.assertEqual(r["measurement"]["piece"], "band")
            self.assertFalse(list(d.glob("*.png")))
            for key in ("action", "decision", "target_mm", "delta_mm", "margin_mm", "ranking", "verdict", "reason"):
                self.assertNotIn(f'"{key}"', json.dumps(r))
            png = call("measure", *args, "--out", str(d / "sample.png"))
            self.assertEqual(png["measurement"]["observed_mm"], r["measurement"]["observed_mm"])
            self.assertTrue(Path(png["image_path"]).read_bytes().startswith(b"\x89PNG"))
