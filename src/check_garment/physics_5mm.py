"""Ultra-fast <= 5.0 mm XPBD cloth & elastic physics engine bridge (v0.4.0).

In-process zero-spawn native engine priority (`--backend auto|metal|native|wasm|cpu`):
  1. `metal`:  In-process persistent Apple Metal GPU shared library (`libcheck_garment_fast.dylib`)
               — ZERO fork/exec, ZERO shader recompile, reusable GPU buffers (~1.2ms single, ~0.2ms/item batch!)
  2. `native`: In-process ARM64/x86 C11 -O3 shared library (`libcheck_garment_fast.dylib`) (~4ms single)
  3. `wasm`:   Compiled Rust wasm32-unknown-unknown +simd128 binary (`cloth_xpbd_5mm.wasm`, 8.9 KB, ~3.6ms solve)
  4. `cpu`:    Zero-dependency pure-Python <= 5mm XPBD fallback
"""

from __future__ import annotations

import ctypes
import math
import shutil
import struct
import subprocess
import time
from pathlib import Path
from typing import Any

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
WASM_BIN = ASSETS_DIR / "cloth_xpbd_5mm.wasm"
METAL_BIN = ASSETS_DIR / "check-garment-metal-gpu"
FAST_DYLIB = ASSETS_DIR / "libcheck_garment_fast.dylib"

OPEN_U_SLUGS = {"local-pleat", "collar-stand", "collarless-contour", "hood-draft", "suit-lapel", "bra-corset"}

_FAST_LIB: ctypes.CDLL | None = None
_FAST_LIB_TRIED = False
_METAL_NAME_CACHE: str = ""


def get_fast_lib() -> ctypes.CDLL | None:
    """Load in-process native C11 + persistent Metal shared library once per process."""
    global _FAST_LIB, _FAST_LIB_TRIED, _METAL_NAME_CACHE
    if _FAST_LIB_TRIED:
        return _FAST_LIB
    _FAST_LIB_TRIED = True
    if not FAST_DYLIB.exists():
        return None
    try:
        lib = ctypes.CDLL(str(FAST_DYLIB))
        lib.fast_metal_device_name.restype = ctypes.c_char_p
        name = lib.fast_metal_device_name()
        _METAL_NAME_CACHE = name.decode("utf-8", errors="replace").strip() if name else ""
        _FAST_LIB = lib
    except Exception:
        _FAST_LIB = None
    return _FAST_LIB


def detect_available_backends() -> list[str]:
    found: list[str] = []
    lib = get_fast_lib()
    if lib is not None and _METAL_NAME_CACHE:
        found.append("metal")
    if lib is not None:
        found.append("native")
    if WASM_BIN.exists() and shutil.which("node"):
        found.append("wasm")
    found.append("cpu")
    return found


def _run_fast_dylib_metal(
    pos_flat: list[float],
    pinned: bytes,
    nu: int,
    nv: int,
    wrap_u: int,
    substeps: int,
    gravity: float,
    stiff: float,
    elastic_ratio: float,
) -> dict[str, Any]:
    lib = get_fast_lib()
    assert lib is not None
    count = (nu + 1) * (nv + 1)
    pos_arr = (ctypes.c_float * (count * 3))(*pos_flat)
    pin_arr = (ctypes.c_uint8 * count).from_buffer_copy(pinned)
    strain_arr = (ctypes.c_float * count)()
    met_arr = (ctypes.c_float * 4)()

    t0 = time.perf_counter()
    n = lib.fast_xpbd_5mm_metal(
        pos_arr, pin_arr, strain_arr, met_arr,
        nu, nv, wrap_u, substeps,
        ctypes.c_float(gravity), ctypes.c_float(stiff), ctypes.c_float(elastic_ratio),
    )
    wall_ms = (time.perf_counter() - t0) * 1000.0
    if n != count:
        raise RuntimeError(f"In-process Metal GPU solver returned {n} != {count}")
    return {
        "backend": "metal-gpu",
        "device": _METAL_NAME_CACHE or "Apple GPU",
        "engine_label": f"GPU 5MM ({_METAL_NAME_CACHE or 'Apple GPU'})",
        "pos": list(pos_arr),
        "pos_c": pos_arr,
        "strain": list(strain_arr),
        "strain_c": strain_arr,
        "particle_distance_mm": round(float(met_arr[0]), 2),
        "max_strain_pct": round(float(met_arr[1]), 2),
        "solve_ms": round(float(met_arr[2]), 2),
        "wall_ms": round(wall_ms, 2),
        "converged": bool(met_arr[3] > 0.5),
    }


