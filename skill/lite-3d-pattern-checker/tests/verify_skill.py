#!/usr/bin/env python3
"""Standalone verification suite for the lite-3d-pattern-checker skill."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
UI_JS = SKILL_DIR / "assets" / "lite_pattern_checker_ui.js"
SCRIPT = SKILL_DIR / "scripts" / "lite_pattern_checker.py"

BANNED_VISIBLE_WORDS = ("WebGL", "localhost", "API", "MCP", "JSON", "Canvas", "shader", "pass@1")


def check_js_syntax() -> None:
    res = subprocess.run(["node", "--check", str(UI_JS)], capture_output=True, text=True)
    assert res.returncode == 0, f"JS syntax failed:\n{res.stderr}"
    print("[PASS] 1/6 UI JS syntax valid (node --check).")


def check_zero_dev_jargon() -> None:
    src = UI_JS.read_text(encoding="utf-8")
    visible_lines = [ln for ln in src.splitlines() if any(t in ln for t in ("label:", "textContent", "innerHTML", "badge"))]
    blob = "\n".join(visible_lines)
    for w in BANNED_VISIBLE_WORDS:
        assert w not in blob, f"Banned developer jargon leaked into visible UI: {w}"
    print("[PASS] 2/6 Zero leaked developer jargon in visible UI.")


def check_js_engine_all_19() -> None:
    probe = (
        f"const m = require({json.dumps(str(UI_JS))});"
        "const keys = Object.keys(m.STRUCTURES);"
        "const minQuads = Math.min(...keys.map(k => m.buildLocalMesh(k, m.STRUCTURES[k].defaultVal, 'non_stretch').quads.length));"
        "const el = m.evaluateCandidate('elastic-cuff', 2.0, 'non_stretch');"
        "console.log(JSON.stringify({count: keys.length, minQuads, elastic: el.verdict}));"
    )
    res = subprocess.run(["node", "-e", probe], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    data = json.loads(res.stdout)
    assert data["count"] == 19, data
    assert data["minQuads"] >= 500, data
    assert data["elastic"] == "ESCALATE_5MM_PHYSICS", data
    print("[PASS] 3/6 JS 3D mesh engine verified across all 19 canonical structures.")


def check_cli_png_and_5mm_gate() -> None:
    with tempfile.TemporaryDirectory() as td:
        p1 = Path(td) / "flare.png"
        r1 = subprocess.run([sys.executable, str(SCRIPT), "--name", "flare-sleeve", "--args", "2.2", "--out", str(p1), "--json"], capture_output=True, text=True)
        assert r1.returncode == 0, r1.stderr
        d1 = json.loads(r1.stdout)
        assert d1["verdict"] == "RECOMMENDED" and d1["arc_length_error_pct"] <= 1.5
        assert p1.exists() and p1.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

        p2 = Path(td) / "crotch.png"
        r2 = subprocess.run([sys.executable, str(SCRIPT), "--name", "trouser-crotch", "--args", "5.0", "--out", str(p2), "--json"], capture_output=True, text=True)
        assert r2.returncode == 0, r2.stderr
        assert json.loads(r2.stdout)["verdict"] == "RECOMMENDED" and p2.exists()

        p3 = Path(td) / "elastic.png"
        r3 = subprocess.run([sys.executable, str(SCRIPT), "--name", "elastic-cuff", "--args", "2.0", "--out", str(p3), "--json"], capture_output=True, text=True)
        assert r3.returncode == 0, r3.stderr
        d3 = json.loads(r3.stdout)
        assert d3["verdict"] == "ESCALATE_5MM_PHYSICS" and d3["requires_5mm_physics"] is True
        assert p3.exists()
    print("[PASS] 4/6 CLI PNG rendering, textbook slugs, arc-length conservation & 5mm gate verified.")


def check_standalone_bake() -> None:
    with tempfile.TemporaryDirectory() as td:
        out_html = Path(td) / "standalone.html"
        r = subprocess.run([sys.executable, str(SCRIPT), "--bake", str(out_html), "--name", "evening-qipao"], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        html = out_html.read_text(encoding="utf-8")
        assert "http://" not in html and "https://" not in html
        assert "evening-qipao" in html
        print(f"[PASS] 5/6 Standalone offline HTML baked cleanly ({out_html.stat().st_size / 1024:.1f} KB, zero external URLs).")


def check_idempotent_injection() -> None:
    with tempfile.TemporaryDirectory() as td:
        host = Path(td) / "host.html"
        host.write_text("<!doctype html><html><body><header class='bc-right'></header></body></html>", encoding="utf-8")
        out1 = Path(td) / "inj1.html"
        out2 = Path(td) / "inj2.html"
        subprocess.run([sys.executable, str(SCRIPT), "--bake", str(out1), "--base-lite-viewer", str(host)], check=True, capture_output=True)
        subprocess.run([sys.executable, str(SCRIPT), "--bake", str(out2), "--base-lite-viewer", str(out1)], check=True, capture_output=True)
        assert out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8")
    print("[PASS] 6/6 Idempotent Lite Viewer HTML plugin injection verified.")


def main() -> int:
    check_js_syntax()
    check_zero_dev_jargon()
    check_js_engine_all_19()
    check_cli_png_and_5mm_gate()
    check_standalone_bake()
    check_idempotent_injection()
    print("ALL STANDALONE LITE 3D PATTERN CHECKER CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
