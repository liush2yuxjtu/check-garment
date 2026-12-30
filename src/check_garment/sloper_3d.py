"""Draft-backed comparative cloth drape on a fixed, 165 cm body envelope."""
from __future__ import annotations

import argparse
from array import array
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import unicodedata

ASSETS = Path(__file__).resolve().parent / "assets"
CONTRACT = "check_garment.sloper3d.v1"
LIST_CONTRACT = "check_garment.sloper3d.list.v1"
MESH_CONTRACT = "check_garment.sloper3d.mesh.v1"
FREESEWING_VERSION = "4.11.0"
LIMITATIONS = [
    "fixed_165cm_standing_avatar",
    "representative_shell_from_freesewing_net_pieces",
    "reduced_order_static_drape",
    "no_closures_interlinings_or_cloth_self_collision",
    "tier_overrides_are_simulated",
    "wind_and_poke_are_viewer_perturbations",
]

# The normalized warp/weft and shear multipliers match Atelier Gate.
ERP_TIERS = {
    4: {"name": "none", "warp_scale": 1.35, "weft_scale": 1.65, "recovery_pct": 0.0},
    3: {"name": "slight", "warp_scale": 1.0, "weft_scale": 1.0, "recovery_pct": 4.2},
    2: {"name": "medium", "warp_scale": 1.0, "weft_scale": 0.68, "recovery_pct": 9.5},
    1: {"name": "high", "warp_scale": 0.65, "weft_scale": 0.38, "recovery_pct": 16.8},
}

SLOPERS = {
    "bella": ("无袖基础衣身", "Sleeveless Woven Bodice", "bodice", "03_cotton_poplin_shirt"),
    "breanna": ("带袖基础衣身", "Sleeved Woven Bodice", "blouse", "03_cotton_poplin_shirt"),
    "teagan": ("针织上衣原型", "Knit Tee Sloper", "knit_top", "09_knit_jersey_tee"),
    "sophie": ("垂感连衣裙", "Slip & Column Dress", "dress", "01_chiffon_sheer"),
    "sasha": ("蓬摆连衣裙", "Flare & Skater Dress", "flare_dress", "02_satin_charmeuse"),
    "sarah": ("基础半裙", "Straight & A-Line Skirt", "skirt", "06_woven_twill_suiting"),
    "sandy": ("圆摆伞裙", "Circle Flare Skirt", "circle_skirt", "01_chiffon_sheer"),
    "titan": ("基础长裤", "Trouser Block", "trousers", "06_woven_twill_suiting"),
    "simone": ("女装衬衫", "Darted Woven Shirt", "shirt", "03_cotton_poplin_shirt"),
    "jaeger": ("结构西装", "Structured Blazer", "outerwear", "08_wool_tweed_coat"),
}

# Exact base constants from atelier-gate/src/lib/fabricPhysicsPresets.ts.
# Tier counts are ordered 4, 3, 2, 1 from public/data/company-stock-v2.json.
def _fabric(label, counts, *, stretchWarp, stretchWeft, shearing, bendWarp, bendWeft,
            buckling, bucklingStiff, friction, weight, thickness, optical):
    tier_counts = {tier: count for tier, count in zip(ERP_TIERS, counts) if count}
    color, sheen, rough, fuzz, alpha, weave, lace = optical
    return {
        "label": label,
        "primary_erp_tier": max(tier_counts, key=tier_counts.__getitem__),
        "supported_erp_tiers": list(tier_counts),
        "erp_stock_counts": tier_counts,
        "stretchWarp": stretchWarp, "stretchWeft": stretchWeft, "shearing": shearing,
        "bendWarp": bendWarp, "bendWeft": bendWeft, "buckling": buckling,
        "bucklingStiff": bucklingStiff, "friction": friction, "weight": weight,
        "thickness": thickness,
        "optical": dict(color=color, sheen=sheen, rough=rough, fuzz=fuzz, alpha=alpha,
                        weave=weave, lace=lace),
    }


FABRICS = {
    "01_chiffon_sheer": _fabric(
        "Chiffon", (164, 87, 24, 77), stretchWarp=240000, stretchWeft=195000, shearing=18000,
        bendWarp=85, bendWeft=72, buckling=.12, bucklingStiff=.15, friction=.18, weight=80,
        thickness=.22, optical=([.46, .56, .65], .30, .46, .05, .78, .16, 0)),
    "02_satin_charmeuse": _fabric(
        "Charmeuse satin", (199, 77, 40, 21), stretchWarp=280000, stretchWeft=145000, shearing=22000,
        bendWarp=140, bendWeft=110, buckling=.15, bucklingStiff=.18, friction=.10, weight=115,
        thickness=.28, optical=([.64, .52, .40], .78, .22, .04, .99, .12, 0)),
    "03_cotton_poplin_shirt": _fabric(
        "Cotton poplin", (386, 0, 0, 0), stretchWarp=520000, stretchWeft=440000, shearing=95000,
        bendWarp=1650, bendWeft=1420, buckling=.42, bucklingStiff=.38, friction=.32, weight=155,
        thickness=.35, optical=([.76, .77, .74], .14, .76, .10, 1.0, .42, 0)),
    "04_woven_stretch_4way": _fabric(
        "Four-way stretch woven", (0, 109, 110, 41), stretchWarp=88000, stretchWeft=32000, shearing=38000,
        bendWarp=920, bendWeft=760, buckling=.34, bucklingStiff=.32, friction=.28, weight=210,
        thickness=.38, optical=([.56, .58, .55], .20, .66, .12, 1.0, .36, 0)),
    "05_linen_slub_crisp": _fabric(
        "Slub linen", (173, 10, 5, 0), stretchWarp=560000, stretchWeft=490000, shearing=115000,
        bendWarp=2600, bendWeft=2250, buckling=.52, bucklingStiff=.48, friction=.45, weight=165,
        thickness=.46, optical=([.70, .66, .57], .08, .90, .22, 1.0, .78, 0)),
    "06_woven_twill_suiting": _fabric(
        "Suiting twill", (143, 0, 0, 0), stretchWarp=540000, stretchWeft=450000, shearing=130000,
        bendWarp=3600, bendWeft=3100, buckling=.56, bucklingStiff=.54, friction=.38, weight=260,
        thickness=.58, optical=([.34, .38, .43], .18, .72, .14, 1.0, .62, 0)),
    "07_denim_heavy": _fabric(
        "Heavy denim", (22, 16, 13, 1), stretchWarp=420000, stretchWeft=220000, shearing=185000,
        bendWarp=7600, bendWeft=6400, buckling=.68, bucklingStiff=.68, friction=.52, weight=360,
        thickness=.88, optical=([.23, .34, .49], .12, .88, .20, 1.0, .82, 0)),
    "08_wool_tweed_coat": _fabric(
        "Wool tweed", (130, 19, 16, 3), stretchWarp=480000, stretchWeft=390000, shearing=155000,
        bendWarp=6800, bendWeft=5900, buckling=.64, bucklingStiff=.62, friction=.58, weight=460,
        thickness=1.35, optical=([.46, .45, .41], .08, .94, .56, 1.0, .72, 0)),
    "09_knit_jersey_tee": _fabric(
        "Jersey", (52, 47, 144, 0), stretchWarp=115000, stretchWeft=34000, shearing=24000,
        bendWarp=420, bendWeft=320, buckling=.22, bucklingStiff=.24, friction=.34, weight=210,
        thickness=.45, optical=([.55, .35, .38], .14, .78, .24, 1.0, .34, 0)),
    "10_knit_nylon_spandex": _fabric(
        "Nylon spandex", (6, 3, 5, 121), stretchWarp=46000, stretchWeft=15500, shearing=14000,
        bendWarp=195, bendWeft=165, buckling=.14, bucklingStiff=.16, friction=.16, weight=220,
        thickness=.42, optical=([.25, .36, .42], .48, .36, .08, .99, .22, 0)),
    "11_knit_rib_2x2": _fabric(
        "2×2 rib knit", (7, 20, 68, 47), stretchWarp=165000, stretchWeft=19000, shearing=22000,
        bendWarp=860, bendWeft=540, buckling=.30, bucklingStiff=.30, friction=.40, weight=320,
        thickness=.72, optical=([.48, .43, .39], .12, .82, .28, 1.0, .74, 0)),
    "12_knit_scuba_interlock": _fabric(
        "Scuba interlock", (1, 6, 85, 68), stretchWarp=120000, stretchWeft=44000, shearing=46000,
        bendWarp=2900, bendWeft=2400, buckling=.48, bucklingStiff=.48, friction=.36, weight=280,
        thickness=1.05, optical=([.30, .39, .39], .22, .62, .14, 1.0, .26, 0)),
    "13_knit_fleece_heavy": _fabric(
        "Heavy fleece", (22, 45, 24, 26), stretchWarp=185000, stretchWeft=68000, shearing=52000,
        bendWarp=4100, bendWeft=3500, buckling=.54, bucklingStiff=.54, friction=.44, weight=380,
        thickness=1.18, optical=([.42, .43, .45], .09, .90, .52, 1.0, .42, 0)),
    "14_velvet_suede_plush": _fabric(
        "Velvet", (33, 3, 3, 1), stretchWarp=195000, stretchWeft=26000, shearing=24000,
        bendWarp=520, bendWeft=390, buckling=.22, bucklingStiff=.26, friction=.46, weight=260,
        thickness=.78, optical=([.56, .22, .28], .24, .58, .88, 1.0, .22, 0)),
    "15_pu_lace_specialty": _fabric(
        "PU lace", (95, 64, 83, 117), stretchWarp=140000, stretchWeft=22000, shearing=18000,
        bendWarp=210, bendWeft=165, buckling=.14, bucklingStiff=.16, friction=.24, weight=120,
        thickness=.36, optical=([.16, .17, .20], .34, .44, .16, .88, .38, 0.0)),
}

# Broad classes run after the more specific names and silhouettes.
_HINTS = (
    ("titan", r"裤|trousers?\b|pants?\b|culottes?\b|jeans?\b"),
    ("jaeger", r"西装|西服|大衣|外套|夹克|\b(?:blazer|jacket|coat|outerwear)\b"),
    ("simone", r"衬衫|衬衣|\b(?:button down|button up|woven shirt)\b"),
    ("sasha", r"泡泡袖.{0,8}裙|蓬摆.{0,8}裙|伞摆连衣裙|蓬蓬裙|"
              r"\b(?:skater|flar(?:e|ed)|puff sleeve|fit and flare)\b.*\bdress\b"),
    ("sandy", r"圆摆裙|圆裙|伞裙|\b(?:circle|circular|full flare)\b.*\bskirt\b"),
    ("sarah", r"半身裙|半裙|一步裙|铅笔裙|\bskirt\b"),
    ("sophie", r"裙|\b(?:dress|slip|gown)\b"),
    ("teagan", r"针织|毛衣|t恤|\b(?:knit|jersey|tee|t shirt|sweater)\b"),
    ("simone", r"\bshirt\b"),
    ("breanna", r"带袖|\bsleeved\b"),
    ("bella", r"无袖|束身|胸衣|吊带|\b(?:sleeveless|bodice|corset|tank)\b"),
    ("breanna", r"上衣|交叠|交叉领|\b(?:blouse|top)\b"),
)


