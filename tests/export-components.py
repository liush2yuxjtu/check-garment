"""Round-trip each study through the CLI. Keep per-piece exports and machine-readable evidence."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from check_garment.atlas import catalog
from check_garment.cli import main


def cli(*args):
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = main([*args, "--json"])
    assert code == 0, args
    return json.loads(stdout.getvalue())


def run(dest):
    dest.mkdir(parents=True, exist_ok=True)
    cases = json.loads(Path(__file__).with_name("inspection-cases.json").read_text())
    samples, checks = {}, {}
    for row in catalog()["rows"]:
        key = row["id"]
        if row["kind"] == "sample":
            sizes = {k:row["sample"][k] for k in ("width", "height")}
            evidence = {}
            for ext in ("svg", "dxf", "json"):
                file = dest / (row["parent"] + "." + ext)
                output = cli("--item",key if ext == "svg" else row["parent"],"--pattern-out",str(file))
                assert output["measurements_mm"] == sizes and not output["fit_verified"]
                readback = cli("pieces","--input",str(file))
                piece, = readback["pieces"]
                assert all(abs(sizes[k] - piece[k+"_mm"]) <= .05 for k in sizes), (key,ext,piece,sizes)
                evidence[ext] = readback
            samples[row["parent"]] = evidence
        if row.get("inspection"):
            example = cases[key]
            ok = example["passValues"]
            negative = {**ok,**example["failChange"]}
            checks[key] = {}
            for expected, values in [("PASS",ok),("FAIL",negative),("UNVERIFIED",{})]:
                output = cli("--item",key,"--measure",json.dumps(values))
                assert output["status"] == expected and not output["fit_verified"], key
                checks[key][expected] = dict(values=values,status=output["status"],results=output["results"])
    assert len(samples) == 80 and len(checks) == 47
    (dest / "readback.json").write_text(json.dumps(samples,ensure_ascii=False,indent=2))
    (dest / "checks.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2))
    print("Verified",len(samples)*3,"exports and",len(checks)*3,"inspection cases")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    run(parser.parse_args().output)
