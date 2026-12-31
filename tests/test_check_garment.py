"""Comprehensive unit & integration tests for check-garment (CPU Quick + GPU/WASM 5mm + Baker)."""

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
from check_garment.catalog import ALL_ALIASES, STRUCTURES, evaluate_candidate, resolve_slug
from check_garment.cli import main as cli_main
from check_garment.physics_5mm import detect_available_backends
from check_garment.renderer import render_single_png, render_sweep_png


class TestCheckGarment(unittest.TestCase):
    def test_all_structures_and_aliases_quick_mode(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for slug, meta in STRUCTURES.items():
                out = Path(td) / f"{slug}.png"
                path, ev = render_single_png(slug, meta["default"], out, precision_mode="quick")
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

    def test_gpu_5mm_wasm_and_metal_backends(self) -> None:
        backends = detect_available_backends()
        self.assertIn("cpu", backends)
        with tempfile.TemporaryDirectory() as td:
            # Test compiled Rust WASM 5mm XPBD backend when available
            if "wasm" in backends:
                out_w = Path(td) / "elastic_wasm.png"
                path, ev = render_single_png("elastic-cuff", 2.0, out_w, precision_mode="gpu-5mm", backend="wasm")
                self.assertTrue(path.exists())
                self.assertEqual(ev["verdict"], "SIMULATED_5MM_OK")
                self.assertFalse(ev["requires_5mm_physics"])
                self.assertEqual(ev["physics"]["backend"], "wasm-5mm")
                self.assertLessEqual(ev["physics"]["particle_distance_mm"], 5.0)
                self.assertGreaterEqual(ev["physics"]["vertex_count"], 3000)

            # Test Apple Metal GPU 5mm XPBD backend when available + verify non-blank 3D pixels
            if "metal" in backends:
                out_m = Path(td) / "elastic_metal.png"
                path, ev = render_single_png("elastic-cuff", 2.0, out_m, precision_mode="gpu-5mm", backend="metal")
                self.assertTrue(path.exists())
                self.assertGreater(path.stat().st_size, 15000)  # Guarantees filled 3D shaded mesh, never blank stage!
                self.assertEqual(ev["verdict"], "SIMULATED_5MM_OK")
                self.assertEqual(ev["physics"]["backend"], "metal-gpu")
                self.assertLessEqual(ev["physics"]["particle_distance_mm"], 5.0)

            # Test pure-Python 5mm fallback always works
            out_c = Path(td) / "flare_cpu5mm.png"
            path, ev = render_single_png("flare-sleeve", 2.2, out_c, precision_mode="gpu-5mm", backend="cpu")
            self.assertTrue(path.exists())
            self.assertEqual(ev["physics"]["backend"], "cpu-5mm")
            self.assertLessEqual(ev["physics"]["particle_distance_mm"], 5.0)

    def test_arc_length_conservation_and_distortion_pruning(self) -> None:
        ev_good = evaluate_candidate("flare-sleeve", 2.2)
        self.assertEqual(ev_good["verdict"], "RECOMMENDED")
        self.assertLessEqual(ev_good["arc_length_error_pct"], 1.5)
        self.assertEqual(evaluate_candidate("flare-sleeve", 3.2)["verdict"], "REJECT_DISTORTED")
        self.assertEqual(evaluate_candidate("local-pleat", 3.4)["verdict"], "REJECT_DISTORTED")
        self.assertEqual(evaluate_candidate("trouser-crotch", 5.0)["verdict"], "RECOMMENDED")
        self.assertEqual(evaluate_candidate("elastic-cuff", 2.0)["verdict"], "ESCALATE_5MM_PHYSICS")

    def test_sweep_png_and_cli_dual_modes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_sweep = Path(td) / "sweep.png"
            path, evals = render_sweep_png("flare-sleeve", [1.5, 1.8, 2.2, 3.0], out_sweep)
            self.assertTrue(path.exists())
            self.assertEqual(len(evals), 4)

            out_q = Path(td) / "cli_quick.png"
            self.assertEqual(cli_main(["--name", "evening-qipao", "--args", "28", "--mode", "quick", "--out", str(out_q), "--json"]), 0)
            self.assertTrue(out_q.exists())

            out_hi = Path(td) / "cli_5mm.png"
            self.assertEqual(cli_main(["--name", "elastic-cuff", "--args", "2.0", "--mode", "gpu-5mm", "--out", str(out_hi), "--json"]), 0)
            self.assertTrue(out_hi.exists())

    def test_bake_standalone_embeds_wasm_webgpu_and_idempotent_injection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_html = Path(td) / "standalone.html"
            size = bake_standalone_html(out_html, structure="elastic-cuff", precision="gpu-5mm")
            self.assertGreater(size, 25000)
            html = out_html.read_text(encoding="utf-8")
            # License notices and SVG namespaces are URLs, not network dependencies.
            self.assertNotRegex(html, r'(?i)<(?:link|script|img)\b[^>]*(?:href|src)=["\']https?://')
            self.assertIn("connect-src blob: data:", html)
            self.assertIn("wasm-unsafe-eval", html)
            self.assertIn("__CHECK_GARMENT_WASM_B64__", html)
            self.assertIn("AGFzbQ", html)  # Valid \0asm base64 WASM header!
            self.assertIn("xpbd_predict", html)  # Real WGSL compute shader!

            host = Path(td) / "host.html"
            host.write_text("<!doctype html><html><body><header class='bc-right'></header>\n\n</body></html>", encoding="utf-8")
            out1 = Path(td) / "inj1.html"
            out2 = Path(td) / "inj2.html"
            inject_into_lite_viewer(host, out1)
            inject_into_lite_viewer(out1, out2)
            self.assertEqual(out1.read_text(encoding="utf-8"), out2.read_text(encoding="utf-8"))

    def test_ui_js_syntax_and_exports(self) -> None:
        js_path = ROOT / "src" / "check_garment" / "assets" / "lite_pattern_checker_ui.js"
        res = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        probe = (
            f"const m = require({json.dumps(str(js_path))});"
            "console.log(JSON.stringify({count: Object.keys(m.STRUCTURES).length,"
            "hiVerts: m.buildLocalMesh('elastic-cuff', 2.0, 'non_stretch', 'gpu-5mm').vertices.length,"
            "hasWgsl: m.WGSL_XPBD_COMPUTE.includes('@compute')}));"
        )
        res2 = subprocess.run(["node", "-e", probe], capture_output=True, text=True)
        self.assertEqual(res2.returncode, 0, res2.stderr)
        data = json.loads(res2.stdout)
        self.assertEqual(data["count"], len(STRUCTURES))
        self.assertGreaterEqual(data["hiVerts"], 4000)
        self.assertTrue(data["hasWgsl"])

    def test_custom_pattern_importers_dxf_svg_json_zprj(self) -> None:
        from check_garment.importers import load_pattern_pieces, parse_dxf_bytes, parse_json_or_csv_bytes, parse_svg_bytes
        from check_garment.renderer import render_custom_piece_png

        # 1. Synthetic ASTM R12 DXF with LWPOLYLINE (mm -> cm auto-scale)
        dxf = (
            "0\nSECTION\n2\nENTITIES\n0\nLWPOLYLINE\n8\n1\n"
            "10\n0\n20\n0\n10\n300\n20\n0\n10\n260\n20\n500\n10\n40\n20\n500\n"
            "0\nENDSEC\n0\nEOF\n"
        ).encode("utf-8")
        pcs_dxf = parse_dxf_bytes(dxf, "test_sleeve.dxf")
        self.assertEqual(len(pcs_dxf), 1)
        self.assertAlmostEqual(pcs_dxf[0]["width_cm"], 30.0, places=1)
        self.assertAlmostEqual(pcs_dxf[0]["height_cm"], 50.0, places=1)

        # 1b. ASTM dual-layer DXF: Layer 14 net sew line MUST take priority over Layer 1 cut line
        dual_dxf = (
            "0\nSECTION\n2\nBLOCKS\n"
            "0\nBLOCK\n2\nsleeve_M\n"
            "0\nLWPOLYLINE\n8\n1\n10\n0\n20\n0\n10\n394.5\n20\n0\n10\n394.5\n20\n646.5\n10\n0\n20\n646.5\n"
            "0\nLWPOLYLINE\n8\n14\n10\n10\n20\n10\n10\n377.8\n20\n10\n10\n377.8\n20\n621.4\n10\n10\n20\n621.4\n"
            "0\nENDBLK\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n"
        ).encode("utf-8")
        pcs_dual = parse_dxf_bytes(dual_dxf, "dual_layer.dxf")
        self.assertEqual(len(pcs_dual), 1)
        self.assertEqual(pcs_dual[0]["source_layer"], "14")
        self.assertAlmostEqual(pcs_dual[0]["width_cm"], 36.78, places=1)
        self.assertAlmostEqual(pcs_dual[0]["height_cm"], 61.14, places=1)
        self.assertAlmostEqual(pcs_dual[0]["cut_width_cm"], 39.45, places=1)
        self.assertAlmostEqual(pcs_dual[0]["cut_height_cm"], 64.65, places=1)

        # 2. SVG polygon + JSON custom piece
        svg = b'<svg><polygon id="my_skirt" points="0,0 40,0 55,70 -15,70"/></svg>'
        pcs_svg = parse_svg_bytes(svg, "skirt.svg")
        self.assertEqual(pcs_svg[0]["name"], "my_skirt")

        js_pts = json.dumps({"name": "custom_cuff", "points": [[0, 0], [32, 0], [32, 28], [0, 28]]}).encode()
        pcs_json = parse_json_or_csv_bytes(js_pts, "cuff.json")
        self.assertEqual(pcs_json[0]["default_op"], "elastic")

        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "custom_5mm.png"
            p, ev = render_custom_piece_png(pcs_dxf[0], 2.0, out, op="tube", precision_mode="gpu-5mm")
            self.assertTrue(p.exists() and p.stat().st_size > 12000)
            self.assertLessEqual(ev["physics"]["particle_distance_mm"], 5.0)

        # 3. Verify real workspace ET .prj and CLO .zprj if mounted
        real_prj = ROOT.parent / "et-clo-autoseam-studio/runs/as_0bc6e3ba6c/MYZ1573F6MLZ.prj"
        if real_prj.exists():
            self.assertGreaterEqual(len(load_pattern_pieces(real_prj)), 4)
        real_zprj = ROOT.parent.parent / "outputs/d2g-ab-proof-2026-12-28/yhz1502_5mm_after/design.zprj"
        if real_zprj.exists():
            self.assertGreaterEqual(len(load_pattern_pieces(real_zprj)), 4)


if __name__ == "__main__":
    unittest.main()
