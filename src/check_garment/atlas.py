"""Searchable garment, component, construction and textbook index.

The metadata is local. Geometry and measured checks use the same JS as the
standalone page. A design-qualified part ID preserves inherited part names.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
import json
import re
import shutil
import subprocess
from pathlib import Path

from . import wardrobe
from .catalog import STRUCTURES

ASSETS = Path(__file__).parent / "assets"
AXES = ("C1", "C2", "C3", "C4", "M1", "V1", "V2", "V3", "V4", "V5", "V6", "E1")
KINDS = ("family", "category", "tag", "operation", "garment", "piece", "sample", "part", "sleeve", "collar", "craft", "design", "fs-piece", "book", "local")


def _load(filename):
    return json.loads((ASSETS / filename).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def catalog():
    data = _load("atlas.json")
    fs = _load("freesewing.json")
    rows = data["rows"]
    taxonomy = _load("taxonomy.json")
    rows.extend(taxonomy)
    names = data["partNames"]
    for slug, meta in STRUCTURES.items():
        label = meta["label"]
        common = dict(id=slug, label=label, group=meta["group_label"], aliases=[meta["en_label"]])
        if slug not in wardrobe.STYLES:
            rows.append(dict(common, kind="local"))
            continue
        style = wardrobe.STYLES[slug]
        common["aliases"].extend(style["aliases"])
        links = []
        for key, cut, _ in style["pieces"]:
            uid = f"block:{slug}/{key}"
            links.append(uid)
            rows.append(dict(id=uid, kind="piece", label=names[key], group=label, key=key,
                             cut=cut, parent=slug, aliases=common["aliases"], links=[slug]))
        rows.append(dict(common, kind="garment", links=links))
    for d in fs["designs"]:
        design = d["id"]
        label = design.title() + " · " + data["designNames"][design]
        uid = "fs:" + design
        links = []
        for p in d["parts"]:
            key = p["key"]
            part_id = uid + "/" + key
            links.append(part_id)
            rows.append(dict(p, id=part_id, kind="fs-piece", label=names[key.split(".")[-1]],
                             design=design, group=label, parent=uid, aliases=[d["name"]], links=[uid]))
        tech = [data["techniques"][k] for k in d["techniques"]]
        rows.append(dict(id=uid, kind="design", label=label, design=design, model=d["model"],
                         aliases=[d["name"], *d["tags"], *d["techniques"], *tech],
                         links=links, credit=[d["design"], d["code"]], techniques=tech))
    # Resolve common component terms against actual cut pieces. A generic
    # category never changes a design or turns a hidden dependency into a piece.
    related = {
        "侧前片": ["前侧片", "前侧上片", "前侧下片"], "侧后片": ["后侧片"],
        "过肩": ["前过肩", "后过肩"], "育克": ["前过肩", "后过肩"],
        "拼接片": ["前拼片", "后拼片"], "荷叶摆": ["前荷叶摆", "后荷叶摆"],
        "袖片": ["短袖片", "长袖片", "插肩袖"], "小宝剑": ["袖衩小宝剑"],
        "袖衩": ["袖衩小宝剑", "袖衩大宝剑"], "领台": ["领座"],
        "罗纹领口": ["领口罗纹"], "领捆条": ["前领捆条", "后领捆条", "领口捆条"],
        "腰头": ["前腰头", "后腰头", "左腰头", "右腰头"],
        "工装袋": ["前工装袋", "后工装袋"], "袋布": ["前袋布", "后袋布"],
        "门襟": ["纽扣门襟", "扣眼门襟"], "肩带": ["前肩带", "后背带"],
        "领结片": ["领结片1", "领结片2", "领结片3"], "触手拼片": ["触手拼片1", "触手拼片2"],
    }
    samples = _load("component_samples.json")
    inspections = _load("inspections.json")
    for row in list(rows):
        if row["kind"] == "craft":
            if row["rule"] == "inspection":
                row["inspection"] = inspections.pop(row["id"])
            elif row["rule"] == "reference":
                raise ValueError(f"Missing craft check for {row['id']}")
        if row["kind"] == "part":
            row["links"] = [r["id"] for r in rows if r["kind"] in ("fs-piece", "piece")
                            and r["label"] in (row["label"], *related.get(row["label"], []))
                            and r.get("type") not in ("reference", "dependency")]
            if row["id"] in samples:
                sample = dict(samples.pop(row["id"]), name=row["label"])
                sid = "sample:" + row["id"]
                rows.append(dict(id=sid, kind="sample", label=row["label"] + (" · 净样" if row["label"].endswith("片") else "样片"),
                                 group=row["group"], parent=row["id"], sample=sample,
                                 aliases=[sample["material"], sample["grain"]], links=[row["id"]]))
                row["links"].insert(0, sid)
                row["sample_id"] = sid
            if not row["links"]:
                raise ValueError(f"Missing component example for {row['id']}")
    if samples or inspections:
        raise ValueError("Unlinked atlas data: " + ", ".join([*samples, *inspections]))
    for uid, label, group, page, pdf, key in _load("book_index.json"):
        chapter = "_".join(uid.split("_")[:2])
        rows.append(dict(id=uid, kind="book", label=label, group=group,
                         volume=int(uid[1]), page=page, pdf=pdf, chapter=chapter,
                         solver=None if key == "-" else key, links=[chapter] if chapter != uid else []))
    by_id = {row["id"]:row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError("Duplicate catalog ID")
    for row in taxonomy:
        if row["kind"] == "category":
            by_id[row["links"][0]]["links"].append(row["id"])
    for row in rows:
        for link in row.get("links", []):
            if link not in by_id:
                raise ValueError(f"Unknown atlas link {link} on {row['id']}")
    counts = Counter(r["kind"] for r in rows)
    types = Counter(r["type"] for r in rows if r["kind"] == "fs-piece")
    return dict(rows=rows, counts=counts, types=types, version=fs["version"],
                axes=Counter(r["axis"] for r in taxonomy if "axis" in r))


def normalized(s):
    return re.sub(r"[\s_-]", "", s.casefold())


def search(query="", kind=None, axis=None):
    tokens = [normalized(t) for t in query.split()]
    for r in catalog()["rows"]:
        if kind == "inspection" and not r.get("inspection"):
            continue
        if (kind and kind != "inspection" and r["kind"] != kind) or (axis and r.get("axis") != axis):
            continue
        index = normalized(" ".join([str(r.get(k, "")) for k in ("id", "label", "group", "area", "solver", "type")]
                                    + r.get("aliases", [])))
        if all(t in index for t in tokens):
            yield r


def lookup(key):
    key = key.casefold()
    rows = catalog()["rows"]
    matches = [r for r in rows if r["id"].casefold() == key]
    if not matches:
        matches = [r for r in rows if r["kind"] in ("tag", "category", "operation")
                   and r["aliases"][0].casefold() == key]
    if not matches:
        matches = [r for r in rows if r["label"].casefold() == key]
    if len(matches) != 1:
        raise ValueError(f"Use a unique atlas ID from --search. Got {key!r}. For sleeves use S01…S19 and collars C01…C34.")
    return matches[0]


def add_arguments(ap):
    ap.add_argument("--atlas", action="store_true", help="Index all garment, piece, craft and book entries")
    ap.add_argument("--axis", type=str.upper, choices=AXES, help="Filter the 278 legacy tags, e.g. V1 categories or V5 details")
    ap.add_argument("--kind", choices=(*KINDS, "inspection"), help="Filter by type or use inspection for craft record forms")
    ap.add_argument("--search", help="Search by Chinese, English, ID or several terms")
    ap.add_argument("--item", help="Inspect an atlas ID, e.g. S07, C10, v2_c6_s1_l6 or fs:simon/simon.collar")
    ap.add_argument("--fs", "--freesewing", help="Draft a FreeSewing JS design, e.g. simon. --piece accepts the qualified part name.")
    ap.add_argument("--measure", help='Measured fields as a JSON object. Use cm unless the field declares another unit.')
    ap.add_argument("--settings", help='FreeSewing {measurements,options,expand} in mm or textbook {body,params} in cm or component {measurements:{width,height}} in mm')


def _obj(raw):
    v = json.loads(raw) if raw is not None else {}
    if not isinstance(v, dict):
        raise ValueError("Expected a JSON object")
    return v


def _node(request):
    node = shutil.which("node")
    if not node:
        raise ValueError("Install Node 22+ for drafting and measurement checks, or open the offline HTML")
    try:
        p = subprocess.run([node, str(ASSETS / "atlas_cli.cjs")], input=json.dumps(request, allow_nan=False),
                           text=True, capture_output=True, timeout=25)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Draft timed out") from exc
    if p.returncode:
        raise ValueError(p.stderr.strip()[-500:])
    return json.loads(p.stdout)


def run(ns):
    if (ns.name or ns.input or ns.list or ns.group or ns.garments or ns.bench or ns.bake or
            ns.target_cm is not None or ns.args or ns.out or ns.has_elastic or
            any(getattr(ns, k, None) is not None for k in ("guide_mm","arm_mm","band_piece","armhole_points_mm")) or ns.op != "auto" or
            ns.mode != "quick" or ns.backend != "auto" or ns.stretch != "non_stretch" or ns.view or
            ns.base_lite_viewer or ns.precision != "quick"):
        raise ValueError("Use atlas commands separately. For a 3D view, export .json then use --input.")
    if any(v is not None and not v.strip() for v in (ns.fs, ns.item, ns.piece, ns.measure, ns.settings)):
        raise ValueError("Empty atlas argument")
    if ns.fs and ns.item:
        raise ValueError("Choose --fs or --item")
    if ns.piece and not ns.fs:
        raise ValueError("Use --piece with --fs DESIGN")
    if not ns.item and not ns.fs:
        if ns.settings or ns.measure or ns.pattern_out or ns.list_pieces:
            raise ValueError("Select an --item or --fs DESIGN first")
        rows = list(search(ns.search or "", ns.kind, ns.axis))
        payload = dict(count=len(rows), counts=Counter(r["kind"] for r in rows), entries=rows,
                       types=Counter(r["type"] for r in rows if r["kind"] == "fs-piece"),
                       axes=Counter(r["axis"] for r in rows if "axis" in r),
                       freesewing_version=catalog()["version"])
        if ns.json:
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(f"{len(rows)} entries · FreeSewing {catalog()['version']}")
            for r in rows:
                print(f"{r['id']:<40} {r['kind']:<10} {r.get('group','')}  {r['label']}  {r.get('type','')}")
        return 0
    if ns.search is not None or ns.kind or ns.atlas or ns.axis:
        raise ValueError("Run --search separately from --item or --fs")
    row = lookup("fs:" + ns.fs if ns.fs else ns.item)
    if ns.fs and row["kind"] != "design":
        raise ValueError("Use --fs DESIGN --piece KEY or --item ID")
    if ns.piece:
        candidates = [lookup(k) for k in row["links"]]
        selected = [r for r in candidates if ns.piece.casefold() in (r["key"].casefold(), r["key"].split(".")[-1].casefold(), r["label"])]
        if len(selected) != 1:
            raise ValueError("Choose one qualified part name from --fs DESIGN --list-pieces")
        row = selected[0]
    kind = row["kind"]
    if ns.list_pieces:
        if kind not in ("design", "garment") or ns.pattern_out or ns.measure or ns.settings:
            raise ValueError("Use --list-pieces with a design or block")
        rows = [lookup(k) for k in row["links"]]
        print(json.dumps(dict(count=len(rows), pieces=rows), ensure_ascii=False, indent=2) if ns.json else
              "\n".join(f"{r['key']}  {r['label']}  {r.get('type','')}" for r in rows))
        return 0
    payload = dict(entry=row, status="UNVERIFIED", fit_verified=False)
    fmt = ns.pattern_out.suffix.lower()[1:] if ns.pattern_out else None
    formats = {"design":("svg","json"), "fs-piece":("svg","json"), "garment":("json",), "piece":("json",)}
    sample = lookup(row["sample_id"]) if row.get("sample_id") else row
    if "sample" in sample:
        formats[kind] = ("svg", "json", "dxf")
    if row.get("solver"):
        formats["book"] = ("svg","dxf")
    if ns.pattern_out and fmt not in formats.get(kind, ()):
        raise ValueError("Unsupported export. Use .svg/.json for FreeSewing, .json for blocks, .svg/.dxf for books or .svg/.json/.dxf for component samples.")
    if ns.measure is not None and row.get("rule","reference") == "reference":
        raise ValueError("No numeric check is defined for this entry")
    if ns.settings is not None and not (kind in ("design", "fs-piece") or row.get("solver") or "sample" in sample):
        raise ValueError("Settings require a FreeSewing design, component sample or textbook solver")
    if kind in ("piece", "garment"):
        slug = row.get("parent", row["id"])
        block = wardrobe.pattern(slug, wardrobe.STYLES[slug]["default"])
        if kind == "piece":
            block["pieces"] = [pc for pc in block["pieces"] if pc["name"] == row["key"]]
        payload["output"] = block
    elif "sample" in sample or kind in ("design", "fs-piece") or row.get("solver") or row.get("rule","reference") != "reference":
        request = dict(row=row, values=_obj(ns.measure), settings=_obj(ns.settings), format=fmt)
        if "sample" in sample:
            request["sample"] = sample
        payload.update(_node(request))
    if ns.pattern_out:
        data = payload.pop("output")
        if isinstance(data, dict):
            payload["omitted"] = data.get("omitted", [])
            data = json.dumps(data, ensure_ascii=False, allow_nan=False)
        ns.pattern_out.parent.mkdir(parents=True, exist_ok=True)
        ns.pattern_out.write_text(data, encoding="utf-8")
        payload["pattern_path"] = str(ns.pattern_out.resolve())
    print(json.dumps(payload, ensure_ascii=False, indent=None if ns.json else 2, allow_nan=False))
    return 0
