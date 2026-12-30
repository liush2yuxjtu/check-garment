"""Offline single-file HTML baker & Atelier Lite Viewer plugin injector.

Embeds BOTH:
  - Compiled Rust wasm32-unknown-unknown <= 5mm XPBD cloth solver (`cloth_xpbd_5mm.wasm`, ~7.3 KB)
  - Real WebGPU WGSL Compute + Depth-Buffered Render pipeline (inside `lite_pattern_checker_ui.js`)
No external dependencies, strict offline CSP (`'wasm-unsafe-eval'`), file:// ready.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

from .atlas import catalog
from .catalog import resolve_slug

ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def _ui_script() -> str:
    data = (ASSETS_DIR / "wardrobe.json").read_text(encoding="utf-8").replace("<", r"\u003c")
    wardrobe = (ASSETS_DIR / "wardrobe.js").read_text(encoding="utf-8")
    ui = (ASSETS_DIR / "lite_pattern_checker_ui.js").read_text(encoding="utf-8")
    index = json.dumps(catalog(), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    scripts = ["freesewing.min.js", "pattern_engine.js", "pattern_cad_kernel.js", "sample_engine.js",
               "inspection_engine.js", "atlas_rules.js", "atlas.js"]
    library = "\n".join((ASSETS_DIR / file).read_text(encoding="utf-8") for file in scripts)
    return f"window.__GARMENT_BLOCKS__={data};\nwindow.__PATTERN_INDEX__={index};\n{wardrobe}\n{library}\n{ui}"


def _css() -> str:
    return "\n".join((ASSETS_DIR / f).read_text(encoding="utf-8") for f in ("lite_pattern_checker_ui.css", "atlas.css"))


def _wasm_bootstrap_script() -> str:
    wasm_path = ASSETS_DIR / "cloth_xpbd_5mm.wasm"
    if not wasm_path.exists():
        return "<script>window.__CHECK_GARMENT_WASM_B64__ = '';</script>"
    b64 = base64.b64encode(wasm_path.read_bytes()).decode("ascii")
    return f'<script id="lite-3d-pattern-checker-wasm">window.__CHECK_GARMENT_WASM_B64__ = "{b64}";</script>'


def bake_standalone_html(
    out_html: Path,
    structure: str = "flare-sleeve",
    view: str = "single",
    precision: str = "quick",
) -> int:
    """Bake a 100% standalone, zero-CDN, strict-CSP offline interactive HTML playground."""
    slug = resolve_slug(structure)
    prec = "gpu-5mm" if precision not in ("quick", "cpu") else "quick"
    css = _css()
    js = _ui_script()
    wasm_tag = _wasm_bootstrap_script()

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'unsafe-inline'; img-src data: blob:; connect-src blob: data:; base-uri 'none'; form-action 'none'" />
  <title>成衣工坊 · 选款试版</title>
  <style>
    html, body {{ margin: 0; padding: 0; width: 100%; }}
    #lite-pattern-checker-root {{ width: 100%; height: 640px; }}
{css}
  </style>
</head>
<body>
  <div id="lite-pattern-checker-root" class="lpc-root" data-structure="{slug}" data-view="{view}" data-precision="{prec}"></div>
  <script>
    (function fitTopWindow() {{
      if (window.self !== window.top && !location.search.includes('gate=1')) return;
      var root = document.getElementById('lite-pattern-checker-root');
      var sync = function () {{ root.style.height = Math.max(620, window.innerHeight) + 'px'; }};
      sync();
      window.addEventListener('resize', sync);
    }})();
  </script>
  {wasm_tag}
  <script id="lite-3d-pattern-checker-js">
{js}
  </script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")
    return out_html.stat().st_size


def inject_into_lite_viewer(base_html: Path, out_html: Path) -> int:
    """Idempotently bake the Lite 3D Pattern Checker (WASM + WebGPU + Quick) into an existing Lite Viewer HTML."""
    if not base_html.exists():
        raise FileNotFoundError(f"Base Lite Viewer HTML not found: {base_html}")
    css = _css()
    js = _ui_script()
    wasm_tag = _wasm_bootstrap_script()
    source = base_html.read_text(encoding="utf-8")

    marker_start = "<!-- LITE-3D-PATTERN-CHECKER-PLUGIN-START -->"
    marker_end = "<!-- LITE-3D-PATTERN-CHECKER-PLUGIN-END -->"
    if marker_start in source and marker_end in source:
        head, rest = source.split(marker_start, 1)
        _, tail = rest.split(marker_end, 1)
        source = head.removesuffix("\n") + tail.removeprefix("\n")

    injection = (
        f"\n{marker_start}\n"
        f"<style id=\"lite-3d-pattern-checker-css\">\n{css}\n</style>\n"
        f"{wasm_tag}\n"
        f"<script id=\"lite-3d-pattern-checker-js\">\n{js}\n</script>\n"
        f"{marker_end}\n"
    )
    if "</body>" not in source:
        raise ValueError("Base HTML missing </body> tag")

    baked = source.replace("</body>", f"{injection}</body>", 1)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(baked, encoding="utf-8")
    return out_html.stat().st_size