def _normalized(text: str) -> str:
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", text).casefold()).strip()


def match_sloper(hint: str) -> str:
    """Resolve a FreeSewing design slug, bilingual title, or representative category."""
    title = _normalized(hint)
    for slug, (zh, en, category, _) in SLOPERS.items():
        if title in (slug, _normalized(zh), _normalized(en), _normalized(category)):
            return slug
    for slug, pattern in _HINTS:
        if re.search(pattern, title):
            return slug
    raise ValueError(f"Cannot match sloper {hint!r}. Use 'check-garment sloper-3d --list'.")


@lru_cache(maxsize=1)
def _designs():
    catalog = json.loads((ASSETS / "freesewing.json").read_text(encoding="utf-8"))
    if catalog["version"] != FREESEWING_VERSION:
        raise ValueError(f"Expected FreeSewing {FREESEWING_VERSION} design catalog")
    return {design["id"]: design for design in catalog["designs"]}


def _sloper_row(slug):
    label, en_label, category, default_fabric = SLOPERS[slug]
    design = _designs()[slug]
    return dict(slug=slug, label=label, en_label=en_label, category=category,
                default_fabric=default_fabric, design=design)


def _catalog(erp_tier=None):
    fabrics = [dict(id=key, **fabric) for key, fabric in FABRICS.items()
               if erp_tier is None or erp_tier in fabric["supported_erp_tiers"]]
    return dict(contract=LIST_CONTRACT, unit="mm", freesewing_version=FREESEWING_VERSION,
                count=len(SLOPERS), slopers=[_sloper_row(slug) for slug in SLOPERS],
                fabric_count=len(fabrics), fabrics=fabrics,
                erp_tiers=[dict(tier=code, name=tier["name"]) for code, tier in ERP_TIERS.items()],
                grain_deg=[0, 45], fit_verified=False, limitations=LIMITATIONS)


def _erp_tier(value):
    for code, tier in ERP_TIERS.items():
        if value.casefold() in (str(code), tier["name"]):
            return code
    raise argparse.ArgumentTypeError("use 4/none, 3/slight, 2/medium or 1/high")


