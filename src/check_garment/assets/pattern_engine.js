/* Shared by the browser, Node bridge and catalog builder. FreeSewing lengths are mm. */
(function (root) {
  'use strict';
  const modelFor = id => ['bent','brian','bruce','carlton','jaeger','simon','shin'].includes(id)
    ? 'cisMaleAdult38' : ['otis','bob'].includes(id) ? 'cisFemaleDoll60' : 'cisFemaleAdult38';
  const variants = id => ({
    library: [{options:{mockRectangle:true,mockSleeve:true,mockTwoPartSleeve:true,mockThreePartHood:true}}],
    charlie: [{options:{waistbandCurve:0.15}}],
    jett: [{expand:true,options:{liningArmscyeShift:0.05,armholeShiftAngle:0}}],
    // Toni uses multiples of a 10 mm base for rib height. Draft 30 mm folded.
    tina: [{options:{frontCoverage:1,splitFrontPart:true}},{options:{ribbingHeight:3,construction:'set-in'}}],
    toni: [{options:{ribbingHeight:3,construction:'set-in'}}],
    octoplushy: [{expand:false,options:{type:'octopus'}},{expand:false,options:{type:'squid'}}],
    shale: [{options:{pocket:'inset',elasticOnlyOnBack:true,splitParts:true}}],
    polly: [{options:{faceType:'snout',legType:'anthro'}},{options:{faceType:'hairline'}}],
    simon: [{options:{separateButtonholePlacket:true,separateButtonPlacket:true}}],
    simone: [{options:{separateButtonholePlacket:true,separateButtonPlacket:true}}],
  })[id] || [];
  const round = n => +n.toFixed(4);
  function assert(condition, message) { if (!condition) throw Error(message); }
  function point(p) {
    assert(p && Number.isFinite(p.x) && Number.isFinite(p.y), 'Invalid path coordinates');
    return [round(p.x),round(p.y)];
  }
  const dist = (p,q) => Math.hypot(p[0]-q[0],p[1]-q[1]);
  const midpoint = (p,q) => [(p[0]+q[0])/2,(p[1]+q[1])/2];
  // Keep the original SVG Beziers. Subdivide only for measurements and polygon import.
  function flatten(points,a,b,c,d,depth=0) {
    const span = dist(a,d);
    const off = p => Math.abs((d[0]-a[0])*(a[1]-p[1])-(d[1]-a[1])*(a[0]-p[0])) / (span || 1);
    if (depth>=14 || (Math.max(off(b),off(c))<0.1 && dist(a,b)+dist(b,c)+dist(c,d)-span<0.1)) {
      points.push(d); return;
    }
    const ab=midpoint(a,b),bc=midpoint(b,c),cd=midpoint(c,d),abc=midpoint(ab,bc),bcd=midpoint(bc,cd),m=midpoint(abc,bcd);
    flatten(points,a,ab,abc,m,depth+1);
    flatten(points,m,bcd,cd,d,depth+1);
  }
  function extractPaths(part) {
    const runs=[];
    for (const [name,path] of Object.entries(part.paths)) {
      if (path.hidden || (name.startsWith('__') && !name.startsWith('__macro_ringsector'))) continue;
      let run;
      for (const op of path.ops) {
        if (op.type==='move') {
          const p=point(op.to);
          run={name,d:'M'+p,points:[p],classes:path.attributes.list.class||[]};
          runs.push(run);
        } else if (run && op.type==='line') {
          const p=point(op.to);run.d+='L'+p;run.points.push(p);
        } else if (run && op.type==='curve') {
          const b=point(op.cp1),c=point(op.cp2),d=point(op.to);
          run.d+='C'+b+' '+c+' '+d;
          flatten(run.points,run.points.at(-1),b,c,d);
        } else if (run && op.type==='close') {
          run.d+='Z';run.points.push(run.points[0]);
        }
      }
    }
    // Gozer uses Point.addCircle, not Path.seam.
    for (const [name,p] of Object.entries(part.points)) {
      const attrs=p.attributes.list,r=+attrs['data-circle']?.[0];
      if (!(r>0 && Number.isFinite(r))) continue;
      const [x,y]=point(p);
      const points=Array.from({length:361},(_,i)=>[x+r*Math.cos(i*Math.PI/180),y+r*Math.sin(i*Math.PI/180)]);
      runs.push({name,d:'M'+[x+r,y]+'A'+[r,r,0,1,0,x-r,y]+'A'+[r,r,0,1,0,x+r,y]+'Z',points,classes:attrs['data-circle-class']||[]});
    }
    return runs.filter(r=>r.points.length>1);
  }
  const area = pts => Math.abs(pts.reduce((a,p,i)=>{const q=pts[(i+1)%pts.length];return a+p[0]*q[1]-p[1]*q[0];},0)/2);
  const closed = pts => pts.length>=4 && dist(pts[0],pts.at(-1))<=0.1 && area(pts)>1;
  function outlines(runs,key) {
    if (/\.(preview|mini)$/.test(key)) return [];
    const edges=runs.filter(r=>
      // These are duplicated construction paths over the actual edges.
      !(key==='polly.anthro_foot_sole' && /saHalf/i.test(r.name)) &&
      !(key==='sarah.back' && /mirroredBack(Top|Bottom)/.test(r.name)) &&
      !(key.startsWith('sophie.') && r.name==='shared') &&
      !r.classes.some(k=>/^(help|hint|note|dashed|dotted|lining-annotation|grainline|sa)$/.test(k))
      && (/seam|outline|^panel\d|^section$|^gore|^body$|^sleeve$|^gusset$|^shield$/i.test(r.name)
        || r.classes.some(k=>/^(fabric|lining|canvas|interfacing|various|ribbing)$/.test(k))
        || (key.startsWith("sophie.") && /Fold$/.test(r.name))
        || /^__macro_ringsector/.test(r.name)
        || /^(crux\.(front|back)pocketfacing|hi\..+Teeth|percy\.(back|pocket_facing)|polly\.|sarah\.|sophie\.|sunny\.|jett\.lining_front)/.test(key)
            && !/fold|mark|helper|notch/i.test(r.name)));
    const remaining=edges.filter(r=>!closed(r.points)).map(r=>r.points);
    const contours=edges.filter(r=>closed(r.points)).map(r=>r.points);
    // Do not close an arbitrary polyline. Join only matching endpoints.
    while(remaining.length) {
      let chain=remaining.shift();
      while(!closed(chain)) {
        const end=chain.at(-1);
        const i=remaining.findIndex(p=>dist(end,p[0])<=0.1||dist(end,p.at(-1))<=0.1);
        if(i<0)break;
        const next=remaining.splice(i,1)[0];
        chain=chain.concat((dist(end,next[0])<=0.1?next:next.slice().reverse()).slice(1));
      }
      if(closed(chain)) contours.push(chain);
    }
    return contours.sort((a,b)=>area(b)-area(a)).map(poly=>({
      // SVG has y down. The local net-pattern reader measures y up from the hem.
      points_cm:poly.map(([x,y])=>[round(x/10),round(-y/10)]),
      area_cm2:round(area(poly)/100),
      perimeter_cm:round(poly.slice(1).reduce((s,p,i)=>s+dist(p,poly[i]),0)/10)
    }));
  }
  function partData(key,part,cut,dependency) {
    const runs=part ? extractPaths(part) : [];
    const pts=runs.flatMap(r=>r.points);
    const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
    const box=pts.length?[Math.min(...xs),Math.min(...ys),Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys)].map(round):null;
    const visible=!!(box && !part.hidden && !dependency && box[2]>0 && box[3]>0);
    return {key,visible,dependency,box,paths:runs.map(r=>r.d),contours:visible?outlines(runs,key):[],
      materials:cut?.materials||{},onFold:!!cut?.cutOnFold,grain:cut?.grain};
  }
  function draft(id,settings={}) {
    const {designs,collection,models}=root.FreeSewingAtlas;
    assert(collection.includes(id),'Unknown design: '+id);
    assert(settings && typeof settings==='object' && !Array.isArray(settings),'Expected settings object');
    for(const k of Object.keys(settings)) assert(['measurements','options','expand'].includes(k),'Unknown setting: '+k);
    const cfg=new designs[id]().getConfig(),model=modelFor(id);
    const measurements={...models[model]},options={};
    for(const key of ['measurements','options'])if(Object.hasOwn(settings,key)){
      const obj=settings[key];
      assert(obj && typeof obj==='object' && !Array.isArray(obj),'Expected object: '+key);
    }
    for (const [key,v] of Object.entries(settings.measurements||{})) {
      assert(Object.hasOwn(measurements,key) && cfg.measurements.includes(key) && Number.isFinite(v) && v>0 && v<=(key==='shoulderSlope'?90:5000),'Invalid measurement: '+key);
      measurements[key]=v;
    }
    for(const [key,v] of Object.entries(settings.options||{})) {
      const def=cfg.options[key];
      if (id==='library' && ['mockRectangle','mockSleeve','mockTwoPartSleeve','mockThreePartHood'].includes(key) && typeof v==='boolean') {
        options[key]=v; continue;
      }
      assert(Object.hasOwn(cfg.options,key) && typeof def==='object' && def,'Unknown option: '+key);
      const scale=def.pct!==undefined?100:1;
      assert(def.list ? def.list.includes(v) : def.bool!==undefined ? typeof v==='boolean' :
        Number.isFinite(v) && Math.abs(v)<=5000 && !(v*scale<def.min || v*scale>def.max), 'Invalid option: '+key);
      options[key]=v;
    }
    assert(settings.expand===undefined||typeof settings.expand==='boolean','Invalid expand setting');
    const p=new designs[id]({measurements,options,sa:0,complete:true,paperless:false,
      ...(settings.expand===undefined?{}:{expand:settings.expand})});
    p.draft();
    const logs=p.getLogs(), sets=[logs.pattern,...logs.sets], errors=sets.flatMap(s=>s.error);
    assert(errors.length===0,errors.join(' '));
    const cutlist=p.setStores[0].get('cutlist')||{};
    const parts=Object.keys(cfg.parts).map(key=>partData(key,p.parts[0][key],cutlist[key],!!cfg.partHide[key]));
    return {id,model,settings,measurements,required:cfg.measurements,parts,warnings:sets.flatMap(s=>s.warn)};
  }
  function svg(parts) {
    const rows=parts.filter(p=>p.box);
    assert(rows.length>0,'No geometry for these settings');
    let y=0,w=0;
    const paths=rows.map(({key,box:[x0,y0,width,height],paths})=>{
      const pos=y;y+=height+20;w=Math.max(w,width);
      return '<g id="'+key+'" transform="translate('+round(5-x0)+' '+round(pos+5-y0)+')">'+
        paths.map(d=>'<path d="'+d+'"/>').join('')+'</g>';
    });
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+(w+10)+'mm" height="'+y+'mm" viewBox="0 0 '+(w+10)+' '+y+'" fill="none" stroke="#174b45" stroke-width="0.5">'+paths.join('')+'</svg>';
  }
  function pattern(id,parts) {
    const pieces=parts.flatMap(p=>p.contours.map((c,i)=>({name:p.key+(i?'-'+(i+1):''),...c})));
    assert(pieces.length,'No closed net outlines for this selection. Use SVG for linework.');
    return {unit:'cm',source:'FreeSewing 4.11.0',design:id,fit_verified:false,pieces,
      omitted:parts.filter(p=>!p.contours.length).map(p=>p.key)};
  }
  root.PatternEngine={modelFor,variants,draft,svg,pattern};
})(globalThis);