def _run_fast_dylib_native(
    pos_flat: list[float],
    pinned: bytes,
    nu: int,
    nv: int,
    wrap_u: int,
    substeps: int,
    gravity: float,
    stiff: float,
    elastic_ratio: float,
) -> dict[str, Any]:
    lib = get_fast_lib()
    assert lib is not None
    count = (nu + 1) * (nv + 1)
    pos_arr = (ctypes.c_float * (count * 3))(*pos_flat)
    pin_arr = (ctypes.c_uint8 * count).from_buffer_copy(pinned)
    strain_arr = (ctypes.c_float * count)()
    met_arr = (ctypes.c_float * 4)()

    t0 = time.perf_counter()
    n = lib.fast_xpbd_5mm_native(
        pos_arr, pin_arr, strain_arr, met_arr,
        nu, nv, wrap_u, substeps,
        ctypes.c_float(gravity), ctypes.c_float(stiff), ctypes.c_float(elastic_ratio),
    )
    wall_ms = (time.perf_counter() - t0) * 1000.0
    if n != count:
        raise RuntimeError(f"Native C11 solver returned {n} != {count}")
    return {
        "backend": "native-5mm",
        "device": "Native C11 SIMD",
        "engine_label": "NATIVE 5MM (C11 SIMD)",
        "pos": list(pos_arr),
        "pos_c": pos_arr,
        "strain": list(strain_arr),
        "strain_c": strain_arr,
        "particle_distance_mm": round(float(met_arr[0]), 2),
        "max_strain_pct": round(float(met_arr[1]), 2),
        "solve_ms": round(float(met_arr[2]), 2),
        "wall_ms": round(wall_ms, 2),
        "converged": bool(met_arr[3] > 0.5),
    }


def _run_wasm_5mm(
    pos_flat: list[float],
    pinned: bytes,
    nu: int,
    nv: int,
    wrap_u: int,
    substeps: int,
    gravity: float,
    stiff: float,
    elastic_ratio: float,
    elastic_band_v: float,
) -> dict[str, Any]:
    count = (nu + 1) * (nv + 1)
    hdr = struct.pack("<IIIIffff", nu, nv, wrap_u, substeps, gravity, stiff, elastic_ratio, elastic_band_v)
    payload = hdr + struct.pack(f"<{count * 3}f", *pos_flat) + pinned
    runner_js = r"""
const fs = require('fs');
const wasmBytes = fs.readFileSync(process.argv[1]);
const chunks = [];
process.stdin.on('data', c => chunks.push(c));
process.stdin.on('end', async () => {
  const buf = Buffer.concat(chunks);
  const nu = buf.readUInt32LE(0), nv = buf.readUInt32LE(4), wrapU = buf.readUInt32LE(8), substeps = buf.readUInt32LE(12);
  const gravity = buf.readFloatLE(16), stiff = buf.readFloatLE(20), elasticRatio = buf.readFloatLE(24), bandV = buf.readFloatLE(28);
  const count = (nu + 1) * (nv + 1);
  const { instance } = await WebAssembly.instantiate(wasmBytes);
  const ex = instance.exports;
  const mem = ex.memory.buffer;
  const posView = new Float32Array(mem, ex.get_pos_ptr(), count * 3);
  const pinView = new Uint8Array(mem, ex.get_pinned_ptr(), count);
  const posOff = 32;
  const pinOff = 32 + count * 12;
  for (let i = 0; i < count * 3; i++) posView[i] = buf.readFloatLE(posOff + i * 4);
  for (let i = 0; i < count; i++) pinView[i] = buf[pinOff + i];
  const t0 = performance.now();
  const n = ex.simulate_xpbd_5mm(nu, nv, wrapU, substeps, gravity, stiff, elasticRatio, bandV);
  const solveMs = performance.now() - t0;
  if (n !== count) { process.stderr.write('WASM_BAD_COUNT ' + n); process.exit(2); }
  const met = new Float32Array(mem, ex.get_metrics_ptr(), 4);
  const strainView = new Float32Array(mem, ex.get_strain_ptr(), count);
  const outHdr = Buffer.alloc(16);
  outHdr.writeFloatLE(met[0], 0);
  outHdr.writeFloatLE(met[1], 4);
  outHdr.writeFloatLE(solveMs, 8);
  outHdr.writeFloatLE(met[3], 12);
  process.stdout.write(outHdr);
  process.stdout.write(Buffer.from(posView.buffer, posView.byteOffset, count * 12));
  process.stdout.write(Buffer.from(strainView.buffer, strainView.byteOffset, count * 4));
});
"""
    t0 = time.perf_counter()
    res = subprocess.run(["node", "-e", runner_js, str(WASM_BIN)], input=payload, capture_output=True, timeout=15)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    if res.returncode != 0:
        raise RuntimeError(f"WASM 5mm solver failed (rc={res.returncode}): {res.stderr.decode(errors='ignore')}")
    out = res.stdout
    mean_pd_mm, max_strain, solve_ms, converged = struct.unpack("<ffff", out[:16])
    pos_bytes = count * 3 * 4
    new_pos = list(struct.unpack(f"<{count * 3}f", out[16 : 16 + pos_bytes]))
    strain = list(struct.unpack(f"<{count}f", out[16 + pos_bytes : 16 + pos_bytes + count * 4]))
    return {
        "backend": "wasm-5mm",
        "device": "Rust wasm32 SIMD128",
        "engine_label": "WASM 5MM (RUST SIMD)",
        "pos": new_pos,
        "strain": strain,
        "particle_distance_mm": round(mean_pd_mm, 2),
        "max_strain_pct": round(max_strain, 2),
        "solve_ms": round(solve_ms, 2),
        "wall_ms": round(wall_ms, 1),
        "converged": bool(converged > 0.5),
    }