def _json(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _run_solver(slugs, fabric, tier, grain):
    request = dict(slugs=slugs, assets=str(ASSETS), fabric=FABRICS[fabric],
                   tier=ERP_TIERS[tier], grain=grain)
    try:
        result = subprocess.run(["node", "-e", _SOLVER + _DRAFT], input=_json(request),
                                capture_output=True, text=True, encoding="utf-8", timeout=25)
    except FileNotFoundError as exc:
        raise ValueError("sloper-3d drafting needs Node.js for the bundled FreeSewing engine") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Timed out while drafting the sloper") from exc
    if result.returncode:
        raise ValueError(result.stderr.strip() or "The FreeSewing drape solver failed")
    return json.loads(result.stdout)


def _write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return str(path.resolve())


def sloper_3d_cli(argv) -> int:
    parser = argparse.ArgumentParser(
        prog="check-garment sloper-3d", allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Compare fabric drape on FreeSewing 4.11.0 slopers.",
        epilog="""Output Schema (stdout JSON):
  --list    -> check_garment.sloper3d.list.v1
               slopers, fabrics, erp_tiers, grain_deg, fit_verified, limitations
  --sloper  -> check_garment.sloper3d.v1
               sloper, design, pieces, fabric, erp_tier, grain_deg, body, metrics,
               outputs, fit_verified, limitations

Positions and pattern dimensions use mm. Metrics name their units.
Node.js drafts the bundled FreeSewing patterns. The exported HTML runs offline.
Exit 0 writes one JSON object. Exit 2 reports an input or export error.""",
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true", help="List slopers and fabric presets")
    action.add_argument("--sloper", "--hint", help="FreeSewing slug or a Chinese/English garment hint")
    parser.add_argument("--fabric", choices=FABRICS, help="Material preset (defaults to the sloper's reference)")
    parser.add_argument("--erp-tier", "--tier", type=_erp_tier, metavar="TIER",
                        help="4 none, 3 slight, 2 medium, 1 high. Filters stock presets with --list.")
    parser.add_argument("--grain-deg", "--grain", type=int, choices=[0, 45], default=0,
                        help="Fabric direction in degrees (default 0)")
    parser.add_argument("--out", type=Path, metavar="FILE.png", help="Three-angle studio PNG")
    parser.add_argument("--glb-out", type=Path, metavar="FILE.glb", help="Binary glTF 2.0 scene")
    parser.add_argument("--mesh-out", type=Path, metavar="FILE.json", help="Triangle mesh with strain and metrics")
    parser.add_argument("--html-out", type=Path, metavar="FILE.html", help="Interactive offline drape viewer")
    parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    destinations = {"png": args.out, "glb": args.glb_out, "json": args.mesh_out, "html": args.html_out}
    for ext, path in destinations.items():
        if path is not None and path.suffix.lower() != "." + ext:
            raise ValueError(f"Output path must end with .{ext}: {path}")
    if args.list:
        if args.fabric or any(destinations.values()) or args.grain_deg:
            raise ValueError("--list accepts --erp-tier for filtering")
        print(_json(_catalog(args.erp_tier)))
        return 0

    slug = match_sloper(args.sloper)
    row = _sloper_row(slug)
    fabric = args.fabric or row["default_fabric"]
    preset = FABRICS[fabric]
    tier = args.erp_tier or preset["primary_erp_tier"]
    slugs = [slug] + ([key for key in SLOPERS if key != slug] if args.html_out else [])
    drafts, scene = _run_solver(slugs, fabric, tier, args.grain_deg)
    draft = drafts[slug]
    pieces = [dict(name=p["key"], cut=p["cut"], on_fold=p["onFold"],
                   width_mm=round(p["width"] * 10, 3), height_mm=round(p["height"] * 10, 3))
              for p in draft["pieces"].values()]
    receipt = dict(
        contract=CONTRACT, unit="mm", sloper=slug, label=row["label"], en_label=row["en_label"],
        category=row["category"], freesewing_version=FREESEWING_VERSION, design=row["design"],
        draft_settings=draft["settings"], pieces=pieces,
        fabric=dict(id=fabric, **preset), erp_tier=tier, erp_stretch=ERP_TIERS[tier]["name"],
        erp_tier_in_stock=tier in preset["supported_erp_tiers"], grain_deg=args.grain_deg,
        body=scene["body_measurements_mm"], metrics=scene["metrics"],
        fit_verified=False, limitations=LIMITATIONS, outputs={},
    )
    if args.out:
        receipt["outputs"]["png"] = _write(args.out, _snapshot(scene, draft, receipt))
    if args.glb_out:
        receipt["outputs"]["glb"] = _write(args.glb_out, _glb(scene, receipt))
    if args.mesh_out:
        mesh = dict(contract=MESH_CONTRACT, unit="mm", axes="x right, y up, z front",
                    sloper=slug, fabric=fabric, erp_tier=tier, grain_deg=args.grain_deg,
                    fit_verified=False, limitations=LIMITATIONS, **scene)
        receipt["outputs"]["mesh"] = _write(args.mesh_out, (_json(mesh) + "\n").encode("utf-8"))
    if args.html_out:
        receipt["outputs"]["html"] = _write(args.html_out, _viewer(drafts, slug, fabric, tier, args.grain_deg))
    print(_json(receipt))
    return 0


# This kernel runs unchanged in Node.js and in the exported viewer. Lengths inside it
# are centimetres. A welded shell approximates the silhouette of each net draft.
_SOLVER = r"""
'use strict';

const TAU = 2 * Math.PI;
const SIDES = 64;
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
const mix = (a, b, t) => a + (b - a) * t;
const round = (x, digits = 3) => +x.toFixed(digits);
const lerp3 = (a, b, t) => a.map((v, i) => mix(v, b[i], t));
const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const subtract = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const dot = (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const angle = i => TAU * i / SIDES;
const ellipseRatio = 1.39;
const ellipsePerimeter = (a, b) => {
  const h = ((a - b) / (a + b)) ** 2;
  return Math.PI * (a + b) * (1 + 3 * h / (10 + Math.sqrt(4 - 3 * h)));
};
const radiusFor = cm => cm / ellipsePerimeter(ellipseRatio, 1);
const BODY_MM = {height:1650, bust:933.5, waist:736.6, hip:1003.3, shoulder_width:376};
const bust = radiusFor(BODY_MM.bust / 10);
const waist = radiusFor(BODY_MM.waist / 10);
const hip = radiusFor(BODY_MM.hip / 10);

// y, x and z centre, x and z radii. Positive Z is the front.
const torso = [
  [74.8, 0, 0, .1, .1], [77, 0, -.8, 10.8, 7.8], [82, 0, -.9, 17.4, 12.3],
  [88.5, 0, -.8, hip * ellipseRatio, hip], [94.5, 0, -.7, 17.2, 11.9],
  [104, 0, -.4, waist * ellipseRatio, waist], [113.5, 0, -.35, 15.1, 10.4],
  [119.7, 0, .5, bust * ellipseRatio, bust], [123, 0, .1, 16.7, 11.2],
  [130, 0, -.5, 17.0, 9.7], [136.2, 0, -.6, 18.8, 8.1],
  [139, 0, -.7, 15.3, 7], [142.5, 0, -.6, 6.05, 5.7],
  [145.8, 0, -.35, 5.85, 5.5], [148.8, 0, .7, 6.5, 7.0],
  [154, 0, .2, 7.3, 8.35], [160, 0, -.4, 6.8, 7.6],
  [163.8, 0, -.6, 3.9, 4.5], [165, 0, -.6, .03, .04]
];
const arm = [
  [79, 45.2, -.5, .03, .03], [81, 44.7, -.15, 2.3, 1.65],
  [85, 43.1, .3, 3.0, 2.2], [89, 41.4, .3, 2.85, 2.5],
  [96, 37.5, .05, 3.4, 3.1], [107, 31.4, -.5, 4.0, 3.7],
  [116, 26.2, -.65, 4.7, 4.4], [125, 21.3, -.7, 5.0, 4.6],
  [132, 17.9, -.7, 5.05, 4.7], [137, 16.8, -.65, 3.8, 3.8],
  [139.6, 16.1, -.6, .03, .03]
];
const leg = [
  [0, 10.6, 2.7, 2.8, 7.2], [1.6, 10.6, 2.7, 4.2, 9.5],
  [4.2, 10.6, 2, 4.0, 8.5], [8, 10.55, .3, 3.7, 4.35],
  [14, 10.45, -.15, 3.65, 3.8], [27, 10.4, -.7, 5.35, 5.1],
  [34, 10.35, -.9, 5.85, 5.45], [44, 10.2, .35, 5.45, 5.35],
  [54, 10.1, .2, 6.1, 6.25], [65, 10.0, -.35, 7.5, 7.75],
  [74.8, 9.65, -.6, 8.55, 9.4], [80, 9.5, -.9, 9.25, 10.4],
  [86.5, 8.4, -.85, 8.8, 10.45], [91, 8.3, -.85, .03, .03]
];
const mirror = profile => profile.map(([y, x, ...rest]) => [y, -x, ...rest]);
const COLLIDERS = [torso, arm, mirror(arm), leg, mirror(leg)];
const CONTACT_DIRECTIONS = Array.from({length:16}, (_, i) => [
  Math.cos(TAU * i / 16), Math.sin(TAU * i / 16)
]);
const BODY_OPTICAL = {color:[.76,.72,.67], sheen:.08, rough:.87, alpha:1, weave:0, fuzz:0, lace:0};

function section(profile, y) {
  if (y < profile[0][0] || y > profile.at(-1)[0]) return null;
  let i = 1;
  while (profile[i][0] < y) i++;
  const a = profile[i - 1], b = profile[i], t = (y - a[0]) / (b[0] - a[0]);
  return [mix(a[1], b[1], t), mix(a[2], b[2], t), mix(a[3], b[3], t), mix(a[4], b[4], t)];
}

function gap(p, profiles = COLLIDERS) {
  let clearance = Infinity;
  for (const profile of profiles) {
    const s = section(profile, p[1]);
    if (s) {
      const [cx, cz, rx, rz] = s;
      const q = Math.hypot((p[0] - cx) / rx, (p[2] - cz) / rz);
      clearance = Math.min(clearance, (q - 1) * Math.min(rx, rz));
    }
  }
  return clearance;
}

function project(p, clearance) {
  p[1] = Math.max(clearance, p[1]);
  if (gap(p) >= clearance - 1e-7) return;
  const ellipses = COLLIDERS.map(profile => section(profile, p[1])).filter(Boolean)
    .map(([cx, cz, rx, rz]) => {
      const scale = 1 + clearance / Math.min(rx, rz);
      return [p[0] - cx, p[2] - cz, 1 / (rx * scale) ** 2, 1 / (rz * scale) ** 2];
    });
  // Clip rays against the union of the expanded ellipses. Picking the shortest
  // escape avoids alternating projections between a torso and an adjacent limb.
  let shortest = Infinity, direction;
  for (const ray of CONTACT_DIRECTIONS) {
    const [x, z] = ray, intervals = [];
    for (const [dx, dz, u, v] of ellipses) {
      const a = x*x*u + z*z*v, b = x*dx*u + z*dz*v, c = dx*dx*u + dz*dz*v - 1;
      const d = b*b - a*c;
      if (d < 0) continue;
      const root = Math.sqrt(d), high = (-b + root) / a;
      if (high > 0) intervals.push([(-b - root) / a, high]);
    }
    intervals.sort((a, b) => a[0] - b[0]);
    let exit = 0;
    for (const [low, high] of intervals) {
      if (low > exit + 1e-7) break;
      exit = Math.max(exit, high);
    }
    if (exit < shortest) {
      shortest = exit;
      direction = ray;
    }
  }
  p[0] += direction[0] * (shortest + 1e-5);
  p[2] += direction[1] * (shortest + 1e-5);
}

function shell() {
  const points = [], faces = [], panels = [], trianglePanels = [], strain = [];
  const add = (p, s = 0) => {
    strain.push(s);
    return points.push(p) - 1;
  };
  const tri = (a, b, c, panel) => {
    faces.push(a, b, c);
    if (panel) {
      if (!panels.includes(panel)) panels.push(panel);
      trianglePanels.push(panels.indexOf(panel));
    }
  };
  const quad = (a, b, c, d, panel) => {
    tri(a, b, c, panel);
    tri(c, b, d, panel);
  };
  const join = (a, b, panel) => {
    for (let j = 0; j < a.length; j++) {
      const next = (j + 1) % a.length;
      quad(a[j], b[j], a[next], b[next], typeof panel === 'function' ? panel(j) : panel);
    }
  };
  return {points, faces, panels, trianglePanels, strain, add, tri, quad, join};
}

function packed(mesh, optical) {
  const points = [], strain = [], remap = new Map(), normals = [];
  const indices = mesh.faces.map(i => {
    if (!remap.has(i)) {
      remap.set(i, points.length);
      points.push(mesh.points[i]);
      strain.push(round(mesh.strain[i]));
      normals.push([0, 0, 0]);
    }
    return remap.get(i);
  });
  for (let i = 0; i < indices.length; i += 3) {
    const [a, b, c] = indices.slice(i, i + 3);
    const p = points[a], q = points[b], r = points[c];
    const ux = q[0] - p[0], uy = q[1] - p[1], uz = q[2] - p[2];
    const vx = r[0] - p[0], vy = r[1] - p[1], vz = r[2] - p[2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    for (const j of [a, b, c]) {
      normals[j][0] += nx; normals[j][1] += ny; normals[j][2] += nz;
    }
  }
  const positions = points.flatMap(p => p.map(v => round(v * 10)));
  const unitNormals = normals.flatMap(([x, y, z]) => {
    const length = Math.hypot(x, y, z);
    return length > 0 ? [x, y, z].map(v => round(v / length, 6)) : [0, 1, 0];
  });
  const data = {positions, normals:unitNormals, indices, optical};
  if (mesh.panels.length) Object.assign(data, {
    strain, strain_unit:'percent', panels:mesh.panels, triangle_panels:mesh.trianglePanels
  });
  return data;
}

function mannequin() {
  const mesh = shell(), sides = 40;
  for (const profile of COLLIDERS) {
    let previous;
    for (const [y, cx, cz, rx, rz] of [...profile].reverse()) {
      const row = Array.from({length:sides}, (_, j) => {
        const a = TAU * j / sides;
        return mesh.add([cx + rx * Math.sin(a), y, cz + rz * Math.cos(a)]);
      });
      if (previous) mesh.join(previous, row);
      else {
        const cap = mesh.add([cx, y, cz]);
        row.forEach((p, j) => mesh.tri(cap, p, row[(j + 1) % sides]));
      }
      previous = row;
    }
    const [y, cx, cz] = profile[0], cap = mesh.add([cx, y, cz]);
    previous.forEach((p, j) => mesh.tri(cap, previous[(j + 1) % sides], p));
  }
  return packed(mesh, BODY_OPTICAL);
}

const SHAPES = {
  bella: {panels:['bella.frontSideDart','bella.back'], neck:[10.1,9,4], ease:1.8},
  breanna: {panels:['breanna.front','breanna.back'], neck:[7.4,6.9,2.4], ease:2.4,
            sleeve:['breanna.sleeve']},
  teagan: {panels:['teagan.front','teagan.back'], neck:[8.7,9.5,3], ease:2.8,
           sleeve:['teagan.sleeve']},
  sophie: {panels:['sophie.frontPanel','sophie.backPanel'], ease:1.85, skirt:true},
  sasha: {panels:['sasha.frontInside','sasha.backInside'], neck:[9.4,12,4.6], ease:2.1,
          skirt:true, sleeve:['library.sleeve']},
  sarah: {panels:['sarah.front','sarah.back'], ease:1.35, skirt:true, waist:true},
  sandy: {panels:['sandy.skirt','sandy.skirt'], ease:1.3, skirt:true, waist:true},
  titan: {panels:['titan.front','titan.back'], ease:1.25, waist:true},
  simone: {panels:['simon.frontRight','simon.back'], neck:[7.4,6.3,2], ease:3.05,
           sleeve:['simon.sleeve'], collar:'simon.collar', collarStand:'simon.collarStand'},
  jaeger: {panels:['jaeger.front','jaeger.back'], neck:[8.5,24,2.7], ease:3.35,
           sleeve:['jaeger.topsleeve','jaeger.undersleeve'],
           collar:'jaeger.collar', collarStand:'jaeger.collarStand'},
};

function material(fabric, tier, grain) {
  const warp = clamp(fabric.stretchWarp * tier.warp_scale, 12000, 900000);
  const weft = clamp(fabric.stretchWeft * tier.weft_scale, 8500, 820000);
  const shear = clamp(fabric.shearing * (.7 + .3 * tier.weft_scale), 10000, 350000);
  const sin = Math.sin(grain * Math.PI / 180), cos = Math.cos(grain * Math.PI / 180);
  // Rotate the orthotropic compliance tensor into the suspended fabric axes.
  const offAxis = (sin * cos) ** 2 / shear;
  const axial = cos ** 4 / warp + sin ** 4 / weft + offAxis;
  const lateral = sin ** 4 / warp + cos ** 4 / weft + offAxis;
  const coupling = 2 * (sin * cos) ** 2 * Math.sqrt(fabric.bendWarp * fabric.bendWeft);
  const bendAxial = (fabric.bendWarp * cos ** 4 + fabric.bendWeft * sin ** 4 + coupling)
                   / (1 + offAxis * 65000);
  const bendLateral = (fabric.bendWeft * cos ** 4 + fabric.bendWarp * sin ** 4 + coupling)
                     / (1 + offAxis * 65000);
  const load = fabric.weight / 160;
  const flexibility = 1 / (1 + bendAxial / (480 * load));
  const biasYield = clamp(offAxis * 12000, 0, .5);
  const recovery = tier.recovery_pct / 16.8 * Math.sqrt(30000 * lateral / (1 + 30000 * lateral));
  const retained = clamp(.99 - .58 * recovery - .32 * flexibility - biasYield * .3, .23, 1);
  return {axial, lateral, bendAxial, bendLateral, load, retained, flexibility,
          clearance:.37 + fabric.thickness * .05,
          buckling:(fabric.buckling + fabric.bucklingStiff) / 2, biasYield};
}

function cutShape(draft, shape) {
  const {id, pieces} = draft;
  const [front, back] = shape.panels.map(key => pieces[key]);
  const frontWidth = front.hem * (front.onFold ? 2 : front.cut);
  const backWidth = back.hem * (back.onFold ? 2 : back.cut);
  const bodyWidth = (front.width + back.width) / 2;
  let hem = frontWidth + backWidth, length = Math.max(front.height, back.height);
  if (id === 'sophie') length = (front.height + back.height) / 2 - 14;
  if (id === 'sasha') {
    const outside = pieces['sasha.frontOutsideBelow'], backOutside = pieces['sasha.backOutside'];
    hem += outside.hem * outside.cut + backOutside.hem * backOutside.cut;
  }
  if (id === 'sandy') {
    hem = TAU * front.width;
    length = front.height - front.innerRadius + pieces['sandy.waistband'].height / 2;
  }
  if (id === 'simone') {
    hem = front.hem + pieces['simon.frontLeft'].hem + backWidth;
  }
  if (id === 'jaeger') hem += pieces['jaeger.side'].hem * 2;
  const ease = shape.ease * clamp(bodyWidth / 24, .82, 1.18);
  return {hem, length, ease};
}

function panelAt(id, shape, j, row) {
  const a = angle(j + .5), front = Math.cos(a) >= 0, side = Math.sin(a);
  if (id === 'sophie' && row < 5) return front ? 'sophie.cup' : 'sophie.backStrap';
  if (id === 'sandy' && row === 0) return 'sandy.waistband';
  if (id === 'sasha' && Math.abs(side) > .63) {
    if (!front) return 'sasha.backOutside';
    return row < 12 ? 'sasha.frontOutsideAbove' : 'sasha.frontOutsideBelow';
  }
  if (id === 'simone') {
    if (front) return side > 0 ? 'simon.frontRight' : 'simon.frontLeft';
    if (row < 4) return 'simon.yoke';
  }
  if (id === 'jaeger' && Math.abs(side) > .94 && row >= 7) return 'jaeger.side';
  return shape.panels[front ? 0 : 1];
}

function upper(mesh, id, shape, cut, m, endY) {
  const fit = [[], []], rows = [];
  let levels;
  if (shape.waist) {
    const band = id === 'sandy' ? 104 - 3.6 : 101.6;
    levels = [104, band, 97.4, 94, 91, endY];
  } else if (id === 'sophie') {
    levels = [126.2, 123, 119.7, 116.2, 113.5, 110, 107, 104, 100, 96, 92, endY];
  } else {
    levels = [140.3, 139.5, 137.8, 135.6, 133.8, 131.3, 128.8, 126.2, 123.6,
              119.7, 116.2, 112.2, 108, 104, 100, 96, 92, 88.5, 85, endY];
    levels = levels.filter((y, i) => i === levels.length - 1 || y > endY + 1.6);
  }
  const openings = shape.neck && [SIDES / 4, SIDES * 3 / 4].map(center => ({
    left:center - 7, right:center + 7, top:2, bottom:8
  }));
  levels.forEach((level, row) => {
    const ring = Array.from({length:SIDES}, (_, j) => {
      const a = angle(j), s = Math.sin(a), c = Math.cos(a);
      let y = level, restEase = cut.ease;
      if (shape.neck && row < 9) {
        const [width, frontDrop, backDrop] = shape.neck;
        const neckline = (c >= 0 ? frontDrop : backDrop) * Math.abs(c) ** 2;
        y -= neckline * (1 - row / 9);
        y += Math.max(0, .95 - Math.abs(row - 1) * .32) * Math.abs(s) ** 6;
        const support = section(torso, y);
        const shoulderWidth = mix(width, Math.max(17.7, support[2]), Math.min(1, row / 2));
        const depth = mix(c >= 0 ? 7.8 : 6.7, support[3], Math.min(1, row / 3));
        const rx = shoulderWidth + .8 * m.retained;
        const rz = depth + .7 * m.retained;
        return mesh.add([s * rx, y, support[1] + c * rz]);
      }
      if (id === 'sophie' && row < 4) {
        const cup = c >= 0 ? -5 * c ** 9 - 3.2 * Math.abs(s) ** 4 : -6.5;
        y += cup * (1 - row / 4) ** 2;
      }
      const [, cz, rx, rz] = section(torso, Math.max(84.7, y));
      if (shape.waist && row === 0) restEase *= .52;
      if (id === 'jaeger' && y < 113) restEase *= 1.15;
      if (id === 'teagan' && y <= 112 && y >= 99) restEase *= 1.2;
      const restX = rx + restEase, restZ = rz + restEase * .78;
      const near = m.clearance + .34;
      const radX = rx + near + Math.max(0, restEase - near) * m.retained;
      const radZ = rz + near + Math.max(0, restEase * .78 - near) * m.retained;
      if ((y >= 100 && y <= 120) || (shape.waist && y > 91)) {
        fit[0].push([s * restX, y, cz + c * restZ]);
        fit[1].push(mesh.points.length);
      }
      const estimate = Math.max(0, (ellipsePerimeter(restX, restZ) /
                                   ellipsePerimeter(radX, radZ) - 1) * 100);
      return mesh.add([s * radX, y, cz + c * radZ], estimate);
    });
    if (row) {
      const previous = rows.at(-1);
      for (let j = 0; j < SIDES; j++) {
        if (openings && openings.some(h => row > h.top && row <= h.bottom && j >= h.left && j < h.right)) continue;
        const k = (j + 1) % SIDES;
        mesh.quad(previous[j], ring[j], previous[k], ring[k], panelAt(id, shape, j, row - 1));
      }
    }
    rows.push(ring);
  });
  return {rows, openings, fit};
}

function armhole(rows, {left, right, top, bottom}) {
  const boundary = [];
  for (let j = left; j < right; j++) boundary.push(rows[top][j]);
  for (let r = top; r < bottom; r++) boundary.push(rows[r][right]);
  for (let j = right; j > left; j--) boundary.push(rows[bottom][j]);
  for (let r = bottom; r > top; r--) boundary.push(rows[r][left]);
  return boundary;
}

function addSleeve(mesh, opening, side, pieces, m, id) {
  let last = opening;
  const sleeve = pieces[0];
  const capY = 132;
  const cuffY = clamp(capY - (sleeve.height - 2) * .80, 87, 118);
  const crossEase = clamp((sleeve.width - 30) * .10 + 1.15, 1, 2.5) * m.retained;
  const n = Math.max(7, Math.ceil((capY - cuffY) / 1.7));
  for (let i = 1; i <= n; i++) {
    const t = i / n, bl = Math.min(1, t * 2.6), y = mix(capY - 8, cuffY, t);
    const [cx, cz, rx, rz] = section(arm, y);
    const ring = opening.map((index, j) => {
      const a = side * (Math.PI * .34 - TAU * j / opening.length);
      const widen = id === 'jaeger' ? .85 : .35;
      const ease = m.clearance + .55 + crossEase + widen;
      const radial = (rx + ease) * Math.cos(a);
      const p = [side * (cx + radial), y + .38 * radial, cz + (rz + ease) * Math.sin(a)];
      return mesh.add(lerp3(mesh.points[index], p, bl), (1 - m.retained) * 2);
    });
    mesh.join(last, ring, j => {
      if (id === 'simone' && i === n) return 'simon.cuff';
      return pieces.length > 1 && j > ring.length / 2 ? pieces[1].key : sleeve.key;
    });
    last = ring;
  }
}

function addStraps(mesh, row, draft) {
  const width = clamp(draft.pieces['sophie.backStrap'].width * .085, 1.5, 2.1);
  for (const side of [1, -1]) {
    const [a, b, c, d] = side > 0 ? [7, 8, 25, 24] : [56, 57, 40, 39];
    let previous = [row[b], row[a]];
    for (let step = 1; step <= 12; step++) {
      const t = step / 12;
      const ring = step === 12 ? [row[d], row[c]] : [0, 1].map(j => {
        const p = mesh.points[row[j ? a : b]], q = mesh.points[row[j ? c : d]];
        const point = lerp3(p, q, t), bridge = Math.sin(Math.PI * t);
        const across = side * 12.7 + (.5 - j) * width;
        point[0] = mix(point[0], across, bridge);
        point[1] += (141.4 - (p[1] + q[1]) / 2) * bridge;
        return mesh.add(point);
      });
      mesh.quad(previous[0], ring[0], previous[1], ring[1], 'sophie.backStrap');
      previous = ring;
    }
  }
}

function addCollar(mesh, row, shape, pieces, m) {
  const stand = pieces[shape.collarStand], fall = pieces[shape.collar];
  const standHeight = clamp(stand.height * .5, 1.3, 2.1);
  const fallWidth = clamp(fall.height * .62, 2.7, 4.7);
  const inset = shape.collar.startsWith('jaeger') ? 10 : 4;
  let last = row.slice(inset, SIDES - inset + 1);
  for (const fold of [false, true]) {
    const next = last.map((index, j) => {
      const p = mesh.points[index].slice(), a = angle(j + inset);
      p[1] += fold ? -fallWidth * (1 + .5 * Math.abs(Math.sin(a)) * (Math.cos(a) > 0)) : standHeight;
      const outset = fold ? fallWidth * .51 : m.clearance * .22;
      p[0] += outset * Math.sin(a);
      p[2] += outset * Math.cos(a);
      return mesh.add(p);
    });
    for (let j = 0; j < next.length - 1; j++) {
      mesh.quad(last[j + 1], next[j + 1], last[j], next[j], fold ? shape.collar : shape.collarStand);
    }
    last = next;
  }
}

// Relax a hanging strip for the mean ring of each span. The energy has a hinge
// memory, neighbour bending, and gravitational potential for the suspended cloth.
function relaxHinges(n, restAngle, span, m) {
  const angles = Array(n).fill(restAngle), extension = [];
  const hinge = .76 + m.bendAxial / 370;
  const smooth = .65 + m.bendAxial / 2100;
  for (let iteration = 0; iteration < 40; iteration++) {
    for (let i = 0; i < n; i++) {
      const hanging = 1 - i / n;
      const load = 7.1 * m.load * (1 + 2.5 * m.biasYield) * (.22 + .78 * hanging);
      const theta = angles[i], left = i ? angles[i - 1] : restAngle;
      const right = i < n - 1 ? angles[i + 1] : theta;
      const gradient = hinge * (theta - restAngle) + smooth * (2 * theta - left - right)
                     + load * Math.sin(theta);
      const curvature = hinge + 2 * smooth + load * Math.cos(theta);
      angles[i] = clamp(theta - .8 * gradient / curvature, -.44, 1.21);
      extension[i] = span * (1 + clamp(m.axial * 9800 * m.load * hanging
                                      * (.035 + .965 * m.flexibility ** 1.6), 0, .16));
    }
  }
  return [angles, extension];
}

function ringProfile(rx, rz, length, waves) {
  const make = amplitude => Array.from({length:SIDES}, (_, j) => {
    const a = angle(j), phase = waves * (a - Math.PI / 2);
    const bump = amplitude * (Math.cos(phase) - .86);
    return [(rx + bump) * Math.sin(a), (rz + bump) * Math.cos(a)];
  });
  if (!waves || length <= ellipsePerimeter(rx, rz)) return {ring:make(0), amplitude:0};
  let low = 0, high = Math.min(rx, rz) * .47;
  for (let iteration = 0; iteration < 16; iteration++) {
    const value = (low + high) / 2, points = make(value);
    const circumference = points.reduce((sum, p, j) => {
      const q = points[(j + 1) % SIDES];
      return sum + Math.hypot(p[0] - q[0], p[1] - q[1]);
    }, 0);
    if (circumference < length) low = value;
    else high = value;
  }
  return {ring:make((low + high) / 2), amplitude:(low + high) / 2};
}

function addSkirt(mesh, last, cut, shape, m, draft, supportY, flatLength) {
  const n = Math.max(16, Math.ceil(flatLength / 2.5));
  const [, cz, bodyX, bodyZ] = section(torso, supportY);
  const rx = bodyX + m.clearance + .4 + cut.ease * m.retained * .45;
  const rz = bodyZ + m.clearance + .4 + cut.ease * m.retained * .35;
  const startC = ellipsePerimeter(rx, rz);
  const endC = cut.hem;
  const riseRadius = (endC - startC) / TAU;
  const restAngle = Math.asin(clamp(riseRadius / flatLength, -.09, .91));
  const [angles, lengths] = relaxHinges(n, restAngle, flatLength / n, m);
  // Balance circumferential bending against gravity. The latter favours a
  // shorter buckle wavelength when a free edge has excess cloth.
  const loadOverBend = 4700 * m.load / (m.bendLateral * (1 + 2 * m.buckling) + 80);
  // A closed two-sided cut favours a bilateral mode about the centre front.
  const waves = 2 * Math.round(clamp(1.4 * loadOverBend ** .34, 1, 6));
  let y = supportY, radius = 0, ring;
  for (let i = 0; i < n; i++) {
    const t = (i + 1) / n;
    y -= lengths[i] * Math.cos(angles[i]);
    radius += lengths[i] * Math.sin(angles[i]);
    const rounded = 1 - .34 * t * clamp(riseRadius / 22, 0, 1);
    const shapeX = rx + radius * rounded, shapeZ = rz + radius;
    const perimeter = mix(startC, endC, t) * (1 + Math.min(.03, m.lateral * 2100) * t);
    const contour = ringProfile(shapeX, shapeZ, perimeter, waves);
    const s = (lengths[i] * Math.cos(angles[i]) / (flatLength / n) - Math.cos(angles[i])) * 100;
    ring = contour.ring.map(([x, z], j) => {
      const dip = .13 * contour.amplitude * Math.sin(waves * angle(j) + .34);
      return mesh.add([x, y + dip * t, z + cz], Math.max(0, s));
    });
    mesh.join(last, ring, j => panelAt(draft.id, shape, j, i + 12));
    last = ring;
  }
  return {hem:[ring], flatWidth:endC / 2};
}

function addLegs(mesh, waistRing, shape, cut, m) {
  // A shared crotch seam divides the pelvis ring into two welded leg tubes.
  const rightOutside = waistRing.slice(0, SIDES / 2 + 1);
  const leftOutside = waistRing.slice(SIDES / 2).concat(waistRing[0]);
  const front = mesh.points[waistRing[0]], back = mesh.points[waistRing[SIDES / 2]];
  const bridge = Array.from({length:SIDES / 2 - 1}, (_, j) => {
    const t = (j + 1) / (SIDES / 2), p = lerp3(front, back, t);
    p[1] = mix(73.4, p[1], Math.abs(2 * t - 1) ** 4);
    return mesh.add(p);
  });
  const hem = [];
  for (const side of [1, -1]) {
    const baseline = side > 0 ? rightOutside.concat([...bridge].reverse()) : leftOutside.concat(bridge);
    let last = baseline;
    const n = 40, top = 76, bottom = clamp(104 - cut.length, 2.8, 6.5);
    for (let i = 1; i <= n; i++) {
      const t = i / n, y = mix(top, bottom, t), [cx, cz, rx, rz] = section(leg, y);
      const drape = clamp((cut.hem / 4 - 17) * .11, .85, 2.4);
      const ease = m.clearance + .54 + drape * m.retained + (y < 12 ? 1.15 : 0);
      const blend = Math.min(1, i / 5);
      const ring = baseline.map((index, j) => {
        const a = angle(j) + (side > 0 ? 0 : Math.PI);
        const lateral = Math.sin(a);
        const width = lateral * side < 0 ? Math.min(rx + ease, cx - .16) : rx + ease;
        const p = [side * cx + width * lateral, y, cz + (rz + ease) * Math.cos(a)];
        return mesh.add(lerp3(mesh.points[index], p, blend), (1 - m.retained) * 3);
      });
      mesh.join(last, ring, j => panelAt('titan', shape, j + (side > 0 ? 0 : SIDES / 2), 11));
      last = ring;
    }
    hem.push(last);
  }
  return {hem, flatWidth:cut.hem / 2};
}

// Check the skin over triangle interiors as well as at vertices.
const CONTACT_SAMPLES = [
  [.5,.5,0], [0,.5,.5], [.5,0,.5], [1/3,1/3,1/3],
  [.75,.25,0], [.25,.75,0], [0,.75,.25], [0,.25,.75], [.75,0,.25], [.25,0,.75]
];
function triangleSample(a, b, c, [u, v, w]) {
  return [u*a[0] + v*b[0] + w*c[0], u*a[1] + v*b[1] + w*c[1], u*a[2] + v*b[2] + w*c[2]];
}

const CELL_CM = 3.5;

function triangleBounds(points) {
  const [a, b, c] = points;
  return [a.map((v, i) => Math.min(v, b[i], c[i])), a.map((v, i) => Math.max(v, b[i], c[i]))];
}

function* cells([min, max]) {
  const a = min.map(v => Math.floor(v / CELL_CM)), b = max.map(v => Math.floor(v / CELL_CM));
  for (let x = a[0]; x <= b[0]; x++) {
    for (let y = a[1]; y <= b[1]; y++) {
      for (let z = a[2]; z <= b[2]; z++) yield [x, y, z].join(',');
    }
  }
}

function indexBody(body) {
  const {positions, indices} = body;
  const point = i => positions.slice(i * 3, i * 3 + 3).map(v => v / 10);
  const grid = new Map();
  for (let i = 0; i < indices.length; i += 3) {
    const points = indices.slice(i, i + 3).map(point), bounds = triangleBounds(points);
    const normal = cross(subtract(points[1], points[0]), subtract(points[2], points[0]));
    const length = Math.hypot(...normal) || 1;
    const cell = {points, bounds, normal:normal.map(v => v / length)};
    for (const key of cells(bounds)) {
      if (!grid.has(key)) grid.set(key, []);
      grid.get(key).push(cell);
    }
  }
  return grid;
}

function segmentHit(p, q, [a, b, c]) {
  const direction = subtract(q,p), e1 = subtract(b,a), e2 = subtract(c,a);
  const h = cross(direction,e2), determinant = dot(e1,h);
  if (Math.abs(determinant) < 1e-10) return null;
  const s = subtract(p,a), u = dot(s,h) / determinant;
  if (u < 0 || u > 1) return null;
  const k = cross(s,e1), v = dot(direction,k) / determinant;
  if (v < 0 || u + v > 1) return null;
  const t = dot(e2,k) / determinant;
  return t >= 0 && t <= 1 ? [t, u, v] : null;
}

function contactFace(face, bodyGrid) {
  const bounds = triangleBounds(face), [min, max] = bounds;
  const candidates = new Set();
  for (const key of cells(bounds)) for (const item of bodyGrid.get(key) || []) candidates.add(item);
  for (const {points, bounds:[lo, hi], normal} of candidates) {
    if (min.some((v, i) => v > hi[i] || max[i] < lo[i])) continue;
    for (let i = 0; i < 3; i++) {
      const j = (i + 1) % 3;
      const edge = segmentHit(face[i], face[j], points);
      if (edge) {
        const weights = [0,0,0];
        weights[i] = 1 - edge[0];
        weights[j] = edge[0];
        return {weights, normal};
      }
      const fromBody = segmentHit(points[i], points[j], face);
      if (fromBody) {
        const [, u, v] = fromBody;
        return {weights:[1-u-v, u, v], normal};
      }
    }
  }
  return null;
}

function shiftFace(face, weights, from, to) {
  const scale = 1 / weights.reduce((sum, value) => sum + value * value, 0);
  face.forEach((point, i) => {
    const weight = scale * weights[i];
    for (let axis = 0; axis < 3; axis++) point[axis] += (to[axis] - from[axis]) * weight;
  });
}

function contact(mesh, clearance, bodyGrid) {
  const {faces, points} = mesh;
  const rest = points.map(p => p.slice());
  const used = [...new Set(faces)];
  used.forEach(i => project(points[i], clearance));
  for (let pass = 0; pass < 15; pass++) {
    let moved = false;
    for (let i = 0; i < faces.length; i += 3) {
      const a = points[faces[i]], b = points[faces[i + 1]], c = points[faces[i + 2]];
      for (const weights of CONTACT_SAMPLES) {
        const p = triangleSample(a, b, c, weights);
        if (gap(p) >= .10 && p[1] >= .10) continue;
        const q = p.slice();
        project(q, Math.max(.28, clearance * .72));
        shiftFace([a,b,c], weights, p, q);
        moved = true;
      }
    }
    if (!moved) break;
    used.forEach(i => project(points[i], clearance));
  }
  let intersections = 0;
  for (let pass = 0; pass < 10; pass++) {
    intersections = 0;
    for (let i = 0; i < faces.length; i += 3) {
      const face = [points[faces[i]], points[faces[i + 1]], points[faces[i + 2]]];
      const hit = contactFace(face, bodyGrid);
      if (!hit) continue;
      intersections++;
      if (pass === 9) continue;
      const p = triangleSample(...face, hit.weights);
      const q = p.map((value, axis) => value + hit.normal[axis] * clearance);
      project(q, clearance);
      shiftFace(face, hit.weights, p, q);
    }
    if (!intersections) break;
    used.forEach(i => project(points[i], clearance));
  }
  if (intersections) throw Error('The garment could not clear the mannequin');

  let minimum = Infinity, vertices = 0, samples = 0;
  for (const i of used) {
    const value = gap(points[i]);
    minimum = Math.min(minimum, value);
    if (value < -1e-5) vertices++;
  }
  for (let i = 0; i < faces.length; i += 3) {
    const a = points[faces[i]], b = points[faces[i + 1]], c = points[faces[i + 2]];
    for (const weights of CONTACT_SAMPLES) {
      const value = gap(triangleSample(a, b, c, weights));
      minimum = Math.min(minimum, value);
      if (value < -1e-5) samples++;
    }
    for (let j = 0; j < 3; j++) {
      const u = faces[i + j], v = faces[i + (j + 1) % 3];
      const initial = distance(rest[u], rest[v]);
      if (initial < .05) continue;
      const stretch = 100 * (distance(points[u], points[v]) / initial - 1);
      mesh.strain[u] = Math.max(mesh.strain[u], stretch);
      mesh.strain[v] = Math.max(mesh.strain[v], stretch);
    }
  }
  return {penetrating_vertices:vertices, penetrating_samples:samples,
          intersecting_triangles:intersections, min_body_clearance_mm:round(minimum * 10)};
}

function measure(mesh, drape, contactMetrics, fit, supportY, countFolds) {
  const hems = drape.hem.map(row => row.map(i => mesh.points[i]));
  const hemPoints = hems.flat();
  const x = hemPoints.map(p => p[0]);
  const width = Math.max(...x) - Math.min(...x);
  const meanY = hemPoints.reduce((sum, p) => sum + p[1], 0) / hemPoints.length;
  let folds = 0;
  if (countFolds) {
    for (const ring of hems) {
      const meanZ = ring.reduce((sum, p) => sum + p[2], 0) / ring.length;
      const radius = ring.map(([x, , z], i) => {
        const a = angle(i);
        const expected = 1 / Math.hypot(Math.sin(a) / 1.09, Math.cos(a));
        return Math.hypot(x, z - meanZ) / expected;
      });
      folds += radius.filter((r, i) => {
        const at = k => radius[(i + k + radius.length) % radius.length];
        return r >= at(-1) && r > at(1) && r - (at(-3) + at(3)) / 2 > .13;
      }).length;
    }
  }
  let rest = 0, recovered = 0, meanGap = 0;
  fit[1].forEach((index, i) => {
    const p = mesh.points[index], target = fit[0][i];
    const g = gap(p, [torso]), r = gap(target, [torso]);
    meanGap += g;
    rest += Math.hypot(target[0], target[2]);
    recovered += Math.max(0, r - g);
  });
  return {
    drape_ratio:round(clamp(1 - width / drape.flatWidth, 0, 1), 4),
    hem_width_cm:round(width), flat_hem_width_cm:round(drape.flatWidth),
    vertical_drop_cm:round(supportY - meanY), fold_count:folds,
    stretch_recovery_drop_pct:round(100 * recovered / Math.max(1, rest)),
    mean_body_gap_cm:round(meanGap / Math.max(1, fit[1].length)),
    ...contactMetrics
  };
}

let cachedMannequin, bodyGrid;
function makeScene(draft, fabric, tier, grain) {
  const id = draft.id, shape = SHAPES[id], cut = cutShape(draft, shape);
  const m = material(fabric, tier, grain), mesh = shell();
  const hang = cut.length * clamp(m.axial * 3900 * m.load * m.flexibility ** 1.5, 0, .05);
  const supportY = id === 'titan' ? 90.3 : shape.skirt ? 88.5
                 : Math.max(78, 140.3 - cut.length - hang);
  const {rows, openings, fit} = upper(mesh, id, shape, cut, m, supportY);
  const last = rows.at(-1);
  let drape = {hem:[last], flatWidth:cut.hem / 2};
  if (shape.sleeve) {
    openings.forEach((opening, i) => {
      addSleeve(mesh, armhole(rows, opening), i === 0 ? 1 : -1,
                shape.sleeve.map(key => draft.pieces[key]), m, id);
    });
  }
  if (shape.collar) addCollar(mesh, rows[0], shape, draft.pieces, m);
  if (id === 'sophie') addStraps(mesh, rows[0], draft);
  if (shape.skirt) {
    const aboveSupport = shape.waist ? 104 - supportY : id === 'sasha' ? 140.3 - supportY : 104 - supportY;
    const fall = clamp(cut.length - aboveSupport, 26, 77);
    drape = addSkirt(mesh, last, cut, shape, m, draft, supportY, fall);
  }
  if (id === 'titan') drape = addLegs(mesh, last, shape, cut, m);
  cachedMannequin ??= mannequin();
  bodyGrid ??= indexBody(cachedMannequin);
  const contactMetrics = contact(mesh, m.clearance, bodyGrid);
  const metricSupportY = shape.waist || shape.skirt ? 104 : 140.3;
  const metrics = measure(mesh, drape, contactMetrics, fit, metricSupportY, shape.skirt);
  return {body:cachedMannequin, garment:packed(mesh, fabric.optical),
          body_measurements_mm:BODY_MM, metrics};
}
"""


_DRAFT = r"""
const fs = require('node:fs');
const path = require('node:path');

const DRAFT_MEASUREMENTS = {
  ankle:228, biceps:295, bustFront:500, bustPointToUnderbust:94, bustSpan:174,
  chest:BODY_MM.bust, crossSeam:720, crossSeamFront:350, crotchDepth:282, heel:304,
  highBust:868, highBustFront:441, hips:BODY_MM.hip, hpsToBust:222,
  hpsToWaistBack:363, hpsToWaistFront:380, inseam:766, knee:354, neck:358,
  seat:BODY_MM.hip, seatBack:533, shoulderSlope:13, shoulderToElbow:315,
  shoulderToShoulder:BODY_MM.shoulder_width, shoulderToWrist:553, underbust:814, upperLeg:582,
  waist:BODY_MM.waist, waistBack:368.3, waistToArmpit:216, waistToFloor:1040,
  waistToHips:155, waistToKnee:600, waistToSeat:172, waistToUnderbust:95,
  waistToUpperLeg:258, wrist:170
};
const DRAFT_OPTIONS = {
  bella:{bellaSleeve:false}, teagan:{fitWaist:true}, sasha:{sleeveLengthBonus:-.32},
  sarah:{length:.56}
};

function horizontalSpan(contour, y) {
  const crossings = [];
  for (let i = 1; i < contour.length; i++) {
    const a = contour[i - 1], b = contour[i];
    if ((a[1] > y) !== (b[1] > y)) crossings.push(mix(a[0], b[0], (y - a[1]) / (b[1] - a[1])));
  }
  return crossings.length ? Math.max(...crossings) - Math.min(...crossings) : 0;
}

function netPart(part) {
  const contour = part.contours[0]?.points_cm;
  const xs = contour?.map(p => p[0]), ys = contour?.map(p => p[1]);
  const left = xs ? Math.min(...xs) : part.box[0] / 10;
  const bottom = ys ? Math.min(...ys) : -(part.box[1] + part.box[3]) / 10;
  const width = xs ? Math.max(...xs) - left : part.box[2] / 10;
  const height = ys ? Math.max(...ys) - bottom : part.box[3] / 10;
  const cutting = part.materials.fabric || Object.values(part.materials)[0] || [];
  const cut = cutting.reduce((sum, entry) => sum + entry.cut, 0) || 1;
  const onFold = Boolean(part.onFold || cutting.some(row => row.onFold));
  const hem = contour ? Math.max(...[.02,.045,.075,.105].map(t => horizontalSpan(contour, bottom + height * t))) : width;
  const stride = contour ? Math.max(1, Math.ceil(contour.length / 100)) : 1;
  const outline = contour?.filter((_, i) => i % stride === 0 || i === contour.length - 1)
                           .map(([x, y]) => [round(x - left, 4), round(y - bottom, 4)]) || [];
  return {key:part.key, width:round(width, 4), height:round(height, 4), cut, onFold,
          hem:hem > 0 ? round(hem, 4) : width, outline};
}

function draftFor(id) {
  const config = new FreeSewingAtlas.designs[id]().getConfig();
  const measurements = Object.fromEntries(config.measurements.filter(key => key in DRAFT_MEASUREMENTS)
                                                              .map(key => [key, DRAFT_MEASUREMENTS[key]]));
  const options = DRAFT_OPTIONS[id] || {};
  const settings = {measurements, options};
  const draft = PatternEngine.draft(id, settings);
  const pieces = Object.fromEntries(draft.parts.filter(p => p.visible).map(p => [p.key, netPart(p)]));
  if (id === 'sandy') pieces['sandy.skirt'].innerRadius = pieces['sandy.waistband'].width / TAU;
  return {id, settings, pieces};
}

try {
  const request = JSON.parse(fs.readFileSync(0, 'utf8'));
  console.log = console.error;
  require(path.join(request.assets, 'freesewing.min.js'));
  require(path.join(request.assets, 'pattern_engine.js'));
  const drafts = Object.fromEntries(request.slugs.map(id => [id, draftFor(id)]));
  const scene = makeScene(drafts[request.slugs[0]], request.fabric, request.tier, request.grain);
  process.stdout.write(JSON.stringify([drafts, scene]));
} catch (error) {
  process.stderr.write(String(error.message));
  process.exitCode = 2;
}
"""


def _glb(scene, receipt):
    binary = bytearray()
    views, accessors, meshes, materials = [], [], [], []

    def accessor(values, code, component_type, kind, target):
        start = len(binary)
        binary.extend(struct.pack(f"<{len(values)}{code}", *values))
        views.append(dict(buffer=0, byteOffset=start, byteLength=len(binary) - start, target=target))
        binary.extend(b"\0" * (-len(binary) % 4))
        count = len(values) if kind == "SCALAR" else len(values) // 3
        accessors.append(dict(bufferView=len(views) - 1, componentType=component_type,
                              type=kind, count=count))
        return len(accessors) - 1

    for key, name in (("body", "165 cm mannequin"), ("garment", receipt["en_label"])):
        mesh = scene[key]
        pos_m = [value / 1000 for value in mesh["positions"]]
        pos = accessor(pos_m, "f", 5126, "VEC3", 34962)
        accessors[pos]["min"] = [min(pos_m[axis::3]) for axis in range(3)]
        accessors[pos]["max"] = [max(pos_m[axis::3]) for axis in range(3)]
        normals = accessor(mesh["normals"], "f", 5126, "VEC3", 34962)
        index_type = ("H", 5123) if len(pos_m) // 3 <= 65536 else ("I", 5125)
        indices = accessor(mesh["indices"], *index_type, "SCALAR", 34963)
        optical = mesh["optical"]
        materials.append(dict(
            name=name if key == "body" else receipt["fabric"]["label"],
            pbrMetallicRoughness=dict(baseColorFactor=[*optical["color"], optical["alpha"]],
                                      metallicFactor=0, roughnessFactor=optical["rough"]),
            alphaMode="BLEND" if optical["alpha"] < 1 else "OPAQUE",
            doubleSided=key == "garment",
        ))
        meshes.append(dict(name=name, primitives=[dict(
            attributes=dict(POSITION=pos, NORMAL=normals), indices=indices,
            material=len(materials) - 1, mode=4,
        )]))

    document = dict(
        asset=dict(version="2.0", generator="check-garment sloper-3d"), scene=0,
        scenes=[dict(nodes=[0, 1])], nodes=[dict(name=m["name"], mesh=i) for i, m in enumerate(meshes)],
        meshes=meshes, materials=materials, accessors=accessors, bufferViews=views,
        buffers=[dict(byteLength=len(binary))],
        extras=dict(contract=CONTRACT, sloper=receipt["sloper"], fit_verified=False),
    )
    chunk = _json(document).encode("utf-8")
    chunk += b" " * (-len(chunk) % 4)
    length = 12 + 8 + len(chunk) + 8 + len(binary)
    return (struct.pack("<4sII", b"glTF", 2, length)
            + struct.pack("<I4s", len(chunk), b"JSON") + chunk
            + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def _studio_triangle(canvas, depth, points, color, alpha, clip):
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = sorted(points, key=lambda p: p[1])
    left, top, right, bottom = clip
    if y2 - y0 < 1e-6:
        return
    width = right - left
    keep = 1 - alpha
    tint = [channel * alpha for channel in color]
    for y in range(max(top, math.ceil(y0)), min(bottom, math.ceil(y2))):
        t = (y - y0) / (y2 - y0)
        xa, za = x0 + (x2 - x0) * t, z0 + (z2 - z0) * t
        if y < y1:
            t = (y - y0) / (y1 - y0)
            xb, zb = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        else:
            t = (y - y1) / (y2 - y1)
            xb, zb = x1 + (x2 - x1) * t, z1 + (z2 - z1) * t
        if abs(xb - xa) < 1e-6:
            continue
        start = max(left, math.ceil(min(xa, xb)))
        stop = min(right, math.ceil(max(xa, xb)))
        step = (zb - za) / (xb - xa)
        for x in range(start, stop):
            z = za + (x - xa) * step
            at = (y - top) * width + (x - left)
            if z < depth[at]:
                continue
            i = (y * canvas.w + x) * 3
            if alpha == 1:
                depth[at] = z
                canvas.buf[i:i + 3] = color
            else:
                canvas.buf[i] = round(canvas.buf[i] * keep + tint[0])
                canvas.buf[i + 1] = round(canvas.buf[i + 1] * keep + tint[1])
                canvas.buf[i + 2] = round(canvas.buf[i + 2] * keep + tint[2])


def _draw_angle(canvas, scene, rect, yaw):
    left, top, right, bottom = rect
    canvas.fill_vgrad(*rect, (245, 246, 247), (224, 230, 235))
    canvas.draw_ellipse_shadow((left + right) // 2, bottom - 37, 73, 12)
    sine, cosine = math.sin(yaw), math.cos(yaw)
    scale = min((bottom - top - 92) / 1650, (right - left - 18) / 1130)
    cx = (left + right) * .5
    cy = bottom - 40
    depth = array("f", [-math.inf]) * ((right - left) * (bottom - top))
    translucent = []
    for mesh in (scene["body"], scene["garment"]):
        opt = mesh["optical"]
        positions = mesh["positions"]
        normals = mesh["normals"]
        vertices = []
        for i in range(0, len(positions), 3):
            x, y, z = positions[i:i + 3]
            nx, ny, nz = normals[i:i + 3]
            vertices.append((cx + scale * (x * cosine + z * sine), cy - scale * y,
                             z * cosine - x * sine, nx * cosine + nz * sine, ny, nz * cosine - nx * sine))
        indices = mesh["indices"]
        for i in range(0, len(indices), 3):
            a, b, c = (vertices[k] for k in indices[i:i + 3])
            nx, ny, nz = (sum(p[j] for p in (a, b, c)) / 3 for j in (3, 4, 5))
            if nz < 0:
                nx, ny, nz = -nx, -ny, -nz
            key = max(0, -.41 * nx + .54 * ny + .73 * nz)
            fill = max(0, .82 * nx - .17 * ny + .55 * nz)
            gloss = opt["sheen"] * max(0, .2 * ny + .8 * nz) ** (5 + 8 * (1 - opt["rough"]))
            light = .57 + .40 * key + .16 * fill + .27 * gloss
            color = bytes(min(255, round(255 * value * light)) for value in opt["color"])
            points = a[:3], b[:3], c[:3]
            if opt["alpha"] >= 1:
                _studio_triangle(canvas, depth, points, color, 1, rect)
            else:
                translucent.append(((a[2] + b[2] + c[2]) / 3, points, color, opt["alpha"]))
    translucent.sort(key=lambda row: row[0])
    for _, points, color, alpha in translucent:
        _studio_triangle(canvas, depth, points, color, alpha, rect)


def _draw_piece(canvas, piece, x, y, w, h):
    ink, muted = (50, 68, 79), (83, 97, 107)
    canvas.stroke_rect(x, y, x + w, y + h, (215, 220, 220))
    scale = min((w - 26) / piece["width"], (h - 57) / piece["height"])
    ox = x + (w - piece["width"] * scale) * .5
    oy = y + 28 + (h - 53 + piece["height"] * scale) * .5
    outline = piece["outline"]
    if not outline:
        width, height = piece["width"], piece["height"]
        outline = [(0, 0), (width, 0), (width, height), (0, height), (0, 0)]
    for (a, b), (c, d) in zip(outline, outline[1:]):
        canvas.draw_line(ox + a * scale, oy - b * scale, ox + c * scale, oy - d * scale, ink, thickness=2)
    name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", piece["key"].split(".")[-1])
    canvas.draw_text(x + 8, y + 9, name[:24], ink, scale=1)
    dims = f'{piece["width"] * 10:.0f} X {piece["height"] * 10:.0f} MM'
    canvas.draw_text(x + 8, y + h - 14, dims, muted, scale=1)


def _snapshot(scene, draft, receipt):
    from .renderer import CanvasRGB

    canvas = CanvasRGB(1600, 900)
    ink, secondary = (30, 36, 39), (73, 87, 96)
    canvas.draw_text(26, 26, receipt["en_label"], ink, scale=3)
    subtitle = f'{receipt["fabric"]["label"]}  /  {receipt["erp_stretch"]} stretch  /  {receipt["grain_deg"]} DEG'
    canvas.draw_text(27, 64, subtitle, secondary, scale=2)

    stage_top, stage_bottom = 96, 793
    for i, (label, yaw) in enumerate((("FRONT", 0), ("45 DEG SIDE", math.pi / 4), ("BACK", math.pi))):
        x = 26 + i * 380
        _draw_angle(canvas, scene, (x, stage_top, x + 369, stage_bottom), yaw)
        canvas.draw_text(x + 15, stage_top + 15, label, ink, scale=2)

    panel_x = 1173
    canvas.draw_text(panel_x, stage_top + 15, "NET PATTERN", ink, scale=2)
    live = set(scene["garment"]["panels"])
    pieces = sorted((p for p in draft["pieces"].values() if p["key"] in live),
                    key=lambda p: p["width"] * p["height"], reverse=True)[:8]
    columns = 2 if len(pieces) > 2 else 1
    rows = (len(pieces) + columns - 1) // columns
    tile_h = min(305, 644 // rows)
    tile_w = 402 // columns
    for i, piece in enumerate(pieces):
        _draw_piece(canvas, piece, panel_x + (i % columns) * tile_w,
                    stage_top + 41 + (i // columns) * tile_h, tile_w - 10, tile_h - 8)

    canvas.fill_rect(26, 814, 1574, 878, (232, 234, 232))
    metrics = scene["metrics"]
    cells = (
        ("HEM WIDTH", f'{metrics["hem_width_cm"]:.2f} CM'),
        ("VERTICAL DROP", f'{metrics["vertical_drop_cm"]:.2f} CM'),
        ("DRAPE RATIO", f'{metrics["drape_ratio"]:.1%}'),
        ("HEM FOLDS", str(metrics["fold_count"])),
        ("BODY GAP", f'{metrics["mean_body_gap_cm"]:.2f} CM'),
    )
    for i, (label, value) in enumerate(cells):
        x = 44 + 308 * i
        canvas.draw_text(x, 824, label, secondary, scale=1)
        canvas.draw_text(x, 844, value, ink, scale=2)
    return canvas.to_png_bytes()


_VIEW = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fabric drape</title>
<style>
  :root {color-scheme:light;font:14px system-ui,sans-serif;color:#1f2426;background:#f7f5f0}
  *,*::before,*::after {box-sizing:border-box}
  body {margin:0;overflow:hidden}
  .workbench {height:100dvh;min-height:320px;display:flex;flex-direction:column}
  header {min-height:46px;padding:0 18px;display:flex;align-items:center;justify-content:space-between;
          gap:12px;border-bottom:1px solid #18171517}
  h1 {font-size:16px;white-space:nowrap;margin:0;font-weight:650}
  output {font-size:12px;color:#46545c;font-variant-numeric:tabular-nums;text-align:right}
  main {flex:1;min-height:0;position:relative;overflow:hidden;background:linear-gradient(#f2f4f8,#e6eaf0)}
  canvas {display:block;width:100%;height:100%;cursor:grab;touch-action:none}
  canvas:active {cursor:grabbing}
  canvas:focus-visible {outline:2px solid #225879;outline-offset:-3px}
  .controls {position:absolute;left:50%;bottom:12px;transform:translateX(-50%);padding:10px;
             display:flex;align-items:end;gap:8px;width:max-content;max-width:calc(100% - 24px);
             border:1px solid #18171518;border-radius:15px;background:#ffffffdf;
             backdrop-filter:blur(14px);box-shadow:0 4px 16px #26343c15}
  label.field {display:grid;min-width:0;gap:4px;color:#4a545b;font-size:11px}
  select,button {min-height:35px;border:1px solid #242d3330;border-radius:8px;background:#fbfbfa;
                 color:#17242d;font:inherit;font-size:13px;padding:0 8px;max-width:100%}
  button {cursor:pointer;font-weight:600}
  button:active {background:#dee9ef}
  button:focus-visible,select:focus-visible,input:focus-visible {outline:2px solid #225879;outline-offset:2px}
  .check {display:flex;align-items:center;min-height:35px;gap:4px;white-space:nowrap;font-size:12px}
  .check input {margin:0;accent-color:#34566b}
  #sloper {max-width:184px}
  #fabric {max-width:155px}
  @media (max-width:740px) {
    .controls {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));width:min(100% - 18px,440px);padding:8px;gap:6px}
    label.field:first-child,label.field:nth-child(3) {grid-column:span 2}
    #sloper,#fabric {max-width:100%;width:100%}
    .check {grid-column:span 2}
    header {padding:0 10px}
  }
  @media (max-width:380px) {
    .controls select,.controls button,.check,output {font-size:11px}
  }
</style>
</head>
<body>
<div class="workbench">
<header>
  <h1>Fabric drape</h1>
  <output id="stats" aria-live="polite"></output>
</header>
<main>
  <canvas id="stage" tabindex="0" aria-label="3D sloper on a mannequin. Drag or use arrow keys to orbit. Scroll or use plus and minus to zoom."></canvas>
  <div class="controls" id="controls">
    <label class="field">Sloper<select id="sloper"></select></label>
    <label class="field">ERP stretch<select id="tier"></select></label>
    <label class="field">Fabric<select id="fabric"></select></label>
    <label class="field">Grain<select id="grain"><option value="0">0°</option><option value="45">45° bias</option></select></label>
    <label class="check"><input type="checkbox" id="stock">Catalog only</label>
    <button type="button" id="wind">Wind</button>
    <button type="button" id="poke">Poke</button>
  </div>
</main>
</div>
<script id="drape-config" type="application/json">__CG_DATA__</script>
<script>
__CG_SOLVER__
__CG_INTERACTION__
</script>
</body>
</html>
"""

_INTERACTION = r"""
(() => {
  const config = JSON.parse(document.getElementById('drape-config').textContent);
  const el = id => document.getElementById(id);
  const sloper = el('sloper'), fabric = el('fabric'), tier = el('tier'), grain = el('grain');
  const stock = el('stock'), stats = el('stats'), canvas = el('stage');
  const ctx = canvas.getContext('2d', {alpha:true});
  const surface = document.createElement('canvas');
  const raster = surface.getContext('2d');
  let bitmap, depth, layers, frame = 0, impulse = null, drag = null;
  let yaw = -.29, pitch = .035, zoom = 1;
  const title = name => name.charAt(0).toUpperCase() + name.slice(1);
  const setOptions = (select, pairs, current) => {
    select.replaceChildren(...pairs.map(([value, label]) => new Option(label, value)));
    if (pairs.some(([value]) => String(value) === String(current))) select.value = current;
  };
  setOptions(sloper, Object.entries(config.slopers), config.start.sloper);
  setOptions(tier, [4,3,2,1].map(n => [n, n + ' · ' + title(config.tiers[n].name)]), config.start.tier);
  grain.value = config.start.grain;

  function filterFabrics(current) {
    const choices = Object.entries(config.fabrics)
      .filter(([, row]) => !stock.checked || row.supported_erp_tiers.includes(+tier.value));
    setOptions(fabric, choices.map(([id, row]) => [id, row.label]), current);
  }
  filterFabrics(config.start.fabric);

  function schedule() {
    if (!frame && !document.hidden) frame = requestAnimationFrame(draw);
  }
  function update() {
    impulse = null;
    const scene = makeScene(config.drafts[sloper.value], config.fabrics[fabric.value],
                            config.tiers[tier.value], +grain.value);
    const range = scene.garment.positions.filter((_, i) => i % 3 === 1);
    layers = [scene.body, scene.garment].map(mesh => ({
      mesh, transformed:new Float32Array(mesh.positions.length), normal:new Float32Array(mesh.normals.length),
      high:Math.max(...range), low:Math.min(...range)
    }));
    const m = scene.metrics;
    stats.textContent = m.hem_width_cm.toFixed(1) + ' cm hem · ' +
                        (100 * m.drape_ratio).toFixed(1) + '% drape · ' + m.fold_count + ' folds';
    schedule();
  }

  function motion(x, y, z, t, layer) {
    const state = config.fabrics[fabric.value];
    const height = (layer.high - y) / Math.max(1, layer.high - layer.low);
    const softness = 1 / (1 + (state.bendWarp + state.bendWeft) / 2700);
    const decay = Math.exp(-(2.8 + 2.2 * state.friction) * t);
    let p;
    if (impulse.kind === 'wind') {
      const wave = 56 * softness * height ** 1.5 * decay;
      p = [(x + wave * Math.sin(12 * t - height * 3)) / 10, y / 10,
           (z + 1.8 * wave * Math.sin(9 * t + x / 120)) / 10];
    } else {
      const hit = Math.exp(-((x / 140) ** 2 + ((height - .58) / .24) ** 2));
      const offset = 70 * softness * hit * decay * Math.sin(19 * t);
      p = [x / 10, y / 10, (z - Math.sign(z) * offset) / 10];
    }
    project(p, .37 + state.thickness * .05);
    return p.map(value => value * 10);
  }

  function rasterTriangle(p, a, b, c, rgb, alpha) {
    const [i,j,k] = [a,b,c].sort((u,v) => p[u+1]-p[v+1]);
    const x0 = p[i], y0 = p[i+1], z0 = p[i+2], x1 = p[j], y1 = p[j+1], z1 = p[j+2];
    const x2 = p[k], y2 = p[k+1], z2 = p[k+2];
    if (y2 - y0 < 1e-6) return;
    const {data, width, height} = bitmap;
    for (let y = Math.max(0, Math.ceil(y0)); y < Math.min(height, Math.ceil(y2)); y++) {
      const t = (y-y0)/(y2-y0), xa = mix(x0,x2,t), za = mix(z0,z2,t);
      const upper = y < y1;
      const l = upper ? (y-y0)/(y1-y0) : (y-y1)/(y2-y1);
      const xb = upper ? mix(x0,x1,l) : mix(x1,x2,l), zb = upper ? mix(z0,z1,l) : mix(z1,z2,l);
      if (Math.abs(xb-xa) < 1e-6) continue;
      const low = Math.max(0,Math.ceil(Math.min(xa,xb))), high = Math.min(width,Math.ceil(Math.max(xa,xb)));
      const step = (zb-za)/(xb-xa);
      for (let x = low; x < high; x++) {
        const at = y*width+x, z = za+(x-xa)*step;
        if (z < depth[at]) continue;
        const offset = 4*at;
        if (alpha === 1) {
          depth[at] = z;
          data[offset] = rgb[0]; data[offset+1] = rgb[1]; data[offset+2] = rgb[2];
          data[offset+3] = 255;
        } else {
          const under = data[offset+3] / 255 * (1-alpha), total = alpha+under;
          for (let channel = 0; channel < 3; channel++) {
            data[offset+channel] = (data[offset+channel]*under+rgb[channel]*alpha)/total;
          }
          data[offset+3] = 255*total;
        }
      }
    }
  }

  function draw(now) {
    frame = 0;
    if (!ctx || !raster || !layers || document.hidden) return;
    const elapsed = impulse ? (now - impulse.at) / 1000 : 0;
    if (elapsed > 1.5) impulse = null;
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2), dpiW = Math.round(w * dpr), dpiH = Math.round(h * dpr);
    if (!bitmap || bitmap.width !== dpiW || bitmap.height !== dpiH) {
      canvas.width = surface.width = dpiW;
      canvas.height = surface.height = dpiH;
      bitmap = raster.createImageData(dpiW,dpiH);
      depth = new Float32Array(dpiW*dpiH);
    }
    bitmap.data.fill(0);
    depth.fill(-Infinity);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const controlsHeight = el('controls').offsetHeight;
    const available = Math.max(120, h - controlsHeight - 23);
    const scale = zoom * Math.min(available * .92 / 1650, w * .87 / 1100);
    const cx = w / 2, cy = available * .51;
    const co = Math.cos(yaw), si = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);

    const groundY = cy + 825 * cp * scale + 4;
    ctx.save();
    ctx.translate(cx, groundY);
    ctx.scale(Math.max(12, 290 * scale), Math.max(3, 38 * scale));
    const shadow = ctx.createRadialGradient(0,0,0,0,0,1);
    shadow.addColorStop(0, '#2b2f4533');
    shadow.addColorStop(1, '#2b2f4500');
    ctx.fillStyle = shadow;
    ctx.fillRect(-1,-1,2,2);
    ctx.restore();

    const transparent = [];
    layers.forEach(({mesh, transformed, normal, high, low}, layerIndex) => {
      const vertices = mesh.positions, normals = mesh.normals, indices = mesh.indices;
      for (let i = 0; i < vertices.length; i += 3) {
        let x = vertices[i], y = vertices[i + 1], z = vertices[i + 2];
        if (impulse && layerIndex === 1) [x,y,z] = motion(x,y,z,elapsed,{high,low});
        const xx = x*co + z*si, zz = z*co - x*si;
        const yy = y - 825;
        transformed[i] = dpr * (cx + scale * xx);
        transformed[i + 1] = dpr * (cy - scale * (yy*cp - zz*sp));
        transformed[i + 2] = yy*sp + zz*cp;
        const nx = normals[i], ny = normals[i + 1], nz = normals[i + 2];
        const zn = nz*co - nx*si;
        normal[i] = nx*co + nz*si;
        normal[i + 1] = ny*cp - zn*sp;
        normal[i + 2] = ny*sp + zn*cp;
      }
      const optical = mesh.optical;
      for (let i = 0; i < indices.length; i += 3) {
        const a = indices[i] * 3, b = indices[i+1] * 3, c = indices[i+2] * 3;
        const sign = normal[a+2] + normal[b+2] + normal[c+2] < 0 ? -1 : 1;
        const nx = sign * (normal[a] + normal[b] + normal[c]) / 3;
        const ny = sign * (normal[a+1] + normal[b+1] + normal[c+1]) / 3;
        const nz = sign * (normal[a+2] + normal[b+2] + normal[c+2]) / 3;
        const key = Math.max(0, -.41*nx + .54*ny + .73*nz);
        const fill = Math.max(0, .82*nx - .17*ny + .55*nz);
        const gloss = optical.sheen * Math.max(0,.2*ny + .8*nz) ** (5 + 8*(1-optical.rough));
        const light = .57 + .40*key + .16*fill + .27*gloss;
        const rgb = optical.color.map(value => Math.min(255, Math.round(255*value*light)));
        if (optical.alpha === 1) rasterTriangle(transformed,a,b,c,rgb,1);
        else transparent.push([(transformed[a+2]+transformed[b+2]+transformed[c+2])/3,
                               transformed,a,b,c,rgb,optical.alpha]);
      }
    });
    transparent.sort((a,b) => a[0]-b[0]);
    for (const [,p,a,b,c,color,alpha] of transparent) {
      rasterTriangle(p,a,b,c,color,alpha);
    }
    raster.putImageData(bitmap,0,0);
    ctx.drawImage(surface,0,0,w,h);
    if (impulse) schedule();
  }

  for (const control of [sloper, fabric, grain]) control.addEventListener('change', update);
  for (const control of [tier, stock]) control.addEventListener('change', () => {
    filterFabrics(fabric.value);
    update();
  });
  for (const kind of ['wind', 'poke']) el(kind).addEventListener('click', () => {
    impulse = {kind, at:performance.now()};
    schedule();
  });
  canvas.addEventListener('pointerdown', event => {
    if (drag) return;
    drag = {id:event.pointerId, x:event.clientX, y:event.clientY};
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (!drag || event.pointerId !== drag.id) return;
    yaw = (yaw + (event.clientX - drag.x) * .012) % TAU;
    pitch = clamp(pitch + (event.clientY - drag.y) * .008, -.95, .95);
    drag.x = event.clientX; drag.y = event.clientY;
    schedule();
  });
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    canvas.addEventListener(event, e => { if (drag?.id === e.pointerId) drag = null; });
  }
  canvas.addEventListener('wheel', event => {
    event.preventDefault();
    zoom = clamp(zoom * Math.exp(-event.deltaY * .001), .72, 1.7);
    schedule();
  }, {passive:false});
  canvas.addEventListener('keydown', event => {
    switch (event.key) {
      case 'ArrowLeft': yaw -= .16; break;
      case 'ArrowRight': yaw += .16; break;
      case 'ArrowUp': pitch = clamp(pitch - .10,-.95,.95); break;
      case 'ArrowDown': pitch = clamp(pitch + .10,-.95,.95); break;
      case '+': case '=': zoom = Math.min(1.7, zoom * 1.1); break;
      case '-': zoom = Math.max(.72, zoom / 1.1); break;
      default: return;
    }
    event.preventDefault();
    schedule();
  });
  window.addEventListener('resize', schedule);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && frame) {
      cancelAnimationFrame(frame);
      frame = 0;
    } else {
      schedule();
    }
  });
  update();
})();
"""


def _viewer(drafts, slug, fabric, tier, grain):
    data = dict(
        drafts=drafts, fabrics=FABRICS, tiers=ERP_TIERS,
        slopers={key: row[1] for key, row in SLOPERS.items()},
        start=dict(sloper=slug, fabric=fabric, tier=tier, grain=grain),
    )
    return (_VIEW.replace("__CG_SOLVER__", _SOLVER).replace("__CG_INTERACTION__", _INTERACTION)
                 .replace("__CG_DATA__", _json(data).replace("<", "\\u003c"))).encode("utf-8")
