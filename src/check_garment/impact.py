"""Headless CLI for the 80-piece real garment-impact craft specification (v0.10.0)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

SPEC_PATH = Path(__file__).resolve().parent / "assets" / "real80_craft_spec.json"

IMPACT_HELP_EPILOG = """Output Schema (stdout JSON):
  impact --list -> {
    "contract": "check_garment.impact.list.v1",
    "count": integer,
    "operators": [string],
    "items": [{
      "index": integer, "name": string, "spu": string, "title": string,
      "part": string, "mode": string, "arg": string, "unit": string,
      "v0": number, "v_ref": number, "v1": number,
      "consequences": { "lo": string, "ok": string, "hi": string }
    }]
  }

  impact --piece <index|name|spu> -> {
    "contract": "check_garment.impact.v1",
    "index": integer,
    "name": string,
    "spu": string,
    "title": string,
    "part": string,
    "operator": string,
    "parameter": {
      "name": string, "unit": string,
      "min": number, "reference": number, "max": number,
      "evaluated": number, "normalized": number
    },
    "state": "lo" | "ok" | "hi",
    "consequence": string,
    "consequences": { "lo": string, "ok": string, "hi": string },
    "fit_verified": false,
    "limitations": [string]
  }

Exit codes:
  0  One JSON object written to stdout.
  2  Unknown piece or invalid parameter input (error on stderr)."""


def _load_specs() -> list[dict]:
    if not SPEC_PATH.is_file():
        raise OSError(f"Missing craft spec asset: {SPEC_PATH}")
    data = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("Invalid real80 craft specification")
    return data


def _format_row(item: dict) -> dict:
    v0 = float(item["v0"])
    v1 = float(item["v1"])
    opt = float(item["optT"])
    v_ref = round(v0 + (v1 - v0) * opt, 4)
    return {
        "index": int(item["index"]),
        "name": item["name"],
        "spu": item["spu"],
        "title": item["title"],
        "part": item["part"],
        "mode": item["mode"],
        "arg": item["arg"],
        "unit": item["unit"],
        "v0": v0,
        "v_ref": v_ref,
        "v1": v1,
        "consequences": {
            "lo": item["lo"],
            "ok": item["ok"],
            "hi": item["hi"],
        },
    }


def _resolve_piece(specs: list[dict], query: str) -> dict:
    q = query.strip()
    if q.startswith("#"):
        q = q[1:].strip()
    if q.isdigit():
        idx = int(q)
        for item in specs:
            if int(item["index"]) == idx:
                return item
    ql = q.lower()
    exact = [
        item for item in specs
        if item["name"].lower() == ql or item["spu"].lower() == ql
    ]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        names = ", ".join(f"#{it['index']} {it['name']} ({it['spu']})" for it in exact[:5])
        raise ValueError(f"Ambiguous piece '{query}'. Choose one by index or SPU: {names}")
    partial = [
        item for item in specs
        if ql in item["name"].lower() or ql in item["title"].lower() or ql in item["spu"].lower()
    ]
    if len(partial) == 1:
        return partial[0]
    if len(partial) > 1:
        names = ", ".join(f"#{it['index']} {it['name']} ({it['spu']})" for it in partial[:5])
        raise ValueError(f"Multiple pieces match '{query}': {names}")
    raise ValueError(f"Unknown piece '{query}'. Run `check-garment impact --list`.")


def impact_cli(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="check-garment impact",
        allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Inspect 80 real factory ETCAD garment-piece parameter operators and garment-level consequences.",
        epilog=IMPACT_HELP_EPILOG,
    )
    parser.add_argument("--list", action="store_true", help="List matching pieces and their 12 parameter operators")
    parser.add_argument("--mode", help="Filter --list by operator mode (e.g. sleeve_puff, trim_ruffle, rib_tension)")
    parser.add_argument("--search", help="Filter --list by Chinese piece name, garment title, part, or SPU")
    parser.add_argument("--piece", help="Evaluate one piece by index (#31 / 31), piece name (袖子), or SPU (ZMZ0735H1ZJY)")
    parser.add_argument("--value", type=float, help="Physical parameter value in the piece's native unit")
    parser.add_argument("--arg", type=float, help="Normalized slider position in [0.0, 1.0] (default: reference optT)")
    parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    ns = parser.parse_args(argv)

    specs = _load_specs()

    if ns.list or (not ns.piece):
        rows = [_format_row(it) for it in specs]
        if ns.mode:
            ml = ns.mode.strip().lower()
            rows = [r for r in rows if r["mode"].lower() == ml]
        if ns.search:
            sl = ns.search.strip().lower()
            rows = [
                r for r in rows
                if sl in r["name"].lower()
                or sl in r["title"].lower()
                or sl in r["part"].lower()
                or sl in r["spu"].lower()
                or sl in r["arg"].lower()
            ]
        ops = sorted({r["mode"] for r in rows})
        print(json.dumps({
            "contract": "check_garment.impact.list.v1",
            "count": len(rows),
            "operators": ops,
            "items": rows,
        }, ensure_ascii=False, allow_nan=False))
        return 0

    if ns.value is not None and ns.arg is not None:
        raise ValueError("Specify either --value or --arg, not both.")

    item = _resolve_piece(specs, ns.piece)
    v0 = float(item["v0"])
    v1 = float(item["v1"])
    opt = float(item["optT"])
    v_ref = round(v0 + (v1 - v0) * opt, 4)

    if ns.value is not None:
        val = float(ns.value)
        span = v1 - v0
        norm = 0.0 if abs(span) < 1e-9 else max(0.0, min(1.0, (val - v0) / span))
    elif ns.arg is not None:
        if not (0.0 <= ns.arg <= 1.0):
            raise ValueError("--arg must be between 0.0 and 1.0")
        norm = float(ns.arg)
        val = round(v0 + (v1 - v0) * norm, 4)
    else:
        norm = opt
        val = v_ref

    if norm < 0.30:
        state = "lo"
    elif norm > 0.78:
        state = "hi"
    else:
        state = "ok"

    consequences = {"lo": item["lo"], "ok": item["ok"], "hi": item["hi"]}
    out = {
        "contract": "check_garment.impact.v1",
        "index": int(item["index"]),
        "name": item["name"],
        "spu": item["spu"],
        "title": item["title"],
        "part": item["part"],
        "operator": item["mode"],
        "parameter": {
            "name": item["arg"],
            "unit": item["unit"],
            "min": v0,
            "reference": v_ref,
            "max": v1,
            "evaluated": round(val, 4),
            "normalized": round(norm, 4),
        },
        "state": state,
        "consequence": consequences[state],
        "consequences": consequences,
        "fit_verified": False,
        "limitations": [
            "Local single-piece lightweight geometric impact reference only.",
            "Verify full-garment sewn fit, wear pressure, and real fabric drape in CLO 3D.",
        ],
    }
    print(json.dumps(out, ensure_ascii=False, allow_nan=False))
    return 0
