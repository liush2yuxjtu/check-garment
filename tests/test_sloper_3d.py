import contextlib
import io
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from check_garment.cli import main
from check_garment.sloper_3d import ASSETS, FABRICS, SLOPERS, match_sloper


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        result = main(list(args))
    if result:
        raise AssertionError(err.getvalue())
    return json.loads(out.getvalue())


class SloperCatalogTests(unittest.TestCase):
    def test_catalog_links_real_designs_and_filters_stock_tiers(self):
        catalog = run_cli("sloper-3d", "--list")
        self.assertEqual(catalog["contract"], "check_garment.sloper3d.list.v1")
        self.assertEqual(catalog["freesewing_version"], "4.11.0")
        raw = json.loads((ASSETS / "freesewing.json").read_text())
        upstream = {d["id"]: d for d in raw["designs"]}
        self.assertEqual(len(catalog["slopers"]), 10)
        self.assertEqual(len(catalog["fabrics"]), 15)
        for row in catalog["slopers"]:
            self.assertEqual(row["design"], upstream[row["slug"]])
        self.assertEqual([row["tier"] for row in catalog["erp_tiers"]], [4, 3, 2, 1])
        for tier in (4, 3, 2, 1):
            filtered = run_cli("sloper-3d", "--list", "--erp-tier", str(tier))
            expected = [f["id"] for f in catalog["fabrics"] if tier in f["supported_erp_tiers"]]
            self.assertGreater(len(expected), 0)
            self.assertEqual([f["id"] for f in filtered["fabrics"]], expected)
        for fabric in catalog["fabrics"]:
            most_common = max(fabric["erp_stock_counts"], key=fabric["erp_stock_counts"].get)
            self.assertEqual(fabric["primary_erp_tier"], int(most_common))
        self.assertEqual(FABRICS["01_chiffon_sheer"]["optical"]["alpha"], .78)
        self.assertEqual(FABRICS["07_denim_heavy"]["bendWarp"], 7600)

    def test_resolves_categories_and_bilingual_title_hints(self):
        hints = {
            "船领抽褶长裙": "sophie", "高领开肩针织上衣": "teagan", "奶油方领束身": "bella",
            "墨黑网纱交叠上衣": "breanna", "阔腿裤": "titan", "泡泡袖裙": "sasha",
            "circle_skirt": "sandy", "pencil skirt": "sarah", "Darted Woven Shirt": "simone",
            "structured blazer": "jaeger", "long sleeve T-shirt": "teagan",
        }
        for hint, slug in hints.items():
            with self.subTest(hint=hint):
                self.assertEqual(match_sloper(hint), slug)
        with self.assertRaises(ValueError):
            match_sloper("unknown design")


