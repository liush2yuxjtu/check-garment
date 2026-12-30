// Node bridge for the identical local engine shipped in the offline HTML.
const fs=require('node:fs');
function run({row,values,settings,format,sample}) {
  for(const k of ['measurements','options','body','params']){
    if(Object.hasOwn(settings,k) && (!settings[k]||typeof settings[k]!=='object'||Array.isArray(settings[k])))
      throw Error('Expected an object for '+k);
  }
  if (row.kind==='design'||row.kind==='fs-piece') {
    require('./freesewing.min.js');
    require('./pattern_engine.js');
    const opts={...row.variant,...settings,options:{...row.variant?.options,...settings.options}};
    if(row.design==='library')opts.options={...PatternEngine.variants('library')[0].options,...opts.options};
    const result=PatternEngine.draft(row.design,opts);
    const parts=result.parts.filter(p=>row.key?p.key===row.key:p.visible);
    if (!parts.length && row.key)throw Error('Unknown part');
    const data={model:result.model,example:row.design==='library',angle_unit:'shoulderSlope in degrees',measurements_mm:result.measurements,required:result.required,
      settings:opts,warnings:result.warnings,parts:parts.map(({paths,contours,...p})=>({...p,
        path_count:paths.length,contours:contours.map(({points_cm,...m})=>m)}))};
    if(format){
      if(parts.some(p=>!p.visible))throw Error('No output for this configuration. This is a hidden or construction-only part.');
      data.output=format==='svg'?PatternEngine.svg(parts):PatternEngine.pattern(row.design,parts);
    }
    return data;
  }
  if(row.kind==='book' && row.solver) {
    require('./pattern_cad_kernel.js');
    if(!PatternCAD.ALL_KEYS.includes(row.solver))throw Error('Unknown solver');
    for(const k of Object.keys(settings))if(!['body','params'].includes(k))throw Error('Expected body/params');
    const ranges={height:[145,185],bust:[72,116],waist:[54,104],hip:[78,122],backLen:[33,45]};
    for (const [k,v] of Object.entries(settings.body||{})){
      if(!Object.hasOwn(ranges,k)||!Number.isFinite(v)||v<ranges[k][0]||v>ranges[k][1])throw Error('Body measurement out of range: '+k);
    }
    const allowed={
      block_bodice:'bustEase dartSize',dart_transfer:'dartAngle slashes gatherRatio dartTarget',
      sleeve_setin:'capDiv capLift fullness',trouser_crotch:'backSlope crotchDrop waistRise',
      collar_stand:'riseCm standCm spread',collarless_contour:'neckDrop contourMm',
      sleeveless_armhole:'ahLift shTrim',sleeve_raglan:'pitchAngle gusset',hood_draft:'hoodH hoodD',
      skirt_flare:'flare tierStep',culotte_draft:'dropCm pleatCm',shirt_blouse:'placket yokeDepth',
      dress_princess:'waistIn hemFlare',suit_lapel:'padCm lapelW',vest_waistcoat:'vCut waistTap',
      coat_outerwear:'bustEase ahDrop',bra_corset:'cupDiff boningCnt',lingerie_swim:'negEase grainAngle',
      evening_qipao:'collarH sideDart slitH',anatomy_sizing:'posture shoulderSlope',
      sizing_chart:'bustCm waistCm',drafting_symbols:'seamCm cornerDeg'
    }[row.solver].split(' ');
    const limits={capDiv:[2.6,5],capLift:[0,5],fullness:[1,2.4],slashes:[1,5]};
    for(const [k,v] of Object.entries(settings.params||{})){
      if(!allowed.includes(k))throw Error('Unknown drafting parameter: '+k);
      if(k==='dartTarget' && PatternCAD.DART_TARGETS.some(t=>t.id===v))continue;
      if(limits[k] && (v<limits[k][0]||v>limits[k][1]))throw Error('Drafting parameter out of range: '+k);
      if(!Number.isFinite(v)||Math.abs(v)>1000) throw Error('Invalid drafting parameter: '+k);
    }
    const s=PatternCAD.solveByKey(row.solver,settings.body,settings.params);
    const data={parameters:allowed,settings,representative:true,metrics:s.metrics,drc:s.drcPass,parts:s.pieces.map(p=>({
      name:p.name,perimeter_mm:p.drc.perimeterMm,closure_mm:p.drc.closureErrMm,intersections:p.drc.selfIntersections}))};
    if(format && !s.drcPass)throw Error('Geometry check failed. Review the measurements before export.');
    if(format) data.output=format==='svg'?PatternCAD.renderSolvedSVG(s,{forExport:true}):PatternCAD.exportSolvedDXF(s,{includeSeam:false});
    if(data.output && /NaN|Infinity|undefined/.test(data.output))throw Error('Invalid geometry');
    return data;
  }
  require('./inspection_engine.js');
  require('./atlas_rules.js');
  const evaluation=AtlasRules.evaluate(row,values);
  if(sample) {
    require('./sample_engine.js');
    const study=ComponentSample.draft(sample,settings);
    const {measurements_mm,pieces,component}=study.pattern;
    Object.assign(evaluation,{representative:true,component,measurements_mm,
      seam_allowance_mm:0,parts:pieces.map(({points_cm,guides_cm,...p})=>({...p,point_count:points_cm.length-1}))});
    if(format)evaluation.output=format==='json'?study.pattern:ComponentSample[format](study);
  }
  return evaluation;
}
try {
  const result=run(JSON.parse(fs.readFileSync(0,'utf8')));
  process.stdout.write(JSON.stringify(result));
} catch(error) {
  process.stderr.write(String(error.message).slice(0,400));
  process.exitCode=2;
}
