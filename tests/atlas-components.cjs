// Verify every component and inspection with the actual offline engines.
const assert = require('node:assert/strict');
const assets = '../src/check_garment/assets/';
const rows = require(assets+'atlas.json').rows;
const samples = require(assets+'component_samples.json');
const checks = require(assets+'inspections.json');
const cases = require('./inspection-cases.json');
require(assets+'inspection_engine.js');
require(assets+'atlas_rules.js');
require(assets+'sample_engine.js');

const report = {samples:[], inspections:[], missing:0, invalid:0};
for(const [id, definition] of Object.entries(samples)){
  const row=rows.find(r=>r.kind==='part'&&r.id===id);
  const sample={...definition,name:row.label};
  const example={parent:id,sample};
  for(const measurements of [{},{width:sample.width*1.25,height:sample.height*.75}]){
    const study=ComponentSample.draft(example,{measurements});
    const piece=study.pattern.pieces[0];
    assert.deepEqual(piece.points_cm[0],piece.points_cm.at(-1),id);
    assert(piece.guides_cm.length && piece.area_cm2>0 && piece.perimeter_cm>0,id);
    assert.equal(study.pattern.fit_verified,false);
    for(const [k,key] of ['width','height'].entries()){
      const v=piece.points_cm.map(p=>p[k]);
      assert(Math.abs(10*(Math.max(...v)-Math.min(...v))-(measurements[key]??sample[key]))<.001,id);
    }
    assert(!/NaN|Infinity|undefined/.test(ComponentSample.svg(study)+ComponentSample.dxf(study)),id);
  }
  for(const m of [{height:4.99},{width:5001},{width:'105'},{size:40}]){
    assert.throws(()=>ComponentSample.draft(example,{measurements:m}));
  }
  report.samples.push(id);
}
for(const r of rows.filter(r=>r.kind==='craft')){
  if(r.rule==='inspection')r.inspection=checks[r.id];
  assert(AtlasRules.fields(r).length,r.id);
  if(!r.inspection)continue;
  const {passValues,failChange}=cases[r.id];
  const evaluate=values=>AtlasRules.evaluate(r,values);
  const pass=evaluate(passValues),fail=evaluate({...passValues,...failChange});
  assert.equal(pass.status,'PASS',r.id);
  assert.equal(fail.status,'FAIL',r.id);
  assert.equal(pass.fit_verified,false);
  assert.equal(evaluate({}).status,'UNVERIFIED');
  assert.throws(()=>evaluate({...passValues,unexpected:0}));
  const used=new Set(r.inspection.checks.flatMap(c=>c.args));
  for(const field of pass.fields){
    const {key,min,max,integer,unit}=field;
    assert(used.has(key),r.id+' '+key);
    const reduced={...passValues};
    delete reduced[key];
    const missing=evaluate(reduced);
    assert.equal(missing.status,'UNVERIFIED');
    assert.deepEqual(missing.missing,[key]);
    report.missing++;
    for(const wrong of unit==='bool' ? [0,'false'] : ['2',NaN,Infinity,min-1,max+1,...(integer?[1.5]:[])]){
      assert.throws(()=>evaluate({...passValues,[key]:wrong}),r.id+' '+key);
      report.invalid++;
    }
  }
  for(const {op,args} of r.inspection.checks){
    if(!['range','order'].includes(op))continue;
    const [lo,hi]=op==='range'?args.slice(1):args;
    assert.throws(()=>evaluate({...passValues,[lo]:passValues[hi]+1}));
  }
  report.inspections.push({id:r.id,pass:pass.status,fail:fail.status,missing:pass.fields.length});
}
assert.equal(report.samples.length,80);
assert.equal(report.inspections.length,47);
assert.deepEqual(report.inspections.map(r=>r.id).sort(),Object.keys(cases).sort());
console.log(JSON.stringify(report));
