/* Independent component studies. The outline is a net pattern, not an allowance.
 * Coordinates in component_samples.json are normalized drawing coordinates.
 * Fit them to the requested bounding box, preserving guide registration. */
(function (root) {
  'use strict';
  const round=n=>+n.toFixed(5);
  const distance=([x,y],[a,b])=>Math.hypot(x-a,y-b);
  const path=points=>'M'+points.join('L');

  function flatten(points,controls,tolerance,depth=0) {
    const first=controls[0],last=controls.at(-1);
    const length=distance(first,last);
    const off=([x,y])=>Math.abs((y-first[1])*(last[0]-first[0])-(x-first[0])*(last[1]-first[1]))/(length||1);
    if (depth>=16 || (length && controls.every(p=>off(p)<=tolerance))) {
      points.push(last);
      return;
    }
    const left=[first],right=[last];
    let level=controls;
    while (level.length>1) {
      level=level.slice(1).map(([x,y],i)=>[(x+level[i][0])/2,(y+level[i][1])/2]);
      left.push(level[0]);right.unshift(level.at(-1));
    }
    flatten(points,left,tolerance,depth+1);
    flatten(points,right,tolerance,depth+1);
  }

  // Parse only the absolute path commands used by the curated samples.
  function readPaths(source,tolerance) {
    const paths=[];
    let points;
    for (const match of source.matchAll(/([MLQCZ])([^MLQCZ]*)/g)) {
      const cmd=match[1];
      if (cmd==='Z')continue;
      const n=match[2].trim().split(/\s+/).map(Number);
      if (n.length!==({M:2,L:2,Q:4,C:6})[cmd] || !n.every(Number.isFinite))throw Error('样片坐标无效');
      if (cmd==='M') {
        points=[];paths.push(points);
      }
      if (cmd==='M'||cmd==='L')points.push(n);
      else {
        const controls=[points.at(-1)];
        for(let i=0;i<n.length;i+=2)controls.push(n.slice(i,i+2));
        flatten(points,controls,tolerance);
      }
    }
    return paths;
  }

  function draft(row,settings={}) {
    const sample=row.sample;
    const m=settings.measurements===undefined ? {} : settings.measurements;
    if (!m || Array.isArray(m) || typeof m!=='object' || Object.keys(settings).some(k=>k!=='measurements') ||
        Object.keys(m).some(k=>k!=='width'&&k!=='height'))throw Error('样片仅支持宽度和高度');
    const {width,height}={width:sample.width,height:sample.height,...m};
    if (![width,height].every(n=>Number.isFinite(n)&&n>=5&&n<=5000))throw Error('样片宽高须在 5 至 5000 毫米之间');
    const tolerance=4/Math.max(width,height);
    const [raw]=readPaths(sample.outline,tolerance);
    if(distance(raw[0],raw.at(-1))===0)raw.pop();
    const xs=raw.map(p=>p[0]),ys=raw.map(p=>p[1]);
    const left=Math.min(...xs),top=Math.min(...ys);
    const sx=width/(Math.max(...xs)-left),sy=height/(Math.max(...ys)-top);
    const scale=([x,y])=>[round((x-left)*sx),round((y-top)*sy)];
    const points=raw.map(scale), guides=readPaths(sample.guides,tolerance).map(g=>g.map(scale));
    let perimeter=0,twiceArea=0;
    for (let i=0;i<points.length;i++) {
      const a=points[i],b=points[(i+1)%points.length];
      perimeter+=distance(a,b);
      twiceArea+=a[0]*b[1]-a[1]*b[0];
    }
    if(!Number.isFinite(perimeter) || !(Math.abs(twiceArea)>1))throw Error('样片轮廓无效');
    const id=row.parent||row.id;
    const cm=([x,y])=>[round(x/10),round((height-y)/10)];
    const piece={name:id+' '+sample.name,cut:sample.cut,material:sample.material,grain:sample.grain,
      points_cm:[...points,points[0]].map(cm),guides_cm:guides.map(g=>g.map(cm)),
      area_cm2:round(Math.abs(twiceArea)/200),perimeter_cm:round(perimeter/10)};
    const pattern={unit:'cm',source:'component-sample',component:id,representative:true,fit_verified:false,
      note:sample.note,seam_allowance_mm:0,measurements_mm:{width,height},pieces:[piece]};
    return {points,guides,box:[0,0,width,height],paths:[path(points)+'Z',...guides.map(path)],pattern};
  }

  function svg({box:[,,w,h],points,guides,pattern}) {
    const boundary='<polygon id="'+pattern.component+'" points="'+points.join(' ')+'"/>';
    const body=boundary+guides.map(g=>'<path data-guide="true" d="'+path(g)+'" stroke-dasharray="3 2"/>').join('');
    return '<svg xmlns="http://www.w3.org/2000/svg" data-unit="mm" width="'+(w+10)+'mm" height="'+(h+10)+'mm" viewBox="-5 -5 '+
      (w+10)+' '+(h+10)+'" stroke="#174b45" stroke-width=".3" fill="none"><title>'+
      pattern.pieces[0].name+' · 示例净样</title>'+body+'</svg>';
  }
  function dxf({points,guides,box:[,,,h]}) {
    const rows=[0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1015',9,'$INSUNITS',70,4,0,'ENDSEC',0,'SECTION',2,'ENTITIES'];
    function contour(line,closed) {
      rows.push(0,'LWPOLYLINE',100,'AcDbEntity',8,closed?1:5,100,'AcDbPolyline',90,line.length,70,closed?1:0);
      for(const [x,y] of line)rows.push(10,x,20,round(h-y));
    }
    contour(points,true);
    for(const guide of guides)contour(guide,false);
    return rows.concat([0,'ENDSEC',0,'EOF','']).join('\n');
  }
  root.ComponentSample={draft,svg,dxf};
})(globalThis);
