// Run on a CPU worker. Compare every configured part including inherited keys.
const assert=require('node:assert/strict');
const path=require('node:path');
const base=path.resolve(__dirname,'../src/check_garment/assets');
const load=name=>require(path.join(base,name));
load('freesewing.min.js');load('pattern_engine.js');load('pattern_cad_kernel.js');load('atlas_rules.js');
const {designs,collection}=FreeSewingAtlas;
const rows=load('freesewing.json').designs;
assert.deepEqual(rows.map(d=>d.id),collection);
const report={designs:[],book:[],types:{},lineOnly:[],warnings:[],contours:0};
for(const d of rows){
  const keys=Object.keys(new designs[d.id]().getConfig().parts).sort();
  assert.deepEqual(d.parts.map(p=>p.key).sort(),keys);
  const drafts=new Map();
  const sample=PatternEngine.draft(d.id,{});
  drafts.set('{}',sample);
  if(sample.warnings.length)report.warnings.push([d.id,sample.warnings]);
  const visible=[];
  for(const p of d.parts){
    report.types[p.type]=(report.types[p.type]||0)+1;
    const opts=JSON.stringify(p.variant||{});
    if(!drafts.has(opts))drafts.set(opts,PatternEngine.draft(d.id,p.variant));
    const pc=drafts.get(opts).parts.find(v=>v.key===p.key);
    assert.equal(pc.visible,['default','optional'].includes(p.type),d.id+'/'+p.key);
    if(!pc.visible)continue;
    const svg=PatternEngine.svg([pc]);
    assert(!/NaN|Infinity|undefined/.test(svg),d.id+'/'+p.key);
    assert(pc.box.every(Number.isFinite)&&pc.paths.length);
    visible.push(pc.key);
    if(!pc.contours.length) report.lineOnly.push([d.id,p.key]);
    else {
      const pack=PatternEngine.pattern(d.id,[pc]);
      assert(pack.pieces.length&&pack.pieces.every(c=>c.area_cm2>0&&c.perimeter_cm>0&&c.points_cm.flat().every(Number.isFinite)));
      report.contours+=pack.pieces.length;
    }
  }
  assert(visible.length,d.id);
  report.designs.push({id:d.id,defined:keys.length,visible});
}
for(const key of PatternCAD.ALL_KEYS){
  const s=PatternCAD.solveByKey(key);
  const svg=PatternCAD.renderSolvedSVG(s,{forExport:true});
  const dxf=PatternCAD.exportSolvedDXF(s,{includeSeam:false});
  assert(!/NaN|Infinity/.test(svg+dxf) && svg.includes('<svg') && dxf.includes('EOF'),key);
  assert(s.drcPass,key);
  report.book.push({key,drc:s.drcPass,pieces:s.pieces.map(p=>p.name)});
}
for(const row of load('atlas.json').rows){
  assert.equal(AtlasRules.evaluate(row).status,'UNVERIFIED');
}
assert.deepEqual(report.lineOnly,[['polly','polly.preview'],['waralee','waralee.mini']]);
assert.deepEqual(report.types,{default:410,optional:61,dependency:141,reference:6});
console.log(JSON.stringify(report));
