"""Whole block geometry is cross-checked against the browser, not just the list length."""
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from check_garment import STRUCTURES, evaluate_candidate, resolve_slug, run_sweep, wardrobe
from check_garment.geometry import build_local_mesh, build_2d_pattern_lines
from check_garment.importers import load_pattern_pieces
from check_garment.physics_5mm import simulate_mesh_5mm


class Wardrobe(unittest.TestCase):
    def test_distinct_real_meshes_and_grades(self):
        self.assertEqual(len(wardrobe.GROUPS), 8)
        self.assertEqual(len(wardrobe.STYLES), 68)
        self.assertEqual(len(STRUCTURES) - len(wardrobe.STYLES), 19)
        fingerprints = set()
        for key, s in wardrobe.STYLES.items():
            with self.subTest(key=key):
                self.assertEqual(resolve_slug(s["label"]), key)
                self.assertEqual(resolve_slug(key.replace("-", "_")), key)
                self.assertEqual(len(set(s["sweep"])), 4)
                hashes, flats = set(), set()
                for value in s["sweep"]:
                    mesh = build_local_mesh(key, value, precision="gpu-5mm")
                    block = wardrobe.pattern(key, value)
                    self.assertEqual(block["measurements_cm"][s["measure"]], value)
                    self.assertTrue(all(math.isfinite(v) for pt in mesh["vertices"] for v in pt))
                    self.assertTrue(all(min(q[:4]) >= 0 and max(q[:4]) < len(mesh["vertices"]) for q in mesh["quads"]))
                    digest = hashlib.sha256(str(mesh["vertices"]).encode()).hexdigest()
                    hashes.add(digest)
                    flats.add(str(block["pieces"]))
                    if value == s["default"]:
                        fingerprints.add(digest)
                    bp = build_2d_pattern_lines(key, value)
                    self.assertEqual(len(bp["outline"]), len(block["pieces"]))
                    for path in bp["outline"]:
                        self.assertEqual(path[0], path[-1])
                        self.assertTrue(all(0 <= x <= 160 and 0 <= y <= 120 for x, y in path))
                    probe = mesh["probe"]
                    self.assertLessEqual(len(probe["vertices"]), 6400)
                    self.assertGreater(len(probe["vertices"]), 20)
                    for a,b,c,d,*_ in probe["quads"]:
                        for i,j in ((a,b),(a,d),(b,c),(c,d)):
                            self.assertLessEqual(math.dist(probe["vertices"][i][:3], probe["vertices"][j][:3]), .491)
                self.assertEqual(len(hashes), 4)
                self.assertEqual(len(flats), 4)
        self.assertEqual(len(fingerprints),len(wardrobe.STYLES))

    def test_flat_boundaries_and_measured_values(self):
        # Recover the controlled dimension from the outlines independently of
        # measurements_cm. Lengths on this block are measured along the axis.
        def cross(a, b, p):
            return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])

        def width(pts, y):
            xs = [x for x, h in pts if abs(y-h) < 1e-4]
            return max(xs)-min(xs)

        def height(pts):
            ys = [p[1] for p in pts]
            return max(ys)-min(ys)

        def hem(pts):
            return width(pts, min(y for _, y in pts))

        for slug, s in wardrobe.STYLES.items():
            for value in s['sweep']:
                with self.subTest(slug=slug, value=value):
                    flat = {p["name"]:p["points_cm"] for p in wardrobe.pattern(slug, value)["pieces"]}
                    for pts in flat.values():
                        edges = list(zip(pts, pts[1:]+pts[:1]))
                        self.assertGreater(abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in edges)), 1)
                        for i, (a,b) in enumerate(edges):
                            self.assertNotEqual(a,b)
                            for c,d in edges[i+2:]:
                                self.assertFalse(cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0)
                    key = s['measure']
                    if key == "leg":
                        result = hem(flat["front_leg"])+hem(flat["back_leg"])
                    elif key == "inseam":
                        result = height(flat["front_leg"])+flat['front_leg'][3][1]
                    elif key == "skirt":
                        if "half_circle" in flat:
                            radii = [math.hypot(x,y) for x,y in flat["half_circle"]]
                            result = max(radii)-min(radii)
                        else:
                            result = height(flat["skirt_panel"])
                    elif key == "sleeve":
                        result = height(flat["sleeve"])
                    elif key == "length":
                        result = height(flat["front"])
                    elif key == "cuff":
                        result = hem(flat["cuff"] if "cuff" in flat else flat["sleeve"])
                    elif key == "waist" and "waistband" in flat:
                        result = hem(flat["waistband"])
                    elif key == "hem" and "front" not in flat:
                        result = 2*hem(flat["tier_3"] if "tier_3" in flat else flat["skirt_panel"])
                    elif key == "hem":
                        result = hem(flat["front"])+hem(flat["back"])
                    else:
                        y = -min(22, .48*height(flat["front"])) if key=="chest" else -min(41, .75*height(flat["front"]))
                        result = width(flat["front"], y)+width(flat["back"], y)
                    self.assertAlmostEqual(result, value, delta=.001)

    def test_browser_equivalence_and_no_fallback(self):
        probe = """
          const m=require('./src/check_garment/assets/lite_pattern_checker_ui.js');
          const g=require('./src/check_garment/assets/wardrobe.js');
          const rows=[];
          for (const [slug,s] of Object.entries(g.styles)) {
            for (const v of s.sweep) {
            const mesh=m.buildLocalMesh(slug,v,'non_stretch','gpu-5mm');
            const e=m.evaluateCandidate(slug,v,'non_stretch','quick');
            rows.push([slug,v,mesh.vertices.length,mesh.quads.length,mesh.probe.part,mesh.probe.vertices.length,
              mesh.vertices[Math.floor(mesh.vertices.length/2)].slice(0,3),e.measurements_cm,
              e.verdict,g.block(slug,v).pieces.length]);
            }
          }
          process.stdout.write(JSON.stringify(rows));"""
        results = json.loads(subprocess.check_output(["node","-e",probe],cwd=ROOT))
        self.assertEqual(len(results),4*len(wardrobe.STYLES))
        for key, value, n, faces, part, count, vertex, cm, verdict, pieces in results:
            with self.subTest(key=key, value=value):
                m = build_local_mesh(key, value, precision="gpu-5mm")
                self.assertEqual(n, len(m["vertices"]))
                self.assertEqual(faces, len(m["quads"]))
                self.assertEqual(count, len(m["probe"]["vertices"]))
                self.assertLess(math.dist(vertex,m["vertices"][n//2][:3]), 1e-5)
                e = evaluate_candidate(key, value)
                self.assertEqual((part,verdict,pieces), (e["focus"],e["verdict"],len(e["piece_names"])))
                for k,v in e["measurements_cm"].items():
                    self.assertAlmostEqual(cm[k],v,delta=.0011)

    def test_export_roundtrip_and_signed_target(self):
        with tempfile.TemporaryDirectory() as directory:
            dst = Path(directory)/"net.json"
            png = Path(directory)/"out.png"
            cli=[sys.executable, "-m", "check_garment.cli"]
            for slug, val in [("mermaid-dress",308),("circle-skirt",86),("tiered-skirt",356),("puff-dress",26)]:
                report=json.loads(subprocess.check_output([*cli, "--name",slug,"--args",str(val),"--pattern-out",str(dst),"--out",str(png),"--json"],cwd=ROOT/"src"))
                pcs=load_pattern_pieces(dst)
                exported=json.loads(dst.read_text())
                self.assertFalse(report["fit_verified"])
                self.assertEqual(len(pcs),len(exported["pieces"]))
                for pc, original in zip(pcs,exported["pieces"]):
                    xs,ys=zip(*original["points_cm"])
                    self.assertAlmostEqual(pc["width_cm"],max(xs)-min(xs),delta=.01)
                    self.assertAlmostEqual(pc["height_cm"],max(ys)-min(ys),delta=.01)
            invalid = subprocess.run([*cli,"--name","hoodie","--args","1.6","--json"],cwd=ROOT/"src",capture_output=True)
            self.assertEqual(invalid.returncode,2)
            self.assertNotIn(b"Traceback", invalid.stderr)
        self.assertIsNone(run_sweep("t-shirt",[88,100,126])["best_candidate"])
        self.assertIsNone(run_sweep("t-shirt",[88,100,126],target_cm=500)["best_candidate"])
        choice = run_sweep("t-shirt",[88,100,126],target_cm=96)["best_candidate"]
        self.assertEqual((choice["value"],choice["adjustment_cm"]),(100,-1))
        self.assertEqual(evaluate_candidate("jeans",78,target_cm=81)["adjustment_cm"],3)
        with self.assertRaises(ValueError):
            evaluate_candidate("blouse",20,has_elastic=True)

    def test_real_local_patch_solve(self):
        mesh = build_local_mesh("wide-leg-pants", 82, precision="gpu-5mm")
        result, pm = simulate_mesh_5mm(mesh,82,backend="wasm")
        self.assertEqual((pm["scope"],pm["part"]),("local_patch","leg"))
        self.assertLessEqual(pm["particle_distance_mm"],5)
        self.assertLessEqual(pm["max_rest_edge_mm"],4.91)
        self.assertLess(pm["max_strain_pct"],10)
        self.assertIsNone(pm["converged"])
        self.assertEqual(pm["vertex_count"],len(mesh["probe"]["vertices"]))
        self.assertEqual(len(result["quads"]),len(mesh["quads"])-len(mesh["probe"]["removed"])+len(mesh["probe"]["quads"]))
        self.assertTrue(any(math.dist(a[:3],b[:3])>.001 for a,b in zip(mesh["probe"]["vertices"], result["probe"]["vertices"])))
        for a,b in zip(mesh["probe"]["vertices"],result["probe"]["vertices"]):
            if a[3] in (0,1) or a[4]==0:
                self.assertLess(math.dist(a[:3],b[:3]),1e-4)

if __name__ == "__main__":
    unittest.main()
