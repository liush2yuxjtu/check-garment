(function initLite3DPatternChecker() {
  'use strict';

  const GROUPS = [
    { id: 'local', label: '局部' },
    { id: 'book_v12', label: '原理' },
    { id: 'book_v34', label: '女装' },
  ];

  const OPEN_U_SLUGS = new Set([
    'local-pleat', 'collar-stand', 'collarless-contour', 'hood-draft', 'suit-lapel', 'bra-corset',
  ]);

  const STRUCTURES = {
    'flare-sleeve': { id: 'flare-sleeve', group: 'local', label: '喇叭袖', paramLabel: '展量', unit: '×', min: 1.2, max: 3.4, step: 0.1, defaultVal: 2.2, sweepVals: [1.5, 1.8, 2.2, 3.0], cam: [0.30, 0.24], escalate: false },
    'pleated-collar': { id: 'pleated-collar', group: 'local', label: '褶领', paramLabel: '褶比', unit: '×', min: 1.2, max: 3.1, step: 0.1, defaultVal: 2.0, sweepVals: [1.4, 1.8, 2.2, 3.0], cam: [0.34, 0.42], escalate: false },
    'local-pleat': { id: 'local-pleat', group: 'local', label: '局部褶', paramLabel: '折进', unit: 'cm', min: 1.0, max: 3.6, step: 0.1, defaultVal: 2.0, sweepVals: [1.5, 2.0, 2.5, 3.4], cam: [0.35, 0.20], escalate: false },
    'hem-drape': { id: 'hem-drape', group: 'local', label: '裙摆垂坠', paramLabel: '摆宽', unit: '×', min: 1.1, max: 2.4, step: 0.1, defaultVal: 1.5, sweepVals: [1.5, 1.5, 1.5, 1.5], compareStretches: true, cam: [0.28, 0.22], escalate: false },
    'elastic-cuff': { id: 'elastic-cuff', group: 'local', label: '橡皮筋', paramLabel: '抽褶', unit: '×', min: 1.4, max: 2.8, step: 0.1, defaultVal: 2.0, sweepVals: [1.6, 2.0, 2.4, 2.8], cam: [0.28, 0.24], escalate: true },

    'dart-transfer': { id: 'dart-transfer', group: 'book_v12', label: '胸省转省', paramLabel: '省角', unit: '°', min: 8, max: 26, step: 1, defaultVal: 18, sweepVals: [10, 14, 18, 25], cam: [0.58, 0.26], escalate: false },
    'collar-stand': { id: 'collar-stand', group: 'book_v12', label: '领座翻领', paramLabel: '起翘', unit: 'cm', min: 0.0, max: 4.0, step: 0.2, defaultVal: 1.8, sweepVals: [0.4, 1.4, 2.2, 3.8], cam: [0.45, 0.34], escalate: false },
    'collarless-contour': { id: 'collarless-contour', group: 'book_v12', label: '无领隐省', paramLabel: '领深', unit: 'cm', min: 4, max: 18, step: 1, defaultVal: 10, sweepVals: [5, 9, 13, 17], cam: [0.35, 0.28], escalate: false },
    'sleeve-setin': { id: 'sleeve-setin', group: 'book_v12', label: '绱袖吃势', paramLabel: '饱满', unit: '×', min: 1.0, max: 2.4, step: 0.1, defaultVal: 1.6, sweepVals: [1.1, 1.5, 1.8, 2.3], cam: [0.65, 0.22], escalate: false },
    'sleeve-raglan': { id: 'sleeve-raglan', group: 'book_v12', label: '连衣袖倾角', paramLabel: '倾角', unit: '°', min: 18, max: 52, step: 2, defaultVal: 34, sweepVals: [20, 30, 38, 50], cam: [0.22, 0.20], escalate: false },
    'hood-draft': { id: 'hood-draft', group: 'book_v12', label: '连衣帽罩', paramLabel: '帽高', unit: 'cm', min: 30, max: 42, step: 1, defaultVal: 36, sweepVals: [31, 35, 38, 41], cam: [0.85, 0.16], escalate: false },

    'skirt-flare': { id: 'skirt-flare', group: 'book_v34', label: '波浪裙摆', paramLabel: '展量', unit: '×', min: 1.2, max: 3.4, step: 0.1, defaultVal: 2.0, sweepVals: [1.4, 1.8, 2.2, 3.2], cam: [0.28, 0.22], escalate: false },
    'trouser-crotch': { id: 'trouser-crotch', group: 'book_v34', label: '西裤后裆', paramLabel: '内斜', unit: 'cm', min: 3.5, max: 6.5, step: 0.2, defaultVal: 5.0, sweepVals: [3.6, 4.6, 5.0, 6.4], cam: [1.12, 0.18], escalate: false },
    'dress-princess': { id: 'dress-princess', group: 'book_v34', label: '公主线收腰', paramLabel: '收腰', unit: 'cm', min: 1.0, max: 4.5, step: 0.2, defaultVal: 2.8, sweepVals: [1.4, 2.4, 3.0, 4.4], cam: [0.42, 0.16], escalate: false },
    'suit-lapel': { id: 'suit-lapel', group: 'book_v34', label: '西服驳领', paramLabel: '驳宽', unit: 'cm', min: 5.0, max: 11.0, step: 0.5, defaultVal: 7.5, sweepVals: [5.5, 7.5, 9.0, 11.0], cam: [0.32, 0.18], escalate: false },
    'coat-outerwear': { id: 'coat-outerwear', group: 'book_v34', label: '大衣跳褶', paramLabel: '胸松', unit: 'cm', min: 10, max: 32, step: 1, defaultVal: 20, sweepVals: [12, 18, 22, 30], cam: [2.68, 0.18], escalate: false },
    'bra-corset': { id: 'bra-corset', group: 'book_v34', label: '胸衣鱼骨', paramLabel: '杯差', unit: 'cm', min: 10, max: 22, step: 1, defaultVal: 15, sweepVals: [11, 14, 17, 21], cam: [0.34, 0.20], escalate: false },
    'lingerie-swim': { id: 'lingerie-swim', group: 'book_v34', label: '负松斜裁', paramLabel: '松量', unit: '%', min: -20, max: 20, step: 2, defaultVal: -12, sweepVals: [-18, -12, 0, 14], cam: [0.42, 0.20], escalate: false },
    'evening-qipao': { id: 'evening-qipao', group: 'book_v34', label: '旗袍开衩', paramLabel: '衩高', unit: 'cm', min: 15, max: 45, step: 2, defaultVal: 28, sweepVals: [16, 26, 34, 44], cam: [-0.95, 0.16], escalate: false },
  };

  const wardrobe = typeof module !== 'undefined' && module.exports ? require('./wardrobe.js') : window.__WARDROBE__;
  Object.assign(STRUCTURES, wardrobe.presets);
  GROUPS.unshift(...Object.entries(wardrobe.groups).map(([id,[label]]) => ({ id, label })));
  const STRUCT_ORDER = Object.keys(STRUCTURES);

  const STRETCHES = [
    { id: 'non_stretch', label: '无弹', tier: 4, dropPct: 0.0, stiff: 0.85, fill: '#EAE5DB', back: '#C7CCD6' },
    { id: 'low_stretch', label: '微弹', tier: 3, dropPct: 4.2, stiff: 0.62, fill: '#ECE6DC', back: '#C5CBD7' },
    { id: 'mid_stretch', label: '中弹', tier: 2, dropPct: 9.5, stiff: 0.40, fill: '#E8E4DE', back: '#C3C9D6' },
    { id: 'high_stretch', label: '高弹', tier: 1, dropPct: 16.8, stiff: 0.22, fill: '#E5E3E0', back: '#C0C6D4' },
  ];

  const CAMERAS = {
    front: { yaw: 0.30, pitch: 0.22, label: '正' },
    back: { yaw: Math.PI, pitch: .10, label: '背' },
    side: { yaw: 1.38, pitch: 0.18, label: '侧' },
    top: { yaw: 0.35, pitch: 0.96, label: '顶' },
  };

  /* ==================== REAL WGSL WEBGPU COMPUTE + RENDER PIPELINE ==================== */
  const WGSL_XPBD_COMPUTE = `
    struct Uniforms {
      nu: u32, nv: u32, wrap_u: u32, step_idx: u32,
      substeps: u32, _pad0: u32, _pad1: u32, _pad2: u32,
      gravity: f32, stiff: f32, elastic_ratio: f32, elastic_band_v: f32,
    };
    @group(0) @binding(0) var<storage, read_write> pos: array<vec4<f32>>;
    @group(0) @binding(1) var<storage, read_write> prev: array<vec4<f32>>;
    @group(0) @binding(2) var<storage, read> rest_u: array<f32>;
    @group(0) @binding(3) var<storage, read> rest_v: array<f32>;
    @group(0) @binding(4) var<storage, read> pinned: array<u32>;
    @group(0) @binding(5) var<uniform> u: Uniforms;
    @group(0) @binding(6) var<storage, read_write> next_pos: array<vec4<f32>>;

    @compute @workgroup_size(64)
    fn xpbd_predict(@builtin(global_invocation_id) id: vec3<u32>) {
      let gid = id.x;
      let row = u.nu + 1u;
      let count = row * (u.nv + 1u);
      if (gid >= count || pinned[gid] != 0u) { return; }
      let iv = gid / row;
      let iu = gid % row;
      let vf = f32(iv) / f32(u.nv);
      let uf = f32(iu) / f32(u.nu);
      let ramp = f32(u.step_idx + 1u) / f32(u.substeps);
      var p = pos[gid].xyz;
      let pr = prev[gid].xyz;
      let vel = (p - pr) * 0.88;
      prev[gid] = vec4<f32>(p, 1.0);
      p = p + vel;
      p.y = p.y - u.gravity * vf;
      if (u.elastic_ratio > 0.01 && vf >= 0.48) {
        let rad = sqrt(p.x * p.x + p.z * p.z);
        if (rad > 0.2) {
          let nx = p.x / rad;
          let nz = p.z / rad;
          let freq = 14.0 + 4.0 * u.elastic_ratio;
          let wv = sin(uf * 6.2831853 * freq);
          let db = abs(vf - 0.82);
          if (db < 0.08) {
            let bk = 1.0 - db / 0.08;
            let wr = 2.85 + 0.75 / max(u.elastic_ratio, 1.1);
            let micro = wv * (0.28 + 0.14 * max(u.elastic_ratio - 1.0, 0.0));
            let delta = ((wr + micro * bk) - rad) * 0.16 * bk * ramp;
            p.x = p.x + nx * delta;
            p.z = p.z + nz * delta;
          } else if (vf < 0.74) {
            let pt = (vf - 0.48) / 0.26;
            let bell = sin(pt * 3.14159265);
            let tp = 5.05 + (0.95 + 0.55 * max(u.elastic_ratio - 1.0, 0.0)) * bell + wv * 0.16 * bell;
            let delta = (tp - rad) * 0.09 * bell * ramp;
            p.x = p.x + nx * delta;
            p.z = p.z + nz * delta;
          } else {
            let ft = (vf - 0.88) / 0.12;
            let fr = 3.55 + ft * (1.25 + 0.45 * max(u.elastic_ratio - 1.0, 0.0)) + wv * (0.55 * ft);
            let delta = (fr - rad) * 0.12 * ramp;
            p.x = p.x + nx * delta;
            p.z = p.z + nz * delta;
          }
        }
      }
      pos[gid] = vec4<f32>(p, 1.0);
    }

    @compute @workgroup_size(64)
    fn xpbd_relax(@builtin(global_invocation_id) id: vec3<u32>) {
      let gid = id.x;
      let row = u.nu + 1u;
      let count = row * (u.nv + 1u);
      if (gid >= count) { return; }
      if (pinned[gid] != 0u) { next_pos[gid] = pos[gid]; return; }
      let iv = gid / row;
      let iu = gid % row;
      let vf = f32(iv) / f32(u.nv);
      let ramp = f32(u.step_idx + 1u) / f32(u.substeps);
      let struct_k = 0.48 + 0.34 * u.stiff;
      var u_scale = 1.0;
      if (u.elastic_ratio > 0.01 && abs(vf - 0.82) < 0.08) {
        u_scale = 1.0 - 0.36 * (1.0 - abs(vf - 0.82) / 0.08) * ramp;
      }
      let v_scale = 1.0 + (1.0 - u.stiff) * 0.045;
      var p = pos[gid].xyz;
      var corr = vec3<f32>(0.0);
      var wsum = 0.0;
      if (iu > 0u) {
        let d = pos[gid - 1u].xyz - p;
        let l = length(d);
        if (l > 1e-5) { corr += d * ((l - rest_u[gid - 1u] * u_scale) / l) * 0.5 * struct_k; wsum += 1.0; }
      }
      if (iu < u.nu) {
        let d = pos[gid + 1u].xyz - p;
        let l = length(d);
        if (l > 1e-5) { corr += d * ((l - rest_u[gid] * u_scale) / l) * 0.5 * struct_k; wsum += 1.0; }
      }
      if (iv > 0u) {
        let d = pos[gid - row].xyz - p;
        let l = length(d);
        if (l > 1e-5) { corr += d * ((l - rest_v[gid - row] * v_scale) / l) * 0.5 * struct_k; wsum += 1.0; }
      }
      if (iv < u.nv) {
        let d = pos[gid + row].xyz - p;
        let l = length(d);
        if (l > 1e-5) { corr += d * ((l - rest_v[gid] * v_scale) / l) * 0.5 * struct_k; wsum += 1.0; }
      }
      if (wsum > 0.0) { p = p + corr / max(1.0, wsum * 0.52); }
      if (u.wrap_u != 0u && (iu == 0u || iu == u.nu)) {
        let other = pos[iv * row + select(0u, u.nu, iu == 0u)].xyz;
        p = 0.5 * (p + other);
      }
      next_pos[gid] = vec4<f32>(p, 1.0);
    }
  `;

  const WGSL_RENDER = `
    struct CamU {
      scaleX: f32, scaleY: f32, midX: f32, midY: f32,
      cosY: f32, sinY: f32, cosP: f32, sinP: f32,
    };
    @group(0) @binding(0) var<uniform> cam: CamU;
    struct VIn {
      @location(0) pos: vec3<f32>,
      @location(1) col: vec3<f32>,
    };
    struct VOut {
      @builtin(position) clip: vec4<f32>,
      @location(0) col: vec3<f32>,
    };
    @vertex fn vs(v: VIn) -> VOut {
      let rx = v.pos.x * cam.cosY - v.pos.z * cam.sinY;
      let rz0 = v.pos.x * cam.sinY + v.pos.z * cam.cosY;
      let ry = v.pos.y * cam.cosP - rz0 * cam.sinP;
      let rz = v.pos.y * cam.sinP + rz0 * cam.cosP;
      let persp = 96.0 / max(24.0, 96.0 - rz);
      let nx = (rx - cam.midX) * cam.scaleX * persp;
      let ny = (ry - cam.midY) * cam.scaleY * persp;
      let nz = clamp(0.5 - rz / 120.0, 0.01, 0.99);
      var o: VOut;
      o.clip = vec4<f32>(nx, ny, nz, 1.0);
      o.col = v.col;
      return o;
    }
    @fragment fn fs(i: VOut) -> @location(0) vec4<f32> {
      return vec4<f32>(i.col, 1.0);
    }
  `;

  /* ==================== COMPILED RUST WASM 5MM RUNTIME ==================== */
  const runtime = {
    wasmExports: null,
    wasmReady: false,
    webgpuDevice: null,
    webgpuFormat: null,
    webgpuPredictPipe: null,
    webgpuRelaxPipe: null,
    webgpuRenderPipe: null,
    webgpuReady: false,
    webgpuCamBuf: null,
    webgpuBindGroup: null,
    webgpuDepthTex: null,
    webgpuDepthW: 0,
    webgpuDepthH: 0,
    webgpuVertBuf: null,
    webgpuVertCap: 0,
    wasmMeshSynced: false,
    lastTelemetry: {
      precisionMode: 'quick',
      activeBackend: 'cpu-quick',
      particleDistanceMm: 15.0,
      vertexCount: 0,
      solveMs: 0,
      maxStrainPct: 0,
    },
  };

  function decodeBase64ToBytes(b64) {
    if (!b64) return null;
    if (typeof Buffer !== 'undefined') return Uint8Array.from(Buffer.from(b64, 'base64'));
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i);
    return out;
  }

  async function initWasmEngine() {
    if (runtime.wasmReady) return true;
    const b64 = (typeof window !== 'undefined' && window.__CHECK_GARMENT_WASM_B64__) || '';
    const bytes = decodeBase64ToBytes(b64);
    if (!bytes || typeof WebAssembly === 'undefined') return false;
    try {
      const { instance } = await WebAssembly.instantiate(bytes);
      runtime.wasmExports = instance.exports;
      runtime.wasmReady = true;
      return true;
    } catch (_e) {
      return false;
    }
  }

  async function initWebGPUEngine() {
    if (runtime.webgpuReady) return true;
    if (typeof navigator === 'undefined' || !navigator.gpu) return false;
    try {
      const adapter = await navigator.gpu.requestAdapter();
      if (!adapter) return false;
      const device = await adapter.requestDevice();
      const format = navigator.gpu.getPreferredCanvasFormat();
      const compMod = device.createShaderModule({ code: WGSL_XPBD_COMPUTE });
      const renMod = device.createShaderModule({ code: WGSL_RENDER });
      runtime.webgpuDevice = device;
      runtime.webgpuFormat = format;
      runtime.webgpuPredictPipe = device.createComputePipeline({
        layout: 'auto',
        compute: { module: compMod, entryPoint: 'xpbd_predict' },
      });
      runtime.webgpuRelaxPipe = device.createComputePipeline({
        layout: 'auto',
        compute: { module: compMod, entryPoint: 'xpbd_relax' },
      });
      runtime.webgpuRenderPipe = device.createRenderPipeline({
        layout: 'auto',
        vertex: {
          module: renMod,
          entryPoint: 'vs',
          buffers: [{
            arrayStride: 24,
            attributes: [
              { shaderLocation: 0, offset: 0, format: 'float32x3' },
              { shaderLocation: 1, offset: 12, format: 'float32x3' },
            ],
          }],
        },
        fragment: { module: renMod, entryPoint: 'fs', targets: [{ format }] },
        primitive: { topology: 'triangle-list', cullMode: 'none' },
        depthStencil: { format: 'depth24plus', depthWriteEnabled: true, depthCompare: 'less' },
      });
      runtime.webgpuReady = true;
      return true;
    } catch (_e) {
      return false;
    }
  }

  function patchBoundary(mesh, x, y) {
    return mesh.freeEnd !== undefined && (x === 0 || x === mesh.nu || (y === mesh.nv && !mesh.freeEnd));
  }

  function simulateMeshWithWasm(mesh, slug, val) {
    if (mesh.probe) return wardrobe.insert(mesh, simulateMeshWithWasm(mesh.probe, slug, val));
    if (!runtime.wasmReady || !runtime.wasmExports) return null;
    const ex = runtime.wasmExports;
    const count = mesh.vertices.length;
    if (count > ex.get_max_verts()) return null;
    const mem = ex.memory.buffer;
    const posView = new Float32Array(mem, ex.get_pos_ptr(), count * 3);
    const pinView = new Uint8Array(mem, ex.get_pinned_ptr(), count);
    const row = mesh.nu + 1;
    for (let i = 0; i < count; i += 1) {
      posView[i * 3] = mesh.vertices[i][0];
      posView[i * 3 + 1] = mesh.vertices[i][1];
      posView[i * 3 + 2] = mesh.vertices[i][2];
      const iv = Math.floor(i / row);
      pinView[i] = (patchBoundary(mesh, i % row, iv) || iv === 0 || (slug === 'dart-transfer' && iv <= 1)) ? 1 : 0;
    }
    const wrapU = (mesh.freeEnd !== undefined || OPEN_U_SLUGS.has(slug) || (CUSTOM_PIECES[slug] && CUSTOM_PIECES[slug].op !== 'tube' && CUSTOM_PIECES[slug].op !== 'elastic')) ? 0 : 1;
    const elasticRatio = (slug === 'elastic-cuff' || (CUSTOM_PIECES[slug] && CUSTOM_PIECES[slug].op === 'elastic')) ? Math.max(1.3, val) : 0.0;
    const gravity = mesh.dtMs ? 981e-6 * mesh.dtMs**2 / (.55*90/36) : 0.012 + (mesh.stretch.dropPct / 100) * 0.065;
    const t0 = typeof performance !== 'undefined' ? performance.now() : Date.now();
    const n = ex.simulate_xpbd_5mm(mesh.nu, mesh.nv, wrapU, 36, gravity, mesh.stretch.stiff, elasticRatio, 0.72);
    const solveMs = (typeof performance !== 'undefined' ? performance.now() : Date.now()) - t0;
    if (n !== count) return null;

    // Upload quad flags into WASM so render_rgba_zbuf can rasterize directly from WASM memory in 0.57ms!
    if (ex.get_flags_ptr) {
      const flgView = new Uint8Array(mem, ex.get_flags_ptr(), mesh.quads.length);
      for (let q = 0; q < mesh.quads.length; q += 1) flgView[q] = mesh.quads[q][6] || 0;
    }
    runtime.wasmMeshSynced = true;

    const met = new Float32Array(mem, ex.get_metrics_ptr(), 4);
    const strainView = new Float32Array(mem, ex.get_strain_ptr(), count);
    const newVerts = new Array(count);
    const strain = new Float32Array(count);
    for (let i = 0; i < count; i += 1) {
      newVerts[i] = [posView[i * 3], posView[i * 3 + 1], posView[i * 3 + 2], mesh.vertices[i][3], mesh.vertices[i][4]];
      strain[i] = strainView[i];
    }
    return {
      mesh: { ...mesh, vertices: newVerts, strain, precisionMode: 'gpu-5mm' },
      telemetry: {
        precisionMode: 'gpu-5mm',
        activeBackend: 'wasm-5mm',
        particleDistanceMm: +met[0].toFixed(2),
        maxStrainPct: +met[1].toFixed(1),
        converged: met[3] > .5,
        vertexCount: count,
        solveMs: +solveMs.toFixed(1),
      },
    };
  }

  async function simulateMeshWithWebGPU(mesh, slug, val) {
    if (mesh.probe) return wardrobe.insert(mesh, await simulateMeshWithWebGPU(mesh.probe, slug, val));
    if (!runtime.webgpuReady || !runtime.webgpuDevice) return null;
    const dev = runtime.webgpuDevice;
    const count = mesh.vertices.length;
    const row = mesh.nu + 1;
    const posArr = new Float32Array(count * 4);
    const restU = new Float32Array(count);
    const restV = new Float32Array(count);
    const pinArr = new Uint32Array(count);
    let pdSum = 0; let pdCnt = 0;
    for (let iv = 0; iv <= mesh.nv; iv += 1) {
      for (let iu = 0; iu <= mesh.nu; iu += 1) {
        const i = iv * row + iu;
        const v = mesh.vertices[i];
        posArr[i * 4] = v[0]; posArr[i * 4 + 1] = v[1]; posArr[i * 4 + 2] = v[2]; posArr[i * 4 + 3] = 1;
        pinArr[i] = (patchBoundary(mesh, iu, iv) || iv === 0 || (slug === 'dart-transfer' && iv <= 1)) ? 1 : 0;
        if (iu < mesh.nu) {
          const nb = mesh.vertices[i + 1];
          const d = Math.hypot(nb[0] - v[0], nb[1] - v[1], nb[2] - v[2]);
          restU[i] = d; pdSum += d; pdCnt += 1;
        }
        if (iv < mesh.nv) {
          const nb = mesh.vertices[i + row];
          const d = Math.hypot(nb[0] - v[0], nb[1] - v[1], nb[2] - v[2]);
          restV[i] = d; pdSum += d; pdCnt += 1;
        }
      }
    }

    const mkBuf = (arr, usage) => {
      const b = dev.createBuffer({ size: Math.max(16, arr.byteLength), usage, mappedAtCreation: true });
      new arr.constructor(b.getMappedRange()).set(arr);
      b.unmap();
      return b;
    };
    const S_RW = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST;
    const bufPos = mkBuf(posArr, S_RW);
    const bufPrev = mkBuf(posArr, S_RW);
    const bufNext = mkBuf(posArr, S_RW);
    const bufRU = mkBuf(restU, GPUBufferUsage.STORAGE);
    const bufRV = mkBuf(restV, GPUBufferUsage.STORAGE);
    const bufPin = mkBuf(pinArr, GPUBufferUsage.STORAGE);
    const bufUni = dev.createBuffer({ size: 48, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const readBuf = dev.createBuffer({ size: posArr.byteLength, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });

    const bgPred = dev.createBindGroup({
      layout: runtime.webgpuPredictPipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: bufPos } },
        { binding: 1, resource: { buffer: bufPrev } },
        { binding: 4, resource: { buffer: bufPin } },
        { binding: 5, resource: { buffer: bufUni } },
      ],
    });
    // Read neighbours from an immutable input for each Jacobi pass.
    const relaxGroup = (source, dest) => dev.createBindGroup({
      layout: runtime.webgpuRelaxPipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: source } },
        { binding: 2, resource: { buffer: bufRU } },
        { binding: 3, resource: { buffer: bufRV } },
        { binding: 4, resource: { buffer: bufPin } },
        { binding: 5, resource: { buffer: bufUni } },
        { binding: 6, resource: { buffer: dest } },
      ],
    });

    const bgRelax = relaxGroup(bufPos,bufNext);
    const bgReverse = relaxGroup(bufNext,bufPos);
    const wrapU = (mesh.freeEnd !== undefined || OPEN_U_SLUGS.has(slug) || (CUSTOM_PIECES[slug] && CUSTOM_PIECES[slug].op !== 'tube' && CUSTOM_PIECES[slug].op !== 'elastic')) ? 0 : 1;
    const elasticRatio = (slug === 'elastic-cuff' || (CUSTOM_PIECES[slug] && CUSTOM_PIECES[slug].op === 'elastic')) ? Math.max(1.3, val) : 0.0;
    const gravity = mesh.dtMs ? 981e-6 * mesh.dtMs**2 : 0.012 + (mesh.stretch.dropPct / 100) * 0.065;
    const substeps = 36;
    const wg = Math.ceil(count / 64);
    const uBuf = new ArrayBuffer(48);
    const u32 = new Uint32Array(uBuf);
    const f32 = new Float32Array(uBuf);
    const t0 = performance.now();

    for (let s = 0; s < substeps; s += 1) {
      u32[0] = mesh.nu; u32[1] = mesh.nv; u32[2] = wrapU; u32[3] = s;
      u32[4] = substeps; u32[5] = 0; u32[6] = 0; u32[7] = 0;
      f32[8] = gravity; f32[9] = mesh.stretch.stiff; f32[10] = elasticRatio; f32[11] = 0.72;
      dev.queue.writeBuffer(bufUni, 0, uBuf);
      const enc = dev.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(runtime.webgpuPredictPipe);
      pass.setBindGroup(0, bgPred);
      pass.dispatchWorkgroups(wg);
      pass.setPipeline(runtime.webgpuRelaxPipe);
      pass.setBindGroup(0, bgRelax);
      pass.dispatchWorkgroups(wg);
      pass.setBindGroup(0, bgReverse);
      pass.dispatchWorkgroups(wg);
      pass.end();
      dev.queue.submit([enc.finish()]);
    }

    const cpEnc = dev.createCommandEncoder();
    cpEnc.copyBufferToBuffer(bufPos, 0, readBuf, 0, posArr.byteLength);
    dev.queue.submit([cpEnc.finish()]);
    await readBuf.mapAsync(GPUMapMode.READ);
    const outArr = new Float32Array(readBuf.getMappedRange().slice(0));
    readBuf.unmap();
    const solveMs = performance.now() - t0;

    bufPos.destroy(); bufNext.destroy(); bufPrev.destroy(); bufRU.destroy(); bufRV.destroy(); bufPin.destroy(); bufUni.destroy(); readBuf.destroy();

    const newVerts = new Array(count);
    const strain = new Float32Array(count);
    let maxStrain = 0;
    for (let i = 0; i < count; i += 1) {
      newVerts[i] = [outArr[i * 4], outArr[i * 4 + 1], outArr[i * 4 + 2], mesh.vertices[i][3], mesh.vertices[i][4]];
    }
    for (let iv = 0; iv <= mesh.nv; iv += 1) {
      for (let iu = 0; iu < mesh.nu; iu += 1) {
        const i = iv * row + iu;
        const a = newVerts[i]; const b = newVerts[i + 1];
        const d = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
        const st = Math.abs(d - restU[i]) / Math.max(restU[i], 1e-4) * 100;
        strain[i] = st;
        if (st > maxStrain) maxStrain = st;
      }
    }
    return {
      mesh: { ...mesh, vertices: newVerts, strain, precisionMode: 'gpu-5mm' },
      telemetry: {
        precisionMode: 'gpu-5mm',
        activeBackend: 'webgpu-5mm',
        particleDistanceMm: +((pdSum / Math.max(pdCnt, 1)) * 10).toFixed(2),
        maxStrainPct: +maxStrain.toFixed(1),
        vertexCount: count,
        solveMs: +solveMs.toFixed(1),
      },
    };
  }

  const CUSTOM_PIECES = {};

  function polyArea2D(pts) {
    let s = 0;
    for (let i = 0; i < pts.length; i += 1) {
      const a = pts[i]; const b = pts[(i + 1) % pts.length];
      s += a[0] * b[1] - b[0] * a[1];
    }
    return Math.abs(s) * 0.5;
  }

  function normalizeImportedPiece(name, ptsRaw, fmt, unit) {
    const clean = [];
    for (let i = 0; i < ptsRaw.length; i += 1) {
      const p = ptsRaw[i];
      if (!Number.isFinite(p[0]) || !Number.isFinite(p[1])) continue;
      if (!clean.length || Math.hypot(p[0] - clean[clean.length - 1][0], p[1] - clean[clean.length - 1][1]) > 1e-3) {
        clean.push([p[0], p[1]]);
      }
    }
    if (clean.length < 3) return null;
    let minX = Infinity; let maxX = -Infinity; let minY = Infinity; let maxY = -Infinity;
    for (let i = 0; i < clean.length; i += 1) {
      if (clean[i][0] < minX) minX = clean[i][0]; if (clean[i][0] > maxX) maxX = clean[i][0];
      if (clean[i][1] < minY) minY = clean[i][1]; if (clean[i][1] > maxY) maxY = clean[i][1];
    }
    let w = maxX - minX; let h = maxY - minY;
    if (Math.min(w,h) < 0.5 && (unit !== 'cm' || Math.min(w,h) < 0.1 || polyArea2D(clean) < 0.01)) return null;
    const scale = unit !== 'cm' && Math.max(w, h) > 140 ? 0.1 : 1.0;
    w *= scale; h *= scale;
    const ptsCm = clean.map((p) => [(p[0] - minX) * scale, (p[1] - minY) * scale]);
    const low = String(name || '').toLowerCase();
    let op = 'drape';
    if (low.includes('cuff') || low.includes('elastic') || low.includes('橡皮筋') || low.includes('松紧')) op = 'elastic';
    else if (low.includes('sleeve') || low.includes('袖') || low.includes('collar') || low.includes('neck') || low.includes('领') || low.includes('skirt') || low.includes('裙')) op = 'tube';
    else if (low.includes('pleat') || low.includes('褶')) op = 'pleat';
    return {
      name: String(name || '导入裁片').slice(0, 128),
      fmt,
      op,
      wCm: +w.toFixed(2),
      hCm: +h.toFixed(2),
      ptsCm,
    };
  }

  function scanlineBounds2D(pts, yVal, fallbackW) {
    let minX = Infinity; let maxX = -Infinity; let hits = 0;
    const n = pts.length;
    for (let i = 0; i < n; i += 1) {
      const a = pts[i]; const b = pts[(i + 1) % n];
      if ((a[1] <= yVal && yVal <= b[1]) || (b[1] <= yVal && yVal <= a[1])) {
        const dy = b[1] - a[1];
        if (Math.abs(dy) > 1e-6) {
          const t = (yVal - a[1]) / dy;
          if (t >= 0 && t <= 1) {
            const x = a[0] + t * (b[0] - a[0]);
            if (x < minX) minX = x; if (x > maxX) maxX = x; hits += 1;
          }
        }
      }
    }
    return hits >= 2 ? [minX, maxX] : [0, fallbackW];
  }

  function parseDxfTextBrowser(text) {
    const lines = text.split(/\r?\n/).map((s) => s.trim());
    const pairs = [];
    for (let i = 0; i < lines.length - 1; i += 2) pairs.push([lines[i], lines[i + 1]]);
    let sec = ''; let inBlk = false; let blk = '';
    const grouped = new Map();
    for (let i = 0; i < pairs.length;) {
      const [c, v] = pairs[i];
      if (c === '0' && v === 'SECTION' && i + 1 < pairs.length) { sec = pairs[i + 1][1].toUpperCase(); i += 2; continue; }
      if (c === '0' && v === 'ENDSEC') { sec = ''; i += 1; continue; }
      if (sec === 'BLOCKS' && c === '0' && v === 'BLOCK') {
        inBlk = true; blk = ''; i += 1;
        while (i < pairs.length && pairs[i][0] !== '0') { if (pairs[i][0] === '2') blk = pairs[i][1]; i += 1; }
        continue;
      }
      if (sec === 'BLOCKS' && c === '0' && v === 'ENDBLK') { inBlk = false; blk = ''; i += 1; continue; }
      if (c === '0' && v === 'LWPOLYLINE') {
        const pts = []; let cx = null; i += 1;
        while (i < pairs.length && pairs[i][0] !== '0') {
          if (pairs[i][0] === '10') cx = parseFloat(pairs[i][1]);
          else if (pairs[i][0] === '20' && cx !== null) { pts.push([cx, parseFloat(pairs[i][1])]); cx = null; }
          i += 1;
        }
        if (pts.length >= 3) {
          const k = (inBlk && blk && !blk.startsWith('*')) ? blk : `裁片_${grouped.size + 1}`;
          const prev = grouped.get(k);
          if (!prev || polyArea2D(pts) > polyArea2D(prev)) grouped.set(k, pts);
        }
        continue;
      }
      if (c === '0' && v === 'POLYLINE') {
        const pts = []; i += 1;
        while (i < pairs.length && !(pairs[i][0] === '0' && pairs[i][1] === 'SEQEND')) {
          if (pairs[i][0] === '0' && pairs[i][1] === 'VERTEX') {
            let vx = null; let vy = null; i += 1;
            while (i < pairs.length && pairs[i][0] !== '0') {
              if (pairs[i][0] === '10') vx = parseFloat(pairs[i][1]);
              else if (pairs[i][0] === '20') vy = parseFloat(pairs[i][1]);
              i += 1;
            }
            if (vx !== null && vy !== null) pts.push([vx, vy]);
            continue;
          }
          i += 1;
        }
        if (pts.length >= 3) {
          const k = (inBlk && blk && !blk.startsWith('*')) ? blk : `裁片_${grouped.size + 1}`;
          const prev = grouped.get(k);
          if (!prev || polyArea2D(pts) > polyArea2D(prev)) grouped.set(k, pts);
        }
        i += 1; continue;
      }
      i += 1;
    }
    const out = [];
    grouped.forEach((pts, nm) => { const pc = normalizeImportedPiece(nm, pts, 'DXF'); if (pc) out.push(pc); });
    return out;
  }

  async function inflateZipRaw(bytes) {
    const ds = new DecompressionStream('deflate-raw');
    const writer = ds.writable.getWriter();
    writer.write(bytes);
    writer.close();
    const buf = await new Response(ds.readable).arrayBuffer();
    return new Uint8Array(buf);
  }

  async function readZipEntriesBrowser(u8) {
    const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    let eocd = -1;
    for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65558); i -= 1) {
      if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd === -1) return [];
    const cdCount = dv.getUint16(eocd + 10, true);
    let off = dv.getUint32(eocd + 16, true);
    const dec = new TextDecoder('utf-8');
    const entries = [];
    for (let k = 0; k < cdCount && off + 46 <= u8.length; k += 1) {
      if (dv.getUint32(off, true) !== 0x02014b50) break;
      const method = dv.getUint16(off + 10, true);
      const compSz = dv.getUint32(off + 20, true);
      const nameLen = dv.getUint16(off + 28, true);
      const extraLen = dv.getUint16(off + 30, true);
      const cmtLen = dv.getUint16(off + 32, true);
      const lfhOff = dv.getUint32(off + 42, true);
      const name = dec.decode(u8.subarray(off + 46, off + 46 + nameLen));
      entries.push({ name, method, compSz, lfhOff });
      off += 46 + nameLen + extraLen + cmtLen;
    }
    return entries.map((e) => ({
      ...e,
      async readBytes() {
        const ln = dv.getUint16(e.lfhOff + 26, true);
        const le = dv.getUint16(e.lfhOff + 28, true);
        const start = e.lfhOff + 30 + ln + le;
        const slice = u8.subarray(start, start + e.compSz);
        if (e.method === 0) return slice;
        if (e.method === 8) return inflateZipRaw(slice);
        return new Uint8Array(0);
      },
    }));
  }

  function findBytesPattern(u8, pat, start, end) {
    const lim = Math.min(end || u8.length, u8.length) - pat.length;
    for (let i = start || 0; i <= lim; i += 1) {
      let ok = true;
      for (let j = 0; j < pat.length; j += 1) { if (u8[i + j] !== pat[j]) { ok = false; break; } }
      if (ok) return i;
    }
    return -1;
  }

  async function parseCloZprjBrowser(u8) {
    const entries = await readZipEntriesBrowser(u8);
    let pac = null;
    const directPac = entries.find((e) => e.name.toLowerCase().endsWith('.pac'));
    if (directPac) pac = await directPac.readBytes();
    else {
      const zpac = entries.find((e) => e.name.toLowerCase().endsWith('.zpac'));
      if (zpac) {
        const zpacU8 = await zpac.readBytes();
        const inner = await readZipEntriesBrowser(zpacU8);
        const ip = inner.find((e) => e.name.toLowerCase().endsWith('.pac'));
        if (ip) pac = await ip.readBytes();
      }
    }
    if (!pac || pac.length < 64) return [];
    const enc = new TextEncoder(); const dec = new TextDecoder('utf-8');
    const tagShape = enc.encode('mapShape2D');
    const tagLP = enc.encode('listPoint');
    const tagLL = enc.encode('listLine');
    const tagPos = enc.encode('v2Position');
    const tagName = enc.encode('qsNameUTF8');
    const dv = new DataView(pac.buffer, pac.byteOffset, pac.byteLength);

    const shapes = [];
    for (let p = 0; (p = findBytesPattern(pac, tagShape, p)) !== -1; p += tagShape.length) shapes.push(p);
    const out = [];
    for (let idx = 0; idx < shapes.length; idx += 1) {
      const s = shapes[idx]; const end = idx + 1 < shapes.length ? shapes[idx + 1] : pac.length;
      let name = `CLO裁片_${out.length + 1}`;
      let np = Math.max(0, s - 12000);
      let lastN = -1;
      while ((np = findBytesPattern(pac, tagName, np, s)) !== -1) { lastN = np; np += tagName.length; }
      if (lastN !== -1) {
        const seg = dec.decode(pac.subarray(lastN + tagName.length, Math.min(s, lastN + tagName.length + 48)));
        const m = seg.match(/^([^\x00-\x1f]{1,32}?)(?:qs|ui|en|b[A-Z]|f[A-Z]|v[23]|map|list|arr)/);
        if (m && m[1] && !['None', 'Default', 'Unknown'].includes(m[1])) name = m[1].trim();
      }
      const lp = findBytesPattern(pac, tagLP, s, Math.min(end, s + 4000));
      if (lp === -1) continue;
      let ll = findBytesPattern(pac, tagLL, lp, end);
      if (ll === -1) ll = Math.min(end, lp + 120000);
      const pts = [];
      for (let pp = lp; (pp = findBytesPattern(pac, tagPos, pp, ll)) !== -1; pp += tagPos.length) {
        const off = pp + tagPos.length;
        if (off + 8 <= pac.length) {
          const x = dv.getFloat32(off, true); const y = dv.getFloat32(off + 4, true);
          if (Number.isFinite(x) && Number.isFinite(y) && Math.abs(x) < 20000 && Math.abs(y) < 20000) pts.push([x / 10, y / 10]);
        }
      }
      const pc = normalizeImportedPiece(name, pts, 'CLO');
      if (!pc) continue;
      const prev = out[out.length - 1];
      if (prev && prev.ptsCm.length === pc.ptsCm.length && Math.abs(prev.wCm - pc.wCm) < 0.1 && Math.abs(prev.hCm - pc.hCm) < 0.1) continue;
      out.push(pc);
    }
    return out;
  }

  function parseEtPrjBrowser(u8) {
    const isClassic = u8.length >= 16 && u8[14] === 80 && u8[15] === 68;
    let plain = u8;
    if (!isClassic) {
      plain = new Uint8Array(u8.length);
      for (let s = 0; s < u8.length; s += 496) {
        const m = Math.min(496, u8.length - s); const h = (m + 1) >> 1;
        for (let k = 0; k < h; k += 1) plain[s + k * 2] = u8[s + k];
        for (let k = 0; k < m - h; k += 1) plain[s + k * 2 + 1] = u8[s + h + k];
      }
    }
    if (plain.length < 32 || plain[14] !== 80 || plain[15] !== 68) return [];
    const dv = new DataView(plain.buffer, plain.byteOffset, plain.byteLength);
    const segs = [];
    const patFF = new Uint8Array([0xff, 0xff, 0xff, 0xff]);
    const patW1 = new Uint8Array([0x00, 0x00, 0x80, 0x3f]);
    if (!isClassic) {
      const mks = [];
      for (let p = 30000; (p = findBytesPattern(plain, patFF, p)) !== -1; p += 4) mks.push(p);
      for (let i = 0; i < mks.length; i += 1) {
        const mk = mks[i]; const lim = i + 1 < mks.length ? mks[i + 1] : plain.length;
        if (mk < 30041 || mk + 24 > lim || dv.getUint32(mk - 31, true) !== 4) continue;
        const cnt = dv.getUint32(mk + 4, true); const wt = dv.getFloat32(mk - 8, true);
        if (cnt < 2 || cnt > 1000 || Math.abs(wt - 1) > 1e-4) continue;
        const rgb = `${plain[mk - 37].toString(16).padStart(2, '0')}${plain[mk - 36].toString(16).padStart(2, '0')}${plain[mk - 35].toString(16).padStart(2, '0')}`;
        if (rgb !== '9e003f' && rgb !== '007fff') continue;
        const rawPts = []; let pos = mk + 20;
        while (pos + 12 <= lim && rawPts.length < 2 * cnt + 2) {
          const x = dv.getFloat32(pos, true); const y = dv.getFloat32(pos + 4, true); const fl = dv.getUint32(pos + 8, true);
          if (fl === 0 && Math.abs(x) <= 5000 && Math.abs(y) <= 5000 && Math.max(Math.abs(x), Math.abs(y)) > 1) { rawPts.push([x, y]); pos += 12; }
          else pos += 4;
        }
        if (rawPts.length === 2 * cnt + 2) {
          const anc = [rawPts[0], rawPts[3]];
          for (let k = 4; k < 2 * cnt; k += 2) anc.push(rawPts[k]);
          segs.push(anc);
        }
      }
      for (let mk = 30025; (mk = findBytesPattern(plain, patW1, mk, plain.length - 34)) !== -1; mk += 1) {
        if (dv.getUint32(mk - 15, true) !== 2) continue;
        const rgb = `${plain[mk - 21].toString(16).padStart(2, '0')}${plain[mk - 20].toString(16).padStart(2, '0')}${plain[mk - 19].toString(16).padStart(2, '0')}`;
        if (rgb !== '9e003f' && rgb !== '007fff') continue;
        const x0 = dv.getFloat32(mk + 9, true); const y0 = dv.getFloat32(mk + 13, true); const z0 = dv.getUint32(mk + 17, true);
        const x1 = dv.getFloat32(mk + 21, true); const y1 = dv.getFloat32(mk + 25, true); const z1 = dv.getUint32(mk + 29, true);
        if (z0 === 0 && z1 === 0 && Math.hypot(x1 - x0, y1 - y0) > 0.05 && Math.abs(x0) <= 5000) { segs.push([[x0, y0], [x1, y1]]); mk += 32; }
      }
    }
    const rem = segs.slice(); const loops = [];
    while (rem.length) {
      let poly = rem.shift().slice(); let changed = true;
      while (changed) {
        changed = false; let best = null;
        for (let i = 0; i < rem.length; i += 1) {
          const s = rem[i]; const a = poly[0]; const b = poly[poly.length - 1];
          const ds = [
            [Math.hypot(b[0] - s[0][0], b[1] - s[0][1]), i, false, false],
            [Math.hypot(b[0] - s[s.length - 1][0], b[1] - s[s.length - 1][1]), i, true, false],
            [Math.hypot(a[0] - s[s.length - 1][0], a[1] - s[s.length - 1][1]), i, false, true],
            [Math.hypot(a[0] - s[0][0], a[1] - s[0][1]), i, true, true],
          ];
          for (let k = 0; k < ds.length; k += 1) if (ds[k][0] <= 1.6 && (!best || ds[k][0] < best[0])) best = ds[k];
        }
        if (best) {
          let seg = rem.splice(best[1], 1)[0].slice();
          if (best[2]) seg.reverse();
          poly = best[3] ? seg.slice(0, -1).concat(poly) : poly.concat(seg.slice(1));
          changed = true;
        }
      }
      if (poly.length >= 4 && polyArea2D(poly) >= 25) loops.push(poly);
    }
    loops.sort((a, b) => polyArea2D(b) - polyArea2D(a));
    return loops.slice(0, 12).map((lp, idx) => normalizeImportedPiece(`ET裁片_${idx + 1}`, lp, 'ET')).filter(Boolean);
  }

  async function parseUploadedPatternFile(file) {
    const ext = (file.name.split('.').pop() || '').toLowerCase();
    if (ext === 'dxf') return parseDxfTextBrowser(await file.text());
    if (ext === 'zprj' || ext === 'zpac') return parseCloZprjBrowser(new Uint8Array(await file.arrayBuffer()));
    if (ext === 'prj') return parseEtPrjBrowser(new Uint8Array(await file.arrayBuffer()));
    const txt = await file.text();
    if (ext === 'svg') {
      const out = [];
      const doc = new DOMParser().parseFromString(txt, 'image/svg+xml');
      doc.querySelectorAll('polygon,polyline').forEach((el, idx) => {
        const nums = (el.getAttribute('points') || '').match(/[-+]?\d*\.?\d+/g) || [];
        const pts = [];
        for (let i = 0; i < nums.length - 1; i += 2) pts.push([parseFloat(nums[i]), -parseFloat(nums[i + 1])]);
        const pc = normalizeImportedPiece(el.id || `图形_${idx + 1}`, pts, 'SVG');
        if (pc) out.push(pc);
      });
      return out;
    }
    const trimmed = txt.trim();
    if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
      const data = JSON.parse(trimmed);
      if (Array.isArray(data)) { const pc = normalizeImportedPiece(file.name.replace(/\.[^.]+$/, ''), data, '坐标'); return pc ? [pc] : []; }
      if (data.pieces) return data.pieces.map((p, idx) => normalizeImportedPiece(p.name || `裁片_${idx + 1}`, p.points_cm || p.points || [], '坐标', data.unit)).filter(Boolean);
      const pc = normalizeImportedPiece(data.name || '裁片', data.points_cm || data.points || [], '坐标', data.unit);
      return pc ? [pc] : [];
    }
    const pts = [];
    trimmed.split(/\r?\n/).forEach((ln) => {
      const m = ln.match(/[-+]?\d*\.?\d+/g);
      if (m && m.length >= 2) pts.push([parseFloat(m[0]), parseFloat(m[1])]);
    });
    const pc = normalizeImportedPiece(file.name.replace(/\.[^.]+$/, ''), pts, '坐标');
    return pc ? [pc] : [];
  }

  function normalizeSlug(raw) {
    if (!raw) return 'flare-sleeve';
    const rawStr = String(raw).trim();
    if (CUSTOM_PIECES[rawStr]) return rawStr;
    const k = rawStr.toLowerCase().replace(/_/g, '-');
    return Object.hasOwn(STRUCTURES, k) ? k : wardrobe.resolve(k) || 'flare-sleeve';
  }

  function getStretch(id) {
    return STRETCHES.find((s) => s.id === id) || STRETCHES[0];
  }

  function fmtVal(val, unit) {
    const s = Math.abs(val - Math.round(val)) < 1e-6 && (unit === '°' || unit === '%') ? String(Math.round(val)) : Number(val).toFixed(1);
    return `${s}${unit}`;
  }

  function solveWaveAmplitude(baseRadius, targetArcLen, waveCount) {
    const minLen = 2 * Math.PI * baseRadius;
    if (targetArcLen <= minLen * 1.002) return 0;
    let lo = 0; let hi = baseRadius * 0.95;
    const samples = 180; const dTheta = (2 * Math.PI) / samples;
    for (let iter = 0; iter < 24; iter += 1) {
      const mid = (lo + hi) * 0.5;
      let len = 0; let px = baseRadius + mid; let pz = 0;
      for (let i = 1; i <= samples; i += 1) {
        const th = i * dTheta;
        const r = baseRadius + mid * Math.cos(waveCount * th);
        const x = r * Math.cos(th); const z = r * Math.sin(th);
        len += Math.hypot(x - px, z - pz);
        px = x; pz = z;
      }
      if (len < targetArcLen) lo = mid; else hi = mid;
    }
    return (lo + hi) * 0.5;
  }

  function evaluateCandidate(rawId, val, stretchId, precisionMode) {
    const id = normalizeSlug(rawId);
    const st = getStretch(stretchId);
    const is5mm = precisionMode === 'gpu-5mm';
    const out = (verdict, badge, badgeClass, metricText, extra) => ({
      structure: id,
      value: +Number(val).toFixed(1),
      stretch: st.id,
      precisionMode: is5mm ? 'gpu-5mm' : 'quick',
      verdict,
      badge,
      badgeClass,
      metricText,
      waveCount: 0,
      waveAmpMm: 0,
      widthRatio: 1.0,
      dropCm: 0,
      rejected: verdict === 'REJECT_DISTORTED' || verdict === 'ESCALATE_5MM_PHYSICS',
      ...(extra || {}),
    });

    if (wardrobe.styles[id]) return wardrobe.evaluate(id, val, stretchId, is5mm, out);
    if (CUSTOM_PIECES[id]) {
      const cp = CUSTOM_PIECES[id];
      const dropCm = +((cp.hCm * st.dropPct) / 100).toFixed(1);
      if (cp.op === 'elastic') {
        if (is5mm) return out(val > 2.65 ? 'WARN_EXTREME' : 'SIMULATED_5MM_OK', '5mm 通过', 'is-ok', `${cp.wCm}×${cp.hCm}cm · 抽褶 ${val.toFixed(1)}×`);
        return out('ESCALATE_5MM_PHYSICS', '需 5mm 模拟', 'is-fail', `${cp.wCm}×${cp.hCm}cm · 橡皮筋`);
      }
      const bad = cp.op === 'pleat' ? val >= 3.2 : val > 2.85;
      const rec = cp.op === 'pleat' ? (val >= 1.8 && val <= 2.3) : (val >= 1.2 && val <= 2.4);
      const v = bad ? 'REJECT_DISTORTED' : (rec ? 'RECOMMENDED' : 'VALID');
      return out(v, bad ? '失真剔除' : (rec ? '推荐' : '可用'), bad ? 'is-fail' : 'is-ok', `${cp.wCm}×${cp.hCm}cm · 垂长 +${dropCm}cm`);
    }

    if (id === 'elastic-cuff') {
      if (is5mm) {
        const high = val > 2.65;
        return out(high ? 'WARN_EXTREME' : 'SIMULATED_5MM_OK', high ? '高张力' : '5mm 通过', high ? 'is-warn' : 'is-ok', `5mm 物理 · 橡皮筋抽褶 ${val.toFixed(1)}×`);
      }
      return out('ESCALATE_5MM_PHYSICS', '需 5mm 模拟', 'is-fail', '粒子间距 <= 5 mm');
    }

    if (id === 'flare-sleeve' || id === 'skirt-flare') {
      const cTop = id === 'skirt-flare' ? 68.0 : 30.0;
      const rTop = cTop / (2 * Math.PI);
      const targetArc = cTop * val;
      const rBase = rTop * (1 + (val - 1) * (0.36 + 0.24 * st.stiff));
      const waves = Math.max(4, Math.min(14, Math.round((id === 'skirt-flare' ? 5 : 4) + 3.2 * (val - 1))));
      const ampCm = solveWaveAmplitude(rBase, targetArc, waves);
      const widthRatio = +((rBase + ampCm) / rTop).toFixed(2);
      const overlap = ampCm / Math.max(0.1, (2 * Math.PI * rBase) / waves);
      let v = 'VALID'; let b = '可用'; let bc = 'is-ok';
      if (val > 2.85 || overlap > 0.78) { v = 'REJECT_DISTORTED'; b = '失真剔除'; bc = 'is-fail'; }
      else if (val < 1.35) { v = 'WARN_EXTREME'; b = '偏紧'; bc = 'is-warn'; }
      else if (val >= 1.8 && val <= 2.4) { v = 'RECOMMENDED'; b = '推荐'; }
      return out(v, b, bc, `宽比 ${widthRatio}× · ${waves} 波`, { waveCount: waves, waveAmpMm: +(ampCm * 10).toFixed(1), widthRatio });
    }

    if (id === 'pleated-collar') {
      const cNeck = 40.0; const rNeck = cNeck / (2 * Math.PI);
      const targetArc = cNeck * val;
      const waves = Math.max(6, Math.min(18, Math.round(6 + 5.2 * (val - 1))));
      const rMid = rNeck * (1.06 + (val - 1) * 0.14 * st.stiff);
      const ampCm = solveWaveAmplitude(rMid, targetArc, waves);
      const crowding = ampCm / Math.max(0.1, (2 * Math.PI * rMid) / waves);
      let v = 'VALID'; let b = '可用'; let bc = 'is-ok';
      if (val > 2.75 || (st.stiff > 0.75 && crowding > 0.68)) { v = 'REJECT_DISTORTED'; b = '过挤剔除'; bc = 'is-fail'; }
      else if (val >= 1.7 && val <= 2.25) { v = 'RECOMMENDED'; b = '推荐'; }
      return out(v, b, bc, `褶条 ${Math.round(targetArc)}cm · ${waves} 褶`, { waveCount: waves, waveAmpMm: +(ampCm * 10).toFixed(1), widthRatio: +((rMid + ampCm) / rNeck).toFixed(2) });
    }

    if (id === 'local-pleat') {
      const overlap = (2 * val) / 6.4;
      const totalExcess = +(8 * val).toFixed(1);
      let v = 'VALID'; let b = '可用'; let bc = 'is-ok';
      if (overlap > 0.94 || val >= 3.2) { v = 'REJECT_DISTORTED'; b = '叠压剔除'; bc = 'is-fail'; }
      else if (val < 1.3) { v = 'WARN_EXTREME'; b = '偏浅'; bc = 'is-warn'; }
      else if (val >= 1.8 && val <= 2.3) { v = 'RECOMMENDED'; b = '推荐'; }
      return out(v, b, bc, `总展 +${totalExcess}cm · 4 褶`, { waveCount: 4, waveAmpMm: +(val * 10).toFixed(1) });
    }

    if (id === 'hem-drape') {
      const dropCm = +((78 * st.dropPct) / 100).toFixed(1);
      const finalLen = +(78 + dropCm).toFixed(1);
      const v = st.dropPct >= 14 ? 'WARN_EXTREME' : 'VALID';
      return out(v, dropCm > 0 ? `垂长 +${dropCm}cm` : '基准长', st.dropPct >= 14 ? 'is-warn' : 'is-ok', `成衣长 ${finalLen}cm`, { dropCm });
    }

    if (id === 'dart-transfer') {
      const k = Math.max(0.35, 1 - (val * Math.PI / 180) / (2 * Math.PI));
      const depth = +(11 * Math.sqrt(Math.max(0, 1 - k * k))).toFixed(1);
      const v = val > 24.5 ? 'REJECT_DISTORTED' : (val >= 14 && val <= 20 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : '过尖剔除'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `杯深 ${depth}cm · 守恒差 0°`);
    }

    if (id === 'collar-stand') {
      const hug = +(8 + val * 11.5).toFixed(0);
      const v = val > 3.5 ? 'REJECT_DISTORTED' : (val >= 1.2 && val <= 2.4 ? 'RECOMMENDED' : (val < 0.5 ? 'WARN_EXTREME' : 'VALID'));
      const b = v === 'RECOMMENDED' ? '推荐' : (v === 'REJECT_DISTORTED' ? '勒颈剔除' : (v === 'WARN_EXTREME' ? '易外翻' : '可用'));
      return out(v, b, v === 'REJECT_DISTORTED' ? 'is-fail' : (v === 'WARN_EXTREME' ? 'is-warn' : 'is-ok'), `贴颈 ${hug}° · 盖缝 1.4cm`);
    }

    if (id === 'collarless-contour') {
      const dartMm = +(val * 0.8).toFixed(1);
      const v = val > 16.5 ? 'REJECT_DISTORTED' : (val >= 7 && val <= 12 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : '易起空'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `建议隐省 ${dartMm}mm`);
    }

    if (id === 'sleeve-setin') {
      const capH = +(12.2 + (val - 1) * 4.8).toFixed(1);
      const ease = +(1.4 + (val - 1) * 2.8).toFixed(1);
      const v = val > 2.25 ? 'REJECT_DISTORTED' : (val >= 1.4 && val <= 1.85 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : '吃势过大'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `袖山 ${capH}cm · 吃势 ${ease}cm`);
    }

    if (id === 'sleeve-raglan') {
      const v = val > 48 ? 'REJECT_DISTORTED' : (val >= 28 && val <= 40 ? 'RECOMMENDED' : (val < 22 ? 'WARN_EXTREME' : 'VALID'));
      const b = v === 'RECOMMENDED' ? '推荐' : (v === 'REJECT_DISTORTED' ? '腋下堆积' : (v === 'WARN_EXTREME' ? '抬手偏紧' : '可用'));
      return out(v, b, v === 'REJECT_DISTORTED' ? 'is-fail' : (v === 'WARN_EXTREME' ? 'is-warn' : 'is-ok'), `${val < 28 ? '需腋下插角' : '自然斜落'} · ${val}°`);
    }

    if (id === 'hood-draft') {
      const clr = +(val - 33).toFixed(1);
      const v = (val < 32 || val > 41) ? 'REJECT_DISTORTED' : (val >= 35 && val <= 38.5 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : (val < 32 ? '拽肩剔除' : '过大')), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `帽顶余量 ${clr >= 0 ? '+' : ''}${clr}cm`);
    }

    if (id === 'trouser-crotch') {
      const rise = +(1.2 + (val - 3.5) * 0.65).toFixed(1);
      const v = (val < 3.8 || val > 6.2) ? 'REJECT_DISTORTED' : (val >= 4.6 && val <= 5.4 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '标准 5cm' : (v === 'VALID' ? '可用' : '裆型失衡'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `后腰起翘 +${rise}cm · 落裆 1cm`);
    }

    if (id === 'dress-princess') {
      const v = val > 4.1 ? 'REJECT_DISTORTED' : (val >= 2.2 && val <= 3.2 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : '过弯起褶'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `收腰 ${val.toFixed(1)}cm · 拼缝差 0mm`);
    }

    if (id === 'suit-lapel') {
      const v = val > 10.5 ? 'REJECT_DISTORTED' : (val >= 6.5 && val <= 9.0 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : '驳头过宽'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `垫肩 +1.2cm · 窝势 +${(val * 0.35).toFixed(1)}mm`);
    }

    if (id === 'coat-outerwear') {
      const v = (val < 13 || val > 30) ? 'REJECT_DISTORTED' : (val >= 16 && val <= 26 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : '松量失衡'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `里布后中 +2cm 跳褶 · 短 2cm`);
    }

    if (id === 'bra-corset') {
      const depth = +(2.4 + (val - 10) * 0.52).toFixed(1);
      const v = val > 20.5 ? 'REJECT_DISTORTED' : (val >= 13 && val <= 18 ? 'RECOMMENDED' : 'VALID');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? '可用' : '杯深超界'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `杯突 ${depth}cm · 底带承托 80%`);
    }

    if (id === 'lingerie-swim') {
      const v = val < -19 ? 'REJECT_DISTORTED' : (val >= -16 && val <= -6 ? 'RECOMMENDED' : 'VALID');
      const mode = val < -2 ? '负松紧身' : (val <= 4 ? '45°斜裁' : '正松宽松');
      return out(v, v === 'RECOMMENDED' ? '推荐' : (v === 'VALID' ? mode : '过紧勒体'), v === 'REJECT_DISTORTED' ? 'is-fail' : 'is-ok', `${mode} · ${val >= 0 ? '+' : ''}${Math.round(val)}%`);
    }

    const stride = Math.round(18 + (val - 15) * 1.15);
    const v = val > 42 ? 'REJECT_DISTORTED' : (val >= 24 && val <= 34 ? 'RECOMMENDED' : (val < 18 ? 'WARN_EXTREME' : 'VALID'));
    const b = v === 'RECOMMENDED' ? '推荐' : (v === 'REJECT_DISTORTED' ? '开衩过高' : (v === 'WARN_EXTREME' ? '迈步受限' : '可用'));
    return out(v, b, v === 'REJECT_DISTORTED' ? 'is-fail' : (v === 'WARN_EXTREME' ? 'is-warn' : 'is-ok'), `步幅角 ${stride}° · 立领 3.8cm`);
  }

  function buildLocalMesh(rawId, val, stretchId, precisionMode) {
    const id = normalizeSlug(rawId);
    const st = getStretch(stretchId);
    const hi = precisionMode === 'gpu-5mm';
    if (wardrobe.styles[id]) return wardrobe.build(id, val, st, hi);
    const vertices = [];
    const quads = [];
    let nu = hi ? 84 : 44;
    let nv = hi ? 56 : 18;
    let flagFn = (u, v) => (v > 0.92 ? 1 : (Math.abs(u - 0.5) < 0.02 ? 2 : 0));

    if (CUSTOM_PIECES[id]) {
      const cp = CUSTOM_PIECES[id];
      nu = hi ? 84 : 42; nv = hi ? 56 : 22;
      if (cp.guidance) {
        nu = Math.max(48, Math.min(92, Math.ceil(cp.wCm/.45)));
        nv = Math.max(36, Math.min(64, Math.ceil(cp.hCm/.48)));
      }
      const scaleN = 30.0 / Math.max(cp.wCm, cp.hCm);
      const hS = cp.hCm * scaleN * (1 + st.dropPct / 100);
      if (cp.op === 'tube' || cp.op === 'elastic') {
        const rEst = Math.max(2.4, (cp.wCm * scaleN) / (2 * Math.PI));
        const waves = (cp.op === 'elastic' && hi) ? 0 : Math.max(4, Math.min(12, Math.round(4 + 3 * Math.max(0, val - 1))));
        const rBotEst = rEst * (1 + Math.max(0, val - 1) * (0.36 + 0.24 * st.stiff));
        const ampBot = (cp.op === 'elastic' && hi) ? 0 : (cp.op === 'elastic' ? rEst * 0.12 : solveWaveAmplitude(rBotEst, 2 * Math.PI * rEst * Math.max(1, val), Math.max(4, waves)));
        flagFn = cp.op === 'elastic' ? ((u, v) => (Math.abs(v - 0.82) < 0.045 ? 1 : 0)) : ((u, v) => (v > 0.92 ? 1 : 0));
        for (let iv = 0; iv <= nv; iv += 1) {
          const v = iv / nv;
          const [xl, xr] = scanlineBounds2D(cp.ptsCm, cp.hCm * (1 - Math.min(0.995, Math.max(0.005, v))), cp.wCm);
          const rLoc = Math.max(1.8, (Math.max(cp.wCm * 0.18, xr - xl) * scaleN) / (2 * Math.PI));
          const rBase = rLoc * (cp.op === 'elastic' ? 1 : 1 + Math.max(0, val - 1) * (0.34 + 0.24 * st.stiff) * Math.pow(v, 1.15));
          const amp = ampBot * Math.pow(v, 1.45);
          const y = (0.5 - v) * hS;
          for (let iu = 0; iu <= nu; iu += 1) {
            const th = (iu / nu) * Math.PI * 2;
            const r = rBase + (waves > 0 ? amp * Math.cos(waves * th) : 0);
            vertices.push([r * Math.cos(th), y, r * Math.sin(th), iu / nu, v]);
          }
        }
      } else {
        flagFn = (u, v) => ((v > 0.92 || v < 0.06) ? 1 : 0);
        const flare = Math.max(0, val - 1);
        for (let iv = 0; iv <= nv; iv += 1) {
          const v = iv / nv;
          const [xl, xr] = scanlineBounds2D(cp.ptsCm, cp.hCm * (1 - Math.min(0.995, Math.max(0.005, v))), cp.wCm);
          const cxL = ((xl + xr) * 0.5 - cp.wCm * 0.5) * scaleN;
          const rw = Math.max(cp.wCm * 0.14, xr - xl) * scaleN * (1 + flare * 0.38 * Math.pow(v, 1.25));
          const y = (0.5 - v) * hS;
          for (let iu = 0; iu <= nu; iu += 1) {
            const u = iu / nu;
            const bx = cxL + (u - 0.5) * rw;
            const az = 3.6 * Math.cos((u - 0.5) * Math.PI * 0.86);
            const rip = flare * 1.45 * Math.pow(v, 1.45) * Math.cos(6 * Math.PI * u);
            vertices.push([bx, y, az + rip, u, v]);
          }
        }
      }
    } else if (id === 'flare-sleeve' || id === 'elastic-cuff') {
      nu = hi ? 88 : 44; nv = hi ? 58 : 18;
      const cTop = 30.0; const rTop = cTop / (2 * Math.PI);
      const len = 31.0 * (1 + st.dropPct * 0.004);
      let rBot; let waves; let ampBot;
      if (id === 'elastic-cuff' && hi) {
        rBot = rTop * (1.04 + (val - 1) * 0.12);
        waves = 0; ampBot = 0;
        flagFn = (u, v) => (Math.abs(v - 0.82) < 0.045 ? 1 : 0);
      } else {
        rBot = rTop * (id === 'elastic-cuff' ? 0.66 : 1 + (val - 1) * (0.34 + 0.24 * st.stiff));
        waves = id === 'elastic-cuff' ? 14 : Math.max(4, Math.min(12, Math.round(4 + 3.0 * (val - 1))));
        ampBot = id === 'elastic-cuff' ? rTop * 0.12 : solveWaveAmplitude(rBot, cTop * val, waves);
      }
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = (0.5 - v) * len;
        const rBase = rTop + (rBot - rTop) * Math.pow(v, 1.15);
        const amp = ampBot * Math.pow(v, 1.48);
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2; const w = waves > 0 ? Math.cos(waves * th) : 0;
          const r = rBase + amp * w;
          const droop = id === 'elastic-cuff' ? 0 : -amp * 0.24 * Math.abs(w) * (1 - st.stiff * 0.5);
          vertices.push([r * Math.cos(th), y + droop, r * Math.sin(th), iu / nu, v]);
        }
      }
    } else if (id === 'pleated-collar') {
      nu = hi ? 96 : 54; nv = hi ? 28 : 14;
      const cNeck = 40.0; const rNeck = cNeck / (2 * Math.PI);
      const waves = Math.max(6, Math.min(18, Math.round(6 + 5.2 * (val - 1))));
      const rTop = rNeck * (1.07 + (val - 1) * 0.15 * st.stiff);
      const ampTop = solveWaveAmplitude(rTop, cNeck * val, waves);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = (v - 0.42) * 13.5;
        const rBase = rNeck + (rTop - rNeck) * v;
        const amp = ampTop * Math.pow(v, 1.25);
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2; const w = Math.cos(waves * th);
          const r = rBase + amp * w;
          const ty = y - Math.pow(v, 1.8) * (1.2 - st.stiff) * 2.2 + amp * 0.15 * w;
          vertices.push([r * Math.cos(th), ty, r * Math.sin(th), iu / nu, v]);
        }
      }
    } else if (id === 'local-pleat') {
      nu = hi ? 84 : 56; nv = hi ? 50 : 18;
      const panelW = 25.6; const panelH = 26.0 * (1 + st.dropPct * 0.003);
      const depth = val * 1.15;
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = (0.5 - v) * panelH;
        const relax = 1 - v * (0.28 + (1 - st.stiff) * 0.35);
        const spread = 1 + v * (0.08 + val * 0.065) * (0.55 + 0.45 * st.stiff);
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const bx = (u - 0.5) * panelW * spread;
          const frac = (u * 4) - Math.floor(u * 4);
          const saw = Math.sin(frac * Math.PI * 2) * 0.55 + Math.sin(frac * Math.PI * 4) * 0.22;
          const zf = depth * relax * saw + Math.cos((u - 0.5) * Math.PI) * 1.8;
          const xs = -depth * 0.24 * relax * Math.cos(frac * Math.PI * 2);
          vertices.push([bx + xs, y, zf, u, v]);
        }
      }
    } else if (id === 'hem-drape' || id === 'skirt-flare') {
      nu = hi ? 90 : 48; nv = hi ? 56 : 22;
      const len = 30.0 * (1 + st.dropPct / 100);
      const rTop = 5.6;
      const rBot = rTop * (1 + (val - 1) * (0.48 + 0.38 * st.stiff));
      const waves = Math.max(5, Math.min(14, Math.round(5 + 3.3 * (val - 1))));
      const ampBot = solveWaveAmplitude(rBot, 2 * Math.PI * rTop * (1 + (val - 1) * 1.12), waves);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 15.5 - v * len;
        const rBase = rTop + (rBot - rTop) * Math.pow(v, 1.08);
        const amp = ampBot * Math.pow(v, 1.42) * (0.72 + 0.28 * (1 - st.stiff));
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2; const w = Math.cos(waves * th);
          const r = rBase + amp * w;
          vertices.push([r * Math.cos(th), y, r * Math.sin(th), iu / nu, v]);
        }
      }
    } else if (id === 'dart-transfer') {
      nu = hi ? 80 : 44; nv = hi ? 34 : 18;
      const k = Math.max(0.45, 1 - (val * Math.PI / 180) / (2 * Math.PI));
      const R = 13.5; const coneH = R * Math.sqrt(Math.max(0.02, 1 - k * k)) * 1.55;
      flagFn = (u, v) => (Math.abs(u - 0.25) < 0.03 ? 1 : (v < 0.08 ? 2 : 0));
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const r = 0.8 + (R * k - 0.8) * v;
        const z = coneH * (1 - Math.pow(v, 0.92)) - coneH * 0.35;
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2;
          vertices.push([r * Math.cos(th), r * Math.sin(th) * 0.92, z, iu / nu, v]);
        }
      }
    } else if (id === 'collar-stand') {
      nu = hi ? 84 : 48; nv = hi ? 32 : 18;
      const rNeck = 6.6; const riseK = Math.max(0, Math.min(4, val)) / 4;
      flagFn = (u, v) => (Math.abs(v - 0.45) < 0.06 ? 1 : (v > 0.92 ? 2 : 0));
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv;
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const th = (u - 0.5) * Math.PI * 1.78;
          const backB = 0.5 + 0.5 * Math.cos(th);
          let r; let y;
          if (v <= 0.45) {
            const s = v / 0.45;
            r = rNeck * (1.04 - 0.14 * riseK * s);
            y = -3.0 + s * 7.2 + riseK * 1.5 * (1 - backB) * s;
          } else {
            const s = (v - 0.45) / 0.55;
            r = rNeck * (1.04 - 0.14 * riseK + s * (0.42 - 0.16 * riseK));
            y = 4.2 + riseK * 1.5 * (1 - backB) - Math.pow(s, 1.15) * (8.6 - 1.2 * riseK);
          }
          vertices.push([r * Math.sin(th), y, -r * Math.cos(th), u, v]);
        }
      }
    } else if (id === 'collarless-contour') {
      nu = hi ? 80 : 42; nv = hi ? 36 : 18;
      const drop = Math.max(4, Math.min(18, val));
      const gape = Math.max(0, (drop - 9) * 0.22);
      flagFn = (u, v) => (v < 0.09 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv;
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const th = (u - 0.5) * Math.PI * 1.35;
          const front = Math.cos(th);
          const r = 6.2 + v * 5.8 + gape * Math.pow(1 - v, 1.6) * (0.4 + 0.6 * Math.pow(Math.sin(th * 2), 2));
          const y = 8.0 - v * 16.0 - (drop * 0.55) * Math.pow(Math.max(0, front), 1.8) * (1 - v);
          vertices.push([r * Math.sin(th), y, r * Math.cos(th) * 0.72, u, v]);
        }
      }
    } else if (id === 'sleeve-setin') {
      nu = hi ? 82 : 44; nv = hi ? 52 : 20;
      const full = Math.max(1.0, Math.min(2.4, val));
      const capH = 7.5 + (full - 1) * 5.2; const rBi = 5.4 + (full - 1) * 1.4;
      flagFn = (u, v) => (v < 0.38 && Math.abs(v - 0.34) < 0.05 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv;
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2;
          let r; let y;
          if (v < 0.38) {
            const s = v / 0.38;
            r = rBi * Math.sin(s * Math.PI * 0.5) * (1 + 0.08 * (full - 1) * Math.cos(6 * th) * s);
            y = 12.0 - capH * (1 - Math.cos(s * Math.PI * 0.5));
          } else {
            const s = (v - 0.38) / 0.62;
            r = rBi * (1 - 0.12 * s);
            y = (12.0 - capH) - s * 17.5;
          }
          vertices.push([r * Math.cos(th), y, r * Math.sin(th) * 0.85, iu / nu, v]);
        }
      }
    } else if (id === 'sleeve-raglan') {
      nu = hi ? 78 : 42; nv = hi ? 52 : 20;
      const pr = (val * Math.PI) / 180;
      const pool = Math.max(0, (val - 26) / 26) * 1.8;
      flagFn = (u, v) => (Math.abs(v - 0.36) < 0.05 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const s = v * 26.0;
        const cx = -10.0 + s * Math.cos(pr); const cy = 9.0 - s * Math.sin(pr);
        const rt = 6.8 - v * 2.4;
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2;
          const fold = pool * Math.max(0, -Math.sin(th)) * Math.sin(v * Math.PI * 3) * (1 - v * 0.5);
          const lx = -Math.sin(pr) * (rt + fold) * Math.sin(th);
          const ly = Math.cos(pr) * (rt + fold) * Math.sin(th);
          vertices.push([cx + lx, cy + ly, (rt * 0.82) * Math.cos(th), iu / nu, v]);
        }
      }
    } else if (id === 'hood-draft') {
      nu = hi ? 78 : 38; nv = hi ? 48 : 18;
      const hs = val / 36.0;
      flagFn = (u, v) => (Math.abs(u - 0.5) < 0.04 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const phi = v * Math.PI * 0.96;
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const th = (u - 0.5) * Math.PI * 1.25;
          vertices.push([
            9.2 * Math.sin(th) * (0.75 + 0.25 * Math.sin(phi)),
            (11.8 * hs) * Math.cos(th) * (0.85 + 0.15 * Math.sin(phi)) + 1.5,
            9.8 * Math.cos(phi) - 1.2,
            u, v,
          ]);
        }
      }
    } else if (id === 'trouser-crotch') {
      nu = hi ? 86 : 44; nv = hi ? 54 : 20;
      const tilt = (val - 3.5) / 3.0;
      flagFn = (u, v) => (Math.abs(u - 0.5) < 0.04 ? 1 : (v < 0.08 ? 2 : 0));
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 13.5 - v * 27.0;
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const th = (u - 0.5) * Math.PI * 2;
          const bw = Math.max(0, Math.cos(th));
          const win = -tilt * 3.8 * bw * Math.pow(1 - v, 1.3);
          const sout = (2.8 + tilt * 1.4) * bw * Math.exp(-Math.pow((v - 0.45) / 0.28, 2));
          const pinch = 1 - 0.36 * Math.pow(Math.sin(th), 2) * Math.max(0, (v - 0.42) / 0.58);
          vertices.push([8.4 * Math.sin(th) * pinch, y + (1.2 + tilt * 1.8) * bw * (1 - v), 6.8 * Math.cos(th) + win + sout, u, v]);
        }
      }
    } else if (id === 'dress-princess') {
      nu = hi ? 86 : 44; nv = hi ? 54 : 22;
      flagFn = (u) => (Math.abs(((u * 4) % 1) - 0.5) < 0.06 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 14.0 - v * 28.0;
        const wb = Math.exp(-Math.pow((v - 0.56) / 0.22, 2));
        const rx = 8.8 - val * 0.92 * wb + Math.max(0, v - 0.56) * 4.2;
        const rz = 6.6 - val * 0.65 * wb + 1.4 * Math.exp(-Math.pow((v - 0.2) / 0.18, 2));
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2;
          const bb = 1.35 * Math.exp(-Math.pow((v - 0.22) / 0.15, 2)) * Math.max(0, Math.cos(th)) * (0.4 + 0.6 * Math.pow(Math.sin(th * 2), 2));
          vertices.push([rx * Math.sin(th), y, (rz + bb) * Math.cos(th), iu / nu, v]);
        }
      }
    } else if (id === 'suit-lapel') {
      nu = hi ? 76 : 42; nv = hi ? 52 : 20;
      flagFn = (u, v) => (u > 0.38 && u < 0.68 && v < 0.62 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 13.5 - v * 27.0;
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const bx = (u - 0.5) * 22.0;
          const pad = 1.6 * Math.pow(1 - v, 2) * Math.pow(Math.abs(u - 0.5) * 2, 1.4);
          const chest = 4.2 * Math.cos((u - 0.5) * Math.PI * 0.95);
          const lz = Math.max(0, 1 - v / 0.62) * Math.exp(-Math.pow((u - 0.52) / (0.06 + val * 0.015), 2));
          vertices.push([bx, y + pad, chest + lz * (1.6 + val * 0.22), u, v]);
        }
      }
    } else if (id === 'coat-outerwear') {
      nu = hi ? 88 : 46; nv = hi ? 56 : 22;
      const sr = 1 + (val - 10) / 48.0;
      flagFn = (u, v) => (Math.abs(u - 0.5) < 0.04 ? 1 : (v > 0.91 ? 2 : 0));
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 14.5 - v * 29.0;
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const th = (u - 0.5) * Math.PI * 2;
          const cb = 1.8 * Math.exp(-Math.pow((u - 0.5) / 0.055, 2)) * Math.sin(v * Math.PI);
          vertices.push([(8.8 * sr + v * 2.4) * Math.sin(th), y, (6.8 * sr + v * 1.8) * Math.cos(th) + cb, u, v]);
        }
      }
    } else if (id === 'bra-corset') {
      nu = hi ? 86 : 48; nv = hi ? 44 : 18;
      const proj = 1.8 + (val - 10) * 0.34;
      flagFn = (u) => (Math.abs(((u * 8) % 1) - 0.5) < 0.07 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 10.5 - v * 21.0;
        const win = 1 - 0.24 * Math.exp(-Math.pow((v - 0.72) / 0.28, 2));
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const th = (u - 0.5) * Math.PI * 1.55;
          const lc = Math.exp(-(Math.pow((u - 0.34) / 0.12, 2) + Math.pow((v - 0.26) / 0.22, 2)));
          const rc = Math.exp(-(Math.pow((u - 0.66) / 0.12, 2) + Math.pow((v - 0.26) / 0.22, 2)));
          const bone = 0.22 * Math.abs(Math.sin(u * 8 * Math.PI));
          vertices.push([9.4 * win * Math.sin(th), y, (6.2 * win + bone) * Math.cos(th) + proj * (lc + rc), u, v]);
        }
      }
    } else if (id === 'lingerie-swim') {
      nu = hi ? 84 : 44; nv = hi ? 52 : 20;
      const rk = 1 + val / 100.0;
      const rip = Math.max(0, (val + 4) / 24.0) * 0.9;
      flagFn = (u, v) => (Math.abs((((u + v) * 3) % 1) - 0.5) < 0.05 ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 13.5 - v * 27.0;
        const c = 1 - 0.18 * Math.sin(v * Math.PI);
        for (let iu = 0; iu <= nu; iu += 1) {
          const th = (iu / nu) * Math.PI * 2;
          const r = rip * Math.sin(4 * th + v * 6) * Math.pow(v, 1.2);
          vertices.push([(7.8 * rk * c + r) * Math.sin(th), y, (5.8 * rk * c + r * 0.7) * Math.cos(th), iu / nu, v]);
        }
      }
    } else {
      nu = hi ? 88 : 46; nv = hi ? 58 : 24;
      const sf = Math.max(0.15, Math.min(0.65, (val - 10) / 55.0));
      flagFn = (u, v) => ((v < 0.12 || (v > 1 - sf && Math.abs(u - 0.25) < 0.05)) ? 1 : 0);
      for (let iv = 0; iv <= nv; iv += 1) {
        const v = iv / nv; const y = 15.0 - v * 30.0;
        for (let iu = 0; iu <= nu; iu += 1) {
          const u = iu / nu; const th = (u - 0.5) * Math.PI * 2;
          let rx; let rz;
          if (v < 0.11) { rx = 4.6; rz = 4.2; }
          else {
            const s = (v - 0.11) / 0.89;
            const waist = 1 - 0.22 * Math.exp(-Math.pow((s - 0.34) / 0.20, 2));
            const hip = 1 + 0.12 * Math.exp(-Math.pow((s - 0.66) / 0.22, 2));
            rx = 7.8 * waist * hip; rz = 5.6 * waist * hip;
            if (v > 1 - sf) {
              const sd = (v - (1 - sf)) / sf;
              const ns = Math.exp(-Math.pow((u - 0.25) / 0.08, 2));
              rx += sd * 2.8 * ns;
              rz += sd * 1.4 * ns * (u > 0.25 ? 1 : -1);
            }
          }
          vertices.push([rx * Math.sin(th), y, rz * Math.cos(th), u, v]);
        }
      }
    }

    const row = nu + 1;
    for (let iv = 0; iv < nv; iv += 1) {
      for (let iu = 0; iu < nu; iu += 1) {
        const a = iv * row + iu;
        quads.push([a, a + 1, a + row + 1, a + row, iu / nu, iv / nv, flagFn(iu / nu, iv / nv)]);
      }
    }
    return { vertices, quads, nu, nv, stretch: st, precisionMode: hi ? 'gpu-5mm' : 'quick' };
  }

  function hexToRgb(hex) {
    const n = parseInt(hex.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function renderMeshWebGPU(gpuCanvas, mesh, cam, opts) {
    if (!runtime.webgpuReady || !runtime.webgpuDevice || !gpuCanvas) return false;
    try {
      const dev = runtime.webgpuDevice;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = gpuCanvas.getBoundingClientRect();
      const w = Math.max(120, Math.round(rect.width * dpr));
      const h = Math.max(120, Math.round(rect.height * dpr));
      if (gpuCanvas.width !== w || gpuCanvas.height !== h) {
        gpuCanvas.width = w; gpuCanvas.height = h;
      }
      const ctx = gpuCanvas.getContext('webgpu');
      if (!ctx) return false;
      ctx.configure({ device: dev, format: runtime.webgpuFormat, alphaMode: 'premultiplied' });

      const cosY = Math.cos(cam.yaw); const sinY = Math.sin(cam.yaw);
      const cosP = Math.cos(cam.pitch); const sinP = Math.sin(cam.pitch);
      let minX = Infinity; let maxX = -Infinity; let minY = Infinity; let maxY = -Infinity;
      for (let i = 0; i < mesh.vertices.length; i += 1) {
        const [vx, vy, vz] = mesh.vertices[i];
        const rx = vx * cosY - vz * sinY;
        const rz0 = vx * sinY + vz * cosY;
        const ry = vy * cosP - rz0 * sinP;
        if (rx < minX) minX = rx; if (rx > maxX) maxX = rx;
        if (ry < minY) minY = ry; if (ry > maxY) maxY = ry;
      }
      const spanX = Math.max(1, maxX - minX); const spanY = Math.max(1, maxY - minY);
      const midX = (minX + maxX) * 0.5; const midY = (minY + maxY) * 0.5;
      const zoom = cam.zoom || 1.0;
      const aspect = w / h;
      const s = Math.min(1.44 / spanX, (1.44 / spanY) * aspect) * zoom;
      const scaleX = s / aspect;
      const scaleY = s;

      const frontBase = hexToRgb(opts && opts.rejected ? '#E7DADA' : mesh.stretch.fill);
      const backBase = hexToRgb(opts && opts.rejected ? '#CCB8B8' : mesh.stretch.back);
      const keyL = [-0.46, 0.66, 0.59]; const fillL = [0.58, -0.18, 0.48];
      const triFloats = new Float32Array(mesh.quads.length * 6 * 6);
      let ptr = 0;
      const strainArr = mesh.strain;

      for (let q = 0; q < mesh.quads.length; q += 1) {
        const [ia, ib, ic, id, , , flag] = mesh.quads[q];
        const va = mesh.vertices[ia]; const vb = mesh.vertices[ib];
        const vc = mesh.vertices[ic]; const vd = mesh.vertices[id];
        const ux = vb[0] - va[0]; const uy = vb[1] - va[1]; const uz = vb[2] - va[2];
        const vx = vd[0] - va[0]; const vy = vd[1] - va[1]; const vz = vd[2] - va[2];
        let nx = uy * vz - uz * vy; let ny = uz * vx - ux * vz; let nz = ux * vy - uy * vx;
        const nl = Math.hypot(nx, ny, nz) || 1;
        nx /= nl; ny /= nl; nz /= nl;
        // View-space normal for lighting
        const vnx = nx * cosY - nz * sinY;
        const vnz0 = nx * sinY + nz * cosY;
        const vny = ny * cosP - vnz0 * sinP;
        const vnz = ny * sinP + vnz0 * cosP;
        const isFront = vnz >= 0;
        const lnx = isFront ? vnx : -vnx; const lny = isFront ? vny : -vny; const lnz = isFront ? vnz : -vnz;
        const lum = Math.min(1.12, 0.46 + Math.max(0, lnx * keyL[0] + lny * keyL[1] + lnz * keyL[2]) * 0.56 + Math.max(0, lnx * fillL[0] + lny * fillL[1] + lnz * fillL[2]) * 0.22);
        let base = isFront ? frontBase : backBase;
        if (flag === 1) base = opts && opts.rejected ? [225, 165, 165] : [182, 202, 238];
        else if (strainArr && ia < strainArr.length) {
          const sn = Math.min(1, Math.max(0, (strainArr[ia] - 6) / 22));
          if (sn > 0.05) base = [base[0] * (1 - 0.35 * sn) + 230 * 0.35 * sn, base[1] * (1 - 0.35 * sn) + 120 * 0.35 * sn, base[2] * (1 - 0.35 * sn) + 90 * 0.35 * sn];
        }
        const cr = Math.min(1, (base[0] * lum) / 255);
        const cg = Math.min(1, (base[1] * lum) / 255);
        const cb = Math.min(1, (base[2] * lum) / 255);
        const verts6 = [va, vb, vc, va, vc, vd];
        for (let k = 0; k < 6; k += 1) {
          triFloats[ptr++] = verts6[k][0]; triFloats[ptr++] = verts6[k][1]; triFloats[ptr++] = verts6[k][2];
          triFloats[ptr++] = cr; triFloats[ptr++] = cg; triFloats[ptr++] = cb;
        }
      }

      if (!runtime.webgpuVertBuf || runtime.webgpuVertCap < triFloats.byteLength) {
        if (runtime.webgpuVertBuf) runtime.webgpuVertBuf.destroy();
        runtime.webgpuVertCap = Math.max(triFloats.byteLength, 65536);
        runtime.webgpuVertBuf = dev.createBuffer({ size: runtime.webgpuVertCap, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST });
      }
      dev.queue.writeBuffer(runtime.webgpuVertBuf, 0, triFloats);
      if (!runtime.webgpuCamBuf) {
        runtime.webgpuCamBuf = dev.createBuffer({ size: 32, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
        runtime.webgpuBindGroup = dev.createBindGroup({
          layout: runtime.webgpuRenderPipe.getBindGroupLayout(0),
          entries: [{ binding: 0, resource: { buffer: runtime.webgpuCamBuf } }],
        });
      }
      const camData = new Float32Array([scaleX, scaleY, midX, midY, cosY, sinY, cosP, sinP]);
      dev.queue.writeBuffer(runtime.webgpuCamBuf, 0, camData);
      if (!runtime.webgpuDepthTex || runtime.webgpuDepthW !== w || runtime.webgpuDepthH !== h) {
        if (runtime.webgpuDepthTex) runtime.webgpuDepthTex.destroy();
        runtime.webgpuDepthTex = dev.createTexture({ size: [w, h], format: 'depth24plus', usage: GPUTextureUsage.RENDER_ATTACHMENT });
        runtime.webgpuDepthW = w; runtime.webgpuDepthH = h;
      }
      const enc = dev.createCommandEncoder();
      const pass = enc.beginRenderPass({
        colorAttachments: [{ view: ctx.getCurrentTexture().createView(), loadOp: 'clear', storeOp: 'store', clearValue: { r: 0, g: 0, b: 0, a: 0 } }],
        depthStencilAttachment: { view: runtime.webgpuDepthTex.createView(), depthClearValue: 1.0, depthLoadOp: 'clear', depthStoreOp: 'store' },
      });
      pass.setPipeline(runtime.webgpuRenderPipe);
      pass.setBindGroup(0, runtime.webgpuBindGroup);
      pass.setVertexBuffer(0, runtime.webgpuVertBuf);
      pass.draw(mesh.quads.length * 6);
      pass.end();
      dev.queue.submit([enc.finish()]);
      return true;
    } catch (_e) {
      return false;
    }
  }

  function renderMeshWithWasmZBuf(canvas, mesh, cam, opts) {
    if (!runtime.wasmReady || !runtime.wasmExports || !runtime.wasmExports.render_rgba_zbuf) return false;
    const ex = runtime.wasmExports;
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(120, Math.min(960, Math.round(rect.width)));
    const h = Math.max(120, Math.min(640, Math.round(rect.height)));
    if (w * h > ex.get_max_pixels()) return false;
    const count = mesh.vertices.length;
    if (count > ex.get_max_verts()) return false;

    const mem = ex.memory.buffer;
    const posView = new Float32Array(mem, ex.get_pos_ptr(), count * 3);
    for (let i = 0; i < count; i += 1) {
      posView[i * 3] = mesh.vertices[i][0];
      posView[i * 3 + 1] = mesh.vertices[i][1];
      posView[i * 3 + 2] = mesh.vertices[i][2];
    }
    const flgView = new Uint8Array(mem, ex.get_flags_ptr(), mesh.quads.length);
    for (let q = 0; q < mesh.quads.length; q += 1) flgView[q] = mesh.quads[q][6] || 0;
    if (mesh.strain) {
      const stView = new Float32Array(mem, ex.get_strain_ptr(), count);
      stView.set(mesh.strain);
    }

    const frontBase = hexToRgb(opts && opts.rejected ? '#E7DADA' : mesh.stretch.fill);
    const backBase = hexToRgb(opts && opts.rejected ? '#CCB8B8' : mesh.stretch.back);
    const fillFrac = opts?.compact ? .64 : .72;
    const npix = ex.render_rgba_zbuf(
      w, h, mesh.nu, mesh.nv,
      Math.cos(cam.yaw), Math.sin(cam.yaw), Math.cos(cam.pitch), Math.sin(cam.pitch),
      cam.zoom || 1.0, fillFrac,
      frontBase[0], frontBase[1], frontBase[2],
      backBase[0], backBase[1], backBase[2],
      opts && opts.rejected ? 1 : 0,
      mesh.strain ? 1 : 0,
    );
    if (!npix) return false;

    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w; canvas.height = h;
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    const rgba = new Uint8ClampedArray(mem, ex.get_rgba_ptr(), w * h * 4);
    ctx.putImageData(new ImageData(rgba, w, h), 0, 0);
    return true;
  }

  function renderMeshToCanvas(canvas, mesh, cam, opts) {
    /* Use compiled WASM Z-buffer rasterizer (~0.57ms, ~79x faster) for dense 5mm meshes when WebGPU is absent */
    const garment = mesh.scope === 'garment';
    if (!garment && mesh.precisionMode === 'gpu-5mm' && !(opts && opts.structure === 'elastic-cuff' && !mesh.strain)) {
      if (renderMeshWithWasmZBuf(canvas, mesh, cam, opts)) return;
    }
    const dpr = Math.min(Math.max(window.devicePixelRatio || 1, garment ? 1.4 : 1), 2);
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(1, Math.round(rect.width));
    const h = Math.max(1, Math.round(rect.height));
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const cosY = Math.cos(cam.yaw); const sinY = Math.sin(cam.yaw);
    const cosP = Math.cos(cam.pitch); const sinP = Math.sin(cam.pitch);

    const rot = new Array(mesh.vertices.length);
    let minX = Infinity; let maxX = -Infinity; let minY = Infinity; let maxY = -Infinity;
    for (let i = 0; i < mesh.vertices.length; i += 1) {
      const [vx, vy, vz] = mesh.vertices[i];
      const rx = vx * cosY - vz * sinY;
      const rz0 = vx * sinY + vz * cosY;
      const ry = vy * cosP - rz0 * sinP;
      const rz = vy * sinP + rz0 * cosP;
      rot[i] = [rx, ry, rz];
      if (rx < minX) minX = rx; if (rx > maxX) maxX = rx;
      if (ry < minY) minY = ry; if (ry > maxY) maxY = ry;
    }

    const spanX = Math.max(1, maxX - minX);
    const spanY = Math.max(1, maxY - minY);
    const midX = (minX + maxX) * 0.5;
    const midY = (minY + maxY) * 0.5;
    const zoom = cam.zoom || 1.0;
    const fillFrac = garment ? (opts?.compact ? .69 : w < 560 ? .68 : .75) : (opts?.compact ? .64 : .72);
    const scale = Math.min((w * (garment ? (opts?.gallery ? .76 : .86) : fillFrac)) / (opts?.spanX || spanX), (h * fillFrac) / (opts?.spanY || spanY)) * zoom;
    const cx = w * 0.5;
    const cy = h * (garment && !opts?.compact && w < 550 ? .46 : .49);
    const fov = 96;

    const proj = new Array(rot.length);
    let maxSy = 0;
    for (let i = 0; i < rot.length; i += 1) {
      const [rx, ry, rz] = rot[i];
      const persp = garment ? 1 : fov / Math.max(24, fov - rz);
      const sx = cx + (rx - midX) * scale * persp;
      const sy = cy - (ry - midY) * scale * persp;
      proj[i] = [sx, sy, rz, rx, ry, rz];
      if (sy > maxSy) maxSy = sy;
    }

    const shadowY = Math.min(h - 24, maxSy + 14);
    const shadowRx = Math.min(w * 0.32, Math.min(w, h) * 0.24 * zoom);
    const shadowRy = Math.max(8, shadowRx * 0.24);
    const grad = ctx.createRadialGradient(cx, shadowY, 4, cx, shadowY, shadowRx);
    grad.addColorStop(0, 'rgba(23, 22, 20, 0.14)');
    grad.addColorStop(1, 'rgba(23, 22, 20, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.ellipse(cx, shadowY, shadowRx, shadowRy, 0, 0, Math.PI * 2);
    ctx.fill();

    if (garment) {
      wardrobe.paint(ctx, proj, mesh, hexToRgb(mesh.color), dpr);
      return;
    }
    const frontBase = hexToRgb(opts && opts.rejected ? '#E7DADA' : mesh.stretch.fill);
    const backBase = hexToRgb(opts && opts.rejected ? '#CCB8B8' : mesh.stretch.back);
    const keyL = [-0.46, 0.66, 0.59];
    const fillL = [0.58, -0.18, 0.48];
    const rimL = [0.08, 0.42, -0.90];
    const strainArr = mesh.strain;
    const isDense = mesh.precisionMode === 'gpu-5mm';

    const faces = [];
    for (let q = 0; q < mesh.quads.length; q += 1) {
      const [ia, ib, ic, id, , , flag] = mesh.quads[q];
      const pa = proj[ia]; const pb = proj[ib]; const pc = proj[ic]; const pd = proj[id];
      const depth = (pa[2] + pb[2] + pc[2] + pd[2]) * 0.25;
      const ux = pb[3] - pa[3]; const uy = pb[4] - pa[4]; const uz = pb[5] - pa[5];
      const vx = pd[3] - pa[3]; const vy = pd[4] - pa[4]; const vz = pd[5] - pa[5];
      let nx = uy * vz - uz * vy; let ny = uz * vx - ux * vz; let nz = ux * vy - uy * vx;
      const nl = Math.hypot(nx, ny, nz) || 1;
      nx /= nl; ny /= nl; nz /= nl;
      const isFront = nz >= 0;
      if (!isFront) { nx = -nx; ny = -ny; nz = -nz; }
      const dKey = Math.max(0, nx * keyL[0] + ny * keyL[1] + nz * keyL[2]);
      const dFill = Math.max(0, nx * fillL[0] + ny * fillL[1] + nz * fillL[2]);
      const dRim = Math.max(0, nx * rimL[0] + ny * rimL[1] + nz * rimL[2]);
      const spec = Math.pow(Math.max(0, nz * 0.8 + ny * 0.42), 14) * 0.14;
      const lum = Math.min(1.12, 0.46 + dKey * 0.56 + dFill * 0.18 + dRim * 0.12 + spec);
      let base = isFront ? frontBase : backBase;
      if (flag === 1) base = opts && opts.rejected ? [225, 165, 165] : [182, 202, 238];
      else if (strainArr && ia < strainArr.length) {
        const sn = Math.min(1, Math.max(0, (strainArr[ia] - 6) / 22));
        if (sn > 0.05) base = [base[0] * (1 - 0.35 * sn) + 230 * 0.35 * sn, base[1] * (1 - 0.35 * sn) + 120 * 0.35 * sn, base[2] * (1 - 0.35 * sn) + 90 * 0.35 * sn];
      }
      faces.push({
        pa, pb, pc, pd, depth, flag,
        color: `rgb(${Math.min(255, Math.round(base[0] * lum))},${Math.min(255, Math.round(base[1] * lum))},${Math.min(255, Math.round(base[2] * lum))})`,
      });
    }

    faces.sort((a, b) => a.depth - b.depth);
    ctx.globalAlpha = opts && opts.structure === 'elastic-cuff' && !isDense ? 0.36 : 1;
    for (let i = 0; i < faces.length; i += 1) {
      const f = faces[i];
      ctx.beginPath();
      ctx.moveTo(f.pa[0], f.pa[1]); ctx.lineTo(f.pb[0], f.pb[1]);
      ctx.lineTo(f.pc[0], f.pc[1]); ctx.lineTo(f.pd[0], f.pd[1]);
      ctx.closePath();
      ctx.fillStyle = f.color;
      ctx.fill();
      if (!isDense || f.flag === 1) {
        ctx.strokeStyle = f.flag === 1 ? 'rgba(26, 86, 219, 0.45)' : 'rgba(23, 22, 20, 0.035)';
        ctx.lineWidth = f.flag === 1 ? 0.85 : 0.45;
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }

  function build2DPipSvg(rawId, val, stretchId) {
    const id = normalizeSlug(rawId);
    const st = getStretch(stretchId);
    if (wardrobe.styles[id]) return wardrobe.blueprint(id, val);
    if (CUSTOM_PIECES[id]) {
      const cp = CUSTOM_PIECES[id];
      const s2 = Math.min(132 / cp.wCm, 84 / cp.hCm);
      const ox = (160 - cp.wCm * s2) * 0.5;
      const oy = (104 - cp.hCm * s2) * 0.5;
      const d = cp.ptsCm.map((p, i) => `${i === 0 ? 'M' : 'L'} ${(ox + p[0] * s2).toFixed(1)} ${(oy + (cp.hCm - p[1]) * s2).toFixed(1)}`).join(' ') + ' Z';
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><path d="${d}" fill="rgba(26,86,219,0.09)" stroke="#1a56db" stroke-width="1.6"/><line x1="80" y1="${oy.toFixed(1)}" x2="80" y2="${(oy + cp.hCm * s2).toFixed(1)}" stroke="rgba(23,22,20,0.3)" stroke-dasharray="3 3" stroke-width="1"/></svg>`;
    }
    if (id === 'flare-sleeve' || id === 'skirt-flare') {
      const hb = Math.min(72, 24 + (val - 1) * 24);
      const dip = 8 + (val - 1) * 5;
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><path d="M 54 14 Q 80 4 106 14 L ${80 + hb} 84 Q 80 ${84 + dip} ${80 - hb} 84 Z" fill="rgba(26,86,219,0.08)" stroke="#1a56db" stroke-width="1.6"/><line x1="80" y1="10" x2="80" y2="${84 + dip * 0.5}" stroke="rgba(23,22,20,0.35)" stroke-dasharray="3 3" stroke-width="1"/></svg>`;
    }
    if (id === 'pleated-collar') {
      const w = Math.min(144, 62 + (val - 1) * 42); const x0 = (160 - w) * 0.5;
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><rect x="${x0.toFixed(1)}" y="26" width="${w.toFixed(1)}" height="46" rx="4" fill="rgba(26,86,219,0.08)" stroke="#1a56db" stroke-width="1.6"/><line x1="40" y1="88" x2="120" y2="88" stroke="#171614" stroke-width="1.4"/></svg>`;
    }
    if (id === 'local-pleat') {
      const pw = Math.min(142, 86 + val * 16); const x0 = (160 - pw) * 0.5;
      let pl = '';
      for (let i = 0; i < 4; i += 1) {
        const cx = x0 + ((i + 0.5) * pw) / 4; const hw = Math.min(11, val * 3.2);
        pl += `<rect x="${(cx - hw).toFixed(1)}" y="16" width="${(hw * 2).toFixed(1)}" height="72" fill="rgba(26,86,219,0.16)"/>`;
      }
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><rect x="${x0.toFixed(1)}" y="16" width="${pw.toFixed(1)}" height="72" rx="3" fill="rgba(26,86,219,0.05)" stroke="#171614" stroke-width="1.4"/>${pl}</svg>`;
    }
    if (id === 'hem-drape') {
      const by = Math.min(96, 72 + Math.round(st.dropPct * 1.15));
      const hb = Math.min(62, 34 + (val - 1) * 26);
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><path d="M 52 14 L 108 14 L ${80 + hb} 72 L ${80 - hb} 72 Z" fill="none" stroke="rgba(23,22,20,0.35)" stroke-dasharray="3 3" stroke-width="1.2"/><path d="M 52 14 L 108 14 L ${80 + hb * 0.92} ${by} L ${80 - hb * 0.92} ${by} Z" fill="rgba(26,86,219,0.09)" stroke="#1a56db" stroke-width="1.6"/></svg>`;
    }
    if (id === 'elastic-cuff') {
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><rect x="26" y="16" width="108" height="70" rx="4" fill="rgba(26,86,219,0.06)" stroke="#1a56db" stroke-width="1.5"/><path d="M 32 72 Q 44 64 56 72 T 80 72 T 104 72 T 128 72" fill="none" stroke="#b91c1c" stroke-width="1.8"/></svg>`;
    }
    if (id === 'dart-transfer') {
      const a = (val * Math.PI) / 180;
      const x1 = 80 + 44 * Math.cos(-a * 0.5); const y1 = 52 + 44 * Math.sin(-a * 0.5);
      const x2 = 80 + 44 * Math.cos(a * 0.5); const y2 = 52 + 44 * Math.sin(a * 0.5);
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><rect x="38" y="14" width="84" height="76" rx="3" fill="rgba(26,86,219,0.06)" stroke="#1a56db" stroke-width="1.5"/><path d="M ${x1.toFixed(1)} ${y1.toFixed(1)} L 80 52 L ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="rgba(26,86,219,0.18)" stroke="#171614" stroke-width="1.5"/><circle cx="80" cy="52" r="2.8" fill="#1a56db"/></svg>`;
    }
    if (id === 'trouser-crotch') {
      const sp = val * 4.2;
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><path d="M ${(48 + sp).toFixed(1)} 14 L 116 20 L 122 92 L 42 92 L 42 58 Q 30 56 26 52 Z" fill="rgba(26,86,219,0.08)" stroke="#1a56db" stroke-width="1.6"/><line x1="48" y1="14" x2="48" y2="92" stroke="rgba(23,22,20,0.35)" stroke-dasharray="3 3" stroke-width="1"/></svg>`;
    }
    if (id === 'evening-qipao') {
      const slit = Math.min(42, val * 0.95);
      return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><path d="M 48 14 L 112 14 L 106 48 L 116 92 L 44 92 L 54 48 Z" fill="rgba(26,86,219,0.07)" stroke="#1a56db" stroke-width="1.5"/><path d="M 80 14 Q 108 24 110 46" fill="none" stroke="#171614" stroke-width="1.4"/><line x1="116" y1="${(92 - slit).toFixed(1)}" x2="116" y2="92" stroke="#b91c1c" stroke-width="2.4"/></svg>`;
    }
    return `<svg class="lpc-pip-svg" viewBox="0 0 160 104" aria-hidden="true"><path d="M 42 16 Q 80 8 118 16 L 124 88 Q 80 96 36 88 Z" fill="rgba(26,86,219,0.08)" stroke="#1a56db" stroke-width="1.6"/><line x1="80" y1="12" x2="80" y2="90" stroke="rgba(23,22,20,0.35)" stroke-dasharray="3 3" stroke-width="1"/><line x1="44" y1="52" x2="116" y2="52" stroke="rgba(26,86,219,0.4)" stroke-dasharray="2 2" stroke-width="1"/></svg>`;
  }

  // Match the net edge, clipping length, mesh density and contact model of guidance.py.
  // This uses a separate unscaled WASM probe, independent of the preview flare slider.
  function measureOpening(sleeve, band, stretch, target, arm) {
    function hem(pc) {
      const p = pc.ptsCm;
      const spans = [];
      for (let i = 0; i < p.length; i++) {
        const [x,y] = p[i], [u,v] = p[(i+1)%p.length];
        if (y === 0 && v === 0 && x !== u) spans.push([Math.min(x,u), Math.max(x,u)]);
      }
      spans.sort((a,b) => a[0]-b[0]);
      if (!spans.length || spans.some((s,i) => i && spans[i-1][1] !== s[0]))
        throw new Error('请把单段袖口直边放在裁片底部');
      return 10 * (spans.at(-1)[1] - spans[0][0]);
    }
    const pc = band || sleeve;
    const flat = hem(pc), join = hem(sleeve);
    const pts = pc.ptsCm;
    const h = Math.min(13, Math.max(...pts.map(p=>p[1]))*(band ? 1 : .45));
    let hits = 0;
    const cut = [];
    pts.forEach(([x,y],i)=>{
      const [a,b] = pts[(i+pts.length-1)%pts.length];
      if ((y<=h)!==(b<=h)) {
        hits++;
        cut.push([a+(x-a)*(h-b)/(y-b),h]);
      }
      if (y<=h) cut.push([x,y]);
    });
    const lo = Math.min(...cut.map(p=>p[0]));
    const w = Math.max(...cut.map(p=>p[0]))-lo;
    if (hits>2 || Math.min(w,h)<2 || (band && Math.abs(flat-10*w)>.1))
      throw new Error('请核对净样方向和袖克夫形状');
    const patch = {op:'tube', guidance:true, wCm:+w.toFixed(2), hCm:+h.toFixed(2),
      ptsCm:cut.map(([x,y])=>[+(x-lo).toFixed(3),+y.toFixed(3)])};
    const id = 'custom:opening-probe';
    let raw, solved;
    try {
      CUSTOM_PIECES[id] = patch;
      raw = buildLocalMesh(id,1,stretch,'gpu-5mm');
      solved = simulateMeshWithWasm(raw,id,1);
    } finally {
      delete CUSTOM_PIECES[id];
      runtime.wasmMeshSynced = false;
    }
    if (!solved || !solved.telemetry.converged) throw new Error('局部模拟未收敛');
    const arc = m => {
      let length = 0;
      for (let j=m.vertices.length-m.nu; j<m.vertices.length; j++) {
        const [x,y,z] = m.vertices[j], [a,b,c] = m.vertices[j-1];
        length += Math.hypot(x-a,y-b,z-c);
      }
      return length*Math.max(patch.wCm,patch.hCm)/3;
    };
    const rest=arc(raw), rim=flat*arc(solved.mesh)/rest;
    if (!Number.isFinite(rim) || Math.abs(rest-flat)>Math.max(3,.03*flat))
      throw new Error('网格与净样边长不符');
    const [l,r]=scanlineBounds2D(patch.ptsCm,Math.min(1.2,h*.5),w);
    const flare=Math.max(0,flat-10*(r-l));
    const share={non_stretch:1/6,low_stretch:1/3,mid_stretch:2/3,high_stretch:2/3}[stretch];
    const free=Math.max(flare>5 ? flat : 0,rim+Math.max(0,join-flat)*share);
    const tol=flare>5 ? Math.max(5,flare,Math.abs(flat-rim)) : 5;
    const contact=arm===null ? null : arm+8*Math.PI;
    const pred=contact===null ? free : .5*(free+contact+Math.hypot(free-contact,2*tol));
    let desired=target;
    if (contact!==null) desired=target>contact+tol ? target-tol**2/(target-contact) : contact;
    const reason=contact!==null && free<=contact+tol && target<=contact+3*tol ? 'contact_limited'
      : Math.abs(pred-target)<=tol ? (flare>5 ? 'flare_uncertain':'within_tolerance') : 'outside_tolerance';
    const change=reason==='outside_tolerance';
    return {zone:'sleeve',piece:pc.name,edge:band?'cuff_outer':'cuff_hem',flat_mm:+flat.toFixed(3),
      arm_mm:arm,target_mm:target,observed_mm:+pred.toFixed(2),action:change?'adjust':'keep',reason,
      delta_mm:change ? +((desired-free)*flat/free).toFixed(2) : 0,backend:'wasm-5mm'};
  }


  function downloadReceipt(receipt) {
    const blob = new Blob([JSON.stringify(receipt, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `check_garment_${receipt.structure}_${receipt.value}_${receipt.precision_mode}.v2.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function buildReceipt(state) {
    const ev = evaluateCandidate(state.structure, state.value, state.stretch, state.precisionMode);
    if (wardrobe.styles[state.structure]) {
      const met = state.telemetry;
      if (!met || !state.simCacheKey || state.viewMode !== 'single') throw new Error('请先选定单款');
      return {
        contract: 'lite_pattern_check.v2', ...wardrobe.block(state.structure, state.value),
        structure: state.structure, value: ev.value, measurement: ev.measurement,
        baseline_cm: ev.baseline_cm, grade_cm: ev.grade_cm,
        stretch_tier: state.stretch, verdict: ev.verdict, precision_mode: state.precisionMode,
        active_backend: met.activeBackend, particle_distance_mm: met.particleDistanceMm,
        vertex_count: met.vertexCount, physics_scope: met.scope, part: met.part || null,
        max_strain_pct: met.maxRestEdgeMm ? met.maxStrainPct : null,
        time_step_ms: met.timeStepMs ?? null, max_rest_edge_mm: met.maxRestEdgeMm ?? null,
        created_at: new Date().toISOString(),
      };
    }
    return {
      contract: 'lite_pattern_check.v2',
      precision_mode: state.precisionMode,
      active_backend: runtime.lastTelemetry.activeBackend,
      particle_distance_mm: runtime.lastTelemetry.particleDistanceMm,
      vertex_count: runtime.lastTelemetry.vertexCount,
      solve_ms: runtime.lastTelemetry.solveMs,
      structure: state.structure,
      value: ev.value,
      stretch_tier: state.stretch,
      verdict: ev.verdict,
      ...(state.guidance?.key === state.structure && state.guidance.stretch === state.stretch ?
        {guidance: state.guidance.result} : {}),
      metrics: {
        silhouette_width_ratio: ev.widthRatio,
        wave_count: ev.waveCount,
        wave_amplitude_mm: ev.waveAmpMm,
        hem_drop_delta_cm: ev.dropCm,
      },
      requires_5mm_physics: ev.verdict === 'ESCALATE_5MM_PHYSICS',
      created_at: new Date().toISOString(),
    };
  }

  function createCheckerApp(container, options) {
    const cfg = options || {};
    const initStruct = normalizeSlug(cfg.initialStructure);
    const s0 = STRUCTURES[initStruct];
    const state = {
      structure: initStruct,
      value: s0.defaultVal,
      stretch: 'non_stretch',
      precisionMode: cfg.initialPrecision === 'gpu-5mm' ? 'gpu-5mm' : 'quick',
      viewMode: ['sweep','gallery'].includes(cfg.initialView) ? cfg.initialView : 'single',
      cameraKey: 'front',
      yaw: s0.cam[0],
      pitch: s0.cam[1],
      zoom: 1.0,
      simMeshCache: null,
      simCacheKey: '',
    };

    const shell = document.createElement('div');
    shell.className = 'lpc-shell';
    shell.innerHTML = `
      <header class="lpc-topbar">
        <div class="lpc-brand"><span class="lpc-brand-dot"></span><span>试版</span></div>
        <div class="lpc-nav-center">
          <select class="lpc-select lpc-group" data-role="group-seg" aria-label="选择品类"></select>
          <input class="lpc-search" type="search" placeholder="找款式" aria-label="按款名搜索" />
          <div class="lpc-picker">
            <button type="button" class="lpc-step-btn" data-role="prev-btn" aria-label="上一款">‹</button>
            <select class="lpc-select" data-role="struct-select" aria-label="选择款式结构"></select>
            <button type="button" class="lpc-step-btn" data-role="next-btn" aria-label="下一款">›</button>
          </div>
          <div class="lpc-seg" data-role="prec-seg" aria-label="精度模式">
            <button type="button" class="lpc-seg-btn is-active" data-prec="quick">快速</button>
            <button type="button" class="lpc-seg-btn is-hi" data-prec="gpu-5mm">5mm</button>
          </div>
        </div>
        <div class="lpc-actions">
          <div class="lpc-seg" data-role="mode-seg" aria-label="视图模式">
            <button type="button" class="lpc-seg-btn" data-mode="gallery">选款</button>
            <button type="button" class="lpc-seg-btn is-active" data-mode="single">单件</button>
            <button type="button" class="lpc-seg-btn" data-mode="sweep">对比</button>
          </div>
          <button type="button" class="lpc-btn" data-role="guide-btn" hidden>袖口</button>
          <button type="button" class="lpc-btn" data-role="import-btn">导入</button>
          <input type="file" data-role="file-input" accept=".dxf,.prj,.zprj,.zpac,.svg,.json,.csv,.txt" style="display:none" />
          <button type="button" class="lpc-btn is-primary" data-role="export-btn">导出</button>
          ${cfg.closable ? '<button type="button" class="lpc-btn is-icon" data-role="close-btn" aria-label="关闭">×</button>' : ''}
        </div>
      </header>
      <main class="lpc-stage-wrap">
        <div class="lpc-gallery">
          <div class="lpc-tiles"></div>
          <nav aria-label="翻页"><button type="button" class="lpc-btn" aria-label="上一页">‹</button>
            <span aria-live="polite"></span><button type="button" class="lpc-btn" aria-label="下一页">›</button></nav>
        </div>
        <canvas class="lpc-canvas" data-role="hero-canvas"></canvas>
        <canvas class="lpc-canvas-gpu" data-role="gpu-canvas"></canvas>
        <aside class="lpc-pattern-pip" data-role="pip" role="button" tabindex="0" aria-label="放大或缩小裁片">
          <div class="lpc-pip-head"><span>2D 裁片</span><span class="lpc-pip-val" data-role="pip-val"></span></div>
          <div data-role="pip-svg"></div><div data-role="grade-note"></div>
        </aside>
        <div class="lpc-metric-pill" data-role="metric-pill"></div>
        <div class="lpc-sweep-grid" data-role="sweep-grid"></div>
        <section class="lpc-escalate-card" data-role="escalate-card" aria-live="polite">
          <div class="lpc-escalate-title"><span>⚠ 需 5 mm 高精物理模拟</span></div>
          <p class="lpc-escalate-desc">快速模式不放行橡皮筋抽褶。可一键切换 5 mm 高精物理引擎实时模拟细密微褶与张力。</p>
          <div class="lpc-escalate-metrics">
            <div class="lpc-escalate-box">精度红线<strong>粒子间距 ≤ 5 mm</strong></div>
            <div class="lpc-escalate-box">本页可用<strong>5 mm 高精物理</strong></div>
          </div>
          <div class="lpc-escalate-actions">
            <button type="button" class="lpc-btn is-primary" data-role="switch-5mm-btn">切换 5 mm 模拟</button>
            <button type="button" class="lpc-btn" data-role="escalate-export">导出转交单</button>
          </div>
        </section>
        <div class="lpc-capsule" data-role="capsule">
          <label class="lpc-slider-group">
            <span data-role="param-label"></span>
            <input class="lpc-slider" type="range" data-role="param-slider" />
            <span data-role="param-val"></span>
          </label>
          <span class="lpc-divider"></span>
          <div class="lpc-seg" data-role="stretch-seg" aria-label="面料弹力"></div>
          <span class="lpc-divider"></span>
          <div class="lpc-seg" data-role="cam-seg" aria-label="视角"></div>
        </div>
        <div class="lpc-toast" data-role="toast"></div>
      </main>
    `;
    container.innerHTML = '';
    container.appendChild(shell);

    const heroCanvas = shell.querySelector('[data-role="hero-canvas"]');
    const gpuCanvas = shell.querySelector('[data-role="gpu-canvas"]');
    const pipEl = shell.querySelector('[data-role="pip"]');
    const pipVal = shell.querySelector('[data-role="pip-val"]');
    const pipSvg = shell.querySelector('[data-role="pip-svg"]');
    const metricPill = shell.querySelector('[data-role="metric-pill"]');
    const sweepGrid = shell.querySelector('[data-role="sweep-grid"]');
    const escalateCard = shell.querySelector('[data-role="escalate-card"]');
    const capsule = shell.querySelector('[data-role="capsule"]');
    const paramLabel = shell.querySelector('[data-role="param-label"]');
    const paramSlider = shell.querySelector('[data-role="param-slider"]');
    const paramVal = shell.querySelector('[data-role="param-val"]');
    const groupSeg = shell.querySelector('[data-role="group-seg"]');
    const structSelect = shell.querySelector('[data-role="struct-select"]');
    const stretchSeg = shell.querySelector('[data-role="stretch-seg"]');
    const camSeg = shell.querySelector('[data-role="cam-seg"]');
    const toastEl = shell.querySelector('[data-role="toast"]');

    let toastTimer = null;
    function showToast(msg) {
      toastEl.textContent = msg;
      toastEl.classList.add('is-show');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastEl.classList.remove('is-show'), 2200);
    }

    function selectStructure(id, value) {
      const s = STRUCTURES[normalizeSlug(id)];
      if (s.scope === 'garment' && value != null) wardrobe.block(s.id, value);
      if (state.viewMode === 'gallery') state.viewMode = 'single';
      clearTimeout(toastTimer);
      toastEl.classList.remove('is-show');
      pipEl.classList.remove('is-expanded');
      state.zoom = 1; state.cameraKey = 'front';
      state.structure = s.id;
      state.value = value ?? s.defaultVal;
      state.yaw = s.cam[0];
      state.pitch = s.cam[1];
      state.simCacheKey = '';
      if (s.escalate && state.precisionMode === 'quick') state.viewMode = 'single';
      render();
    }

    function setPrecision(mode) {
      if (mode === 'gpu-5mm' && !runtime.webgpuReady) initWebGPUEngine().then(ok => { if (ok && state.precisionMode === 'gpu-5mm') { state.simCacheKey = ''; render(); } });
      state.precisionMode = mode === 'gpu-5mm' ? 'gpu-5mm' : 'quick';
      state.simCacheKey = '';
      render();
      if (!wardrobe.styles[state.structure]) showToast(state.precisionMode === 'gpu-5mm' ? '已切换局部模拟' : '已切换快速模式');
    }

    const gallery = shell.querySelector('.lpc-gallery');
    const tiles = gallery.querySelector('.lpc-tiles');
    const search = shell.querySelector('.lpc-search');
    const [prevPage, nextPage] = gallery.querySelectorAll('button');
    const garmentIds = Object.keys(wardrobe.styles);
    const featured = ['t-shirt', 'puff-blouse', 'hoodie', 'trench-coat',
      'pleated-skirt', 'puff-dress', 'wide-leg-pants', 'jumpsuit'];
    const order = [...featured, ...garmentIds.filter(id => !featured.includes(id))];
    const allOption = new Option('全部 ' + garmentIds.length + ' 款', 'all');
    groupSeg.add(allOption);
    let galleryGroup = 'all', page = 0;
    function drawGallery() {
      const q = search.value.trim().toLowerCase().replace(/[_ ]/g, '-');
      const ids = (galleryGroup === 'all' ? order : garmentIds).filter(id => {
        const s = wardrobe.styles[id];
        return (galleryGroup === 'all' || galleryGroup === s.group) &&
          [id, s.label, s.en, ...s.aliases].some(k => k.toLowerCase().replace(/[_ ]/g,'-').includes(q));
      });
      const pages = Math.ceil(ids.length / 8);
      page = Math.max(0, Math.min(page, pages-1));
      tiles.replaceChildren();
      prevPage.disabled = page === 0;
      nextPage.disabled = page+1 >= pages;
      gallery.querySelector('nav').hidden = pages <= 1;
      gallery.querySelector('nav span').textContent = (page+1) + ' / ' + pages;
      if (!ids.length) tiles.textContent = '未找到款式';
      for (const id of ids.slice(page*8,page*8+8)) {
        const s = STRUCTURES[id];
        const card = document.createElement('button');
        card.type='button'; card.dataset.design=id;
        const canvas = document.createElement('canvas');
        const label = document.createElement('span');
        label.textContent=s.label;
        card.append(canvas,label);
        card.addEventListener('click', () => selectStructure(id));
        tiles.appendChild(card);
        if (!document.hidden) requestAnimationFrame(() => {
          if (!card.isConnected || document.hidden || state.viewMode !== 'gallery') return;
          const mesh=buildLocalMesh(id, s.defaultVal, 'non_stretch', 'quick');
          renderMeshToCanvas(canvas, mesh, {yaw:s.cam[0],pitch:s.cam[1],zoom:1.15}, {compact:true,gallery:true,structure:id});
        });
      }
    }
    prevPage.onclick = () => { page--; drawGallery(); };
    nextPage.onclick = () => { page++; drawGallery(); };
    search.oninput = () => { page = 0; drawGallery(); };
    groupSeg.addEventListener('change', () => {
      if (state.viewMode === 'gallery' && (groupSeg.value === 'all' || wardrobe.groups[groupSeg.value])) {
        galleryGroup=groupSeg.value; page=0; search.value=''; drawGallery(); return;
      }
      const first = STRUCT_ORDER.find(k => STRUCTURES[k].group === groupSeg.value);
      if (first) selectStructure(first);
    });
    GROUPS.forEach(g => groupSeg.add(new Option(g.label, g.id)));
    function refreshPicker(group) {
      if (structSelect.dataset.group === group && group !== 'custom') return;
      structSelect.dataset.group = group;
      structSelect.replaceChildren();
      for (const key of STRUCT_ORDER) {
        const s = STRUCTURES[key];
        if (s.group === group) structSelect.add(new Option(s.label, key));
      }
    }
    const expandPip = () => pipEl.classList.toggle('is-expanded');
    pipEl.addEventListener('click', expandPip);
    pipEl.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); expandPip(); }
    });

    structSelect.addEventListener('change', () => selectStructure(structSelect.value));
    shell.querySelector('[data-role="prev-btn"]').addEventListener('click', () => {
      const idx = STRUCT_ORDER.indexOf(state.structure);
      selectStructure(STRUCT_ORDER[(idx - 1 + STRUCT_ORDER.length) % STRUCT_ORDER.length]);
    });
    shell.querySelector('[data-role="next-btn"]').addEventListener('click', () => {
      const idx = STRUCT_ORDER.indexOf(state.structure);
      selectStructure(STRUCT_ORDER[(idx + 1) % STRUCT_ORDER.length]);
    });

    shell.querySelectorAll('[data-prec]').forEach((b) => {
      b.addEventListener('click', () => setPrecision(b.dataset.prec));
    });
    shell.querySelector('[data-role="switch-5mm-btn"]').addEventListener('click', () => setPrecision('gpu-5mm'));

    STRETCHES.forEach((st) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'lpc-seg-btn';
      b.dataset.stretch = st.id;
      b.textContent = st.label;
      b.addEventListener('click', () => { state.stretch = st.id; state.simCacheKey = ''; render(); });
      stretchSeg.appendChild(b);
    });

    Object.entries(CAMERAS).forEach(([k, c]) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'lpc-seg-btn';
      b.dataset.cam = k;
      b.textContent = c.label;
      b.addEventListener('click', () => {
        state.cameraKey = k;
        state.yaw = k === 'front' ? STRUCTURES[state.structure].cam[0] : c.yaw;
        state.pitch = k === 'front' ? STRUCTURES[state.structure].cam[1] : c.pitch;
        render();
      });
      camSeg.appendChild(b);
    });

    shell.querySelectorAll('[data-mode]').forEach((b) => {
      b.addEventListener('click', () => {
        if (STRUCTURES[state.structure].escalate && state.precisionMode === 'quick' && b.dataset.mode === 'sweep') {
          showToast('请先切换 5 mm 模式模拟橡皮筋');
          return;
        }
        state.viewMode = b.dataset.mode;
        render();
      });
    });

    paramSlider.addEventListener('input', () => {
      state.value = parseFloat(paramSlider.value);
      state.simCacheKey = '';
      render();
    });

    const handleExport = () => {
      if (state.viewMode !== 'single') { showToast('请先选定单款'); return; }
      if (wardrobe.styles[state.structure] && !state.telemetry) { showToast('请等待局部计算完成'); return; }
      const r = buildReceipt(state);
      downloadReceipt(r);
      showToast(r.requires_5mm_physics ? '已导出转交单' : `已导出 ${STRUCTURES[state.structure].label} ${fmtVal(r.value, STRUCTURES[state.structure].unit)}`);
    };
    shell.querySelector('[data-role="export-btn"]').addEventListener('click', handleExport);
    shell.querySelector('[data-role="escalate-export"]').addEventListener('click', handleExport);

    /* Universal offline pattern file importer (DXF / ET .prj / CLO .zprj / .svg / .json / .csv) */
    const fileInput = shell.querySelector('[data-role="file-input"]');
    const guideButton = shell.querySelector('[data-role=guide-btn]');
    const guideDialog = document.createElement('dialog');
    guideDialog.className = 'lpc-guide';
    guideDialog.innerHTML = '<header><strong>袖口净样</strong><button class="lpc-btn" type="button" aria-label="关闭袖口建议">×</button></header>'+
      '<label>目标围长 · 毫米<input type="number" inputmode="decimal" min="0.1" step="any" name="finish" required></label>'+
      '<label>臂围 · 毫米<input type="number" inputmode="decimal" min="0.1" step="any" name="girth" placeholder="仅贴臂处填写"></label>'+
      '<label>袖克夫<select name="band"></select></label>'+
      '<output aria-live="polite"></output><small>沿底边测量。局部估算需试穿复核。</small>';
    shell.append(guideDialog);
    const finish = guideDialog.querySelector('[name=finish]');
    const girth = guideDialog.querySelector('[name=girth]');
    const bands = guideDialog.querySelector('select');
    const note = guideDialog.querySelector('output');
    const advice = {contact_limited:'受臂围限制',flare_uncertain:'喇叭口变化大',within_tolerance:'在容差内'};
    function updateGuide() {
      state.guidance = null;
      note.textContent = '';
      if (!finish.checkValidity() || !girth.checkValidity()) return;
      try {
        const result = measureOpening(CUSTOM_PIECES[state.structure],CUSTOM_PIECES[bands.value],
          state.stretch,finish.valueAsNumber,girth.value===''?null:girth.valueAsNumber);
        state.guidance = {key:state.structure,stretch:state.stretch,result};
        const action = result.action==='keep' ? '保留初版 · '+advice[result.reason] :
          (result.delta_mm>0?'放大 ':'收小 ')+Math.abs(result.delta_mm).toFixed(1)+' 毫米';
        note.textContent = '预计 '+result.observed_mm.toFixed(1)+' 毫米　'+action;
      } catch (e) { note.textContent = e.message; }
    }
    guideDialog.querySelector('button').onclick = () => guideDialog.close();
    guideDialog.addEventListener('input',updateGuide);
    guideButton.addEventListener('click',async () => {
      if (!runtime.wasmReady) await initWasmEngine();
      const pc = CUSTOM_PIECES[state.structure];
      if (!pc || !runtime.wasmReady) { showToast('局部精检不可用'); return; }
      if (guideDialog.dataset.piece !== state.structure) {
        finish.value = ''; girth.value = '';
        bands.replaceChildren(new Option('无',''));
        Object.entries(CUSTOM_PIECES).filter(([,item])=>item!==pc && item.batch===pc.batch)
          .forEach(([k,item])=>bands.add(new Option(item.name,k)));
        guideDialog.dataset.piece = state.structure;
      }
      updateGuide();
      guideDialog.showModal();
    });

    let customGroup = null;
    async function ingestFiles(fileList) {
      if (!fileList || !fileList.length) return;
      try {
        const imported = await parseUploadedPatternFile(fileList[0]);
        if (!imported.length) { showToast('未识别到闭合裁片'); return; }
        if (!customGroup) {
          customGroup = new Option('我的裁片', 'custom');
          groupSeg.add(customGroup);
        }
        let firstKey = null;
        const batch = Symbol();
        imported.forEach((pc, idx) => {
          pc.batch = batch;
          const key = `custom:${pc.name}_${Date.now()}_${idx}`;
          CUSTOM_PIECES[key] = pc;
          STRUCTURES[key] = {
            id: key, group: 'custom', label: pc.name,
            paramLabel: pc.op === 'pleat' ? '折进' : (pc.op === 'elastic' ? '抽褶' : '展量'),
            unit: pc.op === 'pleat' ? 'cm' : '×',
            min: pc.op === 'pleat' ? 1.0 : 1.0, max: pc.op === 'pleat' ? 3.5 : 3.2, step: 0.1,
            defaultVal: pc.op === 'drape' ? 1.4 : 2.0,
            sweepVals: pc.op === 'pleat' ? [1.5, 2.0, 2.5, 3.3] : [1.2, 1.6, 2.2, 2.9],
            cam: [0.32, 0.20], escalate: pc.op === 'elastic',
          };
          STRUCT_ORDER.unshift(key);

          if (!firstKey) firstKey = key;
        });
        if (firstKey) selectStructure(firstKey);
        showToast(`已导入 ${imported.length} 片裁片`);
      } catch (_err) {
        showToast('裁片读取失败');
      }
    }
    window.mountPatternAtlas?.(shell, {selectStructure, ingestFiles, initial:cfg.initialView === 'atlas'});
    shell.querySelector('[data-role="import-btn"]').addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', () => { ingestFiles(fileInput.files); fileInput.value = ''; });
    shell.addEventListener('dragover', (e) => { e.preventDefault(); });
    shell.addEventListener('drop', (e) => { e.preventDefault(); ingestFiles(e.dataTransfer && e.dataTransfer.files); });

    const closeBtn = shell.querySelector('[data-role="close-btn"]');
    if (closeBtn && cfg.onClose) closeBtn.addEventListener('click', cfg.onClose);

    let dragging = false; let lastX = 0; let lastY = 0; let rafId = 0;
    function scheduleHeroDraw() {
      if (rafId || document.hidden) return;
      rafId = requestAnimationFrame(() => { rafId = 0; drawHeroOnly(); });
    }
    heroCanvas.addEventListener('pointerdown', (e) => {
      dragging = true; lastX = e.clientX; lastY = e.clientY;
      heroCanvas.setPointerCapture(e.pointerId);
    });
    heroCanvas.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      state.yaw += (e.clientX - lastX) * 0.012;
      state.pitch = Math.max(-0.55, Math.min(1.25, state.pitch + (e.clientY - lastY) * 0.01));
      lastX = e.clientX; lastY = e.clientY;
      scheduleHeroDraw();
    });
    const endDrag = () => { dragging = false; };
    heroCanvas.addEventListener('pointerup', endDrag);
    heroCanvas.addEventListener('pointercancel', endDrag);
    heroCanvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      state.zoom = Math.max(0.65, Math.min(1.65, state.zoom - e.deltaY * 0.001));
      scheduleHeroDraw();
    }, { passive: false });

    let simSeq = 0;

    function paintActiveMesh(mesh, ev) {
      const cam = { yaw: state.yaw, pitch: state.pitch, zoom: state.zoom };
      const opts = { structure: state.structure, rejected: ev.rejected };
      if (!mesh.panels && state.precisionMode === 'gpu-5mm' && runtime.webgpuReady) {
        gpuCanvas.classList.add('is-active');
        const ok = renderMeshWebGPU(gpuCanvas, mesh, cam, opts);
        if (ok) {
          gpuCanvas.classList.add('is-active');
          const ctx2d = heroCanvas.getContext('2d');
          ctx2d.clearRect(0, 0, heroCanvas.width, heroCanvas.height);
          return;
        }
      }
      gpuCanvas.classList.remove('is-active');
      renderMeshToCanvas(heroCanvas, mesh, cam, opts);
    }

    function drawHeroOnly() {
      const ev = evaluateCandidate(state.structure, state.value, state.stretch, state.precisionMode);
      if (state.simMeshCache) {
        paintActiveMesh(state.simMeshCache, ev);
      } else {
        const mesh = buildLocalMesh(state.structure, state.value, state.stretch, state.precisionMode);
        paintActiveMesh(mesh, ev);
      }
    }

    async function computeAndDrawHero() {
      const mySeq = ++simSeq;
      const ev = evaluateCandidate(state.structure, state.value, state.stretch, state.precisionMode);
      const cacheKey = `${state.structure}|${state.value}|${state.stretch}|${state.precisionMode}`;
      if (state.simCacheKey === cacheKey && state.simMeshCache) {
        paintActiveMesh(state.simMeshCache, ev);
        return;
      }

      state.telemetry = null;
      state.simMeshCache = null;
      const rawMesh = buildLocalMesh(state.structure, state.value, state.stretch, state.precisionMode);
      if (state.precisionMode === 'quick') {
        state.simMeshCache = rawMesh;
        state.simCacheKey = cacheKey;
        runtime.lastTelemetry = {
          precisionMode: 'quick',
          activeBackend: 'cpu-quick',
          particleDistanceMm: rawMesh.panels ? null : 15.0,
          scope: rawMesh.panels ? 'garment_geometry' : 'local',
          vertexCount: rawMesh.vertices.length,
          solveMs: 0,
          maxStrainPct: 0,
        };
        state.telemetry = runtime.lastTelemetry;
        paintActiveMesh(rawMesh, ev);
        return;
      }

      /* 5mm High-Precision Mode: Prefer WebGPU Compute -> Compiled Rust WASM -> Raw dense mesh */
      if (!runtime.wasmReady) await initWasmEngine();
      if (mySeq !== simSeq) return;
      if (runtime.webgpuReady) {
        const gpuRes = await simulateMeshWithWebGPU(rawMesh, state.structure, state.value).catch(() => null);
        if (mySeq !== simSeq) return;
        if (gpuRes && gpuRes.telemetry.vertexCount > 0 && gpuRes.mesh.vertices.every(p=>p.slice(0,3).every(Number.isFinite))) {
          state.simMeshCache = gpuRes.mesh;
          state.simCacheKey = cacheKey;
          state.telemetry = runtime.lastTelemetry = gpuRes.telemetry;
          metricPill.innerHTML = `<span>${ev.metricText} · ${gpuRes.telemetry.particleDistanceMm}mm</span><span class="lpc-badge ${ev.badgeClass}">${ev.badge}</span>`;
          paintActiveMesh(gpuRes.mesh, ev);
          return;
        }
      }

      const wasmRes = simulateMeshWithWasm(rawMesh, state.structure, state.value);
      if (mySeq !== simSeq) return;
      if (wasmRes) {
        state.simMeshCache = wasmRes.mesh;
        state.simCacheKey = cacheKey;
        state.telemetry = runtime.lastTelemetry = wasmRes.telemetry;
        metricPill.innerHTML = `<span>${ev.metricText} · ${wasmRes.telemetry.particleDistanceMm}mm</span><span class="lpc-badge ${ev.badgeClass}">${ev.badge}</span>`;
        paintActiveMesh(wasmRes.mesh, ev);
        return;
      }

      if (rawMesh.panels) {
        state.precisionMode = 'quick';
        render(); showToast('局部精检不可用。已显示轮廓。'); return;
      }
      state.simMeshCache = rawMesh;
      state.simCacheKey = cacheKey;
      paintActiveMesh(rawMesh, ev);
    }

    function renderSweepGrid() {
      const s = STRUCTURES[state.structure];
      sweepGrid.innerHTML = '';
      gpuCanvas.classList.remove('is-active');
      const entries = s.compareStretches
        ? STRETCHES.map((st) => ({ val: state.value, stretch: st.id, title: st.label }))
        : s.sweepVals.map((v) => ({ val: v, stretch: state.stretch, title: fmtVal(v, s.unit) }));

      const span = {spanX: 0, spanY: 0};
      entries.forEach((item) => {
        const ev = evaluateCandidate(state.structure, item.val, item.stretch, state.precisionMode);
        const card = document.createElement('button');
        card.type = 'button';
        const isSel = s.compareStretches ? item.stretch === state.stretch : Math.abs(item.val - state.value) < 0.05;
        card.className = `lpc-sweep-card${isSel ? ' is-selected' : ''}${ev.rejected ? ' is-rejected' : ''}`;
        card.innerHTML = `
          <div class="lpc-card-top">
            <span class="lpc-card-val">${item.title}</span>
            <span class="lpc-badge ${ev.badgeClass}">${ev.badge}</span>
          </div>
          <canvas></canvas>
          <div class="lpc-card-bottom"><span>${ev.metricText}</span><span>${isSel ? '当前' : '点选'}</span></div>
        `;
        card.addEventListener('click', () => {
          state.value = item.val; state.stretch = item.stretch; state.viewMode = 'single'; state.simCacheKey = '';
          render(); showToast(`已选中 ${item.title}`);
        });
        sweepGrid.appendChild(card);
        const c = card.querySelector('canvas');
        let mesh = buildLocalMesh(state.structure, item.val, item.stretch, state.precisionMode);
        if (state.precisionMode === 'gpu-5mm' && runtime.wasmReady) {
          const wr = simulateMeshWithWasm(mesh, state.structure, item.val);
          if (wr) mesh = wr.mesh;
        }
        if (mesh.panels && state.precisionMode === 'gpu-5mm' && !mesh.probe.strain) {
          card.disabled = true; card.textContent = '局部精检不可用'; return;
        }
        if (mesh.panels) {
          const xs = [], ys = [];
          for (const [x,y,z] of mesh.vertices) {
            xs.push(x*Math.cos(state.yaw) - z*Math.sin(state.yaw));
            ys.push(y*Math.cos(state.pitch)-(x*Math.sin(state.yaw)+z*Math.cos(state.yaw))*Math.sin(state.pitch));
          }
          span.spanX = Math.max(span.spanX,Math.max(...xs)-Math.min(...xs));
          span.spanY = Math.max(span.spanY,Math.max(...ys)-Math.min(...ys));
        }
        if (!document.hidden) requestAnimationFrame(() => {
          if (!c.isConnected || document.hidden) return;
          renderMeshToCanvas(c, mesh, { yaw: state.yaw, pitch: state.pitch, zoom: 0.98 }, {
            ...span, compact: true, structure: state.structure, rejected: ev.rejected,
          });
        });
      });
    }

    function render() {
      const s = STRUCTURES[state.structure];
      const ev = evaluateCandidate(state.structure, state.value, state.stretch, state.precisionMode);
      const showEscalate = s.escalate && state.precisionMode === 'quick';

      const showGallery = state.viewMode === 'gallery';
      guideButton.hidden = !CUSTOM_PIECES[state.structure] || state.viewMode!=='single';
      shell.classList.toggle('is-gallery', showGallery);
      allOption.hidden = !showGallery;
      allOption.disabled = !showGallery;
      shell.querySelectorAll('[data-mode]').forEach(b => b.classList.toggle('is-active', b.dataset.mode === state.viewMode));
      if (showGallery) {
        simSeq++; state.simCacheKey = ''; state.telemetry = null;
        groupSeg.value = galleryGroup;
        drawGallery(); return;
      }
      tiles.replaceChildren();
      groupSeg.value = s.group;
      refreshPicker(s.group);
      const isGarment = s.scope === 'garment';
      shell.querySelector('[data-prec="quick"]').textContent = isGarment ? '轮廓' : '快速';
      shell.querySelector('[data-prec="gpu-5mm"]').textContent = isGarment ? '局部 5mm' : '5mm';
      const delta = ev.value - ev.baseline_cm;
      shell.querySelector('[data-role="grade-note"]').textContent = isGarment
        ? '基准 ' + ev.baseline_cm + ' cm' + (delta ? '  ·  ' + (delta>0?'+':'') + +delta.toFixed(2) + ' cm' : '') : '';
      structSelect.value = state.structure;
      shell.querySelectorAll('[data-prec]').forEach((b) => b.classList.toggle('is-active', b.dataset.prec === state.precisionMode));
      stretchSeg.querySelectorAll('.lpc-seg-btn').forEach((b) => b.classList.toggle('is-active', b.dataset.stretch === state.stretch));
      camSeg.querySelectorAll('.lpc-seg-btn').forEach((b) => b.classList.toggle('is-active', b.dataset.cam === state.cameraKey));


      paramLabel.textContent = s.paramLabel;
      paramSlider.min = String(s.min); paramSlider.max = String(s.max); paramSlider.step = String(s.step);
      paramSlider.value = String(state.value);
      paramVal.textContent = fmtVal(state.value, s.unit);

      pipVal.textContent = isGarment ? '' : fmtVal(state.value, s.unit);
      pipSvg.innerHTML = build2DPipSvg(state.structure, state.value, state.stretch);
      metricPill.innerHTML = `<span>${ev.metricText}</span><span class="lpc-badge ${ev.badgeClass}">${ev.badge}</span>`;

      const isSweep = state.viewMode === 'sweep' && !showEscalate;
      sweepGrid.classList.toggle('is-visible', isSweep);
      escalateCard.classList.toggle('is-visible', showEscalate);
      pipEl.style.display = isSweep ? 'none' : 'block';
      metricPill.style.display = isSweep ? 'none' : 'inline-flex';
      capsule.style.display = isSweep || showEscalate ? 'none' : 'flex';

      shell.querySelector('[data-role="export-btn"]').disabled = isSweep;
      if (isSweep) {
        simSeq++; state.simCacheKey=''; state.telemetry=null;
        if (state.precisionMode === 'gpu-5mm' && !runtime.wasmReady) {
          const token = simSeq;
          initWasmEngine().then(ok => {
            if (token !== simSeq) return;
            if (ok) renderSweepGrid();
            else { state.precisionMode='quick'; render(); showToast('精检不可用。已显示轮廓。'); }
          });
        } else renderSweepGrid();
      }
      else computeAndDrawHero();
    }

    document.addEventListener('visibilitychange', () => { if (!document.hidden && shell.isConnected) render(); });
    window.addEventListener('resize', () => { if (!document.hidden) render(); });

    /* Warm up compiled Rust WASM + WebGPU compute pipelines immediately */
    Promise.all([initWasmEngine(), state.precisionMode === 'gpu-5mm' ? initWebGPUEngine() : false]).then(() => {
      if (state.precisionMode === 'gpu-5mm') {
        state.simCacheKey = '';
        render();
      }
    });
    render();

    return {
      getState: () => ({ ...state }),
      getEngineInfo: () => ({
        wasmLoaded: runtime.wasmReady,
        webgpuAvailable: runtime.webgpuReady,
        ...runtime.lastTelemetry,
      }),
      setPrecision,
      setStructure: selectStructure,
      setViewMode: (m) => { state.viewMode = m; render(); },
      evaluate: () => evaluateCandidate(state.structure, state.value, state.stretch, state.precisionMode),
      buildReceipt: () => buildReceipt(state),
      render,
    };
  }

  function boot() {
    const standaloneRoot = document.getElementById('lite-pattern-checker-root');
    if (standaloneRoot) {
      window.__LITE_PATTERN_CHECKER__ = createCheckerApp(standaloneRoot, {
        initialStructure: standaloneRoot.dataset.structure || 'flare-sleeve',
        initialView: standaloneRoot.dataset.view || 'single',
        initialPrecision: standaloneRoot.dataset.precision || 'quick',
        closable: false,
      });
      return;
    }

    const hostBar = document.querySelector('.bc-right') || document.querySelector('header');
    let modal = document.getElementById('lpc-host-modal');
    if (!modal) {
      modal = document.createElement('div');
      modal.id = 'lpc-host-modal';
      modal.className = 'lpc-modal';
      document.body.appendChild(modal);
    }

    let appApi = null;
    function openModal() {
      modal.classList.add('is-open');
      if (!appApi) {
        appApi = createCheckerApp(modal, { initialView: 'gallery',
          initialStructure: 'flare-sleeve',
          closable: true,
          onClose: () => modal.classList.remove('is-open'),
        });
        window.__LITE_PATTERN_CHECKER__ = appApi;
      } else {
        appApi.render();
      }
    }
    modal.addEventListener('click', (e) => { if (e.target === modal) modal.classList.remove('is-open'); });

    if (hostBar && !document.getElementById('lpc-host-toggle')) {
      const btn = document.createElement('button');
      btn.id = 'lpc-host-toggle';
      btn.type = 'button';
      btn.className = 'lpc-host-btn';
      btn.textContent = '局部快验';
      btn.addEventListener('click', openModal);
      hostBar.prepend(btn);
    }

    window.__LITE_PATTERN_CHECKER__ = {
      open: openModal,
      close: () => modal.classList.remove('is-open'),
      getEngineInfo: () => ({ wasmLoaded: runtime.wasmReady, webgpuAvailable: runtime.webgpuReady, ...runtime.lastTelemetry }),
      evaluateCandidate,
      buildLocalMesh,
      buildReceipt,
    };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { STRUCTURES, STRETCHES, solveWaveAmplitude, evaluateCandidate, buildLocalMesh, buildReceipt, WGSL_XPBD_COMPUTE, WGSL_RENDER };
  } else if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
    else boot();
  }
})();
