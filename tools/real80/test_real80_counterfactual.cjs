#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '../..');
const HTML_PATH = path.join(ROOT, 'dist', 'check-garment-real80-impact.html');
const ENGINE_PATH = path.join(__dirname, 'pattern_import_engine.js');
const SPEC_PATH = path.join(__dirname, 'real80-craft-spec.json');

require(ENGINE_PATH);
const eng = globalThis.PatternImportEngine;
const html = fs.readFileSync(HTML_PATH, 'utf8');
const specs = JSON.parse(fs.readFileSync(SPEC_PATH, 'utf8'));
const m = html.match(/const DATA = (\{.*?\});\n/);
if (!m) throw new Error('Embedded DATA block not found in baked HTML');
const DATA = JSON.parse(m[1]);

const unflatten = (a) => {
  const out = [];
  for (let i = 0; i + 1 < a.length; i += 2) out.push([a[i], a[i + 1]]);
  return out;
};
const maxArrDiff = (a, b) => {
  let d = 0;
  for (let i = 0; i < a.length; i++) d = Math.max(d, Math.abs(a[i] - b[i]));
  return d;
};

let nanCount = 0;
let totalVerts = 0;
const fails = [];

for (let i = 0; i < DATA.pieces.length; i++) {
  const meta = DATA.pieces[i];
  const ptsMm = unflatten(DATA.sheets[meta.s].items[meta.k].p);
  const raw = { name: meta.n, fabric: meta.g, ptsMm, wMm: meta.w, hMm: meta.h, areaCm2: meta.a, perimCm: meta.pm };
  const spBase = { mode: meta.m, arg: meta.ag, unit: meta.u, v0: meta.v0, v1: meta.v1, optT: meta.ot };
  const span = meta.v1 - meta.v0;
  const spInward = { ...spBase, v0: meta.v0 + span * 0.20, v1: meta.v1 - span * 0.20 };
  const spShiftLo = { ...spBase, v0: meta.v0 + span * 0.15 };

  const oA = eng.buildRealPieceObject(raw, i, spBase);
  const oIn = eng.buildRealPieceObject(raw, i, spInward);
  const oLo = eng.buildRealPieceObject(raw, i, spShiftLo);

  totalVerts += oA.nv;
  for (let v = 0; v < oA.nv * 3; v++) {
    if (!Number.isFinite(oA.p0[v]) || !Number.isFinite(oA.p1[v]) || !Number.isFinite(oA.p2[v])) nanCount++;
  }
  const d01 = maxArrDiff(oA.p0, oA.p1);
  const d12 = maxArrDiff(oA.p1, oA.p2);
  const dp0 = maxArrDiff(oA.p0, oIn.p0);
  const dp2 = maxArrDiff(oA.p2, oIn.p2);
  const dp1 = maxArrDiff(oA.p1, oLo.p1);
  if (d01 <= 1e-4 || d12 <= 1e-4 || dp0 <= 1e-4 || dp2 <= 1e-4 || dp1 <= 1e-4) {
    fails.push({ idx: meta.i, name: meta.n, mode: meta.m, d01, d12, dp0, dp2, dp1 });
  }
}

const extUrls = (html.match(/https?:\/\//g) || []).length;
const staleHit = (html.match(/命中原衣/g) || []).length;
const coverCount = Object.keys(DATA.covers || {}).length;

const summary = {
  pieces: DATA.pieces.length,
  specs: specs.length,
  covers: coverCount,
  totalVerts,
  fits1DrawCall: totalVerts <= 60000,
  extUrls,
  nanCount,
  staleHit,
  failCount: fails.length,
};
console.log(JSON.stringify(summary));

if (
  summary.pieces !== 80 ||
  summary.specs !== 80 ||
  summary.covers !== 80 ||
  !summary.fits1DrawCall ||
  summary.extUrls !== 0 ||
  summary.nanCount !== 0 ||
  summary.staleHit !== 0 ||
  summary.failCount !== 0
) {
  console.error('FAILED:', fails);
  process.exit(1);
}
