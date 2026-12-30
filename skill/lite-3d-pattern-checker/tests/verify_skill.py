#!/usr/bin/env python3
"""Standalone verification suite for the lite-3d-pattern-checker skill (CPU Quick + GPU/WASM 5mm)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
UI_JS = SKILL_DIR / "assets" / "lite_pattern_checker_ui.js"
SCRIPT = SKILL_DIR / "scripts" / "lite_pattern_checker.py"

BANNED_VISIBLE_WORDS = ("WebGL", "WebGPU", "WASM", "localhost", "API", "MCP", "JSON", "Canvas", "shader", "pass@1")


def check_js_syntax() -> None:
    res = subprocess.run(["node", "--check", str(UI_JS)], capture_output=True, text=True)
    assert res.returncode == 0, f"JS syntax failed:\n{res.stderr}"
    print("[PASS] 1/9 UI JS syntax valid (node --check).")


def check_zero_dev_jargon() -> None:
    src = UI_JS.read_text(encoding="utf-8")
    visible_lines = [ln for ln in src.splitlines() if any(t in ln for t in ("label:", "textContent", "innerHTML", "badge"))]
    blob = "\n".join(visible_lines)
    for w in BANNED_VISIBLE_WORDS:
        assert w not in blob, f"Banned developer jargon leaked into visible UI: {w}"
    print("[PASS] 2/9 Zero leaked developer jargon in visible UI.")


def check_js_engine_and_wgsl() -> None:
    probe = (
        f"const m = require({json.dumps(str(UI_JS))});"
        "const keys = Object.keys(m.STRUCTURES);"
        "const garments = keys.filter(k=>m.STRUCTURES[k].scope==='garment').length;"
        "const quickV = m.buildLocalMesh('elastic-cuff', 2.0, 'non_stretch', 'quick').vertices.length;"
        "const hiV = m.buildLocalMesh('elastic-cuff', 2.0, 'non_stretch', 'gpu-5mm').vertices.length;"
        "const qEval = m.evaluateCandidate('elastic-cuff', 2.0, 'non_stretch', 'quick').verdict;"
        "const hiEval = m.evaluateCandidate('elastic-cuff', 2.0, 'non_stretch', 'gpu-5mm').verdict;"
        "console.log(JSON.stringify({count: keys.length, garments, quickV, hiV, qEval, hiEval, wgsl: m.WGSL_XPBD_COMPUTE.includes('@compute')}));"
    )
    res = subprocess.run(["node", "-e", probe], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    d = json.loads(res.stdout)
    assert d["garments"] == 68 and d["count"] - d["garments"] == 19
    assert d["hiV"] > d["quickV"] * 4 and d["qEval"] == "ESCALATE_5MM_PHYSICS" and d["hiEval"] == "SIMULATED_5MM_OK" and d["wgsl"]
    print(f"[PASS] 3/9 JS dual-precision mesh engine & WGSL compute verified (quick={d['quickV']}v vs 5mm={d['hiV']}v).")


def check_cli_quick_mode() -> None:
    with tempfile.TemporaryDirectory() as td:
        p1 = Path(td) / "flare.png"
        r1 = subprocess.run([sys.executable, str(SCRIPT), "--name", "flare-sleeve", "--args", "2.2", "--mode", "quick", "--out", str(p1), "--json"], capture_output=True, text=True)
        assert r1.returncode == 0, r1.stderr
        d1 = json.loads(r1.stdout)
        assert d1["verdict"] == "RECOMMENDED" and d1["arc_length_error_pct"] <= 1.5 and p1.exists()

        p2 = Path(td) / "elastic_q.png"
        r2 = subprocess.run([sys.executable, str(SCRIPT), "--name", "elastic-cuff", "--args", "2.0", "--mode", "quick", "--out", str(p2), "--json"], capture_output=True, text=True)
        assert r2.returncode == 0, r2.stderr
        d2 = json.loads(r2.stdout)
        assert d2["verdict"] == "ESCALATE_5MM_PHYSICS" and d2["requires_5mm_physics"] is True
    print("[PASS] 4/9 CPU Quick CLI mode & fail-closed elastic gate verified.")


def check_cli_gpu_wasm_5mm_mode() -> None:
    with tempfile.TemporaryDirectory() as td:
        p1 = Path(td) / "elastic_wasm.png"
        r1 = subprocess.run([sys.executable, str(SCRIPT), "--name", "elastic-cuff", "--args", "2.0", "--mode", "gpu-5mm", "--backend", "wasm", "--out", str(p1), "--json"], capture_output=True, text=True)
        assert r1.returncode == 0, r1.stderr
        d1 = json.loads(r1.stdout)
        assert d1["verdict"] == "SIMULATED_5MM_OK" and d1["physics"]["backend"] == "wasm-5mm" and d1["physics"]["particle_distance_mm"] <= 5.0 and p1.exists()

        p2 = Path(td) / "elastic_auto.png"
        r2 = subprocess.run([sys.executable, str(SCRIPT), "--name", "elastic-cuff", "--args", "2.0", "--mode", "gpu-5mm", "--out", str(p2), "--json"], capture_output=True, text=True)
        assert r2.returncode == 0, r2.stderr
        d2 = json.loads(r2.stdout)
        assert d2["verdict"] == "SIMULATED_5MM_OK" and d2["physics"]["particle_distance_mm"] <= 5.0 and p2.exists()
    print(f"[PASS] 5/9 GPU/WASM <=5mm XPBD CLI verified (wasm PD={d1['physics']['particle_distance_mm']}mm, auto={d2['physics']['backend']}).")


def check_standalone_bake_with_wasm_webgpu() -> None:
    with tempfile.TemporaryDirectory() as td:
        out_html = Path(td) / "standalone.html"
        r = subprocess.run([sys.executable, str(SCRIPT), "--bake", str(out_html), "--name", "elastic-cuff", "--precision", "gpu-5mm"], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        html = out_html.read_text(encoding="utf-8")
        assert "default-src 'none'" in html and "connect-src blob: data:" in html
        assert "window.__PATTERN_INDEX__" in html and "FreeSewingAtlas" in html
        assert "wasm-unsafe-eval" in html and "AGFzbQ" in html and "xpbd_predict" in html
        print(f"[PASS] 6/9 Offline HTML baked cleanly ({out_html.stat().st_size / 1024:.1f} KB, embedded Rust WASM + WGSL WebGPU, zero CDNs).")


def check_idempotent_injection() -> None:
    with tempfile.TemporaryDirectory() as td:
        host = Path(td) / "host.html"
        host.write_text("<!doctype html><html><body><header class='bc-right'></header></body></html>", encoding="utf-8")
        out1 = Path(td) / "inj1.html"
        out2 = Path(td) / "inj2.html"
        subprocess.run([sys.executable, str(SCRIPT), "--bake", str(out1), "--base-lite-viewer", str(host)], check=True, capture_output=True)
        subprocess.run([sys.executable, str(SCRIPT), "--bake", str(out2), "--base-lite-viewer", str(out1)], check=True, capture_output=True)
        assert out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8")
    print("[PASS] 7/9 Idempotent Lite Viewer HTML plugin injection verified.")


def check_wardrobe() -> None:
    def command(*args):
        return json.loads(subprocess.check_output([sys.executable, str(SCRIPT), *args, "--json"]))

    catalog = command("--garments")
    assert catalog["count"] == 68 and len(catalog["groups"]) == 8
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        block = out / "pants.json"
        report = command("--name", "阔腿裤", "--args", "82", "--pattern-out", str(block),
                         "--out", str(out / "pants.png"))
        assert report["fit_verified"] is False and report["measurements_cm"]["leg"] == 82
        assert command("--input", str(block), "--list-pieces")["count"] == 3
        html = out / "styles.html"
        assert command("--bake", str(html))["view"] == "gallery"
        assert "wide-leg-pants" in html.read_text(encoding="utf-8")
    print("[PASS] 8/9 68 styles, 8 categories, export, re-import and offline gallery.")


def check_atlas() -> None:
    def query(*args):
        return json.loads(subprocess.check_output([sys.executable, str(SCRIPT), *args, "--json"]))
    atlas = query("--atlas")
    assert sum(atlas["axes"].values()) == 278 and atlas["counts"]["fs-piece"] == 618
    assert query("--axis", "V5")["count"] == 67
    assert query("--item", "C10")["status"] == "UNVERIFIED"
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "collar.json"
        query("--fs", "simon", "--piece", "collar", "--pattern-out", str(out))
        assert query("--input", str(out), "--list-pieces")["count"] == 1
        assert atlas["counts"]["sample"] == 80
        assert len([r for r in atlas["entries"] if r.get("inspection")]) == 47
        for ext in ("svg", "json", "dxf"):
            file = Path(folder) / ("sample." + ext)
            sample = query("--item", "P01-10", "--settings", '{"measurements":{"width":120,"height":100}}',
                           "--pattern-out", str(file))
            assert sample["representative"] and not sample["fit_verified"]
            piece, = query("pieces", "--input", str(file))["pieces"]
            assert piece["width_mm"] == 120 and piece["height_mm"] == 100
        values = dict(dx=3, dy=4, limit=5)
        for extra, expected in [({}, "UNVERIFIED"), ({"motif": True}, "PASS"), ({"motif": False}, "FAIL")]:
            result = query("--item", "K01-03", "--measure", json.dumps({**values, **extra}))
            assert result["status"] == expected and not result["fit_verified"]
    print("[PASS] 9/9 Atlas, component exports, inspection records and FreeSewing round trip.")


def main() -> int:
    check_js_syntax()
    check_zero_dev_jargon()
    check_js_engine_and_wgsl()
    check_cli_quick_mode()
    check_cli_gpu_wasm_5mm_mode()
    check_standalone_bake_with_wasm_webgpu()
    check_idempotent_injection()
    check_wardrobe()
    check_atlas()
    print("ALL STANDALONE LITE 3D PATTERN CHECKER CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