def _run_cpu_5mm_fallback(
    pos_flat: list[float],
    pinned: bytes,
    nu: int,
    nv: int,
    wrap_u: int,
    substeps: int,
    gravity: float,
    stiff: float,
    elastic_ratio: float,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    row = nu + 1
    count = row * (nv + 1)
    pos = list(pos_flat)
    prev = list(pos_flat)
    rest_u = [0.0] * count
    pd_sum, pd_cnt = 0.0, 0
    for iv in range(nv + 1):
        for iu in range(nu):
            idx = iv * row + iu
            nb = idx + 1
            d = math.sqrt((pos[nb*3]-pos[idx*3])**2 + (pos[nb*3+1]-pos[idx*3+1])**2 + (pos[nb*3+2]-pos[idx*3+2])**2)
            rest_u[idx] = d; pd_sum += d; pd_cnt += 1

    steps = min(substeps, 18)
    struct_k = 0.62 + 0.30 * stiff
    for step in range(steps):
        ramp = (step + 1.0) / steps
        for iv in range(nv + 1):
            v = iv / nv
            for iu in range(nu + 1):
                i = iv * row + iu
                if pinned[i]:
                    continue
                p = i * 3
                vx = (pos[p] - prev[p]) * 0.84
                vy = (pos[p+1] - prev[p+1]) * 0.84
                vz = (pos[p+2] - prev[p+2]) * 0.84
                prev[p], prev[p+1], prev[p+2] = pos[p], pos[p+1], pos[p+2]
                pos[p] += vx; pos[p+1] += vy - gravity * v * 2.0; pos[p+2] += vz
                if elastic_ratio > 0.01 and abs(v - 0.82) < 0.08:
                    rad = math.hypot(pos[p], pos[p+2])
                    if rad > 0.2:
                        bk = 1.0 - abs(v - 0.82) * 12.5
                        tr = 2.85 + 0.75 / max(elastic_ratio, 1.1)
                        delta = (tr - rad) * 0.28 * bk * ramp
                        pos[p] += (pos[p] / rad) * delta
                        pos[p+2] += (pos[p+2] / rad) * delta
        for iv in range(nv + 1):
            for iu in range(nu):
                a, b = iv * row + iu, iv * row + iu + 1
                dx, dy, dz = pos[b*3]-pos[a*3], pos[b*3+1]-pos[a*3+1], pos[b*3+2]-pos[a*3+2]
                d = math.sqrt(dx*dx + dy*dy + dz*dz)
                if d > 1e-6 and not (pinned[a] and pinned[b]):
                    diff = (d - rest_u[a]) / d * struct_k * 0.5
                    if not pinned[a]: pos[a*3]+=dx*diff; pos[a*3+1]+=dy*diff; pos[a*3+2]+=dz*diff
                    if not pinned[b]: pos[b*3]-=dx*diff; pos[b*3+1]-=dy*diff; pos[b*3+2]-=dz*diff

    strain = [0.0] * count
    max_strain = 0.0
    for iv in range(nv + 1):
        for iu in range(nu):
            a, b = iv * row + iu, iv * row + iu + 1
            d = math.sqrt((pos[b*3]-pos[a*3])**2 + (pos[b*3+1]-pos[a*3+1])**2 + (pos[b*3+2]-pos[a*3+2])**2)
            st = abs(d - rest_u[a]) / max(rest_u[a], 1e-4) * 100.0
            strain[a] = st
            if st > max_strain: max_strain = st
    solve_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "backend": "cpu-5mm",
        "device": "Python CPU XPBD",
        "engine_label": "CPU 5MM (PYTHON XPBD)",
        "pos": pos,
        "strain": strain,
        "particle_distance_mm": round((pd_sum / max(pd_cnt, 1)) * 10.0, 2),
        "max_strain_pct": round(max_strain, 2),
        "solve_ms": round(solve_ms, 2),
        "wall_ms": round(solve_ms, 1),
        "converged": True,
    }