@unittest.skipUnless(shutil.which("node"), "FreeSewing drafting needs Node.js")
class SloperDrapeTests(unittest.TestCase):
    def test_each_design_drafts_shell_and_checks_body_clearance(self):
        for key in SLOPERS:
            with self.subTest(sloper=key):
                data = run_cli("sloper-3d", "--sloper", key)
                self.assertEqual(data["contract"], "check_garment.sloper3d.v1")
                self.assertFalse(data["fit_verified"])
                self.assertTrue(data["limitations"])
                self.assertEqual(data["body"]["height"], 1650)
                self.assertEqual(data["body"]["bust"], 933.5)
                self.assertEqual(data["body"]["waist"], 736.6)
                self.assertEqual(data["body"]["hip"], 1003.3)
                design_parts = {p["key"] for p in data["design"]["parts"]}
                self.assertGreaterEqual(len(data["pieces"]), 2)
                for piece in data["pieces"]:
                    self.assertIn(piece["name"], design_parts)
                    self.assertGreater(piece["width_mm"], 0)
                    self.assertGreater(piece["height_mm"], 0)
                self.assertEqual(data["metrics"]["penetrating_vertices"], 0)
                self.assertEqual(data["metrics"]["penetrating_samples"], 0)
                self.assertEqual(data["metrics"]["intersecting_triangles"], 0)

    def test_drape_comparisons_and_tier_override(self):
        def result(sloper, fabric, *opts):
            return run_cli("sloper-3d", "--sloper", sloper, "--fabric", fabric, *opts)

        for slug in ("sophie", "sandy"):
            with self.subTest(sloper=slug):
                chiffon = result(slug, "01_chiffon_sheer")["metrics"]
                denim = result(slug, "07_denim_heavy")["metrics"]
                self.assertGreater(chiffon["drape_ratio"], denim["drape_ratio"])
                self.assertLess(chiffon["hem_width_cm"], denim["hem_width_cm"])
                self.assertGreater(chiffon["vertical_drop_cm"], denim["vertical_drop_cm"])
                self.assertGreater(chiffon["fold_count"], denim["fold_count"])
                self.assertEqual(chiffon["flat_hem_width_cm"], denim["flat_hem_width_cm"])

                satin = result(slug, "02_satin_charmeuse")["metrics"]
                bias = result(slug, "02_satin_charmeuse", "--grain-deg", "45")["metrics"]
                self.assertGreater(bias["drape_ratio"], satin["drape_ratio"])
                self.assertLess(bias["hem_width_cm"], satin["hem_width_cm"])
                self.assertGreater(bias["vertical_drop_cm"], satin["vertical_drop_cm"])

        knit = result("teagan", "10_knit_nylon_spandex", "--tier", "high")["metrics"]
        woven = result("teagan", "03_cotton_poplin_shirt", "--tier", "none")["metrics"]
        self.assertLess(knit["mean_body_gap_cm"], woven["mean_body_gap_cm"])
        self.assertGreater(knit["stretch_recovery_drop_pct"], woven["stretch_recovery_drop_pct"])
        override = result("teagan", "03_cotton_poplin_shirt", "--tier", "1")
        self.assertFalse(override["erp_tier_in_stock"])
        self.assertLess(override["metrics"]["mean_body_gap_cm"], woven["mean_body_gap_cm"])

    def test_cli_exports_png_glb_mesh_and_offline_viewer(self):
        with tempfile.TemporaryDirectory() as tmp:
            png, glb, mesh, html = [Path(tmp) / ("drape." + ext) for ext in ("png", "glb", "json", "html")]
            data = run_cli("sloper-3d", "--sloper", "sophie", "--fabric", "01_chiffon_sheer",
                           "--out", str(png), "--glb-out", str(glb), "--mesh-out", str(mesh),
                           "--html-out", str(html))
            self.assertEqual(data["outputs"], {p.suffix[1:]: str(p.resolve()) for p in (png, glb, html)}
                             | {"mesh": str(mesh.resolve())})
            raw = png.read_bytes()
            self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack_from(">II", raw, 16), (1600, 900))
            self.assertTrue(raw.endswith(b"IEND\xaeB\x60\x82"))

            raw = glb.read_bytes()
            self.assertEqual(struct.unpack_from("<4sII", raw), (b"glTF", 2, len(raw)))
            json_size, json_kind = struct.unpack_from("<I4s", raw, 12)
            self.assertEqual(json_kind, b"JSON")
            doc = json.loads(raw[20:20 + json_size])
            bin_size, bin_kind = struct.unpack_from("<I4s", raw, 20 + json_size)
            self.assertEqual(bin_kind, b"BIN\0")
            self.assertEqual(bin_size, doc["buffers"][0]["byteLength"])
            self.assertEqual(28 + json_size + bin_size, len(raw))
            self.assertEqual(len(doc["meshes"]), 2)
            self.assertEqual(doc["materials"][1]["alphaMode"], "BLEND")
            self.assertEqual(doc["materials"][1]["pbrMetallicRoughness"]["baseColorFactor"][-1], .78)
            for view in doc["bufferViews"]:
                self.assertEqual(view["byteOffset"] % 4, 0)
                self.assertLessEqual(view["byteOffset"] + view["byteLength"], bin_size)

            model = json.loads(mesh.read_text())
            self.assertEqual(model["metrics"], data["metrics"])
            self.assertEqual(model["unit"], "mm")
            for key in ("body", "garment"):
                geometry = model[key]
                self.assertEqual(len(geometry["positions"]), len(geometry["normals"]))
                self.assertLess(max(geometry["indices"]), len(geometry["positions"]) // 3)
                self.assertTrue(all(math.isfinite(v) for v in geometry["positions"]))
            garment = model["garment"]
            self.assertEqual(len(garment["strain"]), len(garment["positions"]) // 3)
            self.assertEqual(garment["strain_unit"], "percent")
            self.assertEqual(len(garment["triangle_panels"]), len(garment["indices"]) // 3)
            self.assertTrue(set(garment["panels"]).issubset({p["name"] for p in data["pieces"]}))

            page = html.read_text()
            self.assertNotRegex(page, r"<(?:script|link)\b[^>]*(?:src|href)=")
            embedded = re.search(r'<script id="drape-config" type="application/json">(.*?)</script>', page)
            config = json.loads(embedded[1])
            self.assertEqual(set(config["drafts"]), set(SLOPERS))
            self.assertEqual(set(config["fabrics"]), set(FABRICS))
            self.assertEqual(config["start"], dict(sloper="sophie", fabric="01_chiffon_sheer", tier=4, grain=0))
            script = re.search(r"<script>(.*?)</script>", page, flags=re.S)[1]
            subprocess.run(["node", "--check", "-"], input=script, text=True, check=True, timeout=15)


if __name__ == "__main__":
    unittest.main()
