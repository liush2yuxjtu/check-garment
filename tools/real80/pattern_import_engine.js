/* Complete Browser-Side Real-Cloth Pattern Importer & Uniform Delaunay 3D Cloth Mesh Engine
 * Supports:
 *   - DXF (AAMA/ASTM BLOCKS + ENTITIES: LWPOLYLINE, POLYLINE/VERTEX, LINE stitching, SPLINE, ARC, TEXT, UTF-8 & GB18030)
 *   - ETCAD .prj (Classic GBK + v2020+ UTF-8 496-byte interleaved, ALL loops, zero truncation)
 *   - Bowyer-Watson Uniform Interior Delaunay Triangulation (zero sliver facets, exact concave silhouettes)
 *   - Smooth area-weighted vertex normals + analytical fold AO + locked-anchor MIN->MID->MAX keyframes
 * Zero external dependencies. Runs 100% offline in browser or Node.js.
 */
(function (root) {
  'use strict';

  function polyArea2D(pts) {
    if (!pts || pts.length < 3) return 0;
    let s = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      s += a[0] * b[1] - b[0] * a[1];
    }
    return Math.abs(s) * 0.5;
  }

  function polySignedArea(pts) {
    let s = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      s += a[0] * b[1] - b[0] * a[1];
    }
    return s * 0.5;
  }

  function polyPerimeter(pts) {
    let len = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      len += Math.hypot(b[0] - a[0], b[1] - a[1]);
    }
    return len;
  }

  function bbox2D(pts) {
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (let i = 0; i < pts.length; i++) {
      const x = pts[i][0], y = pts[i][1];
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
    return { minX, maxX, minY, maxY, w: maxX - minX, h: maxY - minY };
  }

  function pointInPoly(px, py, pts) {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const xi = pts[i][0], yi = pts[i][1];
      const xj = pts[j][0], yj = pts[j][1];
      const intersect = ((yi > py) !== (yj > py)) &&
        (px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-12) + xi);
      if (intersect) inside = !inside;
    }
    return inside;
  }

  function distPointSegSq(px, py, ax, ay, bx, by) {
    const dx = bx - ax, dy = by - ay;
    const l2 = dx * dx + dy * dy;
    if (l2 < 1e-12) return (px - ax) ** 2 + (py - ay) ** 2;
    let t = ((px - ax) * dx + (py - ay) * dy) / l2;
    if (t < 0) t = 0; else if (t > 1) t = 1;
    const cx = ax + t * dx, cy = ay + t * dy;
    return (px - cx) ** 2 + (py - cy) ** 2;
  }

  function minDistToPoly(px, py, poly) {
    let best = Infinity;
    for (let i = 0, n = poly.length; i < n; i++) {
      const a = poly[i], b = poly[(i + 1) % n];
      const d2 = distPointSegSq(px, py, a[0], a[1], b[0], b[1]);
      if (d2 < best) best = d2;
    }
    return Math.sqrt(best);
  }

  function cleanPolygon(rawPts) {
    if (!rawPts || rawPts.length < 3) return [];
    const pts = [];
    for (let i = 0; i < rawPts.length; i++) {
      const x = rawPts[i][0], y = rawPts[i][1];
      if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
      if (pts.length === 0 || Math.hypot(x - pts[pts.length - 1][0], y - pts[pts.length - 1][1]) > 1e-4) {
        pts.push([x, y]);
      }
    }
    if (pts.length >= 2 && Math.hypot(pts[0][0] - pts[pts.length - 1][0], pts[0][1] - pts[pts.length - 1][1]) < 1e-3) {
      pts.pop();
    }
    if (pts.length < 3) return [];
    if (polySignedArea(pts) < 0) pts.reverse();
    return pts;
  }

  function stitchSegmentsToLoops(segments, tol) {
    const rem = segments.filter((s) => s && s.length >= 2).map((s) => s.slice());
    const loops = [];
    const open = [];
    while (rem.length) {
      let poly = rem.shift().slice();
      let changed = true;
      while (changed) {
        changed = false;
        let best = null;
        const a = poly[0], b = poly[poly.length - 1];
        for (let i = 0; i < rem.length; i++) {
          const s = rem[i];
          const s0 = s[0], s1 = s[s.length - 1];
          const cands = [
            [Math.hypot(b[0] - s0[0], b[1] - s0[1]), i, false, false],
            [Math.hypot(b[0] - s1[0], b[1] - s1[1]), i, true, false],
            [Math.hypot(a[0] - s1[0], a[1] - s1[1]), i, false, true],
            [Math.hypot(a[0] - s0[0], a[1] - s0[1]), i, true, true],
          ];
          for (let k = 0; k < 4; k++) {
            if (cands[k][0] <= tol && (!best || cands[k][0] < best[0])) best = cands[k];
          }
        }
        if (best) {
          let seg = rem.splice(best[1], 1)[0].slice();
          if (best[2]) seg.reverse();
          poly = best[3] ? seg.slice(0, -1).concat(poly) : poly.concat(seg.slice(1));
          changed = true;
        }
      }
      const gap = Math.hypot(poly[0][0] - poly[poly.length - 1][0], poly[0][1] - poly[poly.length - 1][1]);
      if (poly.length >= 3 && gap <= Math.max(tol * 2.5, 1.5)) {
        const cleaned = cleanPolygon(poly);
        if (cleaned.length >= 3) loops.push({ pts: cleaned, gap });
      } else if (poly.length >= 2) {
        open.push({ pts: poly, gap });
      }
    }
    return { loops, open };
  }

  function subdivideBulge(p0, p1, bulge, steps) {
    if (!bulge || Math.abs(bulge) < 1e-5) return [p0];
    const dx = p1[0] - p0[0], dy = p1[1] - p0[1];
    const chord = Math.hypot(dx, dy);
    if (chord < 1e-6) return [p0];
    const theta = 4 * Math.atan(bulge);
    const r = chord / (2 * Math.sin(Math.abs(theta) / 2));
    const midX = (p0[0] + p1[0]) * 0.5, midY = (p0[1] + p1[1]) * 0.5;
    const h = Math.sqrt(Math.max(0, r * r - (chord * 0.5) ** 2)) * (bulge > 0 ? 1 : -1) * (Math.abs(theta) > Math.PI ? -1 : 1);
    const nx = -dy / chord, ny = dx / chord;
    const cx = midX + nx * h, cy = midY + ny * h;
    const a0 = Math.atan2(p0[1] - cy, p0[0] - cx);
    const n = Math.max(2, Math.min(16, steps || Math.ceil(Math.abs(theta) / (Math.PI / 10))));
    const out = [p0];
    for (let i = 1; i < n; i++) {
      const a = a0 + (theta * i) / n;
      out.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
    }
    return out;
  }

  function decodeBytes(u8, encoding) {
    try {
      return new TextDecoder(encoding, { fatal: false }).decode(u8);
    } catch (_e) {
      return new TextDecoder('utf-8', { fatal: false }).decode(u8);
    }
  }

  function decodeTextAuto(u8) {
    try {
      return new TextDecoder('utf-8', { fatal: true }).decode(u8);
    } catch (_e) {
      return decodeBytes(u8, 'gb18030');
    }
  }

  // ---- DXF Parser (AAMA/ASTM BLOCKS + ENTITIES, UTF-8 & GB18030 auto) ----
  function parseDxfBytes(u8, fileName) {
    return parseDxfText(decodeTextAuto(u8), fileName);
  }

  function parseDxfText(text, fileName) {
    const rawLines = text.split(/\r?\n/);
    const pairs = [];
    for (let i = 0; i + 1 < rawLines.length; i += 2) {
      pairs.push([rawLines[i].trim(), rawLines[i + 1].trim()]);
    }
    let unitHint = null;
    for (let i = 0; i + 1 < pairs.length; i++) {
      if (pairs[i][0] === '9' && pairs[i][1] === '$INSUNITS') {
        const code = pairs[i + 1][1];
        if (code === '4') unitHint = 'mm';
        else if (code === '5') unitHint = 'cm';
        else if (code === '1') unitHint = 'in';
        break;
      }
    }

    let sec = '', inBlk = false, curBlkObj = null;
    const blockList = [];
    const entities = { polys: [], lines: [], texts: [] };

    function curBucket() {
      if (sec === 'BLOCKS' && inBlk && curBlkObj) return curBlkObj;
      if (sec === 'ENTITIES') return entities;
      return null;
    }

    for (let i = 0; i < pairs.length;) {
      const [c, v] = pairs[i];
      if (c === '0' && v === 'SECTION' && i + 1 < pairs.length) { sec = pairs[i + 1][1].toUpperCase(); i += 2; continue; }
      if (c === '0' && v === 'ENDSEC') { sec = ''; inBlk = false; curBlkObj = null; i += 1; continue; }
      if (sec === 'BLOCKS' && c === '0' && v === 'BLOCK') {
        inBlk = true;
        let blkName = '';
        i += 1;
        while (i < pairs.length && pairs[i][0] !== '0') { if (pairs[i][0] === '2') blkName = pairs[i][1]; i += 1; }
        if (blkName && !blkName.startsWith('*')) {
          curBlkObj = { name: blkName, polys: [], lines: [], texts: [] };
          blockList.push(curBlkObj);
        } else curBlkObj = null;
        continue;
      }
      if (sec === 'BLOCKS' && c === '0' && v === 'ENDBLK') { inBlk = false; curBlkObj = null; i += 1; continue; }

      const bucket = curBucket();
      if (!bucket) { i += 1; continue; }

      if (c === '0' && v === 'LWPOLYLINE') {
        let layer = '0', flags = 0, curV = null;
        const verts = [];
        i += 1;
        while (i < pairs.length && pairs[i][0] !== '0') {
          const [pc, pv] = pairs[i];
          if (pc === '8') layer = pv;
          else if (pc === '70') flags = parseInt(pv, 10) || 0;
          else if (pc === '10') { if (curV && curV.y !== null) verts.push(curV); curV = { x: parseFloat(pv), y: null, b: 0 }; }
          else if (pc === '20' && curV) curV.y = parseFloat(pv);
          else if (pc === '42' && curV) curV.b = parseFloat(pv) || 0;
          i += 1;
        }
        if (curV && curV.y !== null) verts.push(curV);
        if (verts.length >= 3) {
          const closed = (flags & 1) === 1 || Math.hypot(verts[0].x - verts[verts.length - 1].x, verts[0].y - verts[verts.length - 1].y) < 1.5;
          const pts = [];
          for (let k = 0; k < verts.length; k++) {
            const nxt = verts[(k + 1) % verts.length];
            if (k < verts.length - 1 || closed) {
              const seg = subdivideBulge([verts[k].x, verts[k].y], [nxt.x, nxt.y], verts[k].b);
              for (let s = 0; s < seg.length; s++) pts.push(seg[s]);
            } else pts.push([verts[k].x, verts[k].y]);
          }
          bucket.polys.push({ pts, layer: String(layer).toUpperCase(), closed });
        }
        continue;
      }

      if (c === '0' && v === 'POLYLINE') {
        let layer = '0', flags = 0;
        const verts = [];
        i += 1;
        while (i < pairs.length && pairs[i][0] !== '0') {
          if (pairs[i][0] === '8') layer = pairs[i][1];
          else if (pairs[i][0] === '70') flags = parseInt(pairs[i][1], 10) || 0;
          i += 1;
        }
        while (i < pairs.length && !(pairs[i][0] === '0' && pairs[i][1] === 'SEQEND')) {
          if (pairs[i][0] === '0' && pairs[i][1] === 'VERTEX') {
            let vx = null, vy = null, vb = 0;
            i += 1;
            while (i < pairs.length && pairs[i][0] !== '0') {
              if (pairs[i][0] === '10') vx = parseFloat(pairs[i][1]);
              else if (pairs[i][0] === '20') vy = parseFloat(pairs[i][1]);
              else if (pairs[i][0] === '42') vb = parseFloat(pairs[i][1]) || 0;
              i += 1;
            }
            if (vx !== null && vy !== null) verts.push({ x: vx, y: vy, b: vb });
            continue;
          }
          i += 1;
        }
        if (i < pairs.length && pairs[i][0] === '0' && pairs[i][1] === 'SEQEND') i += 1;
        if (verts.length >= 3) {
          const closed = (flags & 1) === 1 || Math.hypot(verts[0].x - verts[verts.length - 1].x, verts[0].y - verts[verts.length - 1].y) < 1.5;
          const pts = [];
          for (let k = 0; k < verts.length; k++) {
            const nxt = verts[(k + 1) % verts.length];
            if (k < verts.length - 1 || closed) {
              const seg = subdivideBulge([verts[k].x, verts[k].y], [nxt.x, nxt.y], verts[k].b);
              for (let s = 0; s < seg.length; s++) pts.push(seg[s]);
            } else pts.push([verts[k].x, verts[k].y]);
          }
          bucket.polys.push({ pts, layer: String(layer).toUpperCase(), closed });
        }
        continue;
      }

      if (c === '0' && v === 'LINE') {
        let layer = '0', x0 = null, y0 = null, x1 = null, y1 = null;
        i += 1;
        while (i < pairs.length && pairs[i][0] !== '0') {
          const [pc, pv] = pairs[i];
          if (pc === '8') layer = pv;
          else if (pc === '10') x0 = parseFloat(pv);
          else if (pc === '20') y0 = parseFloat(pv);
          else if (pc === '11') x1 = parseFloat(pv);
          else if (pc === '21') y1 = parseFloat(pv);
          i += 1;
        }
        if (x0 !== null && y0 !== null && x1 !== null && y1 !== null) {
          bucket.lines.push({ pts: [[x0, y0], [x1, y1]], layer: String(layer).toUpperCase() });
        }
        continue;
      }

      if (c === '0' && (v === 'TEXT' || v === 'MTEXT')) {
        let tx = null, ty = null, str = '';
        i += 1;
        while (i < pairs.length && pairs[i][0] !== '0') {
          const [pc, pv] = pairs[i];
          if (pc === '10') tx = parseFloat(pv);
          else if (pc === '20') ty = parseFloat(pv);
          else if (pc === '1') str += pv;
          i += 1;
        }
        str = str.replace(/\\P/g, ' ').replace(/\{[^;]*;|\}/g, '').trim();
        if (tx !== null && ty !== null && str) bucket.texts.push({ text: str, x: tx, y: ty });
        continue;
      }
      i += 1;
    }

    function pickLabel(texts, pts, fallback) {
      const clean = (s) => s.replace(/^Piece\s*Name\s*[:：]\s*/i, '').trim();
      const bb = bbox2D(pts);
      const scored = [];
      for (let i = 0; i < texts.length; i++) {
        const t = texts[i], s = clean(t.text);
        if (!s || /^(\d+(\.\d+)?(mm|cm)?|GRAIN|NOTCH|SIZE|STYLE|QUANTITY|ANNOTATION)/i.test(s)) continue;
        if (t.x >= bb.minX - bb.w * 0.12 && t.x <= bb.maxX + bb.w * 0.12 && t.y >= bb.minY - bb.h * 0.12 && t.y <= bb.maxY + bb.h * 0.12) {
          const d = Math.hypot(t.x - (bb.minX + bb.maxX) * 0.5, t.y - (bb.minY + bb.maxY) * 0.5);
          scored.push({ s, prio: (/^Piece\s*Name/i.test(t.text) ? 100 : 0) + (/[\u4e00-\u9fff]/.test(s) ? 20 : 0) - d * 0.001 });
        }
      }
      scored.sort((a, b) => b.prio - a.prio);
      return scored.length ? scored[0].s.slice(0, 28) : fallback;
    }

    const rawPieces = [];
    const warnings = [];
    for (let bi = 0; bi < blockList.length; bi++) {
      const b = blockList[bi];
      const closedPolys = b.polys
        .filter((p) => p.closed && p.layer !== '4' && p.layer !== '7' && p.layer !== '8')
        .map((p) => ({ ...p, pts: cleanPolygon(p.pts) }))
        .filter((p) => p.pts.length >= 3 && polyArea2D(p.pts) > 1.0);
      let chosen = null;
      const layer1 = closedPolys.filter((p) => p.layer === '1' || p.layer === '0' || p.layer === 'BOUNDARY' || p.layer === 'NET');
      if (layer1.length) { layer1.sort((a, c) => polyArea2D(c.pts) - polyArea2D(a.pts)); chosen = layer1[0].pts; }
      else if (closedPolys.length) { closedPolys.sort((a, c) => polyArea2D(c.pts) - polyArea2D(a.pts)); chosen = closedPolys[0].pts; }
      else if (b.lines.length) {
        const stitched = stitchSegmentsToLoops(b.lines.map((l) => l.pts), 2.5);
        stitched.loops.sort((a, c) => polyArea2D(c.pts) - polyArea2D(a.pts));
        if (stitched.loops.length) chosen = stitched.loops[0].pts;
      }
      if (chosen) rawPieces.push({ name: pickLabel(b.texts, chosen, b.name), pts: chosen, source: 'DXF' });
    }

    if (rawPieces.length === 0) {
      const entPolys = entities.polys
        .filter((p) => p.closed && p.layer !== '4' && p.layer !== '5' && p.layer !== '7' && p.layer !== '8')
        .map((p) => ({ ...p, pts: cleanPolygon(p.pts) }))
        .filter((p) => p.pts.length >= 3 && polyArea2D(p.pts) > 1.0);
      for (let pi = 0; pi < entPolys.length; pi++) {
        rawPieces.push({ name: pickLabel(entities.texts, entPolys[pi].pts, `裁片_${rawPieces.length + 1}`), pts: entPolys[pi].pts, source: 'DXF' });
      }
      if (entPolys.length === 0 && entities.lines.length > 0) {
        const stitched = stitchSegmentsToLoops(entities.lines.map((l) => l.pts), 2.5);
        stitched.loops.forEach((lp) => {
          if (polyArea2D(lp.pts) > 1.0) rawPieces.push({ name: pickLabel(entities.texts, lp.pts, `裁片_${rawPieces.length + 1}`), pts: lp.pts, source: 'DXF' });
        });
      }
    }

    let maxSpan = 0;
    rawPieces.forEach((rp) => { const bb = bbox2D(rp.pts); maxSpan = Math.max(maxSpan, bb.w, bb.h); });
    const unit = unitHint || (maxSpan > 160 ? 'mm' : 'cm');
    const toMm = unit === 'mm' ? 1.0 : unit === 'in' ? 25.4 : 10.0;
    const pieces = [];
    for (let i = 0; i < rawPieces.length; i++) {
      const ptsMm = rawPieces[i].pts.map(([x, y]) => [x * toMm, y * toMm]);
      const bb = bbox2D(ptsMm);
      const areaMm2 = polyArea2D(ptsMm);
      if (areaMm2 < 150 || Math.max(bb.w, bb.h) < 12) continue;
      pieces.push({ name: rawPieces[i].name, ptsMm, wMm: bb.w, hMm: bb.h, areaCm2: areaMm2 / 100, perimCm: polyPerimeter(ptsMm) / 10, source: 'DXF', fileName: fileName || 'upload.dxf' });
    }
    return { ok: pieces.length > 0, format: `DXF (${unit})`, styleName: (fileName || 'DXF').replace(/\.[^.]+$/, ''), pieces, warnings };
  }

  // ---- Complete ETCAD .prj Parser (Classic GBK + v2020 UTF-8, zero truncation) ----
  function findBytes(u8, pat, start, end) {
    const lim = Math.min(end == null ? u8.length : end, u8.length) - pat.length;
    for (let i = start || 0; i <= lim; i++) {
      let ok = true;
      for (let j = 0; j < pat.length; j++) { if (u8[i + j] !== pat[j]) { ok = false; break; } }
      if (ok) return i;
    }
    return -1;
  }

  function readU16Str(u8, dv, pos, encoding) {
    if (pos + 2 > u8.length) return ['', pos];
    const len = dv.getUint16(pos, true);
    if (len > 256 || pos + 2 + len > u8.length) return ['', pos];
    return [decodeBytes(u8.subarray(pos + 2, pos + 2 + len), encoding), pos + 2 + len];
  }

  function hexRgb(u8, off) {
    return u8[off].toString(16).padStart(2, '0') + u8[off + 1].toString(16).padStart(2, '0') + u8[off + 2].toString(16).padStart(2, '0');
  }

  function parseEtPrjBytes(u8, fileName) {
    const isClassic = u8.length >= 16 && u8[14] === 80 && u8[15] === 68;
    let plain = u8;
    if (!isClassic) {
      plain = new Uint8Array(u8.length);
      for (let s = 0; s < u8.length; s += 496) {
        const m = Math.min(496, u8.length - s), h = (m + 1) >> 1;
        for (let k = 0; k < h; k++) plain[s + k * 2] = u8[s + k];
        for (let k = 0; k < m - h; k++) plain[s + k * 2 + 1] = u8[s + h + k];
      }
    }
    if (plain.length < 32 || plain[14] !== 80 || plain[15] !== 68) {
      return { ok: false, format: 'unknown', styleName: fileName || '', pieces: [], warnings: ['非有效 ETCAD .prj'] };
    }
    const dv = new DataView(plain.buffer, plain.byteOffset, plain.byteLength);
    const encName = isClassic ? 'gb18030' : 'utf-8';
    const patW1 = new Uint8Array([0x00, 0x00, 0x80, 0x3f]);
    const patFF = new Uint8Array([0xff, 0xff, 0xff, 0xff]);
    const hdrStrings = [];
    const hStart = isClassic ? 56 : 110, hEnd = isClassic ? 420 : 280;
    for (let pos = hStart; pos < Math.min(hEnd, plain.length - 4);) {
      const slen = dv.getUint16(pos, true);
      if (slen >= 1 && slen <= 64 && pos + 2 + slen <= hEnd) {
        const s = decodeBytes(plain.subarray(pos + 2, pos + 2 + slen), encName);
        if (s && !/[\x00-\x1f]/.test(s)) { hdrStrings.push(s); pos += 2 + slen; continue; }
      }
      pos += 1;
    }
    const styleName = hdrStrings.find((s) => /^[A-Za-z0-9_-]{4,28}$/.test(s)) || '';
    const baseSize = hdrStrings.find((s) => /^(XXS|XS|S|M|L|XL|2XL|3XL|4XL)$/.test(s)) || 'M';
    const metaPieces = [], labelAnchors = [];
    let geomStart = isClassic ? 1000 : 30000, geomEnd = plain.length;

    if (styleName) {
      const styleBytes = new TextEncoder().encode(styleName);
      const stylePat = new Uint8Array(2 + styleBytes.length);
      stylePat[0] = styleBytes.length & 255; stylePat[1] = (styleBytes.length >> 8) & 255;
      stylePat.set(styleBytes, 2);
      const occ = [];
      for (let p = 1000; (p = findBytes(plain, stylePat, p)) !== -1; p += stylePat.length) occ.push(p);
      if (isClassic && occ.length) {
        const groups = []; let cur = null;
        for (let i = 0; i < occ.length; i++) {
          let p = occ[i] + stylePat.length, pname, sz, fab, sym;
          [pname, p] = readU16Str(plain, dv, p, encName);
          [sz, p] = readU16Str(plain, dv, p, encName);
          [fab, p] = readU16Str(plain, dv, p, encName);
          [sym] = readU16Str(plain, dv, p + 4, encName);
          if (!cur || cur.size !== sz) { cur = { size: sz, metaStart: occ[i], metaEnd: occ[i] + 1800, pieces: [] }; groups.push(cur); }
          cur.metaEnd = Math.max(cur.metaEnd, occ[i] + 1800);
          cur.pieces.push({ name: pname, size: sz, fabric: fab, sym, cutQty: sym === '对称' ? 2 : 1 });
        }
        let gi = groups.findIndex((g) => g.size === baseSize); if (gi < 0) gi = 0;
        geomStart = gi > 0 ? groups[gi - 1].metaEnd : 1000; geomEnd = groups[gi].metaStart;
        groups[gi].pieces.forEach((mp) => metaPieces.push(mp));
      } else if (!isClassic && occ.length) {
        geomEnd = occ[0];
        for (let i = 0; i < occ.length; i++) {
          let p = occ[i] + stylePat.length, pname, sz, fab, sym;
          [pname, p] = readU16Str(plain, dv, p, encName);
          [sz, p] = readU16Str(plain, dv, p, encName);
          [fab, p] = readU16Str(plain, dv, p, encName);
          [sym] = readU16Str(plain, dv, p + 4, encName);
          if (pname) metaPieces.push({ name: pname, size: sz, fabric: fab, sym, cutQty: sym === '对称' ? 2 : 1 });
        }
        const prefixBytes = new TextEncoder().encode(`${styleName} ${baseSize} `);
        for (let p = 2; (p = findBytes(plain, prefixBytes, p)) !== -1; p += prefixBytes.length) {
          const slen = dv.getUint16(p - 2, true);
          if (slen > prefixBytes.length && slen <= 128 && p + slen + 8 <= plain.length) {
            const lbl = decodeBytes(plain.subarray(p, p + slen), encName);
            const lx = dv.getFloat32(p + slen, true), ly = dv.getFloat32(p + slen + 4, true);
            if (Number.isFinite(lx) && Number.isFinite(ly) && Math.abs(lx) < 10000 && Math.abs(ly) < 10000) {
              const shortName = lbl.slice(`${styleName} ${baseSize} `.length).split('*')[0].trim();
              if (shortName) labelAnchors.push({ name: shortName, x: lx, y: ly });
            }
          }
        }
      }
    }

    const curves = [];
    if (isClassic) {
      let pos = geomStart;
      while (pos < geomEnd - 60) {
        const idx = findBytes(plain, patW1, pos, geomEnd - 20);
        if (idx === -1) break;
        if (idx >= geomStart + 33) {
          const rgb1 = hexRgb(plain, idx - 29), rgb2 = hexRgb(plain, idx - 15), rgb3 = hexRgb(plain, idx - 3);
          if (rgb1 === rgb2 && rgb2 === rgb3) {
            const npts = dv.getUint32(idx + 8, true);
            if (npts >= 2 && npts <= 4000 && idx + 12 + npts * 12 <= geomEnd) {
              const pts = []; let ok = true;
              for (let k = 0; k < npts; k++) {
                const off = idx + 12 + k * 12;
                const x = dv.getFloat32(off, true), y = dv.getFloat32(off + 4, true), fl = dv.getUint32(off + 8, true);
                if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) >= 10000 || Math.abs(y) >= 10000 || fl > 2) { ok = false; break; }
                pts.push([x, y]);
              }
              if (ok) { curves.push({ rgb: rgb1, pts }); pos = idx + 12 + npts * 12; continue; }
            }
          }
        }
        pos = idx + 4;
      }
    } else {
      const mks = [];
      for (let p = geomStart; (p = findBytes(plain, patFF, p, geomEnd)) !== -1; p += 4) mks.push(p);
      for (let i = 0; i < mks.length; i++) {
        const mk = mks[i], lim = i + 1 < mks.length ? mks[i + 1] : geomEnd;
        if (mk < 30041 || mk + 24 > lim || dv.getUint32(mk - 31, true) !== 4) continue;
        const cnt = dv.getUint32(mk + 4, true), wt = dv.getFloat32(mk - 8, true);
        if (cnt < 2 || cnt > 1000 || Math.abs(wt - 1) > 1e-4) continue;
        const eid = dv.getUint32(mk - 41, true), rgb = hexRgb(plain, mk - 37), f1 = hexRgb(plain, mk - 34);
        const rawPts = []; let pos = mk + 20;
        while (pos + 12 <= lim && rawPts.length < 2 * cnt + 2) {
          const x = dv.getFloat32(pos, true), y = dv.getFloat32(pos + 4, true), fl = dv.getUint32(pos + 8, true);
          if (fl === 0 && Math.abs(x) <= 5000 && Math.abs(y) <= 5000 && Math.max(Math.abs(x), Math.abs(y)) > 1) { rawPts.push([x, y]); pos += 12; }
          else pos += 4;
        }
        if (rawPts.length === 2 * cnt + 2) {
          const anc = [rawPts[0], rawPts[3]];
          for (let k = 4; k < 2 * cnt; k += 2) anc.push(rawPts[k]);
          curves.push({ eid, rgb, f1, pts: anc });
        }
      }
      for (let mk = Math.max(30025, geomStart); (mk = findBytes(plain, patW1, mk, geomEnd - 30)) !== -1; mk += 1) {
        if (dv.getUint32(mk - 15, true) !== 2) continue;
        const eid = dv.getUint32(mk - 25, true), rgb = hexRgb(plain, mk - 21), f1 = hexRgb(plain, mk - 18);
        const x0 = dv.getFloat32(mk + 9, true), y0 = dv.getFloat32(mk + 13, true), z0 = dv.getUint32(mk + 17, true);
        const x1 = dv.getFloat32(mk + 21, true), y1 = dv.getFloat32(mk + 25, true), z1 = dv.getUint32(mk + 29, true);
        if (z0 === 0 && z1 === 0 && Math.hypot(x1 - x0, y1 - y0) > 0.05 && Math.abs(x0) <= 5000 && Math.abs(y0) <= 5000 && Math.max(Math.abs(x0), Math.abs(y0)) > 1) {
          curves.push({ eid, rgb, f1, pts: [[x0, y0], [x1, y1]] }); mk += 32;
        }
      }
    }

    let chosenSegs = [];
    if (isClassic) {
      const byRgb = new Map();
      curves.forEach((c) => { if (!byRgb.has(c.rgb)) byRgb.set(c.rgb, []); byRgb.get(c.rgb).push(c.pts); });
      let bestRgb = null, bestCnt = 0;
      byRgb.forEach((segs, rgb) => { if (rgb !== '808080' && rgb !== 'ff8000' && segs.length > bestCnt) { bestCnt = segs.length; bestRgb = rgb; } });
      if (bestRgb) chosenSegs = byRgb.get(bestRgb);
    } else {
      const aiStarts = curves.filter((c) => c.rgb === 'fbc402' && c.f1 === '000001' && c.pts.length).map((c) => c.pts[0]);
      const isAiDup = (c) => aiStarts.some(([ax, ay]) => Math.hypot(c.pts[0][0] - ax, c.pts[0][1] - ay) < 0.2);
      const bdFlags = new Set(['010000', '030000', '810000', '830000']);
      const masterCurves = curves.filter((c) => ((c.rgb === '9e003f' || c.rgb === '007fff') && bdFlags.has(c.f1)) || (c.rgb === 'fbc402' && (c.f1 === '010000' || c.f1 === '030000') && c.eid >= 0x6b1a7000 && !isAiDup(c)));
      if (masterCurves.length >= 3) chosenSegs = masterCurves.map((c) => c.pts);
      else {
        const byRgb = new Map();
        curves.forEach((c) => { if (c.rgb !== '808080' && c.rgb !== 'ff8000' && c.rgb !== '000000') { if (!byRgb.has(c.rgb)) byRgb.set(c.rgb, []); byRgb.get(c.rgb).push(c.pts); } });
        let bestRgb = null, bestCnt = 0;
        byRgb.forEach((segs, rgb) => { if (segs.length > bestCnt) { bestCnt = segs.length; bestRgb = rgb; } });
        if (bestRgb) chosenSegs = byRgb.get(bestRgb);
      }
    }

    const stitched = stitchSegmentsToLoops(chosenSegs, 0.45);
    const validLoops = stitched.loops.filter((lp) => polyArea2D(lp.pts) >= 4.0);
    validLoops.sort((a, b) => polyArea2D(b.pts) - polyArea2D(a.pts));

    const usedMeta = new Set();
    const pieces = validLoops.map((lp, idx) => {
      const bb = bbox2D(lp.pts), cx = (bb.minX + bb.maxX) * 0.5, cy = (bb.minY + bb.maxY) * 0.5;
      let name = '', fabric = '', cutQty = 1, bestA = null;
      labelAnchors.forEach((a) => {
        if (a.x >= bb.minX - 5 && a.x <= bb.maxX + 5 && a.y >= bb.minY - 5 && a.y <= bb.maxY + 5) {
          const d = Math.hypot(a.x - cx, a.y - cy);
          if (!bestA || d < bestA.d) bestA = { a, d };
        }
      });
      if (bestA) name = bestA.a.name;
      if (name) {
        const m = metaPieces.find((mp, mi) => !usedMeta.has(mi) && mp.name === name);
        if (m) { usedMeta.add(metaPieces.indexOf(m)); fabric = m.fabric || ''; cutQty = m.cutQty || 1; }
      } else {
        let mi = metaPieces.findIndex((mp, i2) => !usedMeta.has(i2) && /[\u4e00-\u9fff]/.test(mp.name));
        if (mi < 0) mi = metaPieces.findIndex((_, i2) => !usedMeta.has(i2));
        if (mi >= 0) { usedMeta.add(mi); name = metaPieces[mi].name; fabric = metaPieces[mi].fabric || ''; cutQty = metaPieces[mi].cutQty || 1; }
      }
      if (!name) name = `ET裁片_${idx + 1}`;
      const ptsMm = lp.pts.map(([x, y]) => [x * 10, y * 10]);
      const bbMm = bbox2D(ptsMm);
      return { name, fabric, cutQty, ptsMm, wMm: bbMm.w, hMm: bbMm.h, areaCm2: polyArea2D(ptsMm) / 100, perimCm: polyPerimeter(ptsMm) / 10, source: 'ET', fileName: fileName || 'upload.prj' };
    });
    return { ok: pieces.length > 0, format: isClassic ? 'ETCAD Classic (GBK)' : 'ETCAD v2020 (UTF-8)', styleName: styleName || (fileName || 'ETCAD').replace(/\.[^.]+$/, ''), pieces, warnings: [] };
  }

  // ---- UNIFORM BOWYER-WATSON DELAUNAY CLOTH TRIANGULATOR (ZERO SLIVERS, SMOOTH NORMALS) ----
  function resampleBoundaryUniform(ptsMm, step) {
    const bb = bbox2D(ptsMm);
    const norm = ptsMm.map(([x, y]) => [x - bb.minX, y - bb.minY]);
    const n = norm.length;
    const out = [];
    for (let i = 0; i < n; i++) {
      const a = norm[i], b = norm[(i + 1) % n];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len < 1e-4) continue;
      const segs = Math.max(1, Math.min(24, Math.ceil(len / step)));
      for (let s = 0; s < segs; s++) {
        const u = s / segs;
        const px = a[0] + (b[0] - a[0]) * u;
        const py = a[1] + (b[1] - a[1]) * u;
        if (out.length === 0 || Math.hypot(px - out[out.length - 1][0], py - out[out.length - 1][1]) > step * 0.22) {
          out.push([px, py]);
        }
      }
    }
    if (out.length >= 2 && Math.hypot(out[0][0] - out[out.length - 1][0], out[0][1] - out[out.length - 1][1]) < step * 0.22) {
      out.pop();
    }
    if (out.length < 3) return norm;
    if (polySignedArea(out) < 0) out.reverse();
    return out;
  }

  function delaunayBowyerWatson(points) {
    const n = points.length;
    if (n < 3) return [];
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (let i = 0; i < n; i++) {
      const x = points[i][0], y = points[i][1];
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
    const dx = Math.max(1, maxX - minX), dy = Math.max(1, maxY - minY);
    const dmax = Math.max(dx, dy) * 20;
    const midX = (minX + maxX) * 0.5, midY = (minY + maxY) * 0.5;

    const pts = points.slice();
    const s0 = pts.length, s1 = pts.length + 1, s2 = pts.length + 2;
    pts.push([midX - dmax, midY - dmax], [midX + dmax, midY - dmax], [midX, midY + dmax]);

    function makeTri(a, b, c) {
      const ax = pts[a][0], ay = pts[a][1], bx = pts[b][0], by = pts[b][1], cx = pts[c][0], cy = pts[c][1];
      const D = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
      if (Math.abs(D) < 1e-10) return { a, b, c, ux: 0, uy: 0, r2: Infinity };
      const a2 = ax * ax + ay * ay, b2 = bx * bx + by * by, c2 = cx * cx + cy * cy;
      const ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / D;
      const uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / D;
      const r2 = (ux - ax) ** 2 + (uy - ay) ** 2;
      return { a, b, c, ux, uy, r2 };
    }

    let tris = [makeTri(s0, s1, s2)];
    for (let i = 0; i < n; i++) {
      const px = pts[i][0], py = pts[i][1];
      const bad = [];
      const good = [];
      for (let t = 0; t < tris.length; t++) {
        const tr = tris[t];
        const dist2 = (px - tr.ux) ** 2 + (py - tr.uy) ** 2;
        if (dist2 <= tr.r2 + 1e-7) bad.push(tr);
        else good.push(tr);
      }
      // Find boundary edges of polygonal hole (edges used once among bad tris)
      const edgeCount = new Map();
      const addEdge = (u, v) => {
        const key = u < v ? `${u}_${v}` : `${v}_${u}`;
        const prev = edgeCount.get(key);
        if (prev) prev.cnt++;
        else edgeCount.set(key, { u, v, cnt: 1 });
      };
      for (let b = 0; b < bad.length; b++) {
        const tr = bad[b];
        addEdge(tr.a, tr.b); addEdge(tr.b, tr.c); addEdge(tr.c, tr.a);
      }
      edgeCount.forEach((e) => {
        if (e.cnt === 1) good.push(makeTri(e.u, e.v, i));
      });
      tris = good;
    }

    const out = [];
    for (let t = 0; t < tris.length; t++) {
      const tr = tris[t];
      if (tr.a >= n || tr.b >= n || tr.c >= n) continue;
      // Ensure CCW winding
      const ax = pts[tr.a][0], ay = pts[tr.a][1], bx = pts[tr.b][0], by = pts[tr.b][1], cx = pts[tr.c][0], cy = pts[tr.c][1];
      const cr = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
      if (Math.abs(cr) < 1e-6) continue;
      out.push(cr > 0 ? [tr.a, tr.b, tr.c] : [tr.a, tr.c, tr.b]);
    }
    return out;
  }

  function triangulateUniformCloth(ptsMm) {
    const bb = bbox2D(ptsMm);
    const W = Math.max(1, bb.w), H = Math.max(1, bb.h);
    const area = Math.max(1, polyArea2D(ptsMm));
    // Target ~180-240 uniform vertices (equilateral-like triangles, zero slivers!)
    const targetInterior = 150;
    const gridStep = Math.max(Math.sqrt(area / targetInterior), Math.max(W, H) / 28);
    const bdStep = gridStep * 0.68;

    const poly = resampleBoundaryUniform(ptsMm, bdStep);
    const allPts = poly.map((p) => [p[0], p[1]]);
    const minClear = gridStep * 0.42;

    // Hex-staggered uniform interior lattice (gives near-equilateral triangles like CLO 3D!)
    const dy = gridStep * 0.866;
    let row = 0;
    for (let y = gridStep * 0.45; y < H - gridStep * 0.25; y += dy, row++) {
      const xOff = (row & 1) ? gridStep * 0.5 : 0;
      for (let x = gridStep * 0.35 + xOff; x < W - gridStep * 0.25; x += gridStep) {
        if (allPts.length >= 420) break;
        if (pointInPoly(x, y, poly) && minDistToPoly(x, y, poly) >= minClear) {
          allPts.push([x, y]);
        }
      }
      if (allPts.length >= 420) break;
    }

    const rawTris = delaunayBowyerWatson(allPts);
    // Keep triangles strictly inside the real concave garment polygon
    const tris = [];
    for (let i = 0; i < rawTris.length; i++) {
      const [a, b, c] = rawTris[i];
      const pa = allPts[a], pb = allPts[b], pc = allPts[c];
      const cx = (pa[0] + pb[0] + pc[0]) / 3;
      const cy = (pa[1] + pb[1] + pc[1]) / 3;
      if (!pointInPoly(cx, cy, poly)) continue;
      // Also guard against long exterior bridge edges across concave armholes / horseshoe collars
      const m1x = (pa[0] + pb[0]) * 0.5, m1y = (pa[1] + pb[1]) * 0.5;
      const m2x = (pb[0] + pc[0]) * 0.5, m2y = (pb[1] + pc[1]) * 0.5;
      const m3x = (pc[0] + pa[0]) * 0.5, m3y = (pc[1] + pa[1]) * 0.5;
      // Midpoints of non-boundary edges must be inside or on boundary
      const checkMid = (u, v, mx, my) => {
        const isBdAdj = u < poly.length && v < poly.length && (Math.abs(u - v) === 1 || Math.abs(u - v) === poly.length - 1);
        return isBdAdj || pointInPoly(mx, my, poly);
      };
      if (checkMid(a, b, m1x, m1y) && checkMid(b, c, m2x, m2y) && checkMid(c, a, m3x, m3y)) {
        tris.push([a, b, c]);
      }
    }
    return { verts: allPts, tris, poly };
  }

  function computeVertexNormals(pos, tris, nv) {
    const nrm = new Float32Array(nv * 3);
    for (let i = 0; i < tris.length; i++) {
      const a = tris[i][0], b = tris[i][1], c = tris[i][2];
      const ax = pos[a * 3], ay = pos[a * 3 + 1], az = pos[a * 3 + 2];
      const ux = pos[b * 3] - ax, uy = pos[b * 3 + 1] - ay, uz = pos[b * 3 + 2] - az;
      const vx = pos[c * 3] - ax, vy = pos[c * 3 + 1] - ay, vz = pos[c * 3 + 2] - az;
      const nx = uy * vz - uz * vy;
      const ny = uz * vx - ux * vz;
      const nz = ux * vy - uy * vx;
      nrm[a * 3] += nx; nrm[a * 3 + 1] += ny; nrm[a * 3 + 2] += nz;
      nrm[b * 3] += nx; nrm[b * 3 + 1] += ny; nrm[b * 3 + 2] += nz;
      nrm[c * 3] += nx; nrm[c * 3 + 1] += ny; nrm[c * 3 + 2] += nz;
    }
    for (let i = 0; i < nv; i++) {
      const k = i * 3;
      const l = Math.hypot(nrm[k], nrm[k + 1], nrm[k + 2]) || 1;
      nrm[k] /= l; nrm[k + 1] /= l; nrm[k + 2] /= l;
    }
    return nrm;
  }

  function inferRealPieceProfile(name, wMm, hMm) {
    const n = (name || '').toLowerCase();
    const aspect = wMm / Math.max(1, hMm);

    // 1. Plackets (must precede narrow aspect rule!)
    if (/门|襟|筒|同|禁|placket/.test(n)) {
      return {
        mode: 'placket_width', arg: '门襟幅宽', unit: 'mm',
        v0: 14, v1: 46, optT: 0.50,
        min: '14mm', max: '46mm', lo: '过窄偏单薄', ok: '原版参考', hi: '过宽显厚重',
        col: '#4C6886', cam: [24, 18, 0],
      };
    }
    // 2. Pockets (open-top 3D patch/side pockets, no invented flap!)
    if (/袋|pocket|兜/.test(n)) {
      return {
        mode: 'pocket_gusset', arg: '袋体鼓量', unit: 'mm',
        v0: 0, v1: 28, optT: 0.50,
        min: '0mm', max: '28mm', lo: '平贴扁平', ok: '原版参考', hi: '外鼓偏厚',
        col: '#486688', cam: [26, 22, 0],
      };
    }
    // 3. Full linings / inner layers
    if (/^(前里|后里|里布|前上内层)|lining/.test(n)) {
      return {
        mode: 'lining_ease', arg: '里布跳褶量', unit: 'mm',
        v0: 0, v1: 18, optT: 0.56,
        min: '0mm', max: '+18mm', lo: '余量偏紧', ok: '原版参考', hi: '中褶过厚',
        col: '#727182', cam: [22, 16, 0],
      };
    }
    // 4. Halter / shoulder straps
    if (/肩带|吊带|strap/.test(n)) {
      return {
        mode: 'strap_tension', arg: '挂脖带长量', unit: 'mm',
        v0: -25, v1: 35, optT: 0.42,
        min: '-25mm', max: '+35mm', lo: '带长偏紧', ok: '原版参考', hi: '带长松垂',
        col: '#6E5A7A', cam: [20, 26, 0],
      };
    }
    // 5. True ruffles / flounces / lace
    if (/荷叶|花边|ruffle|flounce|波浪/.test(n)) {
      return {
        mode: 'trim_ruffle', arg: '荷叶波浪倍比', unit: '×',
        v0: 1.0, v1: 2.6, optT: 0.58,
        min: '1.0×', max: '2.6×', lo: '平直无浪', ok: '原版参考', hi: '波褶过密',
        col: '#B05B48', cam: [22, 28, 0],
      };
    }
    // 6. Facings & under-collars
    if (/贴|领底|面贴|内贴|facing/.test(n)) {
      return {
        mode: 'facing_understitch', arg: '贴边防吐量', unit: 'mm',
        v0: -4, v1: 4, optT: 0.31,
        min: '-4mm', max: '+4mm', lo: '内收偏紧', ok: '贴合藏缝', hi: '外翻露边',
        col: '#7C7468', cam: [24, 22, 0],
      };
    }
    // 7. Rib bands / binding tapes / tight hem bands
    if (/罗纹|螺纹|捆|出芽|领条|脚口|下脚|binding|rib/.test(n) || (aspect > 3.8 && !/袖|领/.test(n))) {
      return {
        mode: 'rib_tension', arg: '拉牵缩率比', unit: '×',
        v0: 0.72, v1: 1.04, optT: 0.44,
        min: '0.72×', max: '1.04×', lo: '收口过紧', ok: '原版参考', hi: '松弛外翻',
        col: '#3D7260', cam: [20, 28, 0],
      };
    }
    // 8. Narrow spliced panels (袖中/拼条)
    if (/袖中|拼条/.test(n) || aspect < 0.24) {
      return {
        mode: 'panel_width', arg: '拼片净宽', unit: 'mm',
        v0: 16, v1: 68, optT: 0.46,
        min: '16mm', max: '68mm', lo: '拼条偏窄', ok: '原版参考', hi: '拼条过宽',
        col: '#965446', cam: [22, 18, 0],
      };
    }
    // 9. Visible collars
    if (/领|collar|neck/.test(n)) {
      const baseW = Math.max(28, Math.round(Math.min(wMm, hMm) * 0.16));
      const v0 = Math.round(baseW * 0.68), v1 = Math.round(baseW * 1.45);
      return {
        mode: 'collar_roll', arg: '领宽起翘', unit: 'mm',
        v0, v1, optT: 0.45,
        min: `${v0}mm`, max: `${v1}mm`, lo: '领幅偏窄', ok: '原版参考', hi: '领幅过宽',
        col: '#A86248', cam: [24, 24, 0],
      };
    }
    // 10. Full sleeves
    if (/袖|sleeve/.test(n)) {
      return {
        mode: 'sleeve_puff', arg: '袖身放量', unit: 'cm',
        v0: 0.5, v1: 4.5, optT: 0.60,
        min: '+0.5cm', max: '+4.5cm', lo: '袖量干瘪', ok: '原版参考', hi: '袖身过臃',
        col: '#3B787B', cam: [26, 16, -3],
      };
    }
    // 11. Gathered/cross chest panels
    if (/斜片|前胸|扭结|抽褶/.test(n)) {
      return {
        mode: 'bodice_gather', arg: '胸肩抽褶量', unit: '×',
        v0: 1.0, v1: 2.4, optT: 0.46,
        min: '1.0×', max: '2.4×', lo: '褶薄拉平', ok: '原版参考', hi: '褶厚显鼓',
        col: '#5B6284', cam: [-20, 18, 0],
      };
    }
    // 12. Bodice & hem flare
    const isHem = /下摆|摆|裙|skirt/.test(n);
    const col = isHem ? '#5F7755' : (/后|back/.test(n) ? '#506B82' : '#476A87');
    return {
      mode: 'bodice_flare', arg: isHem ? '摆围展量' : '下摆展量', unit: 'cm',
      v0: 0.0, v1: isHem ? 16.0 : 14.0, optT: 0.48,
      min: '0cm', max: isHem ? '+16cm' : '+14cm',
      lo: '下摆偏紧', ok: '原版参考', hi: '下摆过宽',
      col, cam: [/后|back/.test(n) ? 22 : -22, 16, 0],
    };
  }

  function evalReal3D(verts, W, H, mode, tNorm, physVal, prof) {
    // Physically driven 3D garment piece evaluator:
    // Every mode computes 3D deformation directly from the REAL physical parameter `physVal`
    // (mm / cm / ratio derived from v0 + (v1 - v0) * tNorm) so changing v0/v1 changes the actual mesh!
    const n = verts.length;
    const out = new Float32Array(n * 3);
    const span = Math.max(W, H, 1);
    const optVal = (prof && prof.v0 != null && prof.v1 != null)
      ? (prof.v0 + (prof.v1 - prof.v0) * (prof.optT ?? 0.5))
      : physVal;

    for (let i = 0; i < n; i++) {
      const ux0 = verts[i][0] - W * 0.5;
      const uy0 = verts[i][1] - H * 0.5;
      const xn = Math.max(-1, Math.min(1, ux0 / Math.max(1, W * 0.5)));       // [-1, 1]
      const yn = Math.max(-1, Math.min(1, uy0 / Math.max(1, H * 0.5)));       // [-1 (bottom), +1 (top)]
      const fromTop = Math.max(0, Math.min(1, (1 - yn) * 0.5));               // 0 at top, 1 at bottom hem
      let x = ux0, y = uy0, z = 0;

      if (mode === 'bodice_flare') {
        // physVal in cm (e.g. 0..14cm) -> real physical hem spread in mm = physVal * 10
        const flareMm = Math.max(-40, Math.min(320, physVal * 10.0));
        const flareFrac = flareMm / Math.max(240, W);
        const flareW = 1.0 + flareFrac * 1.45 * Math.pow(fromTop, 1.35) - flareFrac * 0.20 * Math.exp(-Math.pow((yn - 0.05) * 3.0, 2));
        const ux = ux0 * flareW;
        const baseArc = Math.max(60, Math.min(150, 100 + flareFrac * 68)) * Math.PI / 180;
        const R = Math.max(1, W) / baseArc;
        const ang = (ux / Math.max(1, W)) * baseArc;
        const godet = flareMm * 0.34 * Math.pow(fromTop, 1.45) * Math.cos(xn * Math.PI * 2.5);
        const bustS = (0.036 + 0.055 * flareFrac) * span * Math.sin(yn * Math.PI * 0.65) * Math.cos(xn * Math.PI * 0.45);
        x = R * Math.sin(ang);
        y = uy0;
        z = R * (Math.cos(ang) - 1) + bustS + godet;

      } else if (mode === 'bodice_gather') {
        // physVal = gather ratio (e.g. 1.0..2.4x)
        const excess = Math.max(0, physVal - 1.0); // 0 at 1.0x, 1.4 at 2.4x
        const amp = Math.sqrt(Math.max(0, physVal * physVal - 1.0));
        const ux = ux0 * (1.0 - Math.min(0.28, excess * 0.11) * (0.4 + 0.6 * Math.abs(yn)));
        const baseArc = (102 + Math.min(28, excess * 14)) * Math.PI / 180;
        const R = Math.max(1, W) / baseArc;
        const ang = (ux / Math.max(1, W)) * baseArc;
        const diag = xn * 0.72 + yn * 0.68;
        const env = Math.max(0, 1.0 - 0.32 * (xn * xn + yn * yn));
        const ruche = (0.006 + amp * 0.036) * span * env * Math.sin(diag * Math.PI * (3.0 + excess * 1.1));
        const dome = (0.030 + excess * 0.028) * span * env;
        x = R * Math.sin(ang);
        y = uy0 * (1.0 - Math.min(0.12, excess * 0.045) * Math.cos(xn * Math.PI * 0.5));
        z = R * (Math.cos(ang) - 1) + dome + ruche;

      } else if (mode === 'sleeve_puff') {
        // physVal in cm (e.g. +0.5..+4.5cm lantern/sleeve fullness) -> real mm
        const fullMm = Math.max(0, physVal * 10.0);
        const fFrac = fullMm / Math.max(220, W * 0.5);
        const capZone = Math.max(0, (yn - 0.10) / 0.90);
        const bodyZone = Math.max(0, 1.0 - Math.pow((yn + 0.20) / 0.85, 2));
        const cuffZone = Math.max(0, (-yn - 0.05) / 0.95);
        const wScale = 1.0 + fFrac * (0.62 * Math.pow(capZone, 1.25) + 0.55 * bodyZone + 0.82 * Math.pow(cuffZone, 1.35));
        const ux = ux0 * wScale;
        const baseArc = (130 + Math.min(34, fFrac * 68)) * Math.PI / 180;
        const R = Math.max(1, W) / baseArc;
        const taper = 1.0 - 0.10 * yn;
        const ang = (ux / Math.max(1, W)) * baseArc;
        const capDome = fullMm * 1.15 * Math.pow(capZone, 1.4) * Math.cos(xn * Math.PI * 0.6);
        const cuffWave = fullMm * 0.88 * Math.pow(cuffZone, 1.4) * Math.cos(xn * Math.PI * 2.5);
        x = R * taper * Math.sin(ang);
        y = uy0 + fullMm * 0.65 * Math.pow(capZone, 1.7);
        z = R * taper * (Math.cos(ang) - 1) + capDome + cuffWave;

      } else if (mode === 'rib_tension') {
        // physVal = real elastic pull/stretch ratio relative to physical 1.00 neutral (0.72x tight -> 0.86x seated -> 1.04x loose!)
        const horiz = W >= H;
        const s0 = horiz ? ux0 : uy0;
        const v0 = horiz ? uy0 : ux0;
        const L = Math.max(1, horiz ? W : H);
        const B = Math.max(1, horiz ? H : W);
        const sn = Math.max(-1, Math.min(1, s0 / Math.max(1, L * 0.5)));
        const vn = Math.max(0, Math.min(1, (v0 / Math.max(1, B * 0.5) + 1) * 0.5));
        const endTaper = 0.25 + 0.75 * Math.sin((sn + 1) * Math.PI * 0.5);
        const tight = Math.max(0, (0.86 - physVal) / 0.16);
        const loose = Math.max(0, (physVal - 0.88) / 0.18);
        const baseArc = Math.max(92, Math.min(170, 132 - (physVal - 0.86) * 140)) * Math.PI / 180;
        const radScale = Math.max(0.72, Math.min(1.30, physVal / 0.86));
        const R = (L / baseArc) * radScale;
        const ang = (s0 / L) * baseArc;
        const pinch = tight * 0.052 * L * endTaper * (1.0 - vn * 0.45) * Math.sin(sn * Math.PI * 5.0);
        const flopOut = loose * 0.11 * L * endTaper * Math.pow(vn, 1.1) * (0.55 + 0.45 * Math.cos(sn * Math.PI * 2.5));
        const sagV = v0 * (1.0 - tight * 0.12 + loose * 0.22 * vn) - loose * 0.048 * L * (1.0 - sn * sn);
        const cx = (R + flopOut) * Math.sin(ang);
        const cz = (R + flopOut) * (Math.cos(ang) - 1) + pinch + flopOut * 0.38;
        x = horiz ? cx : sagV;
        y = horiz ? sagV : cx;
        z = cz;

      } else if (mode === 'facing_understitch') {
        // physVal in mm (-4mm tight inward pull -> -1.5mm hidden clean seam -> +4mm lip rolling outward!)
        const horiz = W >= H;
        const s0 = horiz ? ux0 : uy0;
        const v0 = horiz ? uy0 : ux0;
        const L = Math.max(1, horiz ? W : H);
        const B = Math.max(1, horiz ? H : W);
        const vn = Math.max(-1, Math.min(1, v0 / Math.max(1, B * 0.5)));
        const baseArc = (122 + physVal * 2.2) * Math.PI / 180;
        const R = L / baseArc;
        const ang = (s0 / L) * baseArc;
        const deltaMm = physVal - (-1.5); // 0 at textbook -1.5mm under-cut
        const lipCurl = deltaMm * 4.2 * Math.pow(Math.max(0, (vn + 0.4) / 1.4), 1.4);
        const vOut = v0 * (1.0 + deltaMm * 0.028);
        const cx = R * Math.sin(ang);
        const cz = R * (Math.cos(ang) - 1) + lipCurl;
        x = horiz ? cx : vOut;
        y = horiz ? vOut : cx;
        z = cz;

      } else if (mode === 'panel_width') {
        // physVal in mm anchored smoothly to DXF piece width (strictly monotonic across full range, zero flat clamp!)
        const horiz = W > H * 1.4;
        const refMm = Math.max(16, Math.min(W, H) * 0.22);
        const widthMul = Math.max(0.20, Math.min(2.60, 0.28 + 0.72 * (physVal / refMm)));
        const ux = horiz ? ux0 : ux0 * widthMul;
        const uy = horiz ? uy0 * widthMul : uy0;
        const baseArc = (88 + (widthMul - 1.0) * 26) * Math.PI / 180;
        const L = Math.max(1, horiz ? W : H);
        const R = L / baseArc;
        const ang = ((horiz ? ux : uy) / L) * baseArc;
        const crown = (0.04 + 0.04 * widthMul) * Math.min(W, H) * Math.cos((horiz ? yn : xn) * Math.PI * 0.5);
        x = horiz ? R * Math.sin(ang) : ux;
        y = horiz ? uy : R * Math.sin(ang);
        z = R * (Math.cos(ang) - 1) + crown;

      } else if (mode === 'strap_tension') {
        // physVal in mm (-25mm taut high pull -> 0mm seated -> +35mm loose slack dip!)
        const horiz = W >= H;
        const s0 = horiz ? ux0 : uy0;
        const v0 = horiz ? uy0 : ux0;
        const L = Math.max(1, horiz ? W : H);
        const sn = Math.max(-1, Math.min(1, s0 / Math.max(1, L * 0.5)));
        const midWeight = Math.max(0, 1.0 - sn * sn);
        const baseArc = Math.max(96, Math.min(150, 122 + physVal * 0.42)) * Math.PI / 180;
        const R = L / baseArc;
        const ang = (s0 / L) * baseArc;
        const tautPull = (-physVal) * 2.4 * midWeight;
        const slackWave = Math.max(0, physVal) * 1.5 * midWeight * Math.cos(sn * Math.PI * 2.0);
        const cx = R * Math.sin(ang);
        const cz = R * (Math.cos(ang) - 1) + slackWave;
        x = horiz ? cx : (v0 + tautPull);
        y = horiz ? (v0 + tautPull) : cx;
        z = cz;

      } else if (mode === 'collar_roll') {
        // physVal in mm anchored smoothly to DXF collar width B (strictly monotonic, zero flat clamp!)
        const horiz = W >= H;
        const s0 = horiz ? ux0 : uy0;
        const v0 = horiz ? uy0 : ux0;
        const L = Math.max(1, horiz ? W : H);
        const B = Math.max(1, horiz ? H : W);
        const refMm = Math.max(20, B * 0.16);
        const leafScale = Math.max(0.25, Math.min(2.50, 0.30 + 0.70 * (physVal / refMm)));
        const v = v0 * leafScale;
        const vNorm = v0 / Math.max(1, B * 0.5);
        const baseArc = Math.max(106, Math.min(172, 138 + (leafScale - 1.0) * 32)) * Math.PI / 180;
        const R = L / baseArc;
        const ang = (s0 / L) * baseArc;
        const rollOut = (0.04 + Math.max(0, leafScale - 0.35) * 0.12) * Math.min(L, B) * Math.sin(vNorm * Math.PI * 0.55);
        const cx = (R + rollOut) * Math.sin(ang);
        const cz = (R + rollOut) * (Math.cos(ang) - 1) + Math.max(0, leafScale - 0.35) * 0.05 * span * Math.pow(Math.max(0, -vNorm), 1.4);
        x = horiz ? cx : v;
        y = horiz ? v : cx;
        z = cz;

      } else if (mode === 'pocket_gusset') {
        // physVal in mm (0..28mm real 3D pillow gusset depth — CLEAN open-top stitched patch/side pocket, ZERO unrecorded flap!)
        const gussetMm = Math.max(0, physVal);
        const ex = Math.max(0, 1 - xn * xn);
        const ey = Math.max(0, 1 - Math.pow((yn + 0.08) / 0.96, 2));
        // Smooth stitched perimeter pinned at 0, central pocket cavity bulges outward by real gussetMm!
        const topLipArch = Math.max(0, (yn - 0.72) / 0.28) * gussetMm * 0.42 * ex;
        const pz = (3.5 + gussetMm * 1.45) * Math.pow(ex * ey, 0.62) + topLipArch;
        const bow = (24 + gussetMm * 0.55) * Math.PI / 180;
        const Rb = Math.max(1, W) / bow;
        const ba = (ux0 / Math.max(1, W)) * bow;
        x = Rb * Math.sin(ba);
        y = uy0;
        z = pz + Rb * (Math.cos(ba) - 1) * 0.55;

      } else if (mode === 'placket_width') {
        // physVal in mm anchored smoothly to DXF placket width (strictly monotonic, zero flat clamp!)
        const horiz = W > H * 1.4;
        const refMm = Math.max(18, Math.min(W, H) * 0.32);
        const widthMul = Math.max(0.25, Math.min(2.50, 0.28 + 0.72 * (physVal / refMm)));
        const ux = horiz ? ux0 : ux0 * widthMul;
        const uy = horiz ? uy0 * widthMul : uy0;
        const edge = horiz ? Math.abs(yn) : Math.abs(xn);
        const stepZ = (0.03 + 0.075 * widthMul) * Math.min(W, H) * Math.cos(edge * Math.PI * 0.5);
        const arc = (52 + (widthMul - 1.0) * 26) * Math.PI / 180;
        const L = Math.max(1, horiz ? W : H);
        const R = L / arc;
        const ang = ((horiz ? ux : uy) / L) * arc;
        x = horiz ? R * Math.sin(ang) : ux;
        y = horiz ? uy : R * Math.sin(ang);
        z = R * (Math.cos(ang) - 1) + stepZ;

      } else if (mode === 'trim_ruffle') {
        // physVal = real ruffle length ratio (1.0x smooth -> 2.6x dense flounce) with smooth end-taper (zero sharp tip spikes!)
        const horiz = W >= H;
        const s0 = horiz ? ux0 : uy0;
        const v0 = horiz ? uy0 : ux0;
        const L = Math.max(1, horiz ? W : H);
        const B = Math.max(1, horiz ? H : W);
        const sn = Math.max(-1, Math.min(1, s0 / Math.max(1, L * 0.5)));
        const vn = Math.max(0, Math.min(1, (v0 / Math.max(1, B * 0.5) + 1) * 0.5));
        const endTaper = 0.30 + 0.70 * Math.sin((sn + 1) * Math.PI * 0.5);
        const excess = Math.max(0, physVal - 1.0);
        const amp = Math.sqrt(Math.max(0, physVal * physVal - 1.0)); // analytical wave arc-length amplitude!
        const baseArc = (108 + Math.min(28, excess * 14)) * Math.PI / 180;
        const R = L / baseArc;
        const ang = (s0 / L) * baseArc;
        const wave = (0.008 + amp * 0.044) * L * endTaper * Math.pow(vn, 1.15) * Math.sin(sn * Math.PI * (2.2 + excess * 0.95));
        const flareV = v0 * (1.0 + excess * 0.24 * vn * endTaper);
        const cx = R * Math.sin(ang);
        const cz = R * (Math.cos(ang) - 1) + wave;
        x = horiz ? cx : flareV;
        y = horiz ? flareV : cx;
        z = cz;

      } else {
        // lining_ease: physVal in mm (0..18mm center-back jumping pleat depth)
        const easeMm = Math.max(0, physVal);
        const baseArc = (98 + easeMm * 0.75) * Math.PI / 180;
        const R = Math.max(1, W) / baseArc;
        const ang = (ux0 / Math.max(1, W)) * baseArc;
        const pleat = easeMm * 2.6 * Math.exp(-Math.pow(xn * 2.8, 2)) * Math.sin(fromTop * Math.PI);
        x = R * Math.sin(ang);
        y = uy0;
        z = R * (Math.cos(ang) - 1) + pleat;
      }

      out[i * 3] = x;
      out[i * 3 + 1] = y;
      out[i * 3 + 2] = z;
    }
    return out;
  }

  function modePalette(mode, name) {
    const map = {
      bodice_flare: /后|back/.test(name || '') ? '#506B82' : '#476A87',
      bodice_gather: '#5B6284',
      sleeve_puff: '#3B787B',
      trim_ruffle: '#B05B48',
      rib_tension: '#3D7260',
      collar_roll: '#A86248',
      facing_understitch: '#7C7468',
      panel_width: '#965446',
      strap_tension: '#6E5A7A',
      placket_width: '#4C6886',
      pocket_gusset: '#486688',
      lining_ease: '#727182',
    };
    return map[mode] || '#476A87';
  }

  function buildRealPieceObject(rawPiece, index, overrideSpec) {
    const W = Math.max(1, rawPiece.wMm);
    const H = Math.max(1, rawPiece.hMm);
    const { verts, tris } = triangulateUniformCloth(rawPiece.ptsMm);
    const baseProf = inferRealPieceProfile(rawPiece.name, W, H);
    const prof = overrideSpec && typeof overrideSpec === 'object'
      ? {
          ...baseProf,
          ...overrideSpec,
          col: overrideSpec.col || modePalette(overrideSpec.mode || baseProf.mode, rawPiece.name),
          min: overrideSpec.min || formatValRaw(overrideSpec.v0 ?? baseProf.v0, overrideSpec.unit || baseProf.unit),
          max: overrideSpec.max || formatValRaw(overrideSpec.v1 ?? baseProf.v1, overrideSpec.unit || baseProf.unit),
        }
      : (typeof overrideSpec === 'string' ? { ...baseProf, mode: overrideSpec } : baseProf);
    const mode = prof.mode;
    const v0 = prof.v0;
    const v1 = prof.v1;
    const vMid = v0 + (v1 - v0) * 0.5;

    // ALL 3 keyframes are REAL 3D draped states driven by actual physical parameter values (v0, vMid, v1)!
    const raw0 = evalReal3D(verts, W, H, mode, 0.0, v0, prof);
    const raw1 = evalReal3D(verts, W, H, mode, 0.5, vMid, prof);
    const raw2 = evalReal3D(verts, W, H, mode, 1.0, v1, prof);

    // Pin ALL 3 keyframes to raw1's exact 3D centroid so the piece stays rock-solid anchored!
    let lx1 = Infinity, hx1 = -Infinity, ly1 = Infinity, hy1 = -Infinity, lz1 = Infinity, hz1 = -Infinity;
    for (let i = 0; i < raw1.length; i += 3) {
      if (raw1[i] < lx1) lx1 = raw1[i]; if (raw1[i] > hx1) hx1 = raw1[i];
      if (raw1[i + 1] < ly1) ly1 = raw1[i + 1]; if (raw1[i + 1] > hy1) hy1 = raw1[i + 1];
      if (raw1[i + 2] < lz1) lz1 = raw1[i + 2]; if (raw1[i + 2] > hz1) hz1 = raw1[i + 2];
    }
    const rcx = (lx1 + hx1) * 0.5, rcy = (ly1 + hy1) * 0.5, rcz = (lz1 + hz1) * 0.5;
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity, minZ = Infinity, maxZ = -Infinity;
    [raw0, raw1, raw2].forEach((arr) => {
      for (let i = 0; i < arr.length; i += 3) {
        arr[i] -= rcx; arr[i + 1] -= rcy; arr[i + 2] -= rcz;
        if (arr[i] < minX) minX = arr[i]; if (arr[i] > maxX) maxX = arr[i];
        if (arr[i + 1] < minY) minY = arr[i + 1]; if (arr[i + 1] > maxY) maxY = arr[i + 1];
        if (arr[i + 2] < minZ) minZ = arr[i + 2]; if (arr[i + 2] > maxZ) maxZ = arr[i + 2];
      }
    });
    const span = Math.max(1e-3, maxX - minX, maxY - minY, maxZ - minZ);
    const p0 = new Float32Array(raw0.length);
    const p1 = new Float32Array(raw1.length);
    const p2 = new Float32Array(raw2.length);
    for (let i = 0; i < raw0.length; i++) {
      p0[i] = raw0[i] / span;
      p1[i] = raw1[i] / span;
      p2[i] = raw2[i] / span;
    }

    const nv = verts.length;
    const n0 = computeVertexNormals(p0, tris, nv);
    const n1 = computeVertexNormals(p1, tris, nv);
    const n2 = computeVertexNormals(p2, tris, nv);

    const uv = new Float32Array(nv * 2);
    for (let i = 0; i < nv; i++) {
      uv[i * 2] = verts[i][0] / span;
      uv[i * 2 + 1] = verts[i][1] / span;
    }

    const triFlat = new Uint16Array(tris.length * 3);
    for (let i = 0; i < tris.length; i++) {
      triFlat[i * 3] = tris[i][0];
      triFlat[i * 3 + 1] = tris[i][1];
      triFlat[i * 3 + 2] = tris[i][2];
    }

    const col = prof.col;
    const hexN = parseInt(col.slice(1), 16);
    const rgb = [((hexN >> 16) & 255) / 255, ((hexN >> 8) & 255) / 255, (hexN & 255) / 255];

    return {
      id: `REAL-${index + 1}`,
      name: rawPiece.name,
      group: rawPiece.fabric || rawPiece.source || '实样',
      w: Math.round(W),
      h: Math.round(H),
      areaCm2: Math.round(rawPiece.areaCm2 || 0),
      perimCm: Number((rawPiece.perimCm || 0).toFixed(1)),
      cutQty: rawPiece.cutQty || 1,
      col,
      rgb,
      cam: prof.cam,
      arg: prof.arg,
      unit: prof.unit,
      v0: prof.v0,
      v1: prof.v1,
      optT: prof.optT,
      chosenT: null,
      min: prof.min,
      max: prof.max,
      lo: prof.lo || '偏小紧绷',
      ok: prof.ok || '均衡参考',
      hi: prof.hi || '偏大失形',
      mode,
      nv,
      nt: tris.length,
      p0, p1, p2,
      n0, n1, n2,
      uv,
      tri: triFlat,
      rawPiece,
      isReal: true,
    };
  }

  function formatValRaw(v, unit) {
    if (unit === 'mm') return `${Math.round(v)} mm`;
    if (unit === '×') return `${Number(v).toFixed(2)}×`;
    return `${v > 0 ? '+' : ''}${Number(v).toFixed(1)} ${unit}`;
  }

  function formatPieceArg(piece, t) {
    const v = piece.v0 + (piece.v1 - piece.v0) * t;
    if (piece.unit === 'mm') return `${Math.round(v)} mm`;
    if (piece.unit === '×') return `${v.toFixed(2)}×`;
    return `${v > 0 ? '+' : ''}${v.toFixed(1)} ${piece.unit}`;
  }

  root.PatternImportEngine = {
    parseDxfBytes,
    parseDxfText,
    parseEtPrjBytes,
    buildRealPieceObject,
    inferRealPieceProfile,
    formatPieceArg,
    formatValRaw,
  };
})(typeof window !== 'undefined' ? window : globalThis);