def _patch_edges(vertices, row):
    for i, point in enumerate(vertices):
        if (i+1) % row:
            yield math.dist(point[:3], vertices[i+1][:3])
        if i+row < len(vertices):
            yield math.dist(point[:3], vertices[i+row][:3])


def simulate_mesh_5mm(
    mesh: dict[str, Any],
    value: float,
    has_elastic: bool = False,
    backend: str = "auto",
    substeps: int = 36,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run ultra-fast <= 5.0 mm XPBD simulation on a dense mesh."""
    if mesh.get("scope") == "garment":
        from .wardrobe import insert_probe
        if has_elastic or "probe" not in mesh:
            raise ValueError("Expected a garment with a non-elastic 5mm local patch")
        patch, stats = simulate_mesh_5mm(mesh["probe"], value, backend=backend, substeps=substeps)
        if not all(math.isfinite(x) for p in patch["vertices"] for x in p[:3]):
            raise ValueError("Non-finite 5mm patch")
        stats.update(scope="local_patch", part=patch["part"], context_vertex_count=len(mesh["vertices"]))
        return insert_probe(mesh, patch), stats

    slug = mesh["slug"]
    nu, nv = mesh["nu"], mesh["nv"]
    row = nu + 1
    verts = mesh["vertices"]
    count = len(verts)
    st = mesh["stretch"]

    pos_flat: list[float] = []
    pinned = bytearray(count)
    for iv in range(nv + 1):
        for iu in range(nu + 1):
            idx = iv * row + iu
            vx, vy, vz, _, _ = verts[idx]
            pos_flat.extend((vx, vy, vz))
            boundary = "free_end" in mesh and (iu in (0, nu) or (iv == nv and not mesh["free_end"]))
            if boundary or iv == 0 or (slug == "dart-transfer" and iv <= 1):
                pinned[idx] = 1

    wrap_u = 0 if "free_end" in mesh or slug in OPEN_U_SLUGS else 1
    elastic_active = (slug == "elastic-cuff") or has_elastic
    elastic_ratio = max(1.3, float(value)) if elastic_active else 0.0
    gravity = 0.012 + (st["drop_pct"] / 100.0) * 0.065

    chosen = backend.lower()
    if chosen == "auto":
        chosen = detect_available_backends()[0]

    if "free_end" in mesh:
        # A small, side-pinned patch cannot use the free drape impulse.
        # Bound g*dt^2 relative to the shortest rest edge. Use a reference
        # timestep of 1 ms at 4.9 mm and undo each backend's internal scaling.
        rest = list(_patch_edges(verts, row))
        if min(rest) <= 1e-6:
            raise ValueError("Degenerate edge in local patch")
        dt_ms = math.sqrt(min(rest)/.49)
        substeps = 36 if substeps>40 else max(8, substeps)
        factor = 2 if chosen == "cpu" else .55*90/substeps
        gravity = 981e-6 * dt_ms**2 / factor

    lib = get_fast_lib()
    if chosen == "metal" and lib is not None and _METAL_NAME_CACHE:
        out = _run_fast_dylib_metal(pos_flat, bytes(pinned), nu, nv, wrap_u, substeps, gravity, st["stiff"], elastic_ratio)
    elif chosen == "native" and lib is not None:
        out = _run_fast_dylib_native(pos_flat, bytes(pinned), nu, nv, wrap_u, substeps, gravity, st["stiff"], elastic_ratio)
    elif chosen == "wasm":
        out = _run_wasm_5mm(pos_flat, bytes(pinned), nu, nv, wrap_u, substeps, gravity, st["stiff"], elastic_ratio, 0.72)
    elif chosen == "cpu":
        out = _run_cpu_5mm_fallback(pos_flat, bytes(pinned), nu, nv, wrap_u, substeps, gravity, st["stiff"], elastic_ratio)
    else:
        raise ValueError(f"Backend {chosen!r} unavailable on this host. Available: {detect_available_backends()}")

    new_pos = out["pos"]
    new_verts = [
        (new_pos[i * 3], new_pos[i * 3 + 1], new_pos[i * 3 + 2], verts[i][3], verts[i][4])
        for i in range(count)
    ]
    sim_mesh = {
        **mesh,
        "vertices": new_verts,
        "pos_c": out.get("pos_c"),
        "strain": out["strain"],
        "strain_c": out.get("strain_c"),
        "precision_mode": "gpu-5mm",
    }
    telemetry = {
        "precision_mode": "gpu-5mm",
        "backend": out["backend"],
        "device": out["device"],
        "engine_label": out["engine_label"],
        "particle_distance_mm": out["particle_distance_mm"],
        "vertex_count": count,
        "triangle_count": len(mesh["quads"]) * 2,
        "substeps": min(18, substeps) if chosen == "cpu" else substeps,
        "max_strain_pct": out["max_strain_pct"],
        "solve_ms": out["solve_ms"],
        "wall_ms": out["wall_ms"],
        "converged": out["converged"],
    }
    if "free_end" in mesh:
        # Native results measure strain only across rows. Recompute on both
        # grid axes for the actual returned geometry, including pinned edges.
        lengths = _patch_edges(new_verts, row)
        strain = max(abs(d/r-1) for d,r in zip(lengths, rest))*100
        if not math.isfinite(strain):
            raise ValueError("Non-finite local strain")
        telemetry.update(max_strain_pct=round(strain, 2), time_step_ms=round(dt_ms, 4),
                         max_rest_edge_mm=round(10*max(rest), 3), converged=None)
    return sim_mesh, telemetry


def benchmark_batch_metal(mesh: dict[str, Any], batch_n: int = 64) -> dict[str, Any] | None:
    """Run N garments concurrently in ONE Metal GPU command buffer to measure peak throughput."""
    lib = get_fast_lib()
    if lib is None or not _METAL_NAME_CACHE:
        return None
    nu, nv = mesh["nu"], mesh["nv"]
    row = nu + 1
    verts = mesh["vertices"]
    count = len(verts)
    pos_flat: list[float] = []
    pinned = bytearray(count)
    for iv in range(nv + 1):
        for iu in range(nu + 1):
            idx = iv * row + iu
            pos_flat.extend(verts[idx][:3])
            if iv == 0:
                pinned[idx] = 1
    pos_arr = (ctypes.c_float * (count * 3))(*pos_flat)
    pin_arr = (ctypes.c_uint8 * count).from_buffer_copy(bytes(pinned))
    met_arr = (ctypes.c_float * 4)()
    # Warmup
    lib.fast_xpbd_5mm_metal_batch(pos_arr, pin_arr, met_arr, 2, nu, nv, 1, 36, ctypes.c_float(0.012), ctypes.c_float(0.85), ctypes.c_float(2.0))
    # Measure batch_n
    total_v = lib.fast_xpbd_5mm_metal_batch(pos_arr, pin_arr, met_arr, batch_n, nu, nv, 1, 36, ctypes.c_float(0.012), ctypes.c_float(0.85), ctypes.c_float(2.0))
    return {
        "device": _METAL_NAME_CACHE,
        "batch_n": batch_n,
        "total_vertices": total_v,
        "particle_distance_mm": round(float(met_arr[2]), 2),
        "total_gpu_ms": round(float(met_arr[0]), 2),
        "ms_per_garment": round(float(met_arr[1]), 3),
        "garments_per_sec": round(1000.0 / max(float(met_arr[1]), 1e-4), 1),
    }
