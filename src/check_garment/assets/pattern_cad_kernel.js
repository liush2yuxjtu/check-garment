/* ============================================================================
 * Real 1:1 Millimeter Architectural 2D Pattern CAD Kernel — ALL 22 Families
 * Covers ALL 44 Chapters of 《世界经典服装设计与纸样》 (Vol 1-4):
 *   - 16-point Gauss-Legendre cubic Bezier arc-length quadrature (exact mm)
 *   - Exact 2D rigid-body rotation matrices around BP (6 selectable dart targets!)
 *   - Exact outward miter seam-allowance polygon offset (+10mm toggleable)
 *   - Multi-layer architectural drafting plates:
 *       * Construction grid & datum lines (BL/WL/HL/CF/CB/crease/roll line)
 *       * Original sloper ghost comparison overlay (live morph diff)
 *       * Internal darts, slash rays, buttons, yokes, slits, notches, grainlines
 *       * 90-degree orthogonality squares & live engineering dimension arrows
 *       * Per-edge hover inspection metadata (segment name + exact mm/cm length)
 *   - Direct 1:1 mm Multi-Layer SVG export & Industrial ASTM R12 ASCII DXF export
 * ========================================================================== */
(function (global) {
  'use strict';

  const GL_T = [
    -0.9894009349916499, -0.9445750230732326, -0.8656312023878318, -0.7554044083550030,
    -0.6178762444026438, -0.4580167776572274, -0.2816035507792589, -0.0950125098376374,
     0.0950125098376374,  0.2816035507792589,  0.4580167776572274,  0.6178762444026438,
     0.7554044083550030,  0.8656312023878318,  0.9445750230732326,  0.9894009349916499,
  ];
  const GL_W = [
    0.0271524594117541, 0.0622535239386479, 0.0951585116824928, 0.1246289712555339,
    0.1495959888165767, 0.1691565193950025, 0.1826034150449236, 0.1894506104550685,
    0.1894506104550685, 0.1826034150449236, 0.1691565193950025, 0.1495959888165767,
    0.1246289712555339, 0.0951585116824928, 0.0622535239386479, 0.0271524594117541,
  ];

  function dist(a, b) { return Math.hypot(b[0] - a[0], b[1] - a[1]); }
  function deg2rad(d) { return (d * Math.PI) / 180; }
  function rad2deg(r) { return (r * 180) / Math.PI; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function lerpPt(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }
  function escXml(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function rotateAround(pt, origin, rad) {
    const dx = pt[0] - origin[0], dy = pt[1] - origin[1];
    const c = Math.cos(rad), s = Math.sin(rad);
    return [origin[0] + dx * c - dy * s, origin[1] + dx * s + dy * c];
  }

  function cubicAt(p0, p1, p2, p3, t) {
    const mt = 1 - t, mt2 = mt * mt, t2 = t * t;
    return [
      mt2 * mt * p0[0] + 3 * mt2 * t * p1[0] + 3 * mt * t2 * p2[0] + t2 * t * p3[0],
      mt2 * mt * p0[1] + 3 * mt2 * t * p1[1] + 3 * mt * t2 * p2[1] + t2 * t * p3[1],
    ];
  }

  function cubicDeriv(p0, p1, p2, p3, t) {
    const mt = 1 - t;
    return [
      3 * mt * mt * (p1[0] - p0[0]) + 6 * mt * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]),
      3 * mt * mt * (p1[1] - p0[1]) + 6 * mt * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1]),
    ];
  }

  function cubicLength(p0, p1, p2, p3) {
    let sum = 0;
    for (let i = 0; i < 16; i++) {
      const t = 0.5 * (GL_T[i] + 1);
      const d = cubicDeriv(p0, p1, p2, p3, t);
      sum += GL_W[i] * Math.hypot(d[0], d[1]);
    }
    return 0.5 * sum;
  }

  function segLen(s) { return s.type === 'C' ? cubicLength(s.p0, s.p1, s.p2, s.p3) : dist(s.p0, s.p1); }

  function segPointAt(s, t) {
    return s.type === 'C' ? cubicAt(s.p0, s.p1, s.p2, s.p3, t) : lerpPt(s.p0, s.p1, t);
  }

  function segTangentAt(s, t) {
    if (s.type === 'C') return cubicDeriv(s.p0, s.p1, s.p2, s.p3, t);
    return [s.p1[0] - s.p0[0], s.p1[1] - s.p0[1]];
  }

  function sampleCubic(p0, p1, p2, p3, steps) {
    const pts = [];
    for (let i = 0; i <= steps; i++) pts.push(cubicAt(p0, p1, p2, p3, i / steps));
    return pts;
  }

  function angleBetweenDeg(v1, v2) {
    const m1 = Math.hypot(v1[0], v1[1]), m2 = Math.hypot(v2[0], v2[1]);
    if (m1 < 1e-9 || m2 < 1e-9) return 0;
    return rad2deg(Math.acos(clamp((v1[0] * v2[0] + v1[1] * v2[1]) / (m1 * m2), -1, 1)));
  }

  function segsIntersect(a, b, c, d) {
    function orient(p, q, r) { return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); }
    const o1 = orient(a, b, c), o2 = orient(a, b, d), o3 = orient(c, d, a), o4 = orient(c, d, b);
    return (o1 * o2 < -1e-6) && (o3 * o4 < -1e-6);
  }

  function countSelfIntersections(poly) {
    let n = poly.length;
    if (n < 4) return 0;
    if (dist(poly[0], poly[n - 1]) < 1e-4) n--;
    let hits = 0;
    for (let i = 0; i < n; i++) {
      const a = poly[i], b = poly[(i + 1) % n];
      for (let j = i + 2; j < n; j++) {
        if (i === 0 && j === n - 1) continue;
        if (segsIntersect(a, b, poly[j], poly[(j + 1) % n])) hits++;
      }
    }
    return hits;
  }

  function polyFromSegments(segments, curveSteps) {
    const st = curveSteps || 18;
    const pts = [];
    for (const seg of segments) {
      const arr = seg.type === 'C' ? sampleCubic(seg.p0, seg.p1, seg.p2, seg.p3, st) : [seg.p0, seg.p1];
      for (let i = (pts.length ? 1 : 0); i < arr.length; i++) pts.push(arr[i]);
    }
    return pts;
  }

  function signedArea(poly) {
    let a = 0;
    const n = poly.length;
    for (let i = 0; i < n; i++) {
      const p = poly[i], q = poly[(i + 1) % n];
      a += p[0] * q[1] - q[0] * p[1];
    }
    return a * 0.5;
  }

  function offsetPolygonOutward(rawPoly, offsetMm) {
    const pts = [];
    for (const p of rawPoly) {
      if (!pts.length || dist(pts[pts.length - 1], p) > 0.2) pts.push(p);
    }
    if (pts.length > 2 && dist(pts[0], pts[pts.length - 1]) < 0.2) pts.pop();
    const n = pts.length;
    if (n < 3 || offsetMm <= 0) return pts;
    // In SVG (y down), clockwise visual polygon has signedArea > 0; outward normal for CW edge (dx,dy) is (dy,-dx)
    const dir = signedArea(pts) >= 0 ? 1 : -1;
    const out = [];
    for (let i = 0; i < n; i++) {
      const prev = pts[(i - 1 + n) % n], cur = pts[i], next = pts[(i + 1) % n];
      const e1 = [cur[0] - prev[0], cur[1] - prev[1]];
      const e2 = [next[0] - cur[0], next[1] - cur[1]];
      const l1 = Math.hypot(e1[0], e1[1]) || 1, l2 = Math.hypot(e2[0], e2[1]) || 1;
      const n1 = [(dir * e1[1]) / l1, (-dir * e1[0]) / l1];
      const n2 = [(dir * e2[1]) / l2, (-dir * e2[0]) / l2];
      let bx = n1[0] + n2[0], by = n1[1] + n2[1];
      const bl = Math.hypot(bx, by);
      if (bl < 1e-4) {
        out.push([cur[0] + n1[0] * offsetMm, cur[1] + n1[1] * offsetMm]);
      } else {
        bx /= bl; by /= bl;
        const cosHalf = clamp(bx * n1[0] + by * n1[1], 0.42, 1.0);
        const miter = Math.min(offsetMm / cosHalf, offsetMm * 1.9);
        out.push([cur[0] + bx * miter, cur[1] + by * miter]);
      }
    }
    return out;
  }

  function polyToClosedD(pts) {
    if (!pts.length) return '';
    const f = n => n.toFixed(2);
    let d = `M ${f(pts[0][0])} ${f(pts[0][1])}`;
    for (let i = 1; i < pts.length; i++) d += ` L ${f(pts[i][0])} ${f(pts[i][1])}`;
    return d + ' Z';
  }

  function pathDFromSegments(segments, close) {
    if (!segments.length) return '';
    const f = n => n.toFixed(2);
    let d = `M ${f(segments[0].p0[0])} ${f(segments[0].p0[1])}`;
    for (const s of segments) {
      if (s.type === 'C') d += ` C ${f(s.p1[0])} ${f(s.p1[1])}, ${f(s.p2[0])} ${f(s.p2[1])}, ${f(s.p3[0])} ${f(s.p3[1])}`;
      else d += ` L ${f(s.p1[0])} ${f(s.p1[1])}`;
    }
    return close ? d + ' Z' : d;
  }

  function computePolyBBox(poly) {
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const pt of poly) {
      if (pt[0] < minX) minX = pt[0];
      if (pt[0] > maxX) maxX = pt[0];
      if (pt[1] < minY) minY = pt[1];
      if (pt[1] > maxY) maxY = pt[1];
    }
    return { minX, maxX, minY, maxY, cx: (minX + maxX) / 2, cy: (minY + maxY) / 2, w: maxX - minX, h: maxY - minY };
  }

  function evaluateContourDRC(segments, axisChecks) {
    const start = segments[0].p0;
    const endSeg = segments[segments.length - 1];
    const end = endSeg.type === 'C' ? endSeg.p3 : endSeg.p1;
    const closureErrMm = dist(start, end);
    const poly = polyFromSegments(segments, 18);
    const selfX = countSelfIntersections(poly);
    let maxOrthoErrDeg = 0;
    for (const chk of (axisChecks || [])) {
      const ang = angleBetweenDeg(chk.tan, chk.axis);
      maxOrthoErrDeg = Math.max(maxOrthoErrDeg, Math.abs(90 - ang));
    }
    return {
      closureErrMm: Number(closureErrMm.toFixed(4)),
      maxOrthoErrDeg: Number(maxOrthoErrDeg.toFixed(3)),
      selfIntersections: selfX,
      perimeterMm: Number(segments.reduce((a, s) => a + segLen(s), 0).toFixed(2)),
      pass: closureErrMm <= 0.1 && maxOrthoErrDeg <= 0.5 && selfX === 0,
      poly,
      bbox: computePolyBBox(poly),
    };
  }

  function makeNotchOnSeg(seg, t, inwardSign, count, label) {
    const pt = segPointAt(seg, t);
    const tan = segTangentAt(seg, t);
    const tl = Math.hypot(tan[0], tan[1]) || 1;
    const tx = tan[0] / tl, ty = tan[1] / tl;
    const nx = (-ty) * (inwardSign || 1), ny = tx * (inwardSign || 1);
    const ticks = [];
    const c = count || 1;
    const offsets = c === 2 ? [-4.5, 4.5] : [0];
    for (const off of offsets) {
      const base = [pt[0] + tx * off, pt[1] + ty * off];
      ticks.push({ p0: base, p1: [base[0] + nx * 7.5, base[1] + ny * 7.5], label: label || '' });
    }
    return ticks;
  }

  function makeGrainline(cx, yTop, yBot, angleDeg, label) {
    const ang = deg2rad(angleDeg || 0);
    const mid = [cx, (yTop + yBot) / 2];
    const half = Math.max(35, (yBot - yTop) / 2);
    const p0 = rotateAround([cx, mid[1] - half], mid, ang);
    const p1 = rotateAround([cx, mid[1] + half], mid, ang);
    return { p0, p1, label: label || (angleDeg ? `${angleDeg}°斜纱` : '直纱') };
  }

  function defaultBody(userBody) {
    const b = userBody || {};
    return {
      height: clamp(Number(b.height ?? 160), 145, 185),
      bust: clamp(Number(b.bust ?? 84), 72, 116),
      waist: clamp(Number(b.waist ?? 68), 54, 104),
      hip: clamp(Number(b.hip ?? 90), 78, 122),
      backLen: clamp(Number(b.backLen ?? 38), 33, 45),
    };
  }

  // ==================== SHARED BODICE FOUNDATION ====================
  function makeBodiceGeometry(body, opts) {
    const o = opts || {};
    const B = body.bust * 10, BL = body.backLen * 10;
    const easeMm = (o.bustEase ?? 8) * 10;
    const ahDropMm = (o.ahDrop ?? 0) * 10;
    const shLiftMm = (o.shLift ?? 0) * 10;
    const shTrimMm = (o.shTrim ?? 0) * 10;
    const neckDropExtra = (o.neckDropExtra ?? 0) * 10;
    const frontLenExtra = (o.frontLenExtra ?? 0);
    const backLenExtra = (o.backLenExtra ?? 0);
    const placketMm = (o.placket ?? 0) * 10;
    const hemExtMm = (o.hemExt ?? 0) * 10;

    const backW = B / 4 + easeMm * 0.22;
    const frontW = B / 4 + easeMm * 0.28 + placketMm;
    const ahDepth = B / 6 + 70 + ahDropMm;
    const bNeckW = B / 12 + 2;
    const bNeckD = bNeckW / 3;
    const fNeckW = bNeckW - 2;
    const fNeckD = bNeckW + 5 + neckDropExtra;
    const shDropB = Math.max(8, 22 - shLiftMm);
    const shDropF = Math.max(10, 26 - shLiftMm);
    const bShX = Math.max(bNeckW + 55, Math.min(backW - 22, B / 10 + 96) - shTrimMm);

    const bBL = BL + backLenExtra + hemExtMm;
    const bCB_top = [0, bNeckD], bSNP = [bNeckW, 0], bSP = [bShX, shDropB];
    const bAH_bot = [backW, ahDepth], bWL_side = [backW - 10, bBL], bCB_bot = [0, bBL];
    const bNeckC1 = [bNeckW * 0.45, bNeckD], bNeckC2 = [bNeckW * 0.92, bNeckD * 0.42];
    const bAH_c1 = [bShX - 18, ahDepth * 0.56], bAH_c2 = [backW - 36, ahDepth];

    const backSegs = [
      { id: 'b_neck', name: '后领窝弧 Back Neck', step: 2, type: 'C', p0: bCB_top, p1: bNeckC1, p2: bNeckC2, p3: bSNP },
      { id: 'b_sh',   name: '后肩线 Back Shoulder', step: 2, type: 'L', p0: bSNP, p1: bSP },
      { id: 'b_ah',   name: '后袖窿弧 Back Armhole', step: 3, type: 'C', p0: bSP, p1: bAH_c1, p2: bAH_c2, p3: bAH_bot },
      { id: 'b_side', name: '后侧缝 Back Side', step: 3, type: 'L', p0: bAH_bot, p1: bWL_side },
      { id: 'b_wl',   name: '后底摆 Back Hem', step: 1, type: 'L', p0: bWL_side, p1: bCB_bot },
      { id: 'b_cb',   name: '后中线 CB', step: 1, type: 'L', p0: bCB_bot, p1: bCB_top },
    ];

    const backShLen = dist(bSNP, bSP);
    const dxOff = backW + 78;
    const cfX = dxOff + frontW;
    const fBL = BL + frontLenExtra + hemExtMm;
    const fCB_top = [cfX, fNeckD];
    const fSNP = [cfX - placketMm - fNeckW, 0];
    const fShDx = Math.sqrt(Math.max(100, backShLen * backShLen - shDropF * shDropF));
    const fSP = [fSNP[0] - fShDx, shDropF];
    const fAH_bot = [dxOff, ahDepth];
    const fWL_side = [dxOff + 10, fBL];
    const fCF_bot = [cfX, fBL];
    const fNeckC1 = [cfX - (cfX - fSNP[0]) * 0.52, fNeckD];
    const fNeckC2 = [fSNP[0], fNeckD * 0.45];
    const fAH_c1 = [fSP[0] + 16, ahDepth * 0.62];
    const fAH_c2 = [dxOff + 34, ahDepth];

    const frontSegs = [
      { id: 'f_neck', name: '前领窝弧 Front Neck', step: 2, type: 'C', p0: fCB_top, p1: fNeckC1, p2: fNeckC2, p3: fSNP },
      { id: 'f_sh',   name: '前肩线 Front Shoulder', step: 2, type: 'L', p0: fSNP, p1: fSP },
      { id: 'f_ah',   name: '前袖窿弧 Front Armhole', step: 3, type: 'C', p0: fSP, p1: fAH_c1, p2: fAH_c2, p3: fAH_bot },
      { id: 'f_side', name: '前侧缝 Front Side', step: 3, type: 'L', p0: fAH_bot, p1: fWL_side },
      { id: 'f_wl',   name: '前底摆 Front Hem', step: 1, type: 'L', p0: fWL_side, p1: fCF_bot },
      { id: 'f_cf',   name: '前中线 CF', step: 1, type: 'L', p0: fCF_bot, p1: fCB_top },
    ];

    const backDRC = evaluateContourDRC(backSegs, [
      { tan: [bNeckC1[0] - bCB_top[0], bNeckC1[1] - bCB_top[1]], axis: [0, 1] },
      { tan: [bWL_side[0] - bCB_bot[0], bWL_side[1] - bCB_bot[1]], axis: [0, 1] },
    ]);
    const frontDRC = evaluateContourDRC(frontSegs, [
      { tan: [fNeckC1[0] - fCB_top[0], fNeckC1[1] - fCB_top[1]], axis: [0, 1] },
      { tan: [fWL_side[0] - fCF_bot[0], fWL_side[1] - fCF_bot[1]], axis: [0, 1] },
    ]);
    const bp = [cfX - placketMm - (B / 10 + 10), ahDepth + 24];
    const backAH = segLen(backSegs[2]), frontAH = segLen(frontSegs[2]);
    const backNeckL = segLen(backSegs[0]), frontNeckL = segLen(frontSegs[0]);
    const shDiff = Math.abs(dist(bSNP, bSP) - dist(fSNP, fSP));

    const guides = [
      { p0: [-14, ahDepth], p1: [cfX + 14, ahDepth], label: 'BL 胸围线' },
      { p0: [-14, BL], p1: [cfX + 14, BL], label: 'WL 腰围线' },
      { p0: [bShX - 18, 0], p1: [bShX - 18, ahDepth], label: '背宽' },
      { p0: [fSP[0] + 16, 0], p1: [fSP[0] + 16, ahDepth], label: '胸宽' },
    ];
    const notches = [
      ...makeNotchOnSeg(backSegs[2], 0.56, 1, 2, '后袖窿双刀口'),
      ...makeNotchOnSeg(frontSegs[2], 0.58, -1, 1, '前袖窿单刀口'),
    ];
    const grainlines = [
      makeGrainline(backW * 0.44, ahDepth * 0.45, Math.min(bBL - 36, ahDepth + 135), 0, '直纱'),
      makeGrainline(dxOff + frontW * 0.52, ahDepth * 0.48, Math.min(fBL - 36, ahDepth + 135), 0, '直纱'),
    ];
    const rightAngles = [
      { pt: bCB_top, u: [1, 0], v: [0, 1] },
      { pt: bCB_bot, u: [1, 0], v: [0, -1] },
      { pt: fCB_top, u: [-1, 0], v: [0, 1] },
      { pt: fCF_bot, u: [-1, 0], v: [0, -1] },
    ];

    return {
      backSegs, frontSegs, backDRC, frontDRC, bp, backW, frontW, ahDepth,
      backAH, frontAH, totalAH: backAH + frontAH,
      backNeckL, frontNeckL, totalHalfNeck: backNeckL + frontNeckL,
      backShLen, shDiff, dxOff, cfX, bBL, fBL, BL, placketMm,
      bSNP, bSP, fSNP, fSP, bCB_top, fCB_top, bAH_bot, fAH_bot, bWL_side, fWL_side,
      guides, notches, grainlines, rightAngles,
    };
  }

  function makeBodiceDartInternals(g, dartDeg) {
    const internals = [];
    // Front bust/waist dart converging on BP with 20mm tip backoff
    const bp = g.bp;
    const tip = [bp[0], bp[1] + 20];
    const halfW = Math.min(28, Math.tan(deg2rad((dartDeg || 16) / 2)) * (g.fBL - bp[1]));
    const leftBase = [bp[0] - halfW, g.fBL];
    const rightBase = [bp[0] + halfW, g.fBL];
    internals.push(
      { p0: leftBase, p1: tip, step: 3, style: 'dart', label: `前胸腰省 ${dartDeg}°` },
      { p0: rightBase, p1: tip, step: 3, style: 'dart' },
      { p0: bp, p1: tip, step: 3, style: 'dashed' }
    );
    // Back shoulder dart (1.2cm) & back waist dart
    const bShMid = lerpPt(g.bSNP, g.bSP, 0.5);
    const bShTip = [bShMid[0] - 8, bShMid[1] + 72];
    internals.push(
      { p0: [bShMid[0] - 6, bShMid[1] + 1], p1: bShTip, step: 2, style: 'dart', label: '肩胛省' },
      { p0: [bShMid[0] + 6, bShMid[1] - 1], p1: bShTip, step: 2, style: 'dart' }
    );
    const bwX = g.backW * 0.48;
    internals.push(
      { p0: [bwX - 11, g.bBL], p1: [bwX, g.ahDepth + 24], step: 3, style: 'dart' },
      { p0: [bwX + 11, g.bBL], p1: [bwX, g.ahDepth + 24], step: 3, style: 'dart' }
    );
    return internals;
  }

  // ==================== 1. block_bodice ====================
  function solveBasicBodice(userBody, params) {
    const body = defaultBody(userBody);
    const ease = params.bustEase ?? 8;
    const dartDeg = params.dartSize ?? 16;
    const g = makeBodiceGeometry(body, { bustEase: ease });
    const gBase = makeBodiceGeometry(body, { bustEase: 8 });
    const dartW = Math.tan(deg2rad(dartDeg / 2)) * (g.fBL - g.bp[1]) * 2;
    const internals = makeBodiceDartInternals(g, dartDeg);
    const dims = [
      { p0: [0, -18], p1: [g.backW, -18], label: `后宽 ${(g.backW/10).toFixed(1)}cm` },
      { p0: [g.dxOff, -18], p1: [g.cfX, -18], label: `前宽 ${(g.frontW/10).toFixed(1)}cm` },
      { p0: [-22, 0], p1: [-22, g.bBL], label: `背长 ${(g.bBL/10).toFixed(1)}cm` },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: '后衣片 Back', segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: '前衣片 Front', segs: g.frontSegs, drc: g.frontDRC, stroke: '#3A6B52' },
      ],
      ghosts: Math.abs(ease - 8) > 0.1 ? [
        { segs: gBase.backSegs, label: '标准松量原版' },
        { segs: gBase.frontSegs },
      ] : [],
      guides: g.guides, internals, notches: g.notches, grainlines: g.grainlines, rightAngles: g.rightAngles, dims,
      heroMetric: `AH ${(g.totalAH/10).toFixed(1)}cm · 肩差 ${g.shDiff.toFixed(1)}mm · 省角 ${dartDeg}°`,
      metrics: {
        backW_cm: +(g.backW / 10).toFixed(2), frontW_cm: +(g.frontW / 10).toFixed(2),
        totalAH_cm: +(g.totalAH / 10).toFixed(2), halfNeck_cm: +(g.totalHalfNeck / 10).toFixed(2),
        shoulderDiff_mm: +g.shDiff.toFixed(3), dartDeg, dartWidth_cm: +(dartW / 10).toFixed(2),
      },
      drcPass: g.backDRC.pass && g.frontDRC.pass && g.shDiff <= 0.1,
      stepDefs: [
        { step: 1, title: '① 基准网格（BL / WL / 前后中线）', formula: `背长=${body.backLen}cm · 后宽=${(g.backW/10).toFixed(1)}cm · 前宽=${(g.frontW/10).toFixed(1)}cm` },
        { step: 2, title: '② 90°正交领窝与等长肩线', formula: `肩长=${(g.backShLen/10).toFixed(2)}cm（前后走线差 ${g.shDiff.toFixed(2)}mm）· 半领窝=${(g.totalHalfNeck/10).toFixed(2)}cm` },
        { step: 3, title: '③ 三次贝塞尔袖窿与 BP 胸省', formula: `总袖窿 AH=${(g.totalAH/10).toFixed(2)}cm · 胸省角=${dartDeg}°（宽 ${(dartW/10).toFixed(1)}cm）` },
      ],
      annotations: { bp: g.bp },
    };
  }

  // ==================== 2. dart_transfer (6 selectable 360° targets!) ====================
  const DART_TARGETS = [
    { id: 'neck',     label: '领口碎褶' },
    { id: 'shoulder', label: '肩线省' },
    { id: 'armhole',  label: '袖窿省' },
    { id: 'side',     label: '侧缝胸省' },
    { id: 'cf',       label: '前中抽褶' },
    { id: 'french',   label: '法式斜腰省' },
  ];

  function solveDartTransfer(userBody, params) {
    const body = defaultBody(userBody);
    const B = body.bust * 10, BL = body.backLen * 10;
    const dartDeg = params.dartAngle ?? 18;
    const slashes = clamp(Math.round(params.slashes ?? 3), 1, 5);
    const gatherRatio = params.gatherRatio ?? 1.5;
    const target = DART_TARGETS.some(t => t.id === params.dartTarget) ? params.dartTarget : 'neck';
    const targetLabel = (DART_TARGETS.find(t => t.id === target) || DART_TARGETS[0]).label;

    const W = B / 4 + 22, ahD = B / 6 + 70, neckW = B / 12, neckD = neckW + 6;
    const bp = [W - (B / 10 + 10), ahD + 22];
    const halfDartW = Math.tan(deg2rad(dartDeg / 2)) * (BL - bp[1]);
    const wDartL = [bp[0] - halfDartW, BL], wDartR = [bp[0] + halfDartW, BL];

    const pCF_top = [W, neckD];
    const pNeckMid = [W - neckW * 0.55, neckD * 0.65];
    const pSNP = [W - neckW, 0];
    const pShMid = lerpPt(pSNP, [20, 26], 0.5);
    const pSP = [20, 26];
    const pAH_mid = [10, ahD * 0.64];
    const pAH_bot = [0, ahD];
    const pSideMid = [4, ahD + (BL - ahD) * 0.42];
    const pWL_side = [10, BL];
    const pCF_mid = [W, ahD + 22];
    const pCF_bot = [W, BL];

    // Original ghost bodice outline (before closing waist dart)
    const ghostSegs = [
      { type: 'L', p0: pCF_top, p1: pSNP },
      { type: 'L', p0: pSNP, p1: pSP },
      { type: 'C', p0: pSP, p1: [pSP[0] + 10, (pSP[1] + pAH_bot[1]) * 0.6], p2: [pAH_bot[0] + 28, pAH_bot[1]], p3: pAH_bot },
      { type: 'L', p0: pAH_bot, p1: pWL_side },
      { type: 'L', p0: pWL_side, p1: pCF_bot },
      { type: 'L', p0: pCF_bot, p1: pCF_top },
    ];

    // Exact rotation angle closing wDartL onto wDartR around BP!
    const rotRad = Math.atan2(wDartR[1] - bp[1], wDartR[0] - bp[0]) - Math.atan2(wDartL[1] - bp[1], wDartL[0] - bp[0]);
    const R = pt => rotateAround(pt, bp, rotRad);
    const rDartClosed = R(wDartL);
    const closureGap = dist(rDartClosed, wDartR);

    // Build exact rotated contour for each target destination along perimeter
    // Perimeter order (CCW in SVG screen coords): pCF_top -> pNeckMid -> pSNP -> pShMid -> pSP -> pAH_mid -> pAH_bot -> pSideMid -> pWL_side -> wDartL | wDartR -> pCF_bot -> pCF_mid -> pCF_top
    let segs = [], openA = pNeckMid, openB = R(pNeckMid), openIdx = 1, rigidArcErr = 0;

    if (target === 'neck') {
      const rNM = R(pNeckMid), rSNP = R(pSNP), rSP = R(pSP), rAH = R(pAH_bot), rWL = R(pWL_side);
      openA = pNeckMid; openB = rNM;
      const lift = (gatherRatio - 1) * 15;
      const midArc = [(pNeckMid[0] + rNM[0]) / 2, Math.min(pNeckMid[1], rNM[1]) - lift];
      segs = [
        { id: 't_cf_neck', name: '前领中段', step: 1, type: 'L', p0: pCF_top, p1: pNeckMid },
        { id: 't_open_arc', name: '领口转省释放弧', step: 3, type: 'C', p0: pNeckMid, p1: midArc, p2: midArc, p3: rNM },
        { id: 't_neck_l', name: '侧领窝段', step: 2, type: 'L', p0: rNM, p1: rSNP },
        { id: 't_sh', name: '旋转后肩线', step: 2, type: 'L', p0: rSNP, p1: rSP },
        { id: 't_ah', name: '旋转后袖窿弧', step: 2, type: 'C', p0: rSP, p1: [rSP[0] + 10, (rSP[1] + rAH[1]) * 0.6], p2: [rAH[0] + 28, rAH[1]], p3: rAH },
        { id: 't_side', name: '旋转后侧缝', step: 2, type: 'L', p0: rAH, p1: rWL },
        { id: 't_wl', name: '闭合原腰省左段', step: 2, type: 'L', p0: rWL, p1: rDartClosed },
        { id: 't_wl_r', name: '原腰省右段', step: 1, type: 'L', p0: rDartClosed, p1: pCF_bot },
        { id: 't_cf', name: '前中线 CF', step: 1, type: 'L', p0: pCF_bot, p1: pCF_top },
      ];
      openIdx = 1;
      rigidArcErr = Math.abs((dist(pNeckMid, pSNP) + dist(pSNP, pSP) + dist(pSP, pAH_bot) + dist(pAH_bot, pWL_side))
        - (dist(rNM, rSNP) + dist(rSNP, rSP) + dist(rSP, rAH) + dist(rAH, rWL)));
    } else if (target === 'shoulder') {
      const rShM = R(pShMid), rSP = R(pSP), rAH = R(pAH_bot), rWL = R(pWL_side);
      openA = pShMid; openB = rShM;
      segs = [
        { id: 't_neck', name: '前领窝', step: 1, type: 'L', p0: pCF_top, p1: pSNP },
        { id: 't_sh1', name: '内肩段', step: 1, type: 'L', p0: pSNP, p1: pShMid },
        { id: 't_open_arc', name: '肩线省开口弧', step: 3, type: 'L', p0: pShMid, p1: rShM },
        { id: 't_sh2', name: '旋转外肩段', step: 2, type: 'L', p0: rShM, p1: rSP },
        { id: 't_ah', name: '旋转袖窿弧', step: 2, type: 'C', p0: rSP, p1: [rSP[0] + 10, (rSP[1] + rAH[1]) * 0.6], p2: [rAH[0] + 28, rAH[1]], p3: rAH },
        { id: 't_side', name: '旋转侧缝', step: 2, type: 'L', p0: rAH, p1: rWL },
        { id: 't_wl', name: '闭合腰省左段', step: 2, type: 'L', p0: rWL, p1: rDartClosed },
        { id: 't_wl_r', name: '腰省右段', step: 1, type: 'L', p0: rDartClosed, p1: pCF_bot },
        { id: 't_cf', name: '前中线 CF', step: 1, type: 'L', p0: pCF_bot, p1: pCF_top },
      ];
      openIdx = 2;
      rigidArcErr = Math.abs((dist(pShMid, pSP) + dist(pSP, pAH_bot) + dist(pAH_bot, pWL_side))
        - (dist(rShM, rSP) + dist(rSP, rAH) + dist(rAH, rWL)));
    } else if (target === 'armhole') {
      const rAHm = R(pAH_mid), rAH = R(pAH_bot), rWL = R(pWL_side);
      openA = pAH_mid; openB = rAHm;
      segs = [
        { id: 't_neck', name: '前领窝', step: 1, type: 'L', p0: pCF_top, p1: pSNP },
        { id: 't_sh', name: '前肩线', step: 1, type: 'L', p0: pSNP, p1: pSP },
        { id: 't_ah1', name: '上袖窿段', step: 1, type: 'L', p0: pSP, p1: pAH_mid },
        { id: 't_open_arc', name: '袖窿省开口弧', step: 3, type: 'L', p0: pAH_mid, p1: rAHm },
        { id: 't_ah2', name: '旋转下袖窿段', step: 2, type: 'L', p0: rAHm, p1: rAH },
        { id: 't_side', name: '旋转侧缝', step: 2, type: 'L', p0: rAH, p1: rWL },
        { id: 't_wl', name: '闭合腰省左段', step: 2, type: 'L', p0: rWL, p1: rDartClosed },
        { id: 't_wl_r', name: '腰省右段', step: 1, type: 'L', p0: rDartClosed, p1: pCF_bot },
        { id: 't_cf', name: '前中线 CF', step: 1, type: 'L', p0: pCF_bot, p1: pCF_top },
      ];
      openIdx = 3;
      rigidArcErr = Math.abs((dist(pAH_mid, pAH_bot) + dist(pAH_bot, pWL_side)) - (dist(rAHm, rAH) + dist(rAH, rWL)));
    } else if (target === 'side') {
      const rSM = R(pSideMid), rWL = R(pWL_side);
      openA = pSideMid; openB = rSM;
      segs = [
        { id: 't_neck', name: '前领窝', step: 1, type: 'L', p0: pCF_top, p1: pSNP },
        { id: 't_sh', name: '前肩线', step: 1, type: 'L', p0: pSNP, p1: pSP },
        { id: 't_ah', name: '前袖窿弧', step: 1, type: 'C', p0: pSP, p1: [pSP[0] + 10, (pSP[1] + pAH_bot[1]) * 0.6], p2: [pAH_bot[0] + 28, pAH_bot[1]], p3: pAH_bot },
        { id: 't_side1', name: '上侧缝段', step: 1, type: 'L', p0: pAH_bot, p1: pSideMid },
        { id: 't_open_arc', name: '侧缝胸省开口', step: 3, type: 'L', p0: pSideMid, p1: rSM },
        { id: 't_side2', name: '旋转下侧缝', step: 2, type: 'L', p0: rSM, p1: rWL },
        { id: 't_wl', name: '闭合腰省左段', step: 2, type: 'L', p0: rWL, p1: rDartClosed },
        { id: 't_wl_r', name: '腰省右段', step: 1, type: 'L', p0: rDartClosed, p1: pCF_bot },
        { id: 't_cf', name: '前中线 CF', step: 1, type: 'L', p0: pCF_bot, p1: pCF_top },
      ];
      openIdx = 4;
      rigidArcErr = Math.abs(dist(pSideMid, pWL_side) - dist(rSM, rWL));
    } else if (target === 'french') {
      const pFr = [10, BL - 30];
      const rFr = R(pFr), rWL = R(pWL_side);
      openA = pFr; openB = rFr;
      segs = [
        { id: 't_neck', name: '前领窝', step: 1, type: 'L', p0: pCF_top, p1: pSNP },
        { id: 't_sh', name: '前肩线', step: 1, type: 'L', p0: pSNP, p1: pSP },
        { id: 't_ah', name: '前袖窿弧', step: 1, type: 'C', p0: pSP, p1: [pSP[0] + 10, (pSP[1] + pAH_bot[1]) * 0.6], p2: [pAH_bot[0] + 28, pAH_bot[1]], p3: pAH_bot },
        { id: 't_side1', name: '侧缝上段', step: 1, type: 'L', p0: pAH_bot, p1: pFr },
        { id: 't_open_arc', name: '法式斜腰省开口', step: 3, type: 'L', p0: pFr, p1: rFr },
        { id: 't_side2', name: '旋转侧腰角', step: 2, type: 'L', p0: rFr, p1: rWL },
        { id: 't_wl', name: '闭合原腰省', step: 2, type: 'L', p0: rWL, p1: rDartClosed },
        { id: 't_wl_r', name: '原腰省右段', step: 1, type: 'L', p0: rDartClosed, p1: pCF_bot },
        { id: 't_cf', name: '前中线 CF', step: 1, type: 'L', p0: pCF_bot, p1: pCF_top },
      ];
      openIdx = 4;
      rigidArcErr = Math.abs(dist(pFr, pWL_side) - dist(rFr, rWL));
    } else {
      // 'cf' — Center Front chest gather: keep bottom-right fixed, rotate upper/left bodice by +rotRad so wDartL meets wDartR!
      const rCFm = R(pCF_mid), rCFt = R(pCF_top), rSNP = R(pSNP), rSP = R(pSP), rAH = R(pAH_bot), rWL = R(pWL_side);
      openA = pCF_mid; openB = rCFm;
      const bulge = (gatherRatio - 1) * 14;
      const midC = [Math.max(pCF_mid[0], rCFm[0]) + bulge, (pCF_mid[1] + rCFm[1]) / 2];
      segs = [
        { id: 't_neck', name: '旋转领窝', step: 2, type: 'L', p0: rCFt, p1: rSNP },
        { id: 't_sh', name: '旋转肩线', step: 2, type: 'L', p0: rSNP, p1: rSP },
        { id: 't_ah', name: '旋转袖窿', step: 2, type: 'C', p0: rSP, p1: [rSP[0] + 10, (rSP[1] + rAH[1]) * 0.6], p2: [rAH[0] + 28, rAH[1]], p3: rAH },
        { id: 't_side', name: '旋转侧缝', step: 2, type: 'L', p0: rAH, p1: rWL },
        { id: 't_wl1', name: '闭合腰省左段', step: 2, type: 'L', p0: rWL, p1: rDartClosed },
        { id: 't_wl2', name: '固定腰省右段', step: 1, type: 'L', p0: rDartClosed, p1: pCF_bot },
        { id: 't_cf_bot', name: '前中下段', step: 1, type: 'L', p0: pCF_bot, p1: pCF_mid },
        { id: 't_open_arc', name: '前中抽褶释放弧', step: 3, type: 'C', p0: pCF_mid, p1: midC, p2: midC, p3: rCFm },
        { id: 't_cf_top', name: '旋转前中上段', step: 2, type: 'L', p0: rCFm, p1: rCFt },
      ];
      openIdx = 7;
      rigidArcErr = Math.abs(dist(pCF_top, pSNP) - dist(rCFt, rSNP));
    }

    const openedAngleDeg = angleBetweenDeg([openA[0] - bp[0], openA[1] - bp[1]], [openB[0] - bp[0], openB[1] - bp[1]]);
    const angleErr = Math.abs(openedAngleDeg - dartDeg);
    const drc = evaluateContourDRC(segs, target === 'cf' ? [] : [{ tan: [rDartClosed[0] - pCF_bot[0], rDartClosed[1] - pCF_bot[1]], axis: [0, 1] }]);

    // Internals: new opened dart legs to BP + closed waist dart ghost + multi-slash rays
    const internals = [
      { p0: bp, p1: openA, step: 3, style: 'dart', label: `${targetLabel} ${openedAngleDeg.toFixed(1)}°` },
      { p0: bp, p1: openB, step: 3, style: 'dart' },
      { p0: bp, p1: wDartL, step: 1, style: 'dashed', label: '原腰省闭合' },
      { p0: bp, p1: wDartR, step: 1, style: 'dashed' },
    ];
    for (let k = 1; k < slashes; k++) {
      const mPt = lerpPt(openA, openB, k / slashes);
      internals.push({ p0: bp, p1: mPt, step: 3, style: 'slash' });
    }

    const guides = [
      { p0: [-28, ahD], p1: [W + 24, ahD], label: 'BL 胸围线' },
      { p0: [-28, BL], p1: [W + 24, BL], label: 'WL 腰围线' },
      { p0: [bp[0], -12], p1: [bp[0], BL + 12], label: 'BP 轴' },
    ];
    const openArcLen = segLen(segs[openIdx]);
    const dims = [
      { p0: openA, p1: openB, label: `释放 ${(openArcLen/10).toFixed(2)}cm · ${openedAngleDeg.toFixed(1)}°`, offset: 14 },
    ];
    const grainlines = [makeGrainline(W - 34, ahD + 35, BL - 25, 0, '直纱')];
    const rightAngles = target === 'cf' ? [] : [{ pt: pCF_bot, u: [-1, 0], v: [0, -1] }];

    return {
      unit: 'mm',
      pieces: [{ name: `BP刚体转省 · ${targetLabel}`, segs, drc, stroke: '#3A6B52' }],
      ghosts: [{ segs: ghostSegs, label: '转省前原版' }],
      guides, internals, grainlines, rightAngles, dims,
      notches: [{ p0: openA, p1: lerpPt(openA, bp, 0.08), label: '省口刀口' }, { p0: openB, p1: lerpPt(openB, bp, 0.08) }],
      dartTargets: DART_TARGETS, activeDartTarget: target,
      heroMetric: `${targetLabel} · 守恒角 ${openedAngleDeg.toFixed(1)}° (差 ${angleErr.toFixed(2)}°) · 弧 ${(openArcLen/10).toFixed(1)}cm`,
      metrics: {
        origDartDeg: dartDeg, openedAngleDeg: +openedAngleDeg.toFixed(4),
        angleConservationErrDeg: +angleErr.toFixed(5), rigidArcErrMm: +rigidArcErr.toFixed(5),
        waistClosureErrMm: +closureGap.toFixed(5), neckOpenArc_cm: +(openArcLen / 10).toFixed(2),
        slashes, gatherRatio, dartTarget: target,
      },
      drcPass: drc.pass && angleErr <= 0.1 && rigidArcErr <= 0.05 && closureGap <= 0.1,
      stepDefs: [
        { step: 1, title: '① 标定 BP 旋转轴与原腰胸省', formula: `原省角=${dartDeg.toFixed(1)}° · 目标位置=${targetLabel} · 省尖退缩 2.0cm` },
        { step: 2, title: '② 绕 BP 刚体矩阵旋转闭合原省', formula: `刚体弧长误差 ${rigidArcErr.toFixed(4)}mm · 原省闭合差 ${closureGap.toFixed(4)}mm` },
        { step: 3, title: `③ ${targetLabel}释放守恒角与弧长`, formula: `实测释放角=${openedAngleDeg.toFixed(2)}°（守恒差 ${angleErr.toFixed(3)}°）· 释放弧 ${(openArcLen/10).toFixed(2)}cm` },
      ],
      annotations: { bp },
    };
  }

  // ==================== 3. sleeve_setin ====================
  function solveSetInSleeve(userBody, params) {
    const body = defaultBody(userBody);
    const bodice = makeBodiceGeometry(body, { bustEase: 8 });
    const targetAH = bodice.totalAH;
    const capDiv = params.capDiv ?? 3.2;
    const capLiftMm = (params.capLift ?? 0) * 10;
    const fullness = params.fullness ?? 1.0;

    function buildSleeve(div, lift, full) {
      const baseCapH = targetAH / div;
      const capH = baseCapH + lift;
      const chord = targetAH / 2;
      const halfBicep = Math.sqrt(Math.max(4000, chord * chord - baseCapH * baseCapH)) * full;
      const slvLen = Math.round(body.height * 3.5);
      const halfCuff = halfBicep * 0.64;
      const top = [0, 0], backUnder = [-halfBicep, capH], frontUnder = [halfBicep, capH];
      const backCuff = [-halfCuff, slvLen], frontCuff = [halfCuff, slvLen];
      const bCapC1 = [-halfBicep * 0.36, 0], bCapC2 = [-halfBicep * 0.58, capH * 1.04];
      const fCapC1 = [halfBicep * 0.34, 0], fCapC2 = [halfBicep * 0.62, capH * 1.10];
      const segs = [
        { id: 's_bcap',  name: '后袖山弧 Back Cap', step: 2, type: 'C', p0: top, p1: bCapC1, p2: bCapC2, p3: backUnder },
        { id: 's_bseam', name: '后袖底缝 Back Underarm', step: 3, type: 'L', p0: backUnder, p1: backCuff },
        { id: 's_cuff',  name: '袖口底边 Cuff', step: 3, type: 'L', p0: backCuff, p1: frontCuff },
        { id: 's_fseam', name: '前袖底缝 Front Underarm', step: 3, type: 'L', p0: frontCuff, p1: frontUnder },
        { id: 's_fcap',  name: '前袖山弧 Front Cap', step: 2, type: 'C', p0: frontUnder, p1: fCapC2, p2: fCapC1, p3: top },
      ];
      return { segs, capH, halfBicep, slvLen, halfCuff, top, backUnder, frontUnder };
    }

    const cur = buildSleeve(capDiv, capLiftMm, fullness);
    const base = buildSleeve(3.2, 0, 1.0);
    const segs = cur.segs;
    const drc = evaluateContourDRC(segs, [
      { tan: [segs[0].p1[0], segs[0].p1[1]], axis: [0, 1] },
      { tan: [segs[4].p2[0], segs[4].p2[1]], axis: [0, 1] },
    ]);
    const totalAS = segLen(segs[0]) + segLen(segs[4]);
    const easeMm = totalAS - targetAH;

    const guides = [
      { p0: [0, -16], p1: [0, cur.slvLen + 16], label: '袖中线' },
      { p0: [-cur.halfBicep - 18, cur.capH], p1: [cur.halfBicep + 18, cur.capH], label: '袖肥线' },
      { p0: [-cur.halfBicep * 0.85, cur.slvLen * 0.56], p1: [cur.halfBicep * 0.85, cur.slvLen * 0.56], label: '肘线 EL' },
    ];
    const internals = fullness > 1.05 ? [
      { p0: [-cur.halfBicep * 0.35, cur.capH * 0.2], p1: [-cur.halfCuff * 0.35, cur.slvLen], step: 3, style: 'slash', label: '展开刀线' },
      { p0: [cur.halfBicep * 0.35, cur.capH * 0.2], p1: [cur.halfCuff * 0.35, cur.slvLen], step: 3, style: 'slash' },
    ] : [];
    const notches = [
      ...makeNotchOnSeg(segs[0], 0.52, -1, 2, '后袖双刀口'),
      ...makeNotchOnSeg(segs[4], 0.48, -1, 1, '前袖单刀口'),
      { p0: [0, 0], p1: [0, 9], label: '肩顶对位' },
    ];
    const dims = [
      { p0: [-cur.halfBicep, cur.capH + 18], p1: [cur.halfBicep, cur.capH + 18], label: `袖肥 ${(cur.halfBicep*2/10).toFixed(1)}cm` },
      { p0: [cur.halfBicep + 22, 0], p1: [cur.halfBicep + 22, cur.capH], label: `袖山高 ${(cur.capH/10).toFixed(1)}cm` },
    ];
    const grainlines = [makeGrainline(0, cur.capH + 45, cur.slvLen - 45, 0, '直纱')];

    return {
      unit: 'mm',
      pieces: [{ name: '绱袖片 Set-In Sleeve', segs, drc, stroke: '#8C4A32' }],
      ghosts: (Math.abs(capLiftMm) > 1 || Math.abs(fullness - 1) > 0.05 || Math.abs(capDiv - 3.2) > 0.1)
        ? [{ segs: base.segs, label: '基础原型袖' }] : [],
      guides, internals, notches, grainlines, dims, rightAngles: [],
      heroMetric: `AH ${(targetAH/10).toFixed(1)}cm · AS ${(totalAS/10).toFixed(1)}cm · 吃势 ${easeMm >= 0 ? '+' : ''}${(easeMm/10).toFixed(1)}cm`,
      metrics: {
        bodiceAH_cm: +(targetAH / 10).toFixed(2), sleeveAS_cm: +(totalAS / 10).toFixed(2),
        capEase_cm: +(easeMm / 10).toFixed(2), capH_cm: +(cur.capH / 10).toFixed(2),
        bicep_cm: +(cur.halfBicep * 2 / 10).toFixed(1),
      },
      drcPass: drc.pass,
      stepDefs: [
        { step: 1, title: '① 耦合衣身实测 AH 与袖山高', formula: `衣身 AH=${(targetAH/10).toFixed(2)}cm · 袖山高=${(cur.capH/10).toFixed(2)}cm · 袖肥=${(cur.halfBicep*2/10).toFixed(1)}cm` },
        { step: 2, title: '② 贝塞尔积分求袖山弧长 AS 与吃势', formula: `实测 AS=${(totalAS/10).toFixed(2)}cm · 吃势 E=${easeMm >= 0 ? '+' : ''}${(easeMm/10).toFixed(2)}cm` },
        { step: 3, title: '③ 定袖底缝与袖口（泡泡袖抬顶）', formula: `展宽 ${fullness.toFixed(1)}× · 抬顶 +${(capLiftMm/10).toFixed(1)}cm · 袖长 ${(cur.slvLen/10).toFixed(0)}cm` },
      ],
      annotations: {},
    };
  }

  // ==================== 4. trouser_crotch (Paired Front + Back!) ====================
  function solveTrouserVol3P70(userBody, params) {
    const body = defaultBody(userBody);
    const H = body.hip * 10, W = body.waist * 10;
    const backSlopeMm = (params.backSlope ?? 5.0) * 10;
    const crotchDropMm = (params.crotchDrop ?? 1.0) * 10;
    const waistRiseMm = (params.waistRise ?? 2.2) * 10;
    const riseD = H / 4 + 35, outseam = Math.round(body.height * 5.8);
    const kneeY = riseD + (outseam - riseD) * 0.46;

    // Front Trouser (left side, shifted cleanly)
    const fHalfH = H / 4 + 6, fCrotchExt = H / 20 + 6;
    const fOffX = -(fHalfH + 170);
    const fWaistCF = [fOffX + 12, 8];
    const fWaistSide = [fOffX + W / 4 + 22, 0];
    const fHipSide = [fOffX + fHalfH + 12, riseD - 65];
    const fHemSide = [fOffX + fHalfH - 18, outseam];
    const fHemIn = [fOffX + 18, outseam];
    const fCrotchPt = [fOffX - fCrotchExt, riseD];
    const frontSegs = [
      { id: 'tr_fwaist', name: '前腰口线', step: 1, type: 'L', p0: fWaistCF, p1: fWaistSide },
      { id: 'tr_fside1', name: '前侧臀弧', step: 3, type: 'C', p0: fWaistSide, p1: [fHipSide[0] - 3, riseD * 0.3], p2: [fHipSide[0], riseD * 0.55], p3: fHipSide },
      { id: 'tr_fside2', name: '前外侧缝', step: 3, type: 'L', p0: fHipSide, p1: fHemSide },
      { id: 'tr_fhem',   name: '前脚口', step: 3, type: 'L', p0: fHemSide, p1: fHemIn },
      { id: 'tr_fin',    name: '前内侧缝', step: 2, type: 'C', p0: fHemIn, p1: [fOffX + 8, kneeY], p2: [fCrotchPt[0] + 24, riseD + 100], p3: fCrotchPt },
      { id: 'tr_fcrotch',name: '前小裆弧', step: 1, type: 'C', p0: fCrotchPt, p1: [fOffX + 6, riseD], p2: [fOffX + 10, riseD * 0.72], p3: fWaistCF },
    ];
    const frontDRC = evaluateContourDRC(frontSegs, []);

    // Back Trouser (right side — Vol 3 p.70 exact 5cm slant + crotch drop + waist rise)
    const bHalfH = H / 4 + 15, bCrotchExt = H / 10 + 5;
    function makeBack(slope, drop, rise) {
      const bWaistCB = [slope, -rise];
      const bWaistSide = [slope + W / 4 + 28, 0];
      const bHipSide = [bHalfH + 20, riseD - 65];
      const bHemSide = [bHalfH - 12, outseam];
      const bHemIn = [24, outseam];
      const bCrotchPt = [-bCrotchExt + slope * 0.5, riseD + drop];
      const bCrotchC1 = [slope * 0.28, riseD * 0.72];
      const bCrotchC2 = [slope * 0.20, riseD + drop];
      return [
        { id: 'tr_bwaist', name: '后腰口（含起翘）', step: 1, type: 'L', p0: bWaistCB, p1: bWaistSide },
        { id: 'tr_bside1', name: '后侧臀弧', step: 2, type: 'C', p0: bWaistSide, p1: [bHipSide[0] - 4, riseD * 0.3], p2: [bHipSide[0], riseD * 0.55], p3: bHipSide },
        { id: 'tr_bside2', name: '后外侧缝', step: 3, type: 'L', p0: bHipSide, p1: bHemSide },
        { id: 'tr_bhem',   name: '后脚口', step: 3, type: 'L', p0: bHemSide, p1: bHemIn },
        { id: 'tr_bin',    name: '后内侧缝（含落裆）', step: 2, type: 'C', p0: bHemIn, p1: [16, kneeY], p2: [bCrotchPt[0] + 38, riseD + drop + 110], p3: bCrotchPt },
        { id: 'tr_bcrotch',name: '后大裆弧（p.70）', step: 1, type: 'C', p0: bCrotchPt, p1: bCrotchC2, p2: bCrotchC1, p3: bWaistCB },
      ];
    }
    const backSegs = makeBack(backSlopeMm, crotchDropMm, waistRiseMm);
    const backBase = makeBack(50, 10, 22);
    const backDRC = evaluateContourDRC(backSegs, []);
    const backCrotchLen = segLen(backSegs[5]), backInseamLen = segLen(backSegs[4]);

    const fCreaseX = (fHemIn[0] + fHemSide[0]) / 2;
    const bCreaseX = (24 + bHalfH - 12) / 2;
    const guides = [
      { p0: [fOffX - fCrotchExt - 16, riseD - 65], p1: [bHalfH + 34, riseD - 65], label: 'HL 臀围线' },
      { p0: [fOffX - fCrotchExt - 16, riseD], p1: [bHalfH + 34, riseD], label: '立裆深线' },
      { p0: [fOffX - 10, kneeY], p1: [bHalfH + 24, kneeY], label: '中裆膝线' },
      { p0: [fCreaseX, -10], p1: [fCreaseX, outseam + 14], label: '前烫迹线' },
      { p0: [bCreaseX, -18], p1: [bCreaseX, outseam + 14], label: '后烫迹线' },
    ];
    const internals = [
      // Front pleat/dart + Back waist dart
      { p0: [fCreaseX - 9, 4], p1: [fCreaseX, 105], step: 1, style: 'dart', label: '前省' },
      { p0: [fCreaseX + 9, 4], p1: [fCreaseX, 105], step: 1, style: 'dart' },
      { p0: [bCreaseX - 12, -waistRiseMm * 0.4], p1: [bCreaseX, 125], step: 1, style: 'dart', label: '后腰省' },
      { p0: [bCreaseX + 12, -waistRiseMm * 0.4], p1: [bCreaseX, 125], step: 1, style: 'dart' },
    ];
    const dims = [
      { p0: [0, -waistRiseMm - 18], p1: [backSlopeMm, -waistRiseMm - 18], label: `后斜 ${(backSlopeMm/10).toFixed(1)}cm` },
      { p0: [-bCrotchExt - 18, riseD], p1: [-bCrotchExt - 18, riseD + crotchDropMm], label: `落裆 ${(crotchDropMm/10).toFixed(1)}cm` },
    ];
    const grainlines = [
      makeGrainline(fCreaseX, riseD + 35, kneeY - 30, 0, '直纱'),
      makeGrainline(bCreaseX, riseD + 35, kneeY - 30, 0, '直纱'),
    ];
    const notches = [
      { p0: [fHipSide[0], kneeY], p1: [fHipSide[0] - 8, kneeY], label: '膝位刀口' },
      { p0: [bHalfH + 6, kneeY], p1: [bHalfH - 2, kneeY] },
    ];

    return {
      unit: 'mm',
      pieces: [
        { name: '女西裤前片 Front', segs: frontSegs, drc: frontDRC, stroke: '#2D5A7B' },
        { name: '女西裤后片（p.70）', segs: backSegs, drc: backDRC, stroke: '#3A6B52' },
      ],
      ghosts: (Math.abs(backSlopeMm - 50) > 1 || Math.abs(crotchDropMm - 10) > 1 || Math.abs(waistRiseMm - 22) > 1)
        ? [{ segs: backBase, label: '标准 5cm 原版' }] : [],
      guides, internals, notches, grainlines, dims, rightAngles: [],
      heroMetric: `后斜 ${(backSlopeMm/10).toFixed(1)}cm · 落裆 ${(crotchDropMm/10).toFixed(1)}cm · 后裆弧 ${(backCrotchLen/10).toFixed(1)}cm`,
      metrics: {
        backSlope_cm: +(backSlopeMm / 10).toFixed(1), crotchDrop_cm: +(crotchDropMm / 10).toFixed(1),
        waistRise_cm: +(waistRiseMm / 10).toFixed(1), backCrotchArc_cm: +(backCrotchLen / 10).toFixed(2),
        backInseam_cm: +(backInseamLen / 10).toFixed(1),
      },
      drcPass: frontDRC.pass && backDRC.pass,
      stepDefs: [
        { step: 1, title: '① 后直裆内斜 5.0cm 与后腰起翘', formula: `内斜=${(backSlopeMm/10).toFixed(1)}cm（标准5 / 丰臀5.5–6 / 平臀4–4.5）· 起翘=${(waistRiseMm/10).toFixed(1)}cm` },
        { step: 2, title: '② 后片落裆延长后内缝消微笑褶', formula: `落裆=${(crotchDropMm/10).toFixed(1)}cm · 实测后裆弧=${(backCrotchLen/10).toFixed(2)}cm` },
        { step: 3, title: '③ 前后烫迹线居中对称定脚口', formula: `后内缝=${(backInseamLen/10).toFixed(1)}cm · 裤长=${(outseam/10).toFixed(0)}cm` },
      ],
      annotations: {},
    };
  }

  // ==================== 5. collar_stand ====================
  function solveCollarStand(userBody, params) {
    const body = defaultBody(userBody);
    const bodice = makeBodiceGeometry(body, { bustEase: 8 });
    const neckHalf = bodice.totalHalfNeck;
    const riseMm = (params.riseCm ?? 1.8) * 10;
    const standMm = (params.standCm ?? 3.2) * 10;
    const spread = params.spread ?? 1.0;
    const leafMm = standMm + 14;

    const sCB_bot = [0, 0], sCF_bot = [neckHalf, -riseMm];
    const sCF_top = [neckHalf - 4, -riseMm - standMm], sCB_top = [0, -standMm];
    const standSegs = [
      { id: 'c_sbot', name: '领座装领线', step: 1, type: 'C', p0: sCB_bot, p1: [neckHalf * 0.48, 0], p2: [neckHalf * 0.82, -riseMm * 0.55], p3: sCF_bot },
      { id: 'c_scf',  name: '领座前门襟', step: 2, type: 'L', p0: sCF_bot, p1: sCF_top },
      { id: 'c_stop', name: '领座上口线', step: 2, type: 'C', p0: sCF_top, p1: [neckHalf * 0.80, -riseMm * 0.55 - standMm], p2: [neckHalf * 0.48, -standMm], p3: sCB_top },
      { id: 'c_scb',  name: '领座后中对折', step: 1, type: 'L', p0: sCB_top, p1: sCB_bot },
    ];
    const standDRC = evaluateContourDRC(standSegs, [
      { tan: [neckHalf * 0.48, 0], axis: [0, 1] },
      { tan: [neckHalf * 0.48, 0], axis: [0, 1] },
    ]);

    const ly = 68;
    const outerExt = (spread - 1) * 55;
    const lCB_in = [0, ly], lCF_in = [neckHalf, ly - riseMm * 0.4];
    const lCF_out = [neckHalf + 18 + outerExt * 0.4, ly + leafMm + outerExt * 0.3];
    const lCB_out = [0, ly + leafMm];
    const leafSegs = [
      { id: 'c_lin',  name: '翻领内口线', step: 2, type: 'C', p0: lCB_in, p1: [neckHalf * 0.5, ly], p2: [neckHalf * 0.82, ly - riseMm * 0.25], p3: lCF_in },
      { id: 'c_lpt',  name: '领尖外斜线', step: 3, type: 'L', p0: lCF_in, p1: lCF_out },
      { id: 'c_lout', name: '翻领外口波浪线', step: 3, type: 'C', p0: lCF_out, p1: [neckHalf * 0.72 + outerExt * 0.2, ly + leafMm + outerExt * 0.28], p2: [neckHalf * 0.42, ly + leafMm], p3: lCB_out },
      { id: 'c_lcb',  name: '翻领后中对折', step: 1, type: 'L', p0: lCB_out, p1: lCB_in },
    ];
    const leafDRC = evaluateContourDRC(leafSegs, [
      { tan: [neckHalf * 0.5, 0], axis: [0, 1] },
      { tan: [neckHalf * 0.42, 0], axis: [0, 1] },
    ]);

    const standBotLen = segLen(standSegs[0]);
    const leafOutLen = segLen(leafSegs[2]);
    const shNotchX = bodice.backNeckL;

    const guides = [
      { p0: [0, -standMm - 24], p1: [0, ly + leafMm + 20], label: 'CB 对折线' },
      { p0: [0, 0], p1: [neckHalf + 14, 0], label: '水平基准线' },
      { p0: [shNotchX, -standMm - 10], p1: [shNotchX, ly + leafMm + 8], label: '肩缝对位' },
    ];
    const internals = spread > 1.05 ? [
      { p0: [neckHalf * 0.35, ly], p1: [neckHalf * 0.38, ly + leafMm], step: 3, style: 'slash', label: '外口展开线' },
      { p0: [neckHalf * 0.68, ly - riseMm * 0.2], p1: [neckHalf * 0.76, ly + leafMm + outerExt * 0.2], step: 3, style: 'slash' },
    ] : [];
    const notches = [
      { p0: [shNotchX, 0], p1: [shNotchX, -7], label: '肩缝刀口' },
      { p0: [shNotchX, ly], p1: [shNotchX, ly + 7] },
    ];
    const dims = [
      { p0: [neckHalf + 14, 0], p1: [neckHalf + 14, -riseMm], label: `起翘 ${(riseMm/10).toFixed(1)}cm` },
      { p0: [-18, -standMm], p1: [-18, 0], label: `领座 ${(standMm/10).toFixed(1)}cm` },
      { p0: [-18, ly], p1: [-18, ly + leafMm], label: `翻领 ${(leafMm/10).toFixed(1)}cm` },
    ];
    const rightAngles = [
      { pt: sCB_bot, u: [1, 0], v: [0, -1] },
      { pt: lCB_in, u: [1, 0], v: [0, 1] },
    ];

    return {
      unit: 'mm',
      pieces: [
        { name: '领座 Stand', segs: standSegs, drc: standDRC, stroke: '#2D5A7B' },
        { name: '翻领面 Collar Leaf', segs: leafSegs, drc: leafDRC, stroke: '#8C4A32' },
      ],
      ghosts: [], guides, internals, notches, dims, rightAngles,
      grainlines: [makeGrainline(neckHalf * 0.5, ly + 8, ly + leafMm - 8, 90, '横纱')],
      heroMetric: `装领 ${(standBotLen/10).toFixed(1)}cm · 领座 ${(standMm/10).toFixed(1)}cm · 翻领 ${(leafMm/10).toFixed(1)}cm`,
      metrics: {
        bodiceHalfNeck_cm: +(neckHalf / 10).toFixed(2), standBottom_cm: +(standBotLen / 10).toFixed(2),
        rise_cm: +(riseMm / 10).toFixed(1), standH_cm: +(standMm / 10).toFixed(1),
        leafW_cm: +(leafMm / 10).toFixed(1), outerRatio: +(leafOutLen / Math.max(1, standBotLen)).toFixed(2),
      },
      drcPass: standDRC.pass && leafDRC.pass,
      stepDefs: [
        { step: 1, title: '① 领下口起翘匹配衣身实测领窝', formula: `半领窝=${(neckHalf/10).toFixed(2)}cm · 实测装领弧=${(standBotLen/10).toFixed(2)}cm · 起翘=${(riseMm/10).toFixed(1)}cm` },
        { step: 2, title: '② 设定领座高与翻领盖缝差', formula: `领座=${(standMm/10).toFixed(1)}cm · 翻领=${(leafMm/10).toFixed(1)}cm（盖缝差 +1.4cm）` },
        { step: 3, title: '③ 领外口波浪单边展开（内圈守恒）', formula: `外口/装领线倍比=${(leafOutLen/Math.max(1,standBotLen)).toFixed(2)}×` },
      ],
      annotations: {},
    };
  }

  // ==================== 6. collarless_contour ====================
  function solveCollarlessContour(userBody, params) {
    const body = defaultBody(userBody);
    const dropCm = params.neckDrop ?? 10;
    const cmm = params.contourMm ?? 8;
    const gRaw = makeBodiceGeometry(body, { bustEase: 8, neckDropExtra: dropCm - 7.5 });
    const gCon = makeBodiceGeometry(body, { bustEase: 8, neckDropExtra: dropCm - 7.5, shTrim: cmm / 10 });
    const rawNeck = segLen(gRaw.frontSegs[0]);
    const conNeck = segLen(gCon.frontSegs[0]);
    const neckMid = segPointAt(gCon.frontSegs[0], 0.55);
    const internals = [
      ...makeBodiceDartInternals(gCon, 16),
      // Neckline contour dart going to BP + 4cm inner facing line
      { p0: [neckMid[0] - cmm * 0.4, neckMid[1]], p1: gCon.bp, step: 2, style: 'slash', label: `隐省 ${cmm}mm` },
      { p0: [neckMid[0] + cmm * 0.4, neckMid[1]], p1: gCon.bp, step: 2, style: 'slash' },
      { p0: [gCon.cfX, gCon.fCB_top[1] + 40], p1: [gCon.fSNP[0] - 32, 32], step: 3, style: 'dashed', label: '内贴边 4cm' },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: '后片（无领配贴边）', segs: gCon.backSegs, drc: gCon.backDRC, stroke: '#2D5A7B' },
        { name: '前片（已收贴合隐省）', segs: gCon.frontSegs, drc: gCon.frontDRC, stroke: '#3A6B52' },
      ],
      ghosts: [{ segs: gRaw.frontSegs, label: '未收隐省原领' }],
      guides: gCon.guides, internals, notches: gCon.notches, grainlines: gCon.grainlines, rightAngles: gCon.rightAngles,
      dims: [{ p0: [gCon.cfX + 18, 0], p1: [gCon.cfX + 18, gCon.fCB_top[1]], label: `开深 ${dropCm}cm` }],
      heroMetric: `前领弧 ${(conNeck/10).toFixed(1)}cm · 隐省收量 ${cmm}mm`,
      metrics: {
        neckDrop_cm: dropCm, contourMm: cmm,
        rawFrontNeck_cm: +(rawNeck / 10).toFixed(2), contouredFrontNeck_cm: +(conNeck / 10).toFixed(2),
        reducedMm: +Math.max(0, rawNeck - conNeck).toFixed(1),
      },
      drcPass: gCon.backDRC.pass && gCon.frontDRC.pass,
      stepDefs: [
        { step: 1, title: '① 确立无领前领开深（无领座翻领）', formula: `前领开深=${dropCm}cm · 90°前中正交` },
        { step: 2, title: '② 领弧斜丝段捏收贴合隐省转入胸省', formula: `隐省收量=${cmm}mm · 领弧实缩 ${Math.max(0, rawNeck - conNeck).toFixed(1)}mm` },
        { step: 3, title: '③ 拷版微缩 2mm 内贴边并压坐倒线', formula: `实测前领弧=${(conNeck/10).toFixed(2)}cm · 零起空外翻` },
      ],
      annotations: { bp: gCon.bp },
    };
  }

  // ==================== 7. sleeveless_armhole ====================
  function solveSleevelessArmhole(userBody, params) {
    const body = defaultBody(userBody);
    const lift = params.ahLift ?? 1.5;
    const trim = params.shTrim ?? 1.2;
    const gBase = makeBodiceGeometry(body, { bustEase: 6 });
    const gSlvless = makeBodiceGeometry(body, { bustEase: 6, ahDrop: -lift, shTrim: trim });
    const ahNotch = segPointAt(gSlvless.frontSegs[2], 0.55);
    const internals = [
      ...makeBodiceDartInternals(gSlvless, 16),
      { p0: ahNotch, p1: gSlvless.bp, step: 3, style: 'slash', label: '袖窿防张口隐省 1cm' },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: '无袖后片', segs: gSlvless.backSegs, drc: gSlvless.backDRC, stroke: '#2D5A7B' },
        { name: '无袖前片（抬底+收肩）', segs: gSlvless.frontSegs, drc: gSlvless.frontDRC, stroke: '#3A6B52' },
      ],
      ghosts: [{ segs: gBase.backSegs, label: '有袖原版' }, { segs: gBase.frontSegs }],
      guides: gSlvless.guides, internals, notches: gSlvless.notches, grainlines: gSlvless.grainlines, rightAngles: gSlvless.rightAngles,
      dims: [{ p0: [gBase.backW + 14, gSlvless.ahDepth], p1: [gBase.backW + 14, gBase.ahDepth], label: `抬底 +${lift}cm` }],
      heroMetric: `有袖 AH ${(gBase.totalAH/10).toFixed(1)}cm → 无袖 ${(gSlvless.totalAH/10).toFixed(1)}cm`,
      metrics: {
        ahLift_cm: lift, shTrim_cm: trim,
        sleevedAH_cm: +(gBase.totalAH / 10).toFixed(2),
        sleevelessAH_cm: +(gSlvless.totalAH / 10).toFixed(2),
      },
      drcPass: gSlvless.backDRC.pass && gSlvless.frontDRC.pass,
      stepDefs: [
        { step: 1, title: '① 以有袖原型为基抬高袖窿底 1–2cm', formula: `抬高 +${lift}cm · 遮盖内衣侧翼防走光` },
        { step: 2, title: '② 肩端点微收 1–1.5cm 保肩头利落', formula: `收肩 -${trim}cm · 前后肩长差 ${gSlvless.shDiff.toFixed(2)}mm` },
        { step: 3, title: '③ 前袖窿收 0.8–1.2cm 隐省消张口', formula: `有袖 AH=${(gBase.totalAH/10).toFixed(1)}cm → 无袖 AH=${(gSlvless.totalAH/10).toFixed(1)}cm` },
      ],
      annotations: { bp: gSlvless.bp },
    };
  }

  // ==================== 8. sleeve_raglan ====================
  function solveRaglanKimono(userBody, params) {
    const body = defaultBody(userBody);
    const B = body.bust * 10, BL = body.backLen * 10;
    const pitch = params.pitchAngle ?? 34;
    const gussetCm = params.gusset ?? 3;
    const halfW = B / 4 + 24, slvL = 360, neckW = B / 12, neckD = 32;

    function buildKimono(pDeg) {
      const rad = deg2rad(pDeg);
      const pCF_top = [0, neckD], pSNP = [neckW, 0];
      const pCuffTop = [neckW + slvL * Math.cos(rad), slvL * Math.sin(rad)];
      const cuffW = 140;
      const pCuffBot = [pCuffTop[0] - cuffW * Math.sin(rad), pCuffTop[1] + cuffW * Math.cos(rad)];
      const pUnderarm = [halfW, B / 6 + 90];
      const pHemSide = [halfW, Math.max(BL + 60, pCuffBot[1] + 55)], pHemCF = [0, pHemSide[1]];
      const uCtrl1 = [Math.max(pUnderarm[0] + 18, (pCuffBot[0] + pUnderarm[0]) * 0.5), Math.max(pUnderarm[1] + 12, pCuffBot[1] + 10)];
      const uCtrl2 = [pUnderarm[0], Math.max(pUnderarm[1] + 28, uCtrl1[1] + 18)];
      return {
        pSNP, pCuffTop, pUnderarm, pHemSide,
        segs: [
          { id: 'r_neck', name: '前领窝', step: 1, type: 'C', p0: pCF_top, p1: [neckW * 0.5, neckD], p2: [neckW, neckD * 0.45], p3: pSNP },
          { id: 'r_top',  name: '连衣袖上斜线', step: 2, type: 'L', p0: pSNP, p1: pCuffTop },
          { id: 'r_cuff', name: '连袖袖口', step: 2, type: 'L', p0: pCuffTop, p1: pCuffBot },
          { id: 'r_uarm', name: '腋下圆弧与侧缝', step: 3, type: 'C', p0: pCuffBot, p1: uCtrl1, p2: uCtrl2, p3: pHemSide },
          { id: 'r_hem',  name: '下摆线', step: 1, type: 'L', p0: pHemSide, p1: pHemCF },
          { id: 'r_cf',   name: '前中线 CF', step: 1, type: 'L', p0: pHemCF, p1: pCF_top },
        ],
      };
    }

    const cur = buildKimono(pitch), base = buildKimono(34);
    const segs = cur.segs;
    const drc = evaluateContourDRC(segs, [
      { tan: [neckW * 0.5, 0], axis: [0, 1] },
      { tan: [cur.pHemSide[0], 0], axis: [0, 1] },
    ]);
    const pieces = [{ name: '连衣袖衣片 Kimono', segs, drc, stroke: '#8C4A32' }];
    if (gussetCm > 0) {
      const gx = halfW + 125, gy = BL - 20, gw = gussetCm * 10, gh = gw * 1.45;
      const gSegs = [
        { id: 'g1', name: '插角边1', step: 3, type: 'L', p0: [gx, gy - gh], p1: [gx + gw, gy] },
        { id: 'g2', name: '插角边2', step: 3, type: 'L', p0: [gx + gw, gy], p1: [gx, gy + gh] },
        { id: 'g3', name: '插角边3', step: 3, type: 'L', p0: [gx, gy + gh], p1: [gx - gw, gy] },
        { id: 'g4', name: '插角边4', step: 3, type: 'L', p0: [gx - gw, gy], p1: [gx, gy - gh] },
      ];
      pieces.push({ name: '腋下菱形插角', segs: gSegs, drc: evaluateContourDRC(gSegs, []), stroke: '#3A6B52' });
    }
    const guides = [
      { p0: [neckW, 0], p1: [neckW + 240, 0], label: `倾角 ${pitch}°` },
      { p0: [-14, B / 6 + 90], p1: [halfW + 30, B / 6 + 90], label: 'BL 胸围线' },
    ];
    const internals = [
      // Raglan seam reference curve from neck to underarm
      { p0: [neckW * 0.65, 16], p1: cur.pUnderarm, step: 2, style: 'dashed', label: '插肩分割线参考' },
    ];
    return {
      unit: 'mm', pieces,
      ghosts: Math.abs(pitch - 34) > 1 ? [{ segs: base.segs, label: '34°基准倾角' }] : [],
      guides, internals, notches: [], rightAngles: [{ pt: [0, neckD], u: [1, 0], v: [0, 1] }],
      grainlines: [makeGrainline(halfW * 0.45, 95, BL - 35, 0, '直纱')],
      dims: [{ p0: [0, cur.pHemSide[1] + 18], p1: [halfW, cur.pHemSide[1] + 18], label: `半宽 ${(halfW/10).toFixed(1)}cm` }],
      heroMetric: `袖倾角 ${pitch}° · 腋下弧 ${(segLen(segs[3])/10).toFixed(1)}cm · 插角 ${gussetCm}cm`,
      metrics: { pitchDeg: pitch, gussetHalfW_cm: gussetCm, underarmCurve_cm: +(segLen(segs[3]) / 10).toFixed(1) },
      drcPass: pieces.every(p => p.drc.pass),
      stepDefs: [
        { step: 1, title: '① 建立衣身中线与 90° 领窝', formula: `半胸宽=${(halfW/10).toFixed(1)}cm · 前中正交 90.0°` },
        { step: 2, title: '② 设定连衣袖倾角（宽松↔贴身）', formula: `袖倾角=${pitch}°（越平越自由，越陡越贴身）` },
        { step: 3, title: '③ 顺滑腋下圆弧与菱形插角补量', formula: `腋下弧长=${(segLen(segs[3])/10).toFixed(1)}cm · 插角余量=${gussetCm}cm` },
      ],
      annotations: {},
    };
  }

  // ==================== 9. hood_draft ====================
  function solveHoodDraft(userBody, params) {
    const body = defaultBody(userBody);
    const bodice = makeBodiceGeometry(body, { bustEase: 10 });
    const hH = (params.hoodH ?? 36) * 10;
    const hD = (params.hoodD ?? 26) * 10;
    const neckHalf = bodice.totalHalfNeck;

    const pFrontTop = [0, 0], pBackMid = [hD, hH * 0.68], pBackNeck = [hD - 18, hH];
    const pFrontNeck = [Math.max(10, hD - 18 - neckHalf * 0.92), hH - 24];
    const segs = [
      { id: 'h_face',  name: '帽口前缘 Face Edge', step: 1, type: 'L', p0: pFrontTop, p1: pFrontNeck },
      { id: 'h_bot',   name: '帽底装领弧 Neckline', step: 3, type: 'C', p0: pFrontNeck, p1: [hD * 0.45, hH + 8], p2: [hD * 0.78, hH + 4], p3: pBackNeck },
      { id: 'h_back',  name: '后颈弧 Back Neck', step: 2, type: 'C', p0: pBackNeck, p1: [hD + 4, hH * 0.85], p2: [hD, hH * 0.72], p3: pBackMid },
      { id: 'h_crown', name: '后脑顶圆弧 Crown', step: 2, type: 'C', p0: pBackMid, p1: [hD, hH * 0.14], p2: [hD * 0.72, 0], p3: pFrontTop },
    ];
    const drc = evaluateContourDRC(segs, [{ tan: [hD * 0.72, 0], axis: [0, 1] }]);
    const botArc = segLen(segs[1]);
    return {
      unit: 'mm',
      pieces: [{ name: '连衣帽侧片 Hood', segs, drc, stroke: '#2D5A7B' }],
      ghosts: [],
      guides: [
        { p0: [0, 0], p1: [hD, 0], label: '帽顶基准' },
        { p0: [hD, 0], p1: [hD, hH], label: '后脑基准' },
      ],
      internals: [{ p0: [18, 0], p1: [pFrontNeck[0] + 18, pFrontNeck[1]], step: 1, style: 'dashed', label: '帽口贴边 2cm' }],
      notches: [...makeNotchOnSeg(segs[1], 0.55, -1, 1, '肩缝对位')],
      grainlines: [makeGrainline(hD * 0.52, hH * 0.22, hH * 0.78, 0, '直纱')],
      rightAngles: [],
      dims: [
        { p0: [0, -16], p1: [hD, -16], label: `帽深 ${(hD/10).toFixed(0)}cm` },
        { p0: [hD + 18, 0], p1: [hD + 18, hH], label: `帽高 ${(hH/10).toFixed(0)}cm` },
      ],
      heroMetric: `帽高 ${(hH/10).toFixed(0)}cm · 帽深 ${(hD/10).toFixed(0)}cm · 帽底 ${(botArc/10).toFixed(1)}cm`,
      metrics: {
        hoodH_cm: +(hH / 10).toFixed(1), hoodD_cm: +(hD / 10).toFixed(1),
        hoodBottom_cm: +(botArc / 10).toFixed(2), bodiceHalfNeck_cm: +(neckHalf / 10).toFixed(2),
      },
      drcPass: drc.pass,
      stepDefs: [
        { step: 1, title: '① 建立帽高（34–38cm）与帽深矩形', formula: `帽高=${(hH/10).toFixed(0)}cm（防戴帽拽肩）· 帽深=${(hD/10).toFixed(0)}cm` },
        { step: 2, title: '② 后脑顶角修圆顺应枕骨球面', formula: `后顶光滑贝塞尔过渡（零 90° 精灵尖角）` },
        { step: 3, title: '③ 校核帽底弧长对齐衣身领窝', formula: `帽底实长=${(botArc/10).toFixed(2)}cm · 衣身半领窝=${(neckHalf/10).toFixed(2)}cm` },
      ],
      annotations: {},
    };
  }

  // ==================== 10. skirt_flare ====================
  function solveSkirtFlare(userBody, params) {
    const body = defaultBody(userBody);
    const W = body.waist * 10, H = body.hip * 10;
    const flareMm = (params.flare ?? 8) * 10;
    const tierStep = params.tierStep ?? 1.4;
    const skirtLen = 620, hipD = 190;
    const qW = W / 4 + 28, qH = H / 4 + 12;

    function buildSkirt(fl) {
      const pCF_w = [0, 0], pSide_w = [qW, -10], pSide_h = [qH, hipD];
      const pSide_hem = [qH + fl, skirtLen], pCF_hem = [0, skirtLen + fl * 0.08];
      return {
        pCF_hem, pSide_hem,
        segs: [
          { id: 'sk_w',    name: '前腰口弧 Waist', step: 1, type: 'C', p0: pCF_w, p1: [qW * 0.5, 0], p2: [qW * 0.82, -5], p3: pSide_w },
          { id: 'sk_hip',  name: '侧臀弧 Hip Curve', step: 2, type: 'C', p0: pSide_w, p1: [qH - 2, hipD * 0.42], p2: [qH, hipD * 0.72], p3: pSide_h },
          { id: 'sk_side', name: '裙侧缝 Side', step: 3, type: 'L', p0: pSide_h, p1: pSide_hem },
          { id: 'sk_hem',  name: 'A姿下摆弧 Hem', step: 3, type: 'C', p0: pSide_hem, p1: [(qH + fl) * 0.65, pCF_hem[1]], p2: [(qH + fl) * 0.35, pCF_hem[1]], p3: pCF_hem },
          { id: 'sk_cf',   name: '前中对折线 CF', step: 1, type: 'L', p0: pCF_hem, p1: pCF_w },
        ],
      };
    }
    const cur = buildSkirt(flareMm), base = buildSkirt(0);
    const segs = cur.segs;
    const drc = evaluateContourDRC(segs, [
      { tan: [qW * 0.5, 0], axis: [0, 1] },
      { tan: [(qH + flareMm) * 0.35, 0], axis: [0, 1] },
    ]);
    const hemArc = segLen(segs[3]);
    const dartX = qW * 0.48;
    const internals = [
      { p0: [dartX - 11, 0], p1: [dartX, 115], step: 1, style: 'dart', label: '腰省' },
      { p0: [dartX + 11, 0], p1: [dartX, 115], step: 1, style: 'dart' },
      { p0: [dartX, 115], p1: [dartX + flareMm * 0.45, skirtLen], step: 3, style: 'slash', label: '展摆剪开线' },
    ];
    return {
      unit: 'mm',
      pieces: [{ name: '女裙前片（A姿展开）', segs, drc, stroke: '#3A6B52' }],
      ghosts: flareMm > 2 ? [{ segs: base.segs, label: '直筒原裙' }] : [],
      guides: [{ p0: [-14, hipD], p1: [qH + flareMm + 16, hipD], label: 'HL 臀围线 (19cm)' }],
      internals, notches: [{ p0: [qH, hipD], p1: [qH - 8, hipD], label: '臀围刀口' }],
      grainlines: [makeGrainline(qW * 0.3, hipD + 40, skirtLen - 55, 0, '直纱')],
      rightAngles: [{ pt: [0, 0], u: [1, 0], v: [0, 1] }, { pt: cur.pCF_hem, u: [1, 0], v: [0, -1] }],
      dims: [
        { p0: [0, skirtLen + 26], p1: [qH + flareMm, skirtLen + 26], label: `1/4摆 ${(hemArc/10).toFixed(1)}cm（总 ${(hemArc*4/10).toFixed(0)}cm）` },
      ],
      heroMetric: `腰臀差 ${((H-W)/10).toFixed(1)}cm · 总摆围 ${(hemArc*4/10).toFixed(0)}cm · 塔裙 ${tierStep}×`,
      metrics: {
        waistHipDiff_cm: +((H - W) / 10).toFixed(1), flare_cm: +(flareMm / 10).toFixed(1),
        quarterHem_cm: +(hemArc / 10).toFixed(1), totalSweep_cm: +(hemArc * 4 / 10).toFixed(1), tierStep,
      },
      drcPass: drc.pass,
      stepDefs: [
        { step: 1, title: '① 锁定腰节线、臀围线与腰口 90° 正交', formula: `腰臀差=${((H-W)/10).toFixed(1)}cm · 净腰=${body.waist}cm / 净臀=${body.hip}cm` },
        { step: 2, title: '② 绘饱满圆顺侧臀弧防侧腰尖角', formula: `1/4臀宽=${(qH/10).toFixed(1)}cm · 臀深=19.0cm` },
        { step: 3, title: '③ 转省放摆与多层塔裙倍比展开', formula: `单侧放摆 +${(flareMm/10).toFixed(0)}cm · 实测总摆围=${(hemArc*4/10).toFixed(1)}cm · 塔裙层倍比=${tierStep}×` },
      ],
      annotations: {},
    };
  }

  // ==================== 11. culotte_draft ====================
  function solveCulotte(userBody, params) {
    const drop = params.dropCm ?? 1.8;
    const pleat = params.pleatCm ?? 8;
    const body = defaultBody(userBody);
    const H = body.hip * 10, W = body.waist * 10;
    const baseRise = H / 4 + 35;
    const riseD = baseRise + drop * 10, len = 660;
    const halfH = H / 4 + 16, flare = pleat * 10;
    const segs = [
      { id: 'cu_w',  name: '裙裤腰口（含遮褶）', step: 1, type: 'L', p0: [0, 0], p1: [W / 4 + 26 + flare * 0.4, 0] },
      { id: 'cu_s',  name: '外展侧缝', step: 3, type: 'L', p0: [W / 4 + 26 + flare * 0.4, 0], p1: [halfH + flare, len] },
      { id: 'cu_h',  name: '裙裤宽脚口', step: 3, type: 'L', p0: [halfH + flare, len], p1: [-55 - flare * 0.5, len] },
      { id: 'cu_in', name: '内侧展开缝', step: 2, type: 'L', p0: [-55 - flare * 0.5, len], p1: [-65, riseD] },
      { id: 'cu_cr', name: '降裆前裆弧', step: 2, type: 'C', p0: [-65, riseD], p1: [-6, riseD], p2: [0, riseD * 0.65], p3: [0, 0] },
    ];
    const drc = evaluateContourDRC(segs, []);
    return {
      unit: 'mm',
      pieces: [{ name: '裙裤前片 Culotte', segs, drc, stroke: '#3A6B52' }],
      ghosts: [],
      guides: [
        { p0: [-80, baseRise], p1: [halfH + flare + 14, baseRise], label: '原裤立裆线' },
        { p0: [-80, riseD], p1: [halfH + flare + 14, riseD], label: `降裆 +${drop}cm` },
      ],
      internals: [
        { p0: [flare * 0.35, 0], p1: [flare * 0.35, len], step: 1, style: 'dashed', label: '中线遮褶折痕' },
      ],
      notches: [{ p0: [flare * 0.35, 0], p1: [flare * 0.35, 8], label: '褶位刀口' }],
      grainlines: [makeGrainline(halfH * 0.5, riseD + 30, len - 50, 0, '直纱')],
      rightAngles: [],
      dims: [{ p0: [-55 - flare * 0.5, len + 20], p1: [halfH + flare, len + 20], label: `单管底摆 ${(segLen(segs[2])/10).toFixed(1)}cm` }],
      heroMetric: `降裆 +${drop}cm · 遮褶 ${pleat}cm · 单摆 ${(segLen(segs[2])/10).toFixed(1)}cm`,
      metrics: { drop_cm: drop, pleatFlare_cm: pleat, halfSweep_cm: +(segLen(segs[2]) / 10).toFixed(1), rise_cm: +(riseD / 10).toFixed(1) },
      drcPass: drc.pass,
      stepDefs: [
        { step: 1, title: '① 以西裤为基建立裙裤腰围与遮褶量', formula: `腰围=${body.waist}cm · 中线遮褶与展开=${pleat}cm` },
        { step: 2, title: '② 适度降裆 1–2.5cm 隐藏裤缝视觉', formula: `降裆 +${drop}cm · 立裆深=${(riseD/10).toFixed(1)}cm` },
        { step: 3, title: '③ 绕烫迹线对称展开裤腿下摆', formula: `单裤管底摆=${(segLen(segs[2])/10).toFixed(1)}cm · 静立如半裙` },
      ],
      annotations: {},
    };
  }

  // ==================== 12. shirt_blouse ====================
  function solveShirtBlouse(userBody, params) {
    const body = defaultBody(userBody);
    const placket = params.placket ?? 1.8;
    const yokeD = params.yokeDepth ?? 10;
    const g = makeBodiceGeometry(body, { bustEase: 10, placket, hemExt: 18 });
    const yokeY = g.bCB_top[1] + yokeD * 10;
    const cfTrueX = g.cfX - placket * 10;
    const internals = [
      // Back yoke seam + CB box pleat
      { p0: [0, yokeY], p1: [g.backW - 14, yokeY], step: 2, style: 'dart', label: `后过肩线 (${yokeD}cm)` },
      { p0: [16, yokeY], p1: [16, g.bBL], step: 2, style: 'dashed', label: '工字活褶' },
      // Front CF placket fold line + button ticks anchored at BP!
      { p0: [cfTrueX, g.fCB_top[1]], p1: [cfTrueX, g.fBL], step: 1, style: 'dashed', label: `前中扣位线 (+${placket}cm搭门)` },
    ];
    for (let k = -1; k <= 3; k++) {
      const by = g.bp[1] + k * 75;
      if (by > g.fCB_top[1] + 12 && by < g.fBL - 20) {
        internals.push({ p0: [cfTrueX - 5, by], p1: [cfTrueX + 5, by], step: 1, style: 'dart' });
      }
    }
    return {
      unit: 'mm',
      pieces: [
        { name: '衬衫后片（含后过肩）', segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: '衬衫前片（含搭门量）', segs: g.frontSegs, drc: g.frontDRC, stroke: '#3A6B52' },
      ],
      ghosts: [], guides: g.guides, internals, notches: g.notches, grainlines: g.grainlines, rightAngles: g.rightAngles,
      dims: [{ p0: [cfTrueX, g.fBL + 18], p1: [g.cfX, g.fBL + 18], label: `搭门 ${placket}cm` }],
      heroMetric: `搭门 +${placket}cm · 后过肩 ${yokeD}cm · AH ${(g.totalAH/10).toFixed(1)}cm`,
      metrics: { placket_cm: placket, yokeDepth_cm: yokeD, totalAH_cm: +(g.totalAH / 10).toFixed(2), shoulderDiff_mm: +g.shDiff.toFixed(3) },
      drcPass: g.backDRC.pass && g.frontDRC.pass && g.shDiff <= 0.1,
      stepDefs: [
        { step: 1, title: '① 女衬衫胸松量（+10cm）与门襟外放搭门', formula: `前中线外放搭门 +${placket}cm · BP 水平线锚定关键扣位` },
        { step: 2, title: '② 后片分割双层后过肩融肩胛省', formula: `过肩深=${yokeD}cm · 下口预留 2–4cm 工字活褶` },
        { step: 3, title: '③ 前后肩走线配对与袖窿核长', formula: `总袖窿 AH=${(g.totalAH/10).toFixed(2)}cm · 肩线差 ${g.shDiff.toFixed(2)}mm` },
      ],
      annotations: { bp: g.bp },
    };
  }

  // ==================== 13. dress_princess ====================
  function solveDressPrincess(userBody, params) {
    const body = defaultBody(userBody);
    const B = body.bust * 10, BL = body.backLen * 10;
    const waistIn = (params.waistIn ?? 2.8) * 10;
    const hemFlare = (params.hemFlare ?? 6) * 10;
    const fullLen = BL + 440;
    const cfW = B / 10 + 10;
    const sideW = B / 4 + 16 - cfW;
    const bpY = B / 6 + 90;

    const cfNeck = [0, 76], cfSNP = [Math.min(70, cfW - 22), 0], cfSh = [cfW + 8, 12];
    const cfBP = [cfW, bpY], cfWaist = [cfW - waistIn * 0.42, BL], cfHemR = [cfW + hemFlare * 0.4, fullLen], cfHemL = [0, fullLen];
    const pC1_top = [cfW + 5, bpY * 0.36], pC2_top = [cfW + 1, bpY * 0.72];
    const pC1_bot = [cfW - waistIn * 0.14, bpY + (BL - bpY) * 0.38], pC2_bot = [cfW - waistIn * 0.36, bpY + (BL - bpY) * 0.76];

    const cfSegs = [
      { id: 'pr_neck',  name: '前领窝', step: 1, type: 'C', p0: cfNeck, p1: [cfSNP[0] * 0.52, 76], p2: [cfSNP[0], 34], p3: cfSNP },
      { id: 'pr_sh1',   name: '内肩线', step: 1, type: 'L', p0: cfSNP, p1: cfSh },
      { id: 'pr_seam1', name: '公主线上段（至BP）', step: 2, type: 'C', p0: cfSh, p1: pC1_top, p2: pC2_top, p3: cfBP },
      { id: 'pr_seam2', name: '公主线中段（BP至腰）', step: 2, type: 'C', p0: cfBP, p1: pC1_bot, p2: pC2_bot, p3: cfWaist },
      { id: 'pr_seam3', name: '公主线下摆展缝', step: 3, type: 'L', p0: cfWaist, p1: cfHemR },
      { id: 'pr_hem1',  name: '前中下摆', step: 3, type: 'L', p0: cfHemR, p1: cfHemL },
      { id: 'pr_cf',    name: '前中线 CF', step: 1, type: 'L', p0: cfHemL, p1: cfNeck },
    ];

    const ox = 58;
    const sfSh = [cfSh[0] + ox, cfSh[1]];
    const sfSP = [Math.max(sfSh[0] + 42, cfW + sideW + ox - 18), 28];
    const sfAH = [Math.max(sfSP[0] + 22, cfW + sideW + ox), bpY - 22];
    const sfWaistOut = [Math.max(cfWaist[0] + ox + 42, sfAH[0] - waistIn * 0.42), BL];
    const sfHemOut = [Math.max(cfHemR[0] + ox + 55, sfAH[0] + hemFlare), fullLen];
    const sfHemIn = [cfHemR[0] + ox, fullLen], sfWaistIn = [cfWaist[0] + ox, BL], sfBP = [cfBP[0] + ox, bpY];

    const sfSegs = [
      { id: 'sf_sh',    name: '外肩线', step: 1, type: 'L', p0: sfSh, p1: sfSP },
      { id: 'sf_ah',    name: '前袖窿弧', step: 1, type: 'C', p0: sfSP, p1: [sfSP[0] - 12, bpY * 0.55], p2: [sfAH[0] - 28, sfAH[1]], p3: sfAH },
      { id: 'sf_side1', name: '侧腰收缝', step: 2, type: 'L', p0: sfAH, p1: sfWaistOut },
      { id: 'sf_side2', name: '侧摆外展缝', step: 3, type: 'L', p0: sfWaistOut, p1: sfHemOut },
      { id: 'sf_hem',   name: '侧片下摆', step: 3, type: 'L', p0: sfHemOut, p1: sfHemIn },
      { id: 'sf_p3',    name: '配对公主线下段', step: 3, type: 'L', p0: sfHemIn, p1: sfWaistIn },
      { id: 'sf_p2',    name: '配对公主线中段', step: 2, type: 'C', p0: sfWaistIn, p1: [pC2_bot[0] + ox, pC2_bot[1]], p2: [pC1_bot[0] + ox, pC1_bot[1]], p3: sfBP },
      { id: 'sf_p1',    name: '配对公主线上段', step: 2, type: 'C', p0: sfBP, p1: [pC2_top[0] + ox, pC2_top[1]], p2: [pC1_top[0] + ox, pC1_top[1]], p3: sfSh },
    ];

    const cfDRC = evaluateContourDRC(cfSegs, [{ tan: [36, 0], axis: [0, 1] }, { tan: [cfHemR[0] - cfHemL[0], 0], axis: [0, 1] }]);
    const sfDRC = evaluateContourDRC(sfSegs, []);
    const seamCF = segLen(cfSegs[2]) + segLen(cfSegs[3]) + segLen(cfSegs[4]);
    const seamSF = segLen(sfSegs[5]) + segLen(sfSegs[6]) + segLen(sfSegs[7]);
    const seamDiff = Math.abs(seamCF - seamSF);

    return {
      unit: 'mm',
      pieces: [
        { name: '公主线前中片 CF', segs: cfSegs, drc: cfDRC, stroke: '#2D5A7B' },
        { name: '公主线侧前片 Side', segs: sfSegs, drc: sfDRC, stroke: '#3A6B52' },
      ],
      ghosts: [],
      guides: [
        { p0: [-14, bpY], p1: [sfHemOut[0] + 14, bpY], label: 'BL 胸高线' },
        { p0: [-14, BL], p1: [sfHemOut[0] + 14, BL], label: 'WL 腰节线' },
      ],
      internals: [],
      notches: [
        { p0: cfBP, p1: [cfBP[0] - 8, cfBP[1]], label: 'BP对位刀口' },
        { p0: sfBP, p1: [sfBP[0] + 8, sfBP[1]] },
        { p0: cfWaist, p1: [cfWaist[0] - 8, cfWaist[1]], label: '腰节刀口' },
        { p0: sfWaistIn, p1: [sfWaistIn[0] + 8, sfWaistIn[1]] },
      ],
      grainlines: [
        makeGrainline(cfW * 0.45, bpY + 40, fullLen - 80, 0, '直纱'),
        makeGrainline((sfWaistIn[0] + sfWaistOut[0]) * 0.5, bpY + 40, fullLen - 80, 0, '直纱'),
      ],
      rightAngles: [{ pt: cfHemL, u: [1, 0], v: [0, -1] }],
      dims: [{ p0: [cfBP[0], bpY - 18], p1: [sfBP[0], bpY - 18], label: `拼缝走线差 ${seamDiff.toFixed(2)}mm` }],
      heroMetric: `公主缝 ${(seamCF/10).toFixed(1)}cm · 走线差 ${seamDiff.toFixed(2)}mm · 收腰 ${(waistIn/10).toFixed(1)}cm`,
      metrics: {
        princessSeam_cm: +(seamCF / 10).toFixed(2), seamTruingDiff_mm: +seamDiff.toFixed(4),
        waistIn_cm: +(waistIn / 10).toFixed(1), hemFlare_cm: +(hemFlare / 10).toFixed(1),
      },
      drcPass: cfDRC.pass && sfDRC.pass && seamDiff <= 0.1,
      stepDefs: [
        { step: 1, title: '① 对齐上下原型腰节线与 BP 锚点', formula: `净胸=${body.bust}cm / 净腰=${body.waist}cm · 无弹款锁后中隐拉至腰下 20cm` },
        { step: 2, title: '② 公主线贯穿 BP 融合胸腰省并走线校核', formula: `公主缝实长=${(seamCF/10).toFixed(2)}cm · 左右拼缝走线差 ${seamDiff.toFixed(3)}mm` },
        { step: 3, title: '③ 展开下摆并加标胸高/腰节刀口', formula: `腰节收量=${(waistIn/10).toFixed(1)}cm · 下摆外展 +${(hemFlare/10).toFixed(1)}cm` },
      ],
      annotations: { bp: cfBP },
    };
  }

  // ==================== 14. suit_lapel ====================
  function solveSuitLapel(userBody, params) {
    const body = defaultBody(userBody);
    const pad = params.padCm ?? 1.2;
    const lapelW = params.lapelW ?? 7.5;
    const g = makeBodiceGeometry(body, { bustEase: 12, shLift: pad, placket: 2.2, hemExt: 22 });
    const gNoPad = makeBodiceGeometry(body, { bustEase: 12, shLift: 0, placket: 2.2, hemExt: 22 });
    const breakPt = [g.cfX, g.BL - 20];
    const rollTop = [g.fSNP[0] + 18, 0];
    const lapelTip = [g.cfX - lapelW * 10, g.ahDepth - 30];
    const internals = [
      ...makeBodiceDartInternals(g, 14),
      { p0: rollTop, p1: breakPt, step: 3, style: 'dashed', label: '驳口折线 Roll Line' },
      { p0: rollTop, p1: lapelTip, step: 3, style: 'dart', label: `驳头宽 ${lapelW}cm` },
      { p0: lapelTip, p1: breakPt, step: 3, style: 'dart' },
      // Pocket welt
      { p0: [g.dxOff + 32, g.BL + 65], p1: [g.cfX - 52, g.BL + 65], step: 1, style: 'dart', label: '袋口' },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: '西服后片（含垫肩抬升）', segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: '西服前片（驳领窝势+0.3cm）', segs: g.frontSegs, drc: g.frontDRC, stroke: '#8C4A32' },
      ],
      ghosts: pad > 0.1 ? [{ segs: gNoPad.backSegs, label: '无垫肩原肩' }, { segs: gNoPad.frontSegs }] : [],
      guides: g.guides, internals, notches: g.notches, grainlines: g.grainlines, rightAngles: g.rightAngles,
      dims: [{ p0: [lapelTip[0], lapelTip[1] - 12], p1: [g.cfX, lapelTip[1] - 12], label: `驳头 ${lapelW}cm` }],
      heroMetric: `垫肩 +${pad}cm · 驳头 ${lapelW}cm · AH ${(g.totalAH/10).toFixed(1)}cm`,
      metrics: { padLift_cm: pad, lapelW_cm: lapelW, totalAH_cm: +(g.totalAH / 10).toFixed(2), shoulderDiff_mm: +g.shDiff.toFixed(3) },
      drcPass: g.backDRC.pass && g.frontDRC.pass && g.shDiff <= 0.1,
      stepDefs: [
        { step: 1, title: '① 叠加 10–14cm 内搭松量与四片框架', formula: `后宽=${(g.backW/10).toFixed(1)}cm · 前宽=${(g.frontW/10).toFixed(1)}cm` },
        { step: 2, title: '② 垫肩厚度同步抬高前后肩端点', formula: `垫肩抬升 +${pad}cm · 前后肩长差 ${g.shDiff.toFixed(2)}mm` },
        { step: 3, title: '③ 驳领宽与外缘 +0.3cm 窝势防反翘', formula: `驳头宽=${lapelW}cm · 总袖窿 AH=${(g.totalAH/10).toFixed(2)}cm` },
      ],
      annotations: { bp: g.bp },
    };
  }

  // ==================== 15. vest_waistcoat ====================
  function solveVestWaistcoat(userBody, params) {
    const body = defaultBody(userBody);
    const vCut = (params.vCut ?? 6) * 10;
    const tap = (params.waistTap ?? 2.8) * 10;
    const g = makeBodiceGeometry(body, { bustEase: 9, ahDrop: 1.5, hemExt: 14 });
    const f = g.frontSegs;
    const fSideHem = f[3].p1, fCFHem = f[4].p1;
    const vMid = [fCFHem[0] - 48, fCFHem[1] + vCut * 0.55];
    const vCF = [fCFHem[0], fCFHem[1] - vCut * 0.45];
    const vestFront = [
      f[0], f[1], f[2],
      { id: 'v_side', name: '马甲收腰侧缝', step: 2, type: 'L', p0: f[3].p0, p1: [fSideHem[0] + tap * 0.25, fSideHem[1]] },
      { id: 'v_hem1', name: '底摆斜尖左段', step: 3, type: 'L', p0: [fSideHem[0] + tap * 0.25, fSideHem[1]], p1: vMid },
      { id: 'v_hem2', name: '前中倒V切口', step: 3, type: 'L', p0: vMid, p1: vCF },
      { id: 'v_cf',   name: '马甲前门襟', step: 1, type: 'L', p0: vCF, p1: f[0].p0 },
    ];
    const vFrontDRC = evaluateContourDRC(vestFront, [{ tan: [f[0].p1[0] - f[0].p0[0], f[0].p1[1] - f[0].p0[1]], axis: [0, 1] }]);
    const internals = [
      ...makeBodiceDartInternals(g, 14),
      { p0: [0, g.BL], p1: [g.backW * 0.65, g.BL], step: 2, style: 'dashed', label: '后腰调节襻' },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: '马甲后片（含后腰调节襻）', segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: '马甲前片（倒V避腿底摆）', segs: vestFront, drc: vFrontDRC, stroke: '#8C4A32' },
      ],
      ghosts: [], guides: g.guides, internals, notches: g.notches, grainlines: g.grainlines, rightAngles: g.rightAngles,
      dims: [{ p0: [g.cfX + 18, vCF[1]], p1: [g.cfX + 18, vMid[1]], label: `倒V高 ${(vCut/10).toFixed(0)}cm` }],
      heroMetric: `倒V切口 ${(vCut/10).toFixed(0)}cm · 收腰 ${(tap/10).toFixed(1)}cm · AH ${(g.totalAH/10).toFixed(1)}cm`,
      metrics: { vCut_cm: +(vCut / 10).toFixed(1), waistTap_cm: +(tap / 10).toFixed(1), totalAH_cm: +(g.totalAH / 10).toFixed(2) },
      drcPass: g.backDRC.pass && vFrontDRC.pass,
      stepDefs: [
        { step: 1, title: '① 设定外搭马甲胸松量与内搭宽裕袖窿', formula: `总袖窿 AH=${(g.totalAH/10).toFixed(2)}cm · 容下衬衫袖不挤皱` },
        { step: 2, title: '② 侧腰与后腰调节襻收合腰身', formula: `收腰量=${(tap/10).toFixed(1)}cm` },
        { step: 3, title: '③ 前门襟底摆绘倒 V 切口坐姿不顶腿', formula: `倒 V 切口高=${(vCut/10).toFixed(1)}cm · 全里布止口缩 2mm` },
      ],
      annotations: { bp: g.bp },
    };
  }

  // ==================== 16. coat_outerwear ====================
  function solveCoatOuterwear(userBody, params) {
    const body = defaultBody(userBody);
    const ease = params.bustEase ?? 20;
    const drop = params.ahDrop ?? 2.8;
    const g = makeBodiceGeometry(body, { bustEase: ease, ahDrop: drop, placket: 6.5, hemExt: 48 });
    const lOffX = g.cfX + 75;
    const lBack = g.backSegs.map(s => {
      const mapPt = pt => [pt[0] + lOffX + (pt[0] > 1 ? 20 : 0), Math.min(pt[1], g.bBL - 20)];
      return s.type === 'C'
        ? { ...s, id: 'l_' + s.id, name: '里布' + s.name, step: 3, p0: mapPt(s.p0), p1: mapPt(s.p1), p2: mapPt(s.p2), p3: mapPt(s.p3) }
        : { ...s, id: 'l_' + s.id, name: '里布' + s.name, step: 3, p0: mapPt(s.p0), p1: mapPt(s.p1) };
    });
    const lDRC = evaluateContourDRC(lBack, []);
    const internals = [
      { p0: [g.cfX - 65, g.fCB_top[1]], p1: [g.cfX - 65, g.fBL], step: 1, style: 'dashed', label: '双排扣前中线 (+6.5cm)' },
      { p0: [lOffX + 20, g.bCB_top[1]], p1: [lOffX + 20, g.bBL - 20], step: 3, style: 'slash', label: '里布后中 +2cm 跳褶' },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: '大衣后片 Shell', segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: '大衣前片（宽搭门）', segs: g.frontSegs, drc: g.frontDRC, stroke: '#8C4A32' },
        { name: '后里布（+2cm跳褶/-2cm）', segs: lBack, drc: lDRC, stroke: '#6E4B7E' },
      ],
      ghosts: [], guides: g.guides, internals, notches: g.notches,
      grainlines: [...g.grainlines, makeGrainline(lOffX + g.backW * 0.55, g.ahDepth, g.bBL - 80, 0, '里布直纱')],
      rightAngles: g.rightAngles,
      dims: [{ p0: [lOffX, g.bBL - 20], p1: [lOffX, g.bBL], label: '底摆缩 2cm 防露里' }],
      heroMetric: `大衣松量 +${ease}cm · 袖窿降 ${drop}cm · 里布+2cm跳褶`,
      metrics: { bustEase_cm: ease, ahDrop_cm: drop, totalAH_cm: +(g.totalAH / 10).toFixed(2), liningCBpleat_cm: 2.0, liningHemShort_cm: 2.0 },
      drcPass: g.backDRC.pass && g.frontDRC.pass && lDRC.pass,
      stepDefs: [
        { step: 1, title: '① 叠加四层防寒叠穿松量（+16–26cm）', formula: `大衣胸围松量 +${ease}cm · 成品胸围=${(body.bust+ease).toFixed(0)}cm` },
        { step: 2, title: '② 同步加深袖窿 2–4cm 防内搭毛衣卡腋', formula: `袖窿加深 ${drop}cm · 总袖窿 AH=${(g.totalAH/10).toFixed(2)}cm` },
        { step: 3, title: '③ 派生全里布：后中 +2cm 跳褶、底摆短 2cm', formula: `里布后中活褶 2.0cm 防崩线 · 底摆缩 2.0cm 防露里` },
      ],
      annotations: { bp: g.bp },
    };
  }

  // ==================== 17. bra_corset ====================
  function solveBraCorset(userBody, params) {
    const body = defaultBody(userBody);
    const diff = params.cupDiff ?? 15;
    const bones = params.boningCnt ?? 8;
    const cupLbl = diff < 12 ? 'A杯' : (diff < 14.5 ? 'B杯' : (diff < 17 ? 'C杯' : (diff < 19.5 ? 'D杯' : 'E杯')));
    const cupW = 140 + (diff - 12) * 3.5;
    const cupH = 95 + (diff - 10) * 4.2;

    const cSegs = [
      { id: 'br_top', name: '下杯拼缝上弧', step: 2, type: 'C', p0: [0, 0], p1: [cupW * 0.35, -16], p2: [cupW * 0.65, -16], p3: [cupW, 0] },
      { id: 'br_bot', name: '钢圈承托底弧', step: 1, type: 'C', p0: [cupW, 0], p1: [cupW * 0.85, cupH], p2: [cupW * 0.15, cupH], p3: [0, 0] },
    ];
    const cDRC = evaluateContourDRC(cSegs, []);

    const cx = cupW + 76, cw = 130, ch = 260, cinch = Math.max(12, (body.bust - body.waist) * 1.4);
    const corSegs = [
      { id: 'co_top', name: '胸衣上口', step: 3, type: 'L', p0: [cx, 0], p1: [cx + cw, 0] },
      { id: 'co_r',   name: '塑身右弧缝', step: 3, type: 'C', p0: [cx + cw, 0], p1: [cx + cw - cinch, ch * 0.45], p2: [cx + cw - cinch, ch * 0.58], p3: [cx + cw, ch] },
      { id: 'co_bot', name: '胸衣下摆', step: 3, type: 'L', p0: [cx + cw, ch], p1: [cx, ch] },
      { id: 'co_l',   name: '塑身左弧缝', step: 3, type: 'C', p0: [cx, ch], p1: [cx + cinch * 0.5, ch * 0.58], p2: [cx + cinch * 0.5, ch * 0.45], p3: [cx, 0] },
    ];
    const corDRC = evaluateContourDRC(corSegs, []);
    const internals = [
      { p0: [cupW * 0.5, -12], p1: [cupW * 0.5, cupH * 0.74], step: 2, style: 'dart', label: 'T形杯中缝' },
      { p0: [cx + cw * 0.5, 0], p1: [cx + cw * 0.5, ch], step: 3, style: 'dashed', label: '纵向鱼骨通道' },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: `三片T形下杯 (${cupLbl})`, segs: cSegs, drc: cDRC, stroke: '#6E4B7E' },
        { name: `塑身衣鱼骨片 (${bones}骨)`, segs: corSegs, drc: corDRC, stroke: '#2D5A7B' },
      ],
      ghosts: [],
      guides: [{ p0: [cx - 12, ch * 0.52], p1: [cx + cw + 12, ch * 0.52], label: 'WL 收腰线' }],
      internals, notches: [], grainlines: [makeGrainline(cx + cw * 0.25, 35, ch - 35, 0, '低弹直纱')],
      rightAngles: [],
      dims: [{ p0: [0, cupH + 16], p1: [cupW, cupH + 16], label: `钢圈弧 ${(segLen(cSegs[1])/10).toFixed(1)}cm` }],
      heroMetric: `${cupLbl} (差 ${diff}cm) · 钢圈弧 ${(segLen(cSegs[1])/10).toFixed(1)}cm · ${bones}骨`,
      metrics: { cupDiff_cm: diff, cupLbl, wireArc_cm: +(segLen(cSegs[1]) / 10).toFixed(2), boningCnt: bones },
      drcPass: cDRC.pass && corDRC.pass,
      stepDefs: [
        { step: 1, title: '① 下胸围底带承托 80% 重量与钢圈弧', formula: `实测钢圈底弧=${(segLen(cSegs[1])/10).toFixed(2)}cm · 前中鸡心平贴胸骨` },
        { step: 2, title: '② 上下胸围差精确切分三维罩杯容积', formula: `差值=${diff}cm（${cupLbl}）· 下杯低弹承托` },
        { step: 3, title: '③ 塑身胸衣多片弧缝与纵向鱼骨通道', formula: `纵向 ${bones} 根鱼骨 · 后中留 4–6cm 平行系带隙` },
      ],
      annotations: {},
    };
  }

  // ==================== 18. lingerie_swim ====================
  function solveLingerieSwim(userBody, params) {
    const body = defaultBody(userBody);
    const ne = params.negEase ?? -12;
    const ang = params.grainAngle ?? 0;
    const len = 540;
    function makeSwim(pct) {
      const sc = 1 + pct / 100;
      const halfB = (body.bust / 4) * 10 * sc, halfW = (body.waist / 4) * 10 * sc, halfH = (body.hip / 4) * 10 * sc;
      return {
        halfB, halfH,
        segs: [
          { id: 'sw_top',  name: '胸口上缘', step: 1, type: 'L', p0: [0, 0], p1: [halfB, 0] },
          { id: 'sw_side', name: '胸腰臀侧曲线', step: 2, type: 'C', p0: [halfB, 0], p1: [halfW, len * 0.44], p2: [halfH, len * 0.72], p3: [halfH * 0.85, len] },
          { id: 'sw_crot', name: '底裆/下摆口', step: 3, type: 'L', p0: [halfH * 0.85, len], p1: [0, len] },
          { id: 'sw_cf',   name: '前中对折线 CF', step: 1, type: 'L', p0: [0, len], p1: [0, 0] },
        ],
      };
    }
    const cur = makeSwim(ne), net = makeSwim(0);
    const drc = evaluateContourDRC(cur.segs, [
      { tan: [cur.halfB, 0], axis: [0, 1] },
      { tan: [cur.halfH * 0.85, 0], axis: [0, 1] },
    ]);
    return {
      unit: 'mm',
      pieces: [{ name: ne < 0 ? `高弹负松量裁片 (${ne}%)` : `宽松正松量裁片 (+${ne}%)`, segs: cur.segs, drc, stroke: '#6E4B7E' }],
      ghosts: Math.abs(ne) > 0.5 ? [{ segs: net.segs, label: '0% 净体尺寸基准' }] : [],
      guides: [
        { p0: [-14, len * 0.44], p1: [Math.max(cur.halfH, net.halfH) + 18, len * 0.44], label: 'WL 腰线' },
        { p0: [-14, len * 0.72], p1: [Math.max(cur.halfH, net.halfH) + 18, len * 0.72], label: 'HL 臀线' },
      ],
      internals: [], notches: [],
      grainlines: [makeGrainline(cur.halfB * 0.48, len * 0.25, len * 0.65, ang, ang ? `${ang}°斜裁纱向` : '直纱')],
      rightAngles: [{ pt: [0, 0], u: [1, 0], v: [0, 1] }, { pt: [0, len], u: [1, 0], v: [0, -1] }],
      dims: [{ p0: [0, -18], p1: [cur.halfB, -18], label: `1/4胸片 ${(cur.halfB/10).toFixed(1)}cm (${ne}%)` }],
      heroMetric: `松量 ${ne}% · 纱向 ${ang}° · 1/4胸 ${(cur.halfB/10).toFixed(1)}cm`,
      metrics: { easePct: ne, grainDeg: ang, patternQuarterBust_cm: +(cur.halfB / 10).toFixed(2), patternQuarterHip_cm: +(cur.halfH / 10).toFixed(2) },
      drcPass: drc.pass,
      stepDefs: [
        { step: 1, title: '① 实测面料弹力锁定正/负松量比率', formula: `松量比率=${ne}% · 1/4胸片宽=${(cur.halfB/10).toFixed(1)}cm（净体 ${(body.bust/4).toFixed(1)}cm）` },
        { step: 2, title: '② 曲线顺应胸腰臀（45°斜裁自然垂坠）', formula: `排料纱向=${ang}° · 最大弹力向横向环绕围度` },
        { step: 3, title: '③ 校核底裆净宽与腿口弹性抽缩比', formula: `1/4臀片宽=${(cur.halfH/10).toFixed(1)}cm · 防下水兜水/勒痕` },
      ],
      annotations: {},
    };
  }

  // ==================== 19. evening_qipao ====================
  function solveEveningQipao(userBody, params) {
    const body = defaultBody(userBody);
    const colH = (params.collarH ?? 3.8) * 10;
    const dart = params.sideDart ?? 14;
    const slit = (params.slitH ?? 28) * 10;
    const g = makeBodiceGeometry(body, { bustEase: 5, hemExt: 52 });
    const slitY = Math.max(g.BL + 30, g.fBL - slit * 0.5);
    const internals = [
      // Traditional curved diagonal qipao placket (大襟弧线)
      { p0: g.fCB_top, p1: [g.dxOff + 22, g.ahDepth + 24], step: 2, style: 'dashed', label: '中式斜开大襟弧线' },
      // Side bust dart if dart > 0
      ...(dart > 0 ? [
        { p0: [g.dxOff, g.ahDepth + 35], p1: g.bp, step: 2, style: 'dart', label: `中西式侧胸省 ${dart}°` },
        { p0: [g.dxOff, g.ahDepth + 35 + dart * 1.4], p1: g.bp, step: 2, style: 'dart' },
      ] : []),
      // Side hem slit mark
      { p0: [g.dxOff + 4, slitY], p1: [g.dxOff + 24, slitY], step: 3, style: 'slash', label: `侧开衩顶 (${(slit/10).toFixed(0)}cm)` },
      // Waist stay tape line
      { p0: [0, g.BL], p1: [g.backW - 6, g.BL], step: 1, style: 'dashed', label: '无肩礼服腰节承重内带' },
    ];
    return {
      unit: 'mm',
      pieces: [
        { name: '礼服/旗袍后片', segs: g.backSegs, drc: g.backDRC, stroke: '#6E4B7E' },
        { name: '前片（大襟/侧省/开衩）', segs: g.frontSegs, drc: g.frontDRC, stroke: '#8C4A32' },
      ],
      ghosts: [], guides: g.guides, internals, notches: g.notches, grainlines: g.grainlines, rightAngles: g.rightAngles,
      dims: [{ p0: [g.dxOff - 18, slitY], p1: [g.dxOff - 18, g.fBL], label: `开衩 ${(slit/10).toFixed(0)}cm` }],
      heroMetric: `立领 ${(colH/10).toFixed(1)}cm · 侧省 ${dart}° · 开衩 ${(slit/10).toFixed(0)}cm`,
      metrics: { collarH_cm: +(colH / 10).toFixed(1), sideDartDeg: dart, slitH_cm: +(slit / 10).toFixed(0), totalAH_cm: +(g.totalAH / 10).toFixed(2) },
      drcPass: g.backDRC.pass && g.frontDRC.pass,
      stepDefs: [
        { step: 1, title: '① 无肩礼服锁自然腰节内带与鱼骨', formula: `腰节承重锚定 · 净腰=${body.waist}cm / 净胸=${body.bust}cm` },
        { step: 2, title: '② 中式立领起翘与平裁/中西式省道抉择', formula: `立领高=${(colH/10).toFixed(1)}cm · ${dart > 0 ? `中西式侧胸省 ${dart}°` : '传统平面连袖归拔'}` },
        { step: 3, title: '③ 核定旗袍侧开衩高度与坐姿步幅', formula: `侧摆开衩=${(slit/10).toFixed(0)}cm · 衩顶三角套结加固` },
      ],
      annotations: { bp: g.bp },
    };
  }

  // ==================== 20. anatomy_sizing ====================
  function solveAnatomyPosture(userBody, params) {
    const body = defaultBody(userBody);
    const postureMm = params.posture ?? 0;
    const shSlope = params.shoulderSlope ?? 20;
    const g = makeBodiceGeometry(body, {
      bustEase: 8,
      frontLenExtra: Math.max(0, postureMm),
      backLenExtra: Math.max(0, -postureMm),
      shLift: (20 - shSlope) * 0.12,
    });
    const gStd = makeBodiceGeometry(body, { bustEase: 8 });
    const label = postureMm > 4 ? '挺胸体（前补长）' : (postureMm < -4 ? '驼背体（后补长）' : '标准体（前后平衡）');
    return {
      unit: 'mm',
      pieces: [
        { name: `后片（后长 ${(g.bBL/10).toFixed(1)}cm）`, segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: `前片（前长 ${(g.fBL/10).toFixed(1)}cm）`, segs: g.frontSegs, drc: g.frontDRC, stroke: '#3A6B52' },
      ],
      ghosts: (Math.abs(postureMm) > 1 || Math.abs(shSlope - 20) > 0.5)
        ? [{ segs: gStd.backSegs, label: '标准体原版' }, { segs: gStd.frontSegs }] : [],
      guides: g.guides, internals: makeBodiceDartInternals(g, 16), notches: g.notches, grainlines: g.grainlines, rightAngles: g.rightAngles,
      dims: [
        { p0: [-22, 0], p1: [-22, g.bBL], label: `后长 ${(g.bBL/10).toFixed(1)}cm` },
        { p0: [g.cfX + 22, 0], p1: [g.cfX + 22, g.fBL], label: `前长 ${(g.fBL/10).toFixed(1)}cm` },
      ],
      heroMetric: `${label} · 肩斜 ${shSlope}° · 补长差 ${Math.abs(postureMm)}mm`,
      metrics: { postureLabel: label, postureMm, shSlopeDeg: shSlope, backLen_cm: +(g.bBL / 10).toFixed(1), frontLen_cm: +(g.fBL / 10).toFixed(1) },
      drcPass: g.backDRC.pass && g.frontDRC.pass,
      stepDefs: [
        { step: 1, title: '① 判定特体偏差方向（挺胸↔驼背）', formula: `${label} · 补长差=${Math.abs(postureMm)}mm` },
        { step: 2, title: '② 顺应真实肩斜调整肩端点与袖窿底', formula: `肩斜角=${shSlope}° · 消腋下八字褶或颈侧横褶` },
        { step: 3, title: '③ 恢复侧缝铅直与底摆水平平衡', formula: `后长=${(g.bBL/10).toFixed(1)}cm · 前长=${(g.fBL/10).toFixed(1)}cm` },
      ],
      annotations: { bp: g.bp },
    };
  }

  // ==================== 21. sizing_chart & 22. drafting_symbols ====================
  function solveSizingBlock(userBody, params) {
    const body = defaultBody(userBody);
    const effB = params.bustCm ?? body.bust;
    const effW = params.waistCm ?? body.waist;
    const diff = effB - effW;
    const cat = diff >= 19 ? 'Y体' : (diff >= 14 ? 'A体' : (diff >= 9 ? 'B体' : 'C体'));
    const g = makeBodiceGeometry({ ...body, bust: effB, waist: effW }, { bustEase: 10 });
    const gRef = makeBodiceGeometry({ ...body, bust: 84, waist: 68 }, { bustEase: 10 });
    return {
      unit: 'mm',
      pieces: [
        { name: `国标 ${body.height}/${effB}${cat} 后片`, segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: `国标 ${body.height}/${effB}${cat} 前片`, segs: g.frontSegs, drc: g.frontDRC, stroke: '#3A6B52' },
      ],
      ghosts: Math.abs(effB - 84) > 0.5 ? [{ segs: gRef.backSegs, label: '160/84A 标准参照' }, { segs: gRef.frontSegs }] : [],
      guides: g.guides, internals: makeBodiceDartInternals(g, 16), notches: g.notches, grainlines: g.grainlines, rightAngles: g.rightAngles,
      dims: [{ p0: [0, -18], p1: [g.backW, -18], label: `B=${effB}cm · W=${effW}cm` }],
      heroMetric: `国标 ${body.height}/${effB}${cat} · 胸腰差 ${diff}cm · AH ${(g.totalAH/10).toFixed(1)}cm`,
      metrics: { standardCode: `${body.height}/${effB}${cat}`, bustWaistDiff_cm: diff, shirtBust_cm: effB + 10, coatBust_cm: effB + 22 },
      drcPass: g.backDRC.pass && g.frontDRC.pass,
      stepDefs: [
        { step: 1, title: '① 计算胸腰差锚定国标号型代号', formula: `胸腰差=${diff}cm → ${body.height}/${effB}${cat}（1 inch = 2.54cm）` },
        { step: 2, title: '② 按品类阶梯叠加成衣松量', formula: `衬衫=${effB+10}cm · 西服=${effB+13}cm · 冬大衣=${effB+22}cm` },
        { step: 3, title: '③ 实时驱动全书原型纸样重算', formula: `当前实测总袖窿 AH=${(g.totalAH/10).toFixed(2)}cm` },
      ],
      annotations: { bp: g.bp },
    };
  }

  function solveDraftingSymbols(userBody, params) {
    const body = defaultBody(userBody);
    const seamMm = (params.seamCm ?? 1.0) * 10;
    const deg = params.cornerDeg ?? 90;
    const g = makeBodiceGeometry(body, { bustEase: 8 });
    const sOff = seamMm;
    const w = g.backW, h = g.bBL;
    const seamSegs = [
      { id: 'sa_1', name: '上口毛板缝份', step: 3, type: 'L', p0: [-sOff, -sOff], p1: [w + sOff, -sOff] },
      { id: 'sa_2', name: '侧边毛板缝份', step: 3, type: 'L', p0: [w + sOff, -sOff], p1: [w + sOff, h + sOff * 2.5] },
      { id: 'sa_3', name: '下摆宽折边缝份', step: 3, type: 'L', p0: [w + sOff, h + sOff * 2.5], p1: [-sOff, h + sOff * 2.5] },
      { id: 'sa_4', name: '后中缝份', step: 3, type: 'L', p0: [-sOff, h + sOff * 2.5], p1: [-sOff, -sOff] },
    ];
    const saDRC = evaluateContourDRC(seamSegs, []);
    return {
      unit: 'mm',
      pieces: [
        { name: '净样板 Net Pattern', segs: g.backSegs, drc: g.backDRC, stroke: '#2D5A7B' },
        { name: `工业毛板框 (+${(seamMm/10).toFixed(1)}cm缝份)`, segs: seamSegs, drc: saDRC, stroke: '#8C4A32' },
      ],
      ghosts: [], guides: g.guides.slice(0, 2), internals: [], notches: g.notches.slice(0, 2),
      grainlines: [g.grainlines[0]], rightAngles: g.rightAngles.slice(0, 2),
      dims: [{ p0: [w, h * 0.5], p1: [w + sOff, h * 0.5], label: `缝份 ${(seamMm/10).toFixed(1)}cm` }],
      heroMetric: `90° 正交误差 ${g.backDRC.maxOrthoErrDeg}° · 缝份 +${(seamMm/10).toFixed(1)}cm`,
      metrics: { cornerDeg: deg, seam_cm: +(seamMm / 10).toFixed(1), hemSeam_cm: +(seamMm * 2.5 / 10).toFixed(1), orthoErrDeg: g.backDRC.maxOrthoErrDeg },
      drcPass: g.backDRC.pass && saDRC.pass,
      stepDefs: [
        { step: 1, title: '① 校核前/后中对称轴 90° 正交切线', formula: `实测正交误差=${g.backDRC.maxOrthoErrDeg}°（标准 ≤ 0.5°）` },
        { step: 2, title: '② 标注直纱双箭头、对折符与单双刀口', formula: `前单刀口 / 后双刀口 · 杜绝左右袖装反` },
        { step: 3, title: '③ 分层加放工业生产缝份', formula: `常规缝份 +${(seamMm/10).toFixed(1)}cm · 下摆折边 +${(seamMm*2.5/10).toFixed(1)}cm` },
      ],
      annotations: {},
    };
  }

  function solveByKey(svgKey, userBody, params) {
    const p = params || {};
    switch (svgKey) {
      case 'block_bodice':       return solveBasicBodice(userBody, p);
      case 'dart_transfer':      return solveDartTransfer(userBody, p);
      case 'sleeve_setin':       return solveSetInSleeve(userBody, p);
      case 'trouser_crotch':     return solveTrouserVol3P70(userBody, p);
      case 'collar_stand':       return solveCollarStand(userBody, p);
      case 'collarless_contour': return solveCollarlessContour(userBody, p);
      case 'sleeveless_armhole': return solveSleevelessArmhole(userBody, p);
      case 'sleeve_raglan':      return solveRaglanKimono(userBody, p);
      case 'hood_draft':         return solveHoodDraft(userBody, p);
      case 'skirt_flare':        return solveSkirtFlare(userBody, p);
      case 'culotte_draft':      return solveCulotte(userBody, p);
      case 'shirt_blouse':       return solveShirtBlouse(userBody, p);
      case 'dress_princess':     return solveDressPrincess(userBody, p);
      case 'suit_lapel':         return solveSuitLapel(userBody, p);
      case 'vest_waistcoat':     return solveVestWaistcoat(userBody, p);
      case 'coat_outerwear':     return solveCoatOuterwear(userBody, p);
      case 'bra_corset':         return solveBraCorset(userBody, p);
      case 'lingerie_swim':      return solveLingerieSwim(userBody, p);
      case 'evening_qipao':      return solveEveningQipao(userBody, p);
      case 'anatomy_sizing':     return solveAnatomyPosture(userBody, p);
      case 'sizing_chart':       return solveSizingBlock(userBody, p);
      case 'drafting_symbols':   return solveDraftingSymbols(userBody, p);
      default:                   return solveBasicBodice(userBody, p);
    }
  }

  // ==================== ARCHITECTURAL SVG RENDERER ====================
  function renderSolvedSVG(solved, opts) {
    const o = opts || {};
    const activeStep = o.activeStep || 0;
    const forExport = !!o.forExport;
    const showGhost = o.showGhost !== false;
    const showSeam = !!o.showSeam;
    const showAnnotations = o.showAnnotations !== false;
    const seamMm = Number(o.seamMm || 10);

    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    function expandPt(pt) {
      if (pt[0] < minX) minX = pt[0];
      if (pt[0] > maxX) maxX = pt[0];
      if (pt[1] < minY) minY = pt[1];
      if (pt[1] > maxY) maxY = pt[1];
    }
    for (const pc of solved.pieces) for (const pt of pc.drc.poly) expandPt(pt);
    if (showGhost && !forExport) {
      for (const gh of (solved.ghosts || [])) for (const pt of polyFromSegments(gh.segs, 10)) expandPt(pt);
    }

    const pad = forExport ? (showSeam ? 32 : 24) : 52;
    const padR = forExport ? pad : 92;
    const vx = minX - pad, vy = minY - pad;
    const vw = (maxX - minX) + pad + padR;
    const vh = (maxY - minY) + pad * 2 + (forExport ? 22 : 34);
    const baseFs = clamp(vw / 44, 10, 17);

    const defs = forExport ? '' : `
      <defs>
        <pattern id="cad-mm-minor" width="10" height="10" patternUnits="userSpaceOnUse">
          <path d="M 10 0 L 0 0 0 10" fill="none" stroke="#EDE8DC" stroke-width="0.55" />
        </pattern>
        <pattern id="cad-mm-major" width="50" height="50" patternUnits="userSpaceOnUse">
          <rect width="50" height="50" fill="url(#cad-mm-minor)" />
          <path d="M 50 0 L 0 0 0 50" fill="none" stroke="#DFD8C8" stroke-width="0.95" />
        </pattern>
      </defs>
      <rect x="${vx.toFixed(1)}" y="${vy.toFixed(1)}" width="${vw.toFixed(1)}" height="${vh.toFixed(1)}" fill="url(#cad-mm-major)" />
    `;

    let body = '';

    // 1. Construction Grid / Datum Lines
    if (!forExport && showAnnotations && (solved.guides || []).length) {
      body += '<g class="layer-guides" pointer-events="none">';
      for (const gd of solved.guides) {
        body += `<line x1="${gd.p0[0].toFixed(1)}" y1="${gd.p0[1].toFixed(1)}" x2="${gd.p1[0].toFixed(1)}" y2="${gd.p1[1].toFixed(1)}" stroke="#9C9589" stroke-width="0.95" stroke-dasharray="5 4" />`;
        if (gd.label) {
          const isHoriz = Math.abs(gd.p1[1] - gd.p0[1]) < Math.abs(gd.p1[0] - gd.p0[0]);
          const lx = isHoriz ? gd.p1[0] + 4 : gd.p0[0] + 4;
          const ly = isHoriz ? gd.p1[1] + 3 : gd.p0[1] - 4;
          body += `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" font-size="${(baseFs * 0.76).toFixed(1)}" fill="#7A7368">${escXml(gd.label)}</text>`;
        }
      }
      body += '</g>';
    }

    // 2. Original Sloper Ghost Overlay (live morph diff!)
    if (!forExport && showGhost && (solved.ghosts || []).length) {
      body += '<g class="layer-ghost" pointer-events="none">';
      for (const gh of solved.ghosts) {
        const d = pathDFromSegments(gh.segs, true);
        body += `<path d="${d}" fill="rgba(45,90,123,0.04)" stroke="#6B859C" stroke-width="1.35" stroke-dasharray="6 4" stroke-opacity="0.72" />`;
      }
      body += '</g>';
    }

    // 3. Pattern Pieces (Cut + Optional Seam Allowance + Hoverable Segments)
    for (const pc of solved.pieces) {
      const fullD = pathDFromSegments(pc.segs, true);
      body += `<g data-piece="${escXml(pc.name)}">`;
      if (showSeam) {
        const saPoly = offsetPolygonOutward(pc.drc.poly, seamMm);
        const saD = polyToClosedD(saPoly);
        body += `<path data-seam-allowance="1" d="${saD}" fill="none" stroke="#8C4A32" stroke-width="${forExport ? 0.35 : 1.15}" stroke-dasharray="5 3" stroke-opacity="0.82" />`;
      }
      if (forExport) {
        body += `<path data-export-contour="1" d="${fullD}" fill="none" stroke="${pc.stroke}" stroke-width="0.5" />`;
      } else {
        body += `<path d="${fullD}" fill="#FFFFFF" fill-opacity="0.93" stroke="none" />`;
        for (const seg of pc.segs) {
          const isHi = activeStep > 0 && seg.step === activeStep;
          const isDim = activeStep > 0 && seg.step !== activeStep;
          const d = pathDFromSegments([seg], false);
          const lenMm = segLen(seg);
          const segLabel = seg.name || seg.id;
          // Invisible wider hit area for effortless hover inspection!
          body += `<path class="cad-seg-hit" data-step="${seg.step}" data-seg="${escXml(seg.id)}" data-seg-name="${escXml(segLabel)}" data-len-mm="${lenMm.toFixed(2)}" d="${d}" fill="none" stroke="transparent" stroke-width="14" style="cursor:pointer;" />`;
          body += `<path class="cad-seg-vis" data-step="${seg.step}" data-seg="${escXml(seg.id)}" d="${d}" fill="none" stroke="${isHi ? '#B42318' : pc.stroke}" stroke-width="${isHi ? 3.4 : 2.0}" stroke-opacity="${isDim ? 0.30 : 1.0}" stroke-linecap="round" pointer-events="none" />`;
        }
      }
      const bb = pc.drc.bbox;
      const fs = clamp(baseFs * 0.96, 10, 16);
      const halo = 'paint-order="stroke" stroke="#FFFFFF" stroke-width="4.5" stroke-linejoin="round"';
      body += `<text x="${bb.cx.toFixed(1)}" y="${(bb.cy - 2).toFixed(1)}" text-anchor="middle" font-size="${fs.toFixed(1)}" font-weight="700" fill="${pc.stroke}" ${halo} pointer-events="none">${escXml(pc.name)}</text>`;
      body += `<text x="${bb.cx.toFixed(1)}" y="${(bb.cy + fs * 1.25).toFixed(1)}" text-anchor="middle" font-size="${(fs * 0.78).toFixed(1)}" fill="#6B655B" ${halo} pointer-events="none">周长 ${(pc.drc.perimeterMm / 10).toFixed(1)}cm</text>`;
      body += `</g>`;
    }

    // 4. Internal Features (Darts, Slash Rays, Plackets, Yokes)
    if ((solved.internals || []).length) {
      body += '<g class="layer-internals" pointer-events="none">';
      for (const it of solved.internals) {
        const isHi = !forExport && activeStep > 0 && it.step === activeStep;
        const col = isHi ? '#B42318' : (it.style === 'slash' ? '#B45309' : (it.style === 'dart' ? '#3A6B52' : '#7A7368'));
        const dash = it.style === 'dart' ? '' : (it.style === 'slash' ? '4 3' : '3 3');
        const sw = forExport ? 0.35 : (isHi ? 2.4 : 1.35);
        body += `<line x1="${it.p0[0].toFixed(1)}" y1="${it.p0[1].toFixed(1)}" x2="${it.p1[0].toFixed(1)}" y2="${it.p1[1].toFixed(1)}" stroke="${col}" stroke-width="${sw}" ${dash ? `stroke-dasharray="${dash}"` : ''} />`;
        if (!forExport && showAnnotations && it.label) {
          const mp = lerpPt(it.p0, it.p1, 0.5);
          body += `<text x="${(mp[0] + 4).toFixed(1)}" y="${(mp[1] - 3).toFixed(1)}" font-size="${(baseFs * 0.74).toFixed(1)}" fill="${col}" font-weight="600" paint-order="stroke" stroke="#FFFFFF" stroke-width="3.6" stroke-linejoin="round">${escXml(it.label)}</text>`;
        }
      }
      body += '</g>';
    }

    // 5. ASTM Alignment Notches & 90° Right-Angle Symbols
    if ((solved.notches || []).length) {
      body += '<g class="layer-notches" pointer-events="none">';
      for (const nt of solved.notches) {
        body += `<line x1="${nt.p0[0].toFixed(1)}" y1="${nt.p0[1].toFixed(1)}" x2="${nt.p1[0].toFixed(1)}" y2="${nt.p1[1].toFixed(1)}" stroke="#B42318" stroke-width="${forExport ? 0.45 : 1.8}" />`;
      }
      body += '</g>';
    }
    if (!forExport && showAnnotations && (solved.rightAngles || []).length) {
      body += '<g class="layer-ortho" pointer-events="none">';
      const sz = 9;
      for (const ra of solved.rightAngles) {
        const p1 = [ra.pt[0] + ra.u[0] * sz, ra.pt[1] + ra.u[1] * sz];
        const p2 = [p1[0] + ra.v[0] * sz, p1[1] + ra.v[1] * sz];
        const p3 = [ra.pt[0] + ra.v[0] * sz, ra.pt[1] + ra.v[1] * sz];
        body += `<polyline points="${p1[0].toFixed(1)},${p1[1].toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)} ${p3[0].toFixed(1)},${p3[1].toFixed(1)}" fill="none" stroke="#2D6A4F" stroke-width="1.2" />`;
      }
      body += '</g>';
    }

    // 6. Industrial Grainline Double-Arrows
    if ((solved.grainlines || []).length && (forExport || showAnnotations)) {
      body += '<g class="layer-grain" pointer-events="none">';
      for (const gl of solved.grainlines) {
        const dx = gl.p1[0] - gl.p0[0], dy = gl.p1[1] - gl.p0[1];
        const l = Math.hypot(dx, dy) || 1;
        const ux = dx / l, uy = dy / l, nx = -uy, ny = ux;
        const a = 7, w = 3.2;
        const a0L = [gl.p0[0] + ux * a + nx * w, gl.p0[1] + uy * a + ny * w];
        const a0R = [gl.p0[0] + ux * a - nx * w, gl.p0[1] + uy * a - ny * w];
        const a1L = [gl.p1[0] - ux * a + nx * w, gl.p1[1] - uy * a + ny * w];
        const a1R = [gl.p1[0] - ux * a - nx * w, gl.p1[1] - uy * a - ny * w];
        const sw = forExport ? 0.35 : 1.05;
        body += `<line x1="${gl.p0[0].toFixed(1)}" y1="${gl.p0[1].toFixed(1)}" x2="${gl.p1[0].toFixed(1)}" y2="${gl.p1[1].toFixed(1)}" stroke="#6B655B" stroke-width="${sw}" />`;
        body += `<polyline points="${a0L[0].toFixed(1)},${a0L[1].toFixed(1)} ${gl.p0[0].toFixed(1)},${gl.p0[1].toFixed(1)} ${a0R[0].toFixed(1)},${a0R[1].toFixed(1)}" fill="none" stroke="#6B655B" stroke-width="${sw}" />`;
        body += `<polyline points="${a1L[0].toFixed(1)},${a1L[1].toFixed(1)} ${gl.p1[0].toFixed(1)},${gl.p1[1].toFixed(1)} ${a1R[0].toFixed(1)},${a1R[1].toFixed(1)}" fill="none" stroke="#6B655B" stroke-width="${sw}" />`;
        if (!forExport && gl.label) {
          const mp = lerpPt(gl.p0, gl.p1, 0.22);
          body += `<text x="${(mp[0] + 5).toFixed(1)}" y="${mp[1].toFixed(1)}" font-size="${(baseFs * 0.72).toFixed(1)}" fill="#8B857B">${escXml(gl.label)}</text>`;
        }
      }
      body += '</g>';
    }

    // 7. Live Architectural Dimension Callouts
    if (!forExport && showAnnotations && (solved.dims || []).length) {
      body += '<g class="layer-dims" pointer-events="none">';
      for (const dm of solved.dims) {
        const dx = dm.p1[0] - dm.p0[0], dy = dm.p1[1] - dm.p0[1];
        const l = Math.hypot(dx, dy);
        if (l < 1) continue;
        const nx = -dy / l, ny = dx / l;
        const off = dm.offset || 0;
        const a = [dm.p0[0] + nx * off, dm.p0[1] + ny * off];
        const b = [dm.p1[0] + nx * off, dm.p1[1] + ny * off];
        const mp = lerpPt(a, b, 0.5);
        body += `<line x1="${a[0].toFixed(1)}" y1="${a[1].toFixed(1)}" x2="${b[0].toFixed(1)}" y2="${b[1].toFixed(1)}" stroke="#1A1815" stroke-width="0.95" stroke-opacity="0.72" />`;
        body += `<line x1="${(a[0]-nx*3.5).toFixed(1)}" y1="${(a[1]-ny*3.5).toFixed(1)}" x2="${(a[0]+nx*3.5).toFixed(1)}" y2="${(a[1]+ny*3.5).toFixed(1)}" stroke="#1A1815" stroke-width="1.1" />`;
        body += `<line x1="${(b[0]-nx*3.5).toFixed(1)}" y1="${(b[1]-ny*3.5).toFixed(1)}" x2="${(b[0]+nx*3.5).toFixed(1)}" y2="${(b[1]+ny*3.5).toFixed(1)}" stroke="#1A1815" stroke-width="1.1" />`;
        body += `<text x="${(mp[0] + (Math.abs(dx) < 5 ? 6 : 0)).toFixed(1)}" y="${(mp[1] - 4).toFixed(1)}" text-anchor="${Math.abs(dx) < 5 ? 'start' : 'middle'}" font-size="${(baseFs * 0.78).toFixed(1)}" font-weight="600" fill="#1A1815" paint-order="stroke" stroke="#FAF8F2" stroke-width="3.5" stroke-linejoin="round">${escXml(dm.label)}</text>`;
      }
      body += '</g>';
    }

    // 8. BP Apex Anchor
    if (solved.annotations && solved.annotations.bp) {
      const bp = solved.annotations.bp;
      body += `<circle cx="${bp[0].toFixed(1)}" cy="${bp[1].toFixed(1)}" r="4.5" fill="#B42318" stroke="#FFFFFF" stroke-width="1.4" />`;
      body += `<text x="${(bp[0] + 8).toFixed(1)}" y="${(bp[1] + 4).toFixed(1)}" font-size="${(baseFs * 0.85).toFixed(1)}" font-weight="700" fill="#B42318">BP</text>`;
    }

    // 9. Calibrated 10 cm (100 mm) Graphic Scale Bar
    const sbX = vx + 16, sbY = vy + vh - 14;
    const sbFs = clamp(baseFs * 0.82, 9.5, 14);
    body += `
      <g class="layer-scalebar" pointer-events="none">
        <line x1="${sbX.toFixed(1)}" y1="${sbY.toFixed(1)}" x2="${(sbX + 100).toFixed(1)}" y2="${sbY.toFixed(1)}" stroke="#1A1815" stroke-width="2" />
        <line x1="${sbX.toFixed(1)}" y1="${(sbY - 4).toFixed(1)}" x2="${sbX.toFixed(1)}" y2="${(sbY + 4).toFixed(1)}" stroke="#1A1815" stroke-width="1.5" />
        <line x1="${(sbX + 50).toFixed(1)}" y1="${(sbY - 2.5).toFixed(1)}" x2="${(sbX + 50).toFixed(1)}" y2="${(sbY + 2.5).toFixed(1)}" stroke="#1A1815" stroke-width="1.1" />
        <line x1="${(sbX + 100).toFixed(1)}" y1="${(sbY - 4).toFixed(1)}" x2="${(sbX + 100).toFixed(1)}" y2="${(sbY + 4).toFixed(1)}" stroke="#1A1815" stroke-width="1.5" />
        <text x="${(sbX + 108).toFixed(1)}" y="${(sbY + 4).toFixed(1)}" font-size="${sbFs.toFixed(1)}" fill="#1A1815">10 cm (1:1 实尺)</text>
      </g>
    `;

    const dimsAttr = forExport ? `width="${vw.toFixed(2)}mm" height="${vh.toFixed(2)}mm"` : `width="100%" height="100%"`;
    return `<svg xmlns="http://www.w3.org/2000/svg" ${dimsAttr} viewBox="${vx.toFixed(2)} ${vy.toFixed(2)} ${vw.toFixed(2)} ${vh.toFixed(2)}" data-vb="${vx.toFixed(2)} ${vy.toFixed(2)} ${vw.toFixed(2)} ${vh.toFixed(2)}" style="display:block;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;">${defs}${body}</svg>`;
  }

  // ==================== INDUSTRIAL ASTM R12 ASCII DXF EXPORTER ====================
  function exportSolvedDXF(solved, opts) {
    const o = opts || {};
    const includeSeam = o.includeSeam !== false;
    const seamMm = Number(o.seamMm || 10);
    // Invert Y axis so DXF uses standard Cartesian Y-up millimeter coordinates
    const lines = [
      '0', 'SECTION', '2', 'HEADER',
      '9', '$ACADVER', '1', 'AC1015',
      '9', '$INSUNITS', '70', '4', // 4 = Millimeters
      '0', 'ENDSEC',
      '0', 'SECTION', '2', 'ENTITIES',
    ];
    function addClosedPoly(layer, pts) {
      const clean = [];
      for (const p of pts) {
        if (!clean.length || dist(clean[clean.length - 1], p) > 0.05) clean.push(p);
      }
      if (clean.length > 2 && dist(clean[0], clean[clean.length - 1]) < 0.05) clean.pop();
      if (clean.length < 3) return;
      lines.push('0', 'LWPOLYLINE', '8', String(layer), '90', String(clean.length), '70', '1');
      for (const p of clean) {
        lines.push('10', p[0].toFixed(3), '20', (-p[1]).toFixed(3));
      }
    }
    function addLine(layer, p0, p1) {
      lines.push(
        '0', 'LINE', '8', String(layer),
        '10', p0[0].toFixed(3), '20', (-p0[1]).toFixed(3),
        '11', p1[0].toFixed(3), '21', (-p1[1]).toFixed(3)
      );
    }
    // Layer 1 = Cut / Net Contour (ASTM D6673), Layer 11 = Seam Allowance, Layer 4 = Notches, Layer 8 = Grainline, Layer 5 = Internals
    for (const pc of solved.pieces) {
      addClosedPoly('1', pc.drc.poly);
      if (includeSeam) {
        addClosedPoly('11', offsetPolygonOutward(pc.drc.poly, seamMm));
      }
    }
    for (const nt of (solved.notches || [])) addLine('4', nt.p0, nt.p1);
    for (const gl of (solved.grainlines || [])) addLine('8', gl.p0, gl.p1);
    for (const it of (solved.internals || [])) addLine('5', it.p0, it.p1);
    lines.push('0', 'ENDSEC', '0', 'EOF');
    return lines.join('\n') + '\n';
  }

  global.PatternCAD = {
    ALL_KEYS: [
      'block_bodice', 'dart_transfer', 'sleeve_setin', 'trouser_crotch',
      'collar_stand', 'collarless_contour', 'sleeveless_armhole', 'sleeve_raglan',
      'hood_draft', 'skirt_flare', 'culotte_draft', 'shirt_blouse',
      'dress_princess', 'suit_lapel', 'vest_waistcoat', 'coat_outerwear',
      'bra_corset', 'lingerie_swim', 'evening_qipao', 'anatomy_sizing',
      'sizing_chart', 'drafting_symbols',
    ],
    DART_TARGETS,
    solveByKey,
    renderSolvedSVG,
    exportSolvedDXF,
    cubicLength,
    rotateAround,
    evaluateContourDRC,
    offsetPolygonOutward,
  };
})(typeof window !== 'undefined' ? window : globalThis);
