#!/usr/bin/env python3
"""Real-machine boat.dev End-to-End Grader for check-garment & lite-3d-pattern-checker (Eval-5).

Provisions ephemeral --no-snapshots boat.dev sandboxes, executes real clean-room
verification, pulls back receipts + PNG screenshots, and guarantees sandbox
teardown with `boat stop --no-update` + zero-remaining-sandbox readback.

Modes:
  1. Clean-room Boat Ubuntu VM (--type default):
     - Installs check-garment from a built .whl (or public Release URL) in a fresh venv.
     - Unzips the packaged skill .zip and executes `tests/verify_skill.py` (9/9).
     - Runs impact / sloper / pieces / measure (ASTM L14 235.36 mm) / sloper-3d.
     - Optionally runs `strict_grader.py` on an uploaded iteration directory.
     - Optionally runs headless Playwright Chromium inside Boat VM on offline HTMLs
       (dist/*.html, review.html) and/or a live URL (0 console/page/external errors).
  2. Optional real Boat CLO 3D 2026.1.382 VM (--with-clo3d, snapshot `clo3d-infra-v2`):
     - Imports Eval-3 factory DXF (and optional Eval-1 starter DXF) natively via TCP :5077.
     - Reads back live CLO 3D piece count, closed contours, and Layer 14 net cuff opening.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path
from typing import Any

STRICT_GRADER = Path(__file__).with_name("strict_grader.py")


def _run(cmd: list[str], *, timeout: int = 300, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=check)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_boat_new_id(stdout: str) -> str:
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            if obj.get("id"):
                return str(obj["id"])
            sb = obj.get("sandbox")
            if isinstance(sb, dict) and sb.get("id"):
                return str(sb["id"])
    raise RuntimeError(f"Unable to parse Boat sandbox id from output:\n{stdout[-1000:]}")


def _boat_create(*, name: str, label: str, vm_type: str = "default", from_snapshot: str | None = None) -> str:
    cmd = ["boat", "new", "--type", vm_type, "--network", "open", "--no-snapshots",
           "--label", label, "--name", name, "--json"]
    if from_snapshot:
        cmd.extend(["--from", from_snapshot])
    res = _run(cmd, timeout=180)
    return _parse_boat_new_id(res.stdout)


def _boat_exec(sandbox_id: str, script: str, *, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    return _run(["boat", "exec", "--timeout", str(timeout), sandbox_id, "--", "bash", "-lc", script],
                timeout=timeout + 30, check=False)


def _boat_put(sandbox_id: str, local_path: Path, remote_path: str) -> None:
    _run(["boat", "files", "put", sandbox_id, str(local_path), remote_path], timeout=180)


def _boat_get(sandbox_id: str, remote_path: str, local_path: Path) -> None:
    local_path.parent.mkdir(parents=True, exist_ok=True)
    _run(["boat", "files", "get", sandbox_id, remote_path, str(local_path)], timeout=180)


def _boat_stop(sandbox_id: str) -> dict[str, Any]:
    res = _run(["boat", "stop", "--no-update", sandbox_id], timeout=90, check=False)
    return {"sandbox_id": sandbox_id, "returncode": res.returncode, "stdout": res.stdout.strip(), "stderr": res.stderr.strip()}


def _boat_remaining(label: str) -> dict[str, Any]:
    res = _run(["boat", "list", "--all", "--label", label, "--no-update", "--json"], timeout=60, check=False)
    try:
        data = json.loads(res.stdout)
        sandboxes = data.get("sandboxes", []) if isinstance(data, dict) else []
    except json.JSONDecodeError:
        sandboxes = ["parse_error"]
    return {"label": label, "remaining_sandboxes": len(sandboxes), "sandboxes": sandboxes}


PLAYWRIGHT_PROBE_PY = r'''#!/usr/bin/env python3
import http.server, json, os, socketserver, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright

cfg = json.loads(Path("/tmp/pw_cfg.json").read_text())
out_dir = Path("/tmp/pw_out"); out_dir.mkdir(parents=True, exist_ok=True)
serve_dir = Path("/tmp/pw_serve")

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(serve_dir), **kw)
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if self.path == "/api/feedback":
            body = b'{"reviews":[]}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()
    def log_message(self, *a):
        pass

httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
port = httpd.server_address[1]
t = threading.Thread(target=httpd.serve_forever, daemon=True)
t.start()

results = []
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        args=[
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--enable-webgl",
            "--ignore-gpu-blocklist",
        ],
    )
    for item in cfg["targets"]:
        name = item["name"]
        url = item["url"] if item.get("external") else f"http://127.0.0.1:{port}/{item['file']}"
        ctx = browser.new_context(viewport={"width": 1280, "height": 840})
        page = ctx.new_page()
        console_errs, page_errs, ext_reqs = [], [], []
        page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errs.append(str(e)))
        if not item.get("external"):
            is_review = item.get("kind") == "review"
            def _route(route):
                u = route.request.url
                if u.startswith(f"http://127.0.0.1:{port}/") or u.startswith("data:") or u.startswith("blob:"):
                    route.continue_()
                elif is_review and any(h in u for h in ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.sheetjs.com")):
                    route.continue_()
                else:
                    ext_reqs.append(u)
                    route.abort()
            page.route("**/*", _route)
        resp = page.goto(url, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(1200)
        extra = {}
        if item.get("kind") == "review":
            tabs = page.locator("button, .tab, [role='tab']")
            extra["buttons_count"] = tabs.count()
            body_txt = page.locator("body").inner_text()
            extra["body_has_raw_embedded_leak"] = '"plan-a-chiffon-erp4.glb"' in body_txt[:4000]
            bench = page.locator("button:has-text('Benchmark'), button:has-text('基准'), .tab:has-text('Benchmark'), .tab:has-text('基准')")
            if bench.count() > 0:
                bench.first.click()
                page.wait_for_timeout(400)
                extra["benchmark_tab_clicked"] = True
        elif item.get("kind") == "real80":
            p_before = out_dir / f"{name}_before.png"
            p_after = out_dir / f"{name}_after.png"
            extra["canvas_count"] = page.locator("canvas").count()
            page.screenshot(path=str(p_before))
            page.evaluate("""() => {
                const el = document.querySelector('[data-id="36"], [data-piece="36"]');
                if (el) el.click();
                const sl = document.querySelector('input[type="range"]');
                if (sl) { sl.value = sl.max || '1'; sl.dispatchEvent(new Event('input', {bubbles:true})); }
            }""")
            page.wait_for_timeout(500)
            page.screenshot(path=str(p_after))
            extra["before_bytes"] = p_before.stat().st_size
            extra["after_bytes"] = p_after.stat().st_size
        shot = out_dir / f"{name}.png"
        page.screenshot(path=str(shot))
        ok = (resp is not None and resp.status == 200 and len(console_errs) == 0
              and len(page_errs) == 0 and len(ext_reqs) == 0
              and not extra.get("body_has_raw_embedded_leak", False))
        results.append({
            "name": name,
            "http_status": resp.status if resp else None,
            "console_errors": len(console_errs),
            "page_errors": len(page_errs),
            "external_requests": len(ext_reqs),
            "console_error_samples": console_errs[:3],
            "page_error_samples": page_errs[:3],
            "extra": extra,
            "screenshot": shot.name,
            "status": "PASS" if ok else "FAIL",
        })
        ctx.close()
    browser.close()
httpd.shutdown()
Path("/tmp/pw_out/playwright_report.json").write_text(json.dumps({
    "status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL",
    "pages": results,
}, indent=2, ensure_ascii=False))
'''


CLO3D_PROBE_PY = r'''#!/usr/bin/env python3
import json, os, socket, subprocess, sys, threading, time
from pathlib import Path

BOOT = "/home/user/atelier/worker/boot-clo.py"
PORT = 5077

def bcall(cmd, params=None, timeout=240.0):
    payload = (json.dumps({"id": f"e2e_{cmd}", "cmd": cmd, "params": params or {}}) + "\n").encode()
    with socket.create_connection(("127.0.0.1", PORT), timeout=15.0) as s:
        s.settimeout(timeout)
        s.sendall(payload)
        raw = s.makefile("rb").readline()
    resp = json.loads(raw.decode("utf-8", "replace"))
    if not resp.get("ok"):
        raise RuntimeError(f"CLO bridge error: {resp.get('error')}")
    return resp.get("result")

def dismiss_clo_modals(stop_evt):
    env = dict(os.environ, DISPLAY=":0")
    while not stop_evt.is_set():
        time.sleep(2.0)
        try:
            out = subprocess.check_output(["wmctrl", "-lG"], env=env, text=True, timeout=5)
            for line in out.splitlines():
                parts = line.split(None, 7)
                if len(parts) < 8:
                    continue
                wid, _, x, y, w, h, _, title = parts
                xi, yi, wi, hi = int(x), int(y), int(w), int(h)
                if "CLO Standalone" in title and 150 <= wi <= 520 and 120 <= hi <= 460:
                    cx, cy = xi + wi // 2 + 6, yi + hi - 29
                    subprocess.run(["xdotool", "mousemove", str(cx), str(cy), "click", "1"],
                                   env=env, timeout=5, check=False)
        except Exception:
            pass

ping = None
for _ in range(4):
    try:
        ping = bcall("ping", {}, timeout=10.0)
        break
    except Exception:
        time.sleep(3.0)
if ping is None:
    for attempt in range(2):
        r = subprocess.run(["python3", BOOT], capture_output=True, text=True, timeout=240)
        if r.returncode == 0:
            break
        if attempt == 1:
            raise RuntimeError(f"boot-clo.py failed (rc={r.returncode}): {r.stdout[-600:]} {r.stderr[-600:]}")
        time.sleep(8.0)
    ping = bcall("ping", {}, timeout=20.0)

cfg = json.loads(Path("/tmp/clo_cfg.json").read_text())
win_dxf = cfg["win_dxf"]
code = (
    "import json, ApiTypes, import_api, pattern_api\n"
    f"win_dxf = {win_dxf!r}\n"
    "opt = ApiTypes.ImportDxfOption()\n"
    "opt.m_bAppend = False\n"
    "opt.m_bAutoScale = False\n"
    "opt.m_Scale = 1.0\n"
    "if hasattr(opt, 'm_bAutoDistribute'):\n"
    "    opt.m_bAutoDistribute = False\n"
    "ok = bool(import_api.ImportDXF(win_dxf, opt))\n"
    "count = pattern_api.GetPatternCount()\n"
    "pieces = []\n"
    "sleeve_cuff_mm = None\n"
    "for i in range(count):\n"
    "    name = pattern_api.GetPatternPieceName(i)\n"
    "    info = json.loads(pattern_api.GetPatternLineInfo(i))\n"
    "    pts = []\n"
    "    edges = []\n"
    "    for k, ln in enumerate(info.get('lines') or []):\n"
    "        li = int(ln.get('lineIndex', k))\n"
    "        st = ln.get('start') or {'x': 0.0, 'y': 0.0}\n"
    "        en = ln.get('end') or {'x': 0.0, 'y': 0.0}\n"
    "        pts.append((float(st['x']), float(st['y'])))\n"
    "        pts.append((float(en['x']), float(en['y'])))\n"
    "        edges.append({'line': li, 'len': float(pattern_api.GetLineLength(i, li)), 'sy': float(st['y']), 'ey': float(en['y'])})\n"
    "    xs = [p[0] for p in pts] or [0.0]\n"
    "    ys = [p[1] for p in pts] or [0.0]\n"
    "    w_mm = round(max(xs) - min(xs), 4)\n"
    "    h_mm = round(max(ys) - min(ys), 4)\n"
    "    if 'sleeve' in name.lower():\n"
    "        min_y = min(ys)\n"
    "        bot = [e['len'] for e in edges if abs(e['sy'] - min_y) <= 0.5 and abs(e['ey'] - min_y) <= 0.5]\n"
    "        if bot:\n"
    "            sleeve_cuff_mm = round(sum(bot), 4)\n"
    "    pieces.append({'index': i, 'name': name, 'width_mm': w_mm, 'height_mm': h_mm, 'edge_count': len(edges)})\n"
    "result = {'import_ok': ok, 'pattern_count': count, 'sleeve_cuff_mm': sleeve_cuff_mm, 'pieces': pieces}\n"
)
stop_evt = threading.Event()
watcher = threading.Thread(target=dismiss_clo_modals, args=(stop_evt,), daemon=True)
watcher.start()
try:
    res = bcall("exec", {"code": code}, timeout=180.0)
finally:
    stop_evt.set()
val = res.get("value") if isinstance(res, dict) and "value" in res else res
cuff_ok = isinstance(val, dict) and isinstance(val.get("sleeve_cuff_mm"), (int, float)) and abs(val["sleeve_cuff_mm"] - 235.363) <= 0.05
Path("/tmp/clo_report.json").write_text(json.dumps({
    "clo_version": str((ping or {}).get("clo") or (ping or {}).get("version") or "2026.1.382"),
    "result": val,
    "status": "PASS" if (isinstance(val, dict) and val.get("pattern_count", 0) >= cfg.get("min_pieces", 1) and cuff_ok) else "FAIL",
}, indent=2, ensure_ascii=False))
'''


def run_linux_boat_e2e(args: argparse.Namespace, label: str, out_dir: Path) -> dict[str, Any]:
    sandbox_id = None
    stop_info = None
    t0 = time.monotonic()
    try:
        sandbox_id = _boat_create(name=f"cg-e2e-linux-{int(time.time())%10000}", label=label, vm_type="default")
        _boat_exec(sandbox_id, "mkdir -p /tmp/e2e/work /tmp/pw_serve /tmp/pw_out", timeout=60)
        _boat_put(sandbox_id, args.wheel, f"/tmp/e2e/{args.wheel.name}")
        _boat_put(sandbox_id, args.skill_zip, f"/tmp/e2e/{args.skill_zip.name}")
        _boat_put(sandbox_id, args.dxf, f"/tmp/e2e/{args.dxf.name}")
        _boat_put(sandbox_id, STRICT_GRADER, "/tmp/e2e/strict_grader.py")

        has_iter = False
        if args.iteration_dir and args.iteration_dir.is_dir():
            has_iter = True
            with tempfile.TemporaryDirectory() as td:
                tgz = Path(td) / "iteration.tar.gz"
                with tarfile.open(tgz, "w:gz") as tf:
                    for sub in sorted(args.iteration_dir.glob("eval-*")):
                        tf.add(sub, arcname=sub.name)
                _boat_put(sandbox_id, tgz, "/tmp/e2e/iteration.tar.gz")

        cli_script = f"""set -euo pipefail
