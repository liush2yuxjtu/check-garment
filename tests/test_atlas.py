"""Check the cross-index and the same JavaScript runtime shipped in the offline page."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from check_garment.atlas import catalog, lookup, search
from check_garment.cli import main
from check_garment.importers import load_pattern_pieces, parse_json_or_csv_bytes


def command(*args, code=0):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        status = main([*args, "--json"])
    if status != code:
        raise AssertionError((args, status, err.getvalue()))
    return json.loads(out.getvalue()) if status == 0 else err.getvalue()


class Atlas(unittest.TestCase):
    def test_closed_catalog(self):
        data = catalog()
        rows = data["rows"]
        ids = {r["id"] for r in rows}
        self.assertEqual(len(ids), len(rows))
        self.assertEqual(data["counts"], dict(family=22, category=57, tag=221, operation=27, garment=68,
                         piece=244, sample=80, local=19, part=157, sleeve=19, collar=34, craft=184,
                         design=74, book=749, **{"fs-piece":618}))
        self.assertEqual(data["types"], dict(default=410, optional=61, dependency=141, reference=6))
        self.assertEqual(data["axes"], dict(C1=8, C2=5, C3=4, C4=4, M1=11, V1=57, V2=37, V3=36,
                                            V4=27, V5=67, V6=11, E1=11))
        for r in rows:
            self.assertFalse(set(r.get("links", [])) - ids)
            if "axis" in r or r["kind"] == "operation":
                self.assertTrue(r["links"])
                self.assertIs(lookup(r["aliases"][0]), r)
        self.assertEqual(command("--axis", "v5")["count"], 67)
        self.assertEqual(command("--kind","inspection")["counts"], {"craft":47})
        self.assertEqual(command("--kind","sample")["count"], 80)
        self.assertEqual(lookup("C026")["label"], "阔腿裤/裙裤")
        self.assertEqual(lookup("exp_neck_N02")["links"], ["C02"])
        self.assertEqual(lookup("exp_slv_N02")["links"], ["S02"])
        self.assertIn("fs:simon/simon.cuff",lookup("P02-10")["links"])
        self.assertIn("fs:simone/simon.collarStand", {r["id"] for r in search("Simone 领座", "fs-piece")})
        self.assertIn("unique atlas ID", command("--item", "N02", code=2))

    def test_rule_boundaries_and_missing_inputs(self):
        def check(uid, **kwargs):
            r = command("--item", uid, "--measure", json.dumps(kwargs))
            self.assertFalse(r["fit_verified"])
            return r["status"]
        cap = dict(frontHole=20, backHole=22, frontCap=20.5, backCap=23)
        self.assertEqual(check("S07", **cap), "UNVERIFIED")
        self.assertEqual(check("S07", knit=True, **cap), "PASS")
        self.assertEqual(check("S03", knit=True, **cap), "UNVERIFIED")
        for value, status in [(22, "FAIL"), (23.01, "FAIL"), (23, "PASS")]:
            self.assertEqual(check("S02", knit=True, **dict(cap, backCap=value)), status)
        self.assertEqual(check("C10", neck=38, edge=38.2, upper=38, bodyNeck=37), "PASS")
        self.assertEqual(check("C10", neck=38, edge=38.2, upper=36, bodyNeck=37), "FAIL")
        self.assertEqual(check("K05-11", folds=3, intake=4, tol=0, **{"from":40, "to":28}), "PASS")
        self.assertEqual(check("K03-11", width=1, sa=.3, cut=4.8, tol=.1), "FAIL")

    def test_net_sample_preserves_units_and_internal_lines(self):
        rows = catalog()["rows"]
        self.assertTrue(all(r["links"] for r in rows if r["kind"] == "part"))
        self.assertEqual(sum(bool(r.get("inspection")) for r in rows), 47)
        for r in rows:
            if r["kind"] == "sample":
                self.assertEqual(lookup(r["parent"])["sample_id"], r["id"])
        with tempfile.TemporaryDirectory() as temp:
            for suffix in ("svg", "dxf", "json"):
                f = Path(temp) / ("chest." + suffix)
                out = command("--item", "P01-10", "--settings", '{"measurements":{"width":120,"height":100}}',
                              "--measure", '{"target":12,"actual":12,"tol":0}', "--pattern-out", str(f))
                self.assertEqual(out["status"], "PASS")
                self.assertFalse(out["fit_verified"])
                self.assertEqual(out["seam_allowance_mm"], 0)
                piece, = load_pattern_pieces(f)
                self.assertEqual((piece["width_cm"],piece["height_cm"]), (12,10))
            for settings in ('{"measurements":{"height":0}}','{"measurements":{"wrong":35}}','{"options":{}}'):
                command("--item","sample:P05-03","--settings",settings,code=2)
            command("--item","sample:P05-03","--measure","{}",code=2)
            self.assertEqual(command("--item","sample:P05-03")["component"],"P05-03")

    def test_inspections(self):
        case = json.loads(Path(__file__).with_name("inspection-cases.json").read_text())["K11-10"]
        values = case["passValues"]
        for delta, status in [({}, "PASS"), (dict(unresolved=1), "FAIL"), (case["failChange"], "FAIL"),
                              (dict(endTest=None), "UNVERIFIED")]:
            r = command("--item","K11-10","--measure",json.dumps({**values,**delta}))
            self.assertEqual(r["status"],status)
            self.assertFalse(r["fit_verified"])
        for delta in [dict(checked=1.5),dict(endTest=1),dict(other=0)]:
            command("--item","K11-10","--measure",json.dumps({**values,**delta}),code=2)

    def test_design_and_piece_round_trip(self):
        pieces = command("--fs", "simon", "--list-pieces")["pieces"]
        self.assertIn("simon.collarStand", [r["key"] for r in pieces])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            f = root / "part.json"
            result = command("--fs", "simon", "--piece", "collar", "--pattern-out", str(f))
            part, = load_pattern_pieces(f)
            self.assertEqual(part["name"], "simon.collar")
            self.assertAlmostEqual(part["area_cm2"], result["parts"][0]["contours"][0]["area_cm2"], delta=.1)
            resized = command("--item", "fs:simon/simon.collar", "--settings", '{"measurements":{"neck":440}}')
            self.assertNotEqual(result["parts"][0]["box"], resized["parts"][0]["box"])
            svg = root / "optional.svg"
            opt = command("--fs", "simon", "--piece", "buttonPlacket", "--pattern-out", str(svg))
            self.assertEqual(opt["entry"]["type"], "optional")
            self.assertIn('id="simon.buttonPlacket"', svg.read_text())
            self.assertIn("mm", svg.read_text())
            command("--item", "block:wide-leg-pants/front_leg", "--pattern-out", str(f))
            self.assertEqual(load_pattern_pieces(f)[0]["name"], "front_leg")

    def test_narrow_strip_is_preserved_only_with_explicit_units(self):
        for design, key, width in [("hortensia", "zipperPanel", .43), ("toni", "cuff", 6)]:
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "strip.json"
                command("--fs", design, "--piece", key, "--pattern-out", str(path))
                piece, = load_pattern_pieces(path)
                self.assertEqual(piece["width_cm"], width)
        strip = {"points_cm":[[0,0],[0,25],[.2,25],[.2,0],[0,0]]}
        self.assertFalse(parse_json_or_csv_bytes(json.dumps(strip).encode()))
        strip["unit"] = "cm"
        self.assertEqual(len(parse_json_or_csv_bytes(json.dumps(strip).encode())), 1)
        strip["points_cm"] = [[0,0],[.1,2],[.2,4]]
        self.assertFalse(parse_json_or_csv_bytes(json.dumps(strip).encode()))

    def test_book_is_representative(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "sleeve.dxf"
            r = command("--item","v2_c6_s1_l6", "--settings", '{"params":{"capLift":0.573}}',
                        "--pattern-out", str(dest))
            self.assertTrue(r["representative"] and r["drc"])
            self.assertFalse(r["fit_verified"])
            self.assertEqual((r["entry"]["page"], r["entry"]["pdf"]), (166,180))
            self.assertEqual(r["metrics"]["capEase_cm"], 2.5)
            self.assertIn("EOF", dest.read_text())

    def test_invalid_requests_do_not_export(self):
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp)/"rejected.json"
            for args in [
                ["--item","S01","--measure",'{"frontCap":-1}'],
                ["--item","S01","--measure",'{"frontCap":NaN}'],
                ["--item","S01","--measure",'{"unknown":0}'],
                ["--item","C026","--measure","{}"],
                ["--atlas","--guide-mm","120"],
                ["--item","v2_c6","--settings",'{"params":{"notUsed":1}}'],
                ["--fs","simon","--settings",'{"options":[]}'],
                ["--fs","simon","--settings",'{"measurements":{"neck":0}}'],
                ["--fs","simon","--settings",'{"options":{"unknown":0}}'],
                ["--fs","simon","--piece","absent","--pattern-out",str(dest)],
                ["--fs","polly","--piece","preview","--pattern-out",str(dest)],
            ]:
                with self.subTest(args=args):
                    self.assertTrue(command(*args,code=2))
                    self.assertFalse(dest.exists())
