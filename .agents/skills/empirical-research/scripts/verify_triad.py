#!/usr/bin/env python3
"""Verify, list, and cherry-pick the 3 elemental check-garment skills.

Zero external dependencies (Python 3.9+ stdlib).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from zipfile import ZipFile

REPO_ROOT = Path(__file__).resolve().parents[4]
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
TRIAD = (
    ("design-principles", "DP"),
    ("project-goals", "PG"),
    ("empirical-research", "ER"),
)
ITEM_HEADING_RE = re.compile(r"^###\s+((?:DP|PG|ER)-\d{2})\s+·\s+(.+?)\s*$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FORBIDDEN_MEASURE_KEYS = (
    "action",
    "decision",
    "target_mm",
    "delta_mm",
    "margin_mm",
    "ranking",
    "verdict",
    "reason",
)
FORBIDDEN_AGENT_ONLY_MODULES = (
    "sloper.py",
    "sloper_3d.py",
    "wardrobe.py",
    "atlas.py",
    "baker.py",
    "preview.py",
    "wardrobe.json",
    "atlas.json",
    "freesewing.min.js",
)


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        raise ValueError("Missing YAML frontmatter opening ---")
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        raise ValueError("Missing YAML frontmatter closing ---")
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


def parse_items(skill_name: str, text: str) -> list[dict[str, Any]]:
    lines = text.splitlines()
    items: list[dict[str, Any]] = []
    for idx, line in enumerate(lines):
        m = ITEM_HEADING_RE.match(line)
        if m:
            items.append(
                {
                    "skill": skill_name,
                    "id": m.group(1),
                    "title": m.group(2),
                    "start_line": idx,
                }
            )
    for pos, item in enumerate(items):
        end_line = len(lines)
        if pos + 1 < len(items):
            end_line = items[pos + 1]["start_line"]
        else:
            for scan in range(item["start_line"] + 1, len(lines)):
                if lines[scan].startswith("## "):
                    end_line = scan
                    break
        item["end_line"] = end_line
    return items


def list_all_items() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    num = 1
    for skill_name, _prefix in TRIAD:
        skill_file = SKILLS_ROOT / skill_name / "SKILL.md"
        if not skill_file.is_file():
            continue
        for item in parse_items(skill_name, skill_file.read_text(encoding="utf-8")):
            out.append(
                {
                    "num": num,
                    "id": item["id"],
                    "skill": skill_name,
                    "title": item["title"],
                }
            )
            num += 1
    return out


def verify_structure() -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for skill_name, prefix in TRIAD:
        skill_dir = SKILLS_ROOT / skill_name
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            checks.append({"check": f"skill:{skill_name}", "passed": False, "detail": "SKILL.md missing"})
            continue
        text = skill_md.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        name_ok = meta.get("name") == skill_name
        desc = meta.get("description", "")
        desc_ok = 20 <= len(desc) <= 1024
        line_count = len(text.splitlines())
        items = parse_items(skill_name, text)
        prefix_ok = bool(items) and all(it["id"].startswith(prefix + "-") for it in items)
        dup_ids = [it["id"] for it in items if it["id"] in seen_ids]
        seen_ids.update(it["id"] for it in items)

        broken_links: list[str] = []
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "file://", "#")):
                continue
            target_path = (skill_dir / target.split("#", 1)[0]).resolve()
            if not target_path.exists():
                broken_links.append(target)

        passed = name_ok and desc_ok and prefix_ok and not dup_ids and not broken_links and line_count <= 250
        checks.append(
            {
                "check": f"skill:{skill_name}",
                "passed": passed,
                "items": len(items),
                "lines": line_count,
                "desc_chars": len(desc),
                "broken_links": broken_links,
                "dup_ids": dup_ids,
            }
        )

        eval_file = skill_dir / "evals" / "evals.json"
        if not eval_file.is_file():
            checks.append({"check": f"evals:{skill_name}", "passed": False, "detail": "evals.json missing"})
            continue
        eval_data = json.loads(eval_file.read_text(encoding="utf-8"))
        evals = eval_data.get("evals", [])
        evals_ok = (
            eval_data.get("skill_name") == skill_name
            and isinstance(evals, list)
            and len(evals) >= 2
            and all(
                isinstance(e.get("id"), int)
                and e.get("name")
                and e.get("prompt")
                and e.get("expected_output")
                and isinstance(e.get("assertions"), list)
                and len(e["assertions"]) >= 2
                for e in evals
            )
        )
        checks.append({"check": f"evals:{skill_name}", "passed": evals_ok, "count": len(evals)})
    return checks


def run_cmd(args: list[str], cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=False, timeout=120)


def verify_live_invariants() -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    # 1. Zero runtime dependencies in pyproject.toml (DP-05)
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    zero_deps = bool(re.search(r"^dependencies\s*=\s*\[\s*\]\s*$", pyproject, re.M))
    checks.append({"check": "DP-05:zero-runtime-deps", "passed": zero_deps})

    # 2. Cold-start CLI help schemas under stdlib-only Python (DP-05 / PG-02)
    env_cmd = [
        sys.executable,
        "-S",
        "-c",
        f"import sys; sys.path.insert(0, {str(REPO_ROOT / 'src')!r}); from check_garment.cli import main; raise SystemExit(main(sys.argv[1:]))",
    ]
    help_proc = run_cmd([*env_cmd, "-h"])
    sub_ok = True
    for sub, contract in (
        ("pieces", "check_garment.pieces.v1"),
        ("measure", "check_garment.measure.v1"),
        ("sloper", "check_garment.sloper.v1"),
    ):
        sp = run_cmd([*env_cmd, sub, "-h"])
        if sp.returncode != 0 or contract not in sp.stdout:
            sub_ok = False
    help_ok = (
        help_proc.returncode == 0
        and sub_ok
        and all(
            tok in help_proc.stdout
            for tok in ("check_garment.pieces.v1", "check_garment.measure.v1", "check_garment.sloper.v1", "fit_verified")
        )
    )
    checks.append({"check": "PG-02:cold-start-help-schemas", "passed": help_ok, "exit_code": help_proc.returncode})

    # 3. Sloper JSON contract: unit=mm, fit_verified=false, zero forbidden keys (DP-01 / DP-02)
    sloper_proc = run_cmd([*env_cmd, "sloper", "--name", "阔腿裤", "--value-mm", "800"])
    sloper_ok = False
    detail = sloper_proc.stderr.strip()
    if sloper_proc.returncode == 0:
        payload = json.loads(sloper_proc.stdout)
        leaked = [k for k in FORBIDDEN_MEASURE_KEYS if f'"{k}"' in sloper_proc.stdout]
        sloper_ok = (
            payload.get("contract") == "check_garment.sloper.v1"
            and payload.get("unit") == "mm"
            and payload.get("fit_verified") is False
            and not leaked
        )
        detail = f"leaked={leaked}, fit_verified={payload.get('fit_verified')}"
    checks.append({"check": "DP-01/DP-02:sloper-ruler-boundary", "passed": sloper_ok, "detail": detail})

    # 4. Fail-closed elastic gate in quick mode (DP-03 / PG-03)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        out_png = str(tmp_path / "elastic.png")
        elastic_proc = run_cmd([*env_cmd, "--name", "elastic-cuff", "--args", "2.0", "--mode", "quick", "--out", out_png, "--json"])
        elastic_ok = False
        verdict = None
        if elastic_proc.returncode == 0:
            ep = json.loads(elastic_proc.stdout)
            verdict = ep.get("verdict")
            elastic_ok = verdict == "ESCALATE_5MM_PHYSICS"
        checks.append({"check": "DP-03:fail-closed-elastic-gate", "passed": elastic_ok, "verdict": verdict})

        # 5. PG-02 behavioral isolation: extract --agent-only ZIP outside repo and execute pieces + measure under python3 -S
        agent_zip = tmp_path / "check-garment-agent.zip"
        pkg_proc = run_cmd([sys.executable, str(REPO_ROOT / "tools" / "package_skill.py"), "--agent-only", "--out", str(agent_zip)])
        size_kb = round(agent_zip.stat().st_size / 1024.0, 1) if agent_zip.is_file() else -1.0
        leaked_files: list[str] = []
        extracted_ok = False
        iso_detail = pkg_proc.stderr.strip()
        if pkg_proc.returncode == 0 and agent_zip.is_file():
            with ZipFile(agent_zip) as zf:
                names = zf.namelist()
                leaked_files = [n for n in names if any(n.endswith("/" + bad) for bad in FORBIDDEN_AGENT_ONLY_MODULES)]
                extract_dir = tmp_path / "extracted"
                zf.extractall(extract_dir)
            skill_root = extract_dir / "lite-3d-pattern-checker"
            runner = skill_root / "scripts" / "lite_pattern_checker.py"
            sample_pattern = tmp_path / "sample_sleeve.json"
            sample_pattern.write_text(
                json.dumps(
                    {
                        "unit": "cm",
                        "pieces": [
                            {"name": "sleeve", "points_cm": [[0, 0], [25, 0], [25, 40], [0, 40]]},
                            {"name": "band", "points_cm": [[0, 0], [19, 0], [19, 10], [0, 10]]},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            expected_sha = hashlib.sha256(sample_pattern.read_bytes()).hexdigest()
            p_proc = run_cmd([sys.executable, "-S", str(runner), "pieces", "--input", str(sample_pattern)], cwd=skill_root)
            m_proc = run_cmd(
                [sys.executable, "-S", str(runner), "measure", "--input", str(sample_pattern), "--piece", "sleeve", "--band-piece", "band", "--stretch", "mid_stretch"],
                cwd=skill_root,
            )
            bad_piece = run_cmd(
                [sys.executable, "-S", str(runner), "measure", "--input", str(sample_pattern), "--piece", "missing"],
                cwd=skill_root,
            )
            bad_flag = run_cmd([sys.executable, "-S", str(runner), "--guide-mm", "230"], cwd=skill_root)
            sloper_blocked = run_cmd([sys.executable, "-S", str(runner), "sloper", "--list"], cwd=skill_root)
            if p_proc.returncode == 0 and m_proc.returncode == 0:
                p_json = json.loads(p_proc.stdout)
                m_json = json.loads(m_proc.stdout)
                leaked_keys = [k for k in FORBIDDEN_MEASURE_KEYS if f'"{k}"' in m_proc.stdout]
                png_created = list(skill_root.glob("*.png"))
                extracted_ok = (
                    not leaked_files
                    and not leaked_keys
                    and not png_created
                    and p_json.get("contract") == "check_garment.pieces.v1"
                    and p_json.get("input_sha256") == expected_sha
                    and m_json.get("contract") == "check_garment.measure.v1"
                    and m_json.get("unit") == "mm"
                    and m_json.get("input_sha256") == expected_sha
                    and m_json.get("measurement", {}).get("physics", {}).get("converged") is True
                    and bad_piece.returncode == 2
                    and bad_flag.returncode == 2
                    and sloper_blocked.returncode == 2
                )
                iso_detail = (
                    f"leaked_files={leaked_files}, leaked_keys={leaked_keys}, "
                    f"exit_codes=(missing:{bad_piece.returncode}, guide_mm:{bad_flag.returncode}, sloper:{sloper_blocked.returncode})"
                )
            else:
                iso_detail = f"pieces_rc={p_proc.returncode} measure_rc={m_proc.returncode} err={m_proc.stderr.strip()}"
        checks.append(
            {
                "check": "PG-02:standalone-agent-only-behavior",
                "passed": extracted_ok,
                "baseline_size_kb": size_kb,
                "detail": iso_detail,
            }
        )

    return checks


def verify_full_suite() -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    suites = [
        ("suite:unittest", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"]),
        ("suite:atlas-components", ["node", "tests/atlas-components.cjs"]),
        ("suite:verify-skill", [sys.executable, "skill/lite-3d-pattern-checker/tests/verify_skill.py"]),
    ]
    for name, cmd in suites:
        proc = run_cmd(cmd)
        checks.append({"check": name, "passed": proc.returncode == 0, "exit_code": proc.returncode})
    return checks


def resolve_selector_tokens(tokens: list[str], inventory: list[dict[str, Any]]) -> set[str]:
    by_num = {str(it["num"]): it["id"] for it in inventory}
    valid_ids = {it["id"] for it in inventory}
    selected: set[str] = set()
    for raw in tokens:
        tok = raw.strip().lstrip("#").upper()
        if not tok:
            continue
        if tok in by_num:
            selected.add(by_num[tok])
        elif tok in valid_ids:
            selected.add(tok)
        else:
            raise ValueError(f"Unknown item token: {raw!r}")
    return selected


def apply_cherry_pick(keep_ids: set[str], *, apply: bool) -> dict[str, Any]:
    summary: dict[str, Any] = {"applied": apply, "skills": {}}
    for skill_name, _prefix in TRIAD:
        skill_md = SKILLS_ROOT / skill_name / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        items = parse_items(skill_name, text)
        kept = [it["id"] for it in items if it["id"] in keep_ids]
        dropped = [it["id"] for it in items if it["id"] not in keep_ids]
        summary["skills"][skill_name] = {"kept": kept, "dropped": dropped}
        if not apply:
            continue

        drop_ranges = [(it["start_line"], it["end_line"]) for it in items if it["id"] not in keep_ids]
        new_lines: list[str] = []
        idx = 0
        while idx < len(lines):
            skipped = False
            for s, e in drop_ranges:
                if s <= idx < e:
                    idx = e
                    skipped = True
                    break
            if skipped:
                continue
            line = lines[idx]
            if line.startswith("> Draft candidate set"):
                label = ", ".join(kept) if kept else "none"
                line = f"> Active locked set ({label}) cherry-picked by owner.\n"
            new_lines.append(line)
            idx += 1
        updated = re.sub(r"\n{3,}", "\n\n", "".join(new_lines)).rstrip() + "\n"
        skill_md.write_text(updated, encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verify triad skills and live invariants (default)")
    parser.add_argument("--full", action="store_true", help="Also run full repo unittest, node atlas, and verify_skill")
    parser.add_argument("--list-items", action="store_true", help="Print JSON inventory of all candidate items")
    parser.add_argument("--cherry-pick", help="Comma-separated item numbers (#1,2) or IDs (DP-01,PG-02) to keep")
    parser.add_argument("--drop", help="Comma-separated item numbers or IDs to drop (keeps all others)")
    parser.add_argument("--apply", action="store_true", help="Write cherry-pick changes to SKILL.md files (default dry-run)")
    args = parser.parse_args(argv)

    inventory = list_all_items()
    if args.list_items:
        print(json.dumps({"count": len(inventory), "items": inventory}, ensure_ascii=False, indent=2))
        return 0

    if args.cherry_pick or args.drop:
        if args.cherry_pick and args.drop:
            parser.error("Use either --cherry-pick or --drop, not both")
        if args.cherry_pick:
            keep = resolve_selector_tokens(args.cherry_pick.split(","), inventory)
        else:
            drop = resolve_selector_tokens(args.drop.split(","), inventory)
            keep = {it["id"] for it in inventory} - drop
        res = apply_cherry_pick(keep, apply=args.apply)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    checks = verify_structure() + verify_live_invariants()
    if args.full:
        checks.extend(verify_full_suite())
    passed = all(c["passed"] for c in checks)
    print(json.dumps({"passed": passed, "total": len(checks), "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