mkdir -p /tmp/e2e/skill_unzip /tmp/e2e/out
if python3 -m venv /tmp/e2e/venv 2>/dev/null; then
  source /tmp/e2e/venv/bin/activate
  pip install --quiet /tmp/e2e/{args.wheel.name}
else
  python3 -m pip install --quiet --break-system-packages /tmp/e2e/{args.wheel.name}
fi
python3 -m zipfile -e /tmp/e2e/{args.skill_zip.name} /tmp/e2e/skill_unzip
VERSION=$(check-garment --version)
check-garment impact --list > /tmp/e2e/out/impact_list.json
check-garment impact --piece "#36" --arg 1.0 > /tmp/e2e/out/impact_36_hi.json
check-garment sloper --list > /tmp/e2e/out/sloper_list.json
check-garment pieces --input /tmp/e2e/{args.dxf.name} > /tmp/e2e/out/pieces.json
check-garment measure --input /tmp/e2e/{args.dxf.name} --piece sleeve_M --arm-mm 239 --stretch non_stretch --backend wasm --out /tmp/e2e/out/cuff.png > /tmp/e2e/out/measure.json
check-garment sloper-3d --list > /tmp/e2e/out/sloper3d_list.json
check-garment sloper-3d --sloper sophie --fabric 01_chiffon_sheer --erp-tier 4 --grain-deg 0 --out /tmp/e2e/out/chiffon.png --glb-out /tmp/e2e/out/chiffon.glb --html-out /tmp/e2e/out/chiffon.html > /tmp/e2e/out/chiffon.json
python3 /tmp/e2e/skill_unzip/lite-3d-pattern-checker/tests/verify_skill.py > /tmp/e2e/out/verify_skill.txt
python3 - <<'PY'
import json
from pathlib import Path
out = Path("/tmp/e2e/out")
imp = json.loads((out / "impact_36_hi.json").read_text())
pcs = json.loads((out / "pieces.json").read_text())
msr = json.loads((out / "measure.json").read_text())
s3d = json.loads((out / "chiffon.json").read_text())
vtxt = (out / "verify_skill.txt").read_text()
summary = {{
    "version": "{args.wheel.name}",
    "impact_count": json.loads((out / "impact_list.json").read_text())["count"],
    "impact_36_hi": {{"state": imp["state"], "evaluated": imp["parameter"]["evaluated"], "fit_verified": imp["fit_verified"]}},
    "sloper_count": json.loads((out / "sloper_list.json").read_text())["count"],
    "pieces_count": len(pcs["pieces"]),
    "sleeve_M_flat_mm": msr["measurement"]["flat_mm"],
    "sleeve_M_source_layer": msr["measurement"].get("source_layer"),
    "sleeve_M_pd_mm": msr["measurement"]["physics"]["particle_distance_mm"],
    "sleeve_M_fit_verified": msr["fit_verified"],
    "sloper3d_hem_cm": s3d["metrics"]["hem_width_cm"],
    "sloper3d_fit_verified": s3d["fit_verified"],
    "verify_skill_passed": "ALL STANDALONE LITE 3D PATTERN CHECKER CHECKS PASSED." in vtxt,
    "status": "PASS" if (
        imp["state"] == "hi"
        and abs(msr["measurement"]["flat_mm"] - 235.36) <= 0.05
        and msr["fit_verified"] is False
        and s3d["fit_verified"] is False
        and "ALL STANDALONE LITE 3D PATTERN CHECKER CHECKS PASSED." in vtxt
    ) else "FAIL",
}}
(out / "linux_cli_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
PY
"""
        cli_run = _boat_exec(sandbox_id, cli_script, timeout=300)
        cli_summary_path = out_dir / "linux_cli_summary.json"
        linux_cli: dict[str, Any] = {"returncode": cli_run.returncode}
        if cli_run.returncode == 0:
            _boat_get(sandbox_id, "/tmp/e2e/out/linux_cli_summary.json", cli_summary_path)
            linux_cli.update(json.loads(cli_summary_path.read_text(encoding="utf-8")))
        else:
            linux_cli.update(status="FAIL", stderr=cli_run.stderr[-1500:], stdout=cli_run.stdout[-1500:])

        # Strict grader inside clean Boat Linux VM
        strict_result: dict[str, Any] = {"status": "SKIPPED"}
        if has_iter:
            sg_cmd = f"""set -euo pipefail
mkdir -p /tmp/e2e/iter
tar -xzf /tmp/e2e/iteration.tar.gz -C /tmp/e2e/iter
if [ -x /tmp/e2e/venv/bin/python3 ]; then
  PY=/tmp/e2e/venv/bin/python3
else
  PY=python3
fi
$PY -c "import numpy" 2>/dev/null || $PY -m pip install --quiet numpy 2>/dev/null || true
$PY /tmp/e2e/strict_grader.py --iteration-dir /tmp/e2e/iter --dxf /tmp/e2e/{args.dxf.name} --out /tmp/e2e/out/strict_audit.json
"""
            sg_run = _boat_exec(sandbox_id, sg_cmd, timeout=300)
            if sg_run.returncode == 0:
                sg_local = out_dir / "strict_audit_boat.json"
                _boat_get(sandbox_id, "/tmp/e2e/out/strict_audit.json", sg_local)
                strict_doc = json.loads(sg_local.read_text(encoding="utf-8"))
                strict_result = {
                    "status": "COMPLETED",
                    "comparison_summary": strict_doc["comparison_summary"],
                    "kernel_selfcheck": strict_doc["kernel_selfcheck"],
                    "report_file": str(sg_local),
                }
            else:
                strict_result = {"status": "FAIL", "stderr": sg_run.stderr[-1200:]}

        # Playwright HTML E2E inside Boat Linux VM
        pw_result: dict[str, Any] = {"status": "SKIPPED"}
        pw_targets = []
        for idx, html_path in enumerate(args.html or []):
            remote_name = f"page_{idx}_{html_path.name}"
            _boat_put(sandbox_id, html_path, f"/tmp/pw_serve/{remote_name}")
            kind = "review" if "review" in html_path.name.lower() else ("real80" if "real80" in html_path.name.lower() else "generic")
            pw_targets.append({"name": html_path.stem, "file": remote_name, "external": False, "kind": kind})
        if args.live_url:
            pw_targets.append({"name": "live_pages", "url": args.live_url, "external": True, "kind": "real80"})
        if pw_targets:
            with tempfile.TemporaryDirectory() as td:
                cfg_f = Path(td) / "pw_cfg.json"
                cfg_f.write_text(json.dumps({"targets": pw_targets}), encoding="utf-8")
                probe_f = Path(td) / "pw_probe.py"
                probe_f.write_text(PLAYWRIGHT_PROBE_PY, encoding="utf-8")
                _boat_put(sandbox_id, cfg_f, "/tmp/pw_cfg.json")
                _boat_put(sandbox_id, probe_f, "/tmp/pw_probe.py")
            pw_cmd = """set -euo pipefail
if [ -x /tmp/e2e/venv/bin/python3 ]; then
  PY=/tmp/e2e/venv/bin/python3
else
  PY=python3
fi
$PY -c "import playwright" 2>/dev/null || ($PY -m pip install --quiet playwright && $PY -m playwright install chromium)
$PY /tmp/pw_probe.py
"""
            pw_run = _boat_exec(sandbox_id, pw_cmd, timeout=300)
            if pw_run.returncode == 0:
                pw_local = out_dir / "playwright_report.json"
                _boat_get(sandbox_id, "/tmp/pw_out/playwright_report.json", pw_local)
                pw_result = json.loads(pw_local.read_text(encoding="utf-8"))
                for page_row in pw_result.get("pages", []):
                    shot = page_row.get("screenshot")
                    if shot:
                        _boat_get(sandbox_id, f"/tmp/pw_out/{shot}", out_dir / "screenshots" / shot)
            else:
                pw_result = {"status": "FAIL", "stdout": pw_run.stdout[-1500:], "stderr": pw_run.stderr[-1500:]}

        return {
            "sandbox_id": sandbox_id,
            "duration_seconds": round(time.monotonic() - t0, 2),
            "linux_vm": linux_cli,
            "strict_audit": strict_result,
            "playwright_web": pw_result,
        }
    finally:
        if sandbox_id:
            stop_info = _boat_stop(sandbox_id)
            (out_dir / "linux_stop_readback.json").write_text(json.dumps(stop_info, indent=2), encoding="utf-8")


def run_clo3d_boat_e2e(args: argparse.Namespace, label: str, out_dir: Path) -> dict[str, Any]:
    sandbox_id = None
    t0 = time.monotonic()
    try:
        sandbox_id = _boat_create(
            name=f"cg-e2e-clo3d-{int(time.time())%10000}",
            label=label,
            vm_type="large",
            from_snapshot="clo3d-infra-v2",
        )
        remote_dir = "/home/user/clo-wine/prefix/drive_c/work_cg_e2e"
        _boat_exec(sandbox_id, f"mkdir -p {remote_dir}", timeout=60)
        _boat_put(sandbox_id, args.dxf, f"{remote_dir}/{args.dxf.name}")
        with tempfile.TemporaryDirectory() as td:
            cfg_f = Path(td) / "clo_cfg.json"
            cfg_f.write_text(json.dumps({"win_dxf": f"C:/work_cg_e2e/{args.dxf.name}", "min_pieces": 3}), encoding="utf-8")
            probe_f = Path(td) / "clo_probe.py"
            probe_f.write_text(CLO3D_PROBE_PY, encoding="utf-8")
            _boat_put(sandbox_id, cfg_f, "/tmp/clo_cfg.json")
            _boat_put(sandbox_id, probe_f, "/tmp/clo_probe.py")
        run = _boat_exec(sandbox_id, "python3 /tmp/clo_probe.py", timeout=480)
        if run.returncode == 0:
            clo_local = out_dir / "clo3d_report.json"
            _boat_get(sandbox_id, "/tmp/clo_report.json", clo_local)
            doc = json.loads(clo_local.read_text(encoding="utf-8"))
            doc["sandbox_id"] = sandbox_id
            doc["duration_seconds"] = round(time.monotonic() - t0, 2)
            return doc
        return {"sandbox_id": sandbox_id, "status": "FAIL", "stdout": run.stdout[-1500:], "stderr": run.stderr[-1500:]}
    finally:
        if sandbox_id:
            stop_info = _boat_stop(sandbox_id)
            (out_dir / "clo3d_stop_readback.json").write_text(json.dumps(stop_info, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Real-machine boat.dev E2E grader for check-garment (Eval-5).")
    parser.add_argument("--wheel", required=True, type=Path, help="Built check-garment .whl path")
    parser.add_argument("--skill-zip", required=True, type=Path, help="Packaged lite-3d-pattern-checker .zip path")
    parser.add_argument("--dxf", required=True, type=Path, help="Factory DXF (SP-DENIM-BLOUSE-01_M.dxf) for ASTM Layer 14 check")
    parser.add_argument("--iteration-dir", type=Path, help="Optional eval iteration dir to audit with strict_grader.py inside Boat VM")
    parser.add_argument("--html", type=Path, action="append", help="Offline HTML file(s) to verify via Boat Playwright")
    parser.add_argument("--live-url", help="Optional public URL (e.g. GitHub Pages) to verify via Boat Playwright")
    parser.add_argument("--with-clo3d", action="store_true", help="Also run real Boat CLO 3D 2026.1.382 (clo3d-infra-v2) DXF import verification")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory for boat_e2e_report.json & screenshots")
    args = parser.parse_args(argv)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    label = f"job=cg-e2e-grader-{int(time.time())%100000}"

    linux_bundle = run_linux_boat_e2e(args, label, args.out_dir)
    clo3d_bundle = run_clo3d_boat_e2e(args, label, args.out_dir) if args.with_clo3d else {"status": "SKIPPED"}
    cleanup = _boat_remaining(label)

    overall_ok = (
        linux_bundle["linux_vm"].get("status") == "PASS"
        and linux_bundle["playwright_web"].get("status") in ("PASS", "SKIPPED")
        and clo3d_bundle.get("status") in ("PASS", "SKIPPED")
        and cleanup["remaining_sandboxes"] == 0
    )
    report = {
        "contract": "check_garment.boat_e2e_grader.v1",
        "overall_status": "PASS" if overall_ok else "FAIL",
        "inputs": {
            "wheel": {"name": args.wheel.name, "sha256": _sha256(args.wheel), "bytes": args.wheel.stat().st_size},
            "skill_zip": {"name": args.skill_zip.name, "sha256": _sha256(args.skill_zip), "bytes": args.skill_zip.stat().st_size},
            "dxf": {"name": args.dxf.name, "sha256": _sha256(args.dxf), "bytes": args.dxf.stat().st_size},
        },
        "linux_sandbox_id": linux_bundle["sandbox_id"],
        "linux_vm": linux_bundle["linux_vm"],
        "strict_audit": linux_bundle["strict_audit"],
        "playwright_web": linux_bundle["playwright_web"],
        "clo3d_vm": clo3d_bundle,
        "cleanup": cleanup,
    }
    report_path = args.out_dir / "boat_e2e_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "overall_status": report["overall_status"],
        "linux_vm": report["linux_vm"].get("status"),
        "playwright_web": report["playwright_web"].get("status"),
        "clo3d_vm": report["clo3d_vm"].get("status"),
        "remaining_sandboxes": cleanup["remaining_sandboxes"],
        "report_path": str(report_path),
    }, indent=2, ensure_ascii=False))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
