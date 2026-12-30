/* Shared graded controls, in centimetres. Keep in step with wardrobe.py. */
(function loadWardrobe() {
  'use strict';
  const node = typeof module !== 'undefined' && module.exports;
  const data = node ? require('./wardrobe.json') : window.__GARMENT_BLOCKS__;
  const { styles, measures, groups } = data;
  const aliases = new Map();
  const normalize = key => key.toLowerCase().replace(/[_ ]/g, '-');
  const presets = {};
  const color = {
    tops: '#98bcb8', shirts: '#afbfe0', knits: '#cc9b7d', outerwear: '#ad9c7b',
    skirts: '#84a1bc', dresses: '#c78a7d', pants: '#728fad', onepiece: '#769e97',
  };
  const regions = { sleeve: '袖片', body: '衣身', leg: '裤腿', skirt: '裙片', seat: '上裆' };
  for (const [id, s] of Object.entries(styles)) {
    for (const key of [id, s.label, s.en, ...s.aliases]) aliases.set(normalize(key), id);
    presets[id] = {
      id, group: s.group, label: s.label, paramLabel: measures[s.measure][0], unit: 'cm',
      min: s.sweep[0], max: s.sweep[3], step: .5, defaultVal: s.default, sweepVals: s.sweep,
      cam: [-.22, .105], escalate: false, scope: 'garment',
    };
  }

  function gradeFor(s, value) {
    if (!(value >= s.sweep[0] && value <= s.sweep[3])) throw new RangeError('尺寸超出范围');
    const t = (value - s.sweep[0]) / (s.sweep[3] - s.sweep[0]);
    return x => Array.isArray(x) ? x[0] + (x[1] - x[0]) * t : x;
  }

  function block(id, value) {
    const s = styles[id], grade = gradeFor(s, value);
    const pieces = s.pieces.map(([name, cut, points]) => ({
      name, cut, points_cm: points.map(([x, y]) => [+grade(x).toFixed(4), +(-grade(y)).toFixed(4)]),
    }));
    const cm = Object.fromEntries(Object.entries(s.cm).map(([k, v]) => [k, +grade(v).toFixed(3)]));
    return { slug: id, unit: 'cm', scope: 'illustrative_net_blocks', seam_allowance: false,
      fit_verified: false, measurements_cm: cm, pieces };
  }

  function evaluate(id, value, stretch, dense, out) {
    const s = styles[id], { measurements_cm } = block(id, value);
    const [label, , divisor] = measures[s.measure];
    const warn = ['leggings', 'unitard', 'bike-shorts'].includes(id) && ['low_stretch', 'non_stretch'].includes(stretch);
    return out(warn ? 'WARN_EXTREME' : 'VALID', warn ? '需核弹力' : (dense ? regions[s.focus[0]] + '局部' : '示意'),
      warn ? 'is-warn' : 'is-block', label + ' ' + value + ' cm',
      { scope: 'garment', measurement: s.measure, measurements_cm, focus: s.focus[0],
        baseline_cm: s.default, grade_cm: +((value-s.default)/divisor).toFixed(3), fit_verified: false });
  }

  function blueprint(id, value) {
    let offset = 0, height = 0;
    const shapes = block(id, value).pieces.map(pc => {
      let pts = pc.points_cm;
      const span = k => Math.max(...pts.map(p => p[k])) - Math.min(...pts.map(p => p[k]));
      if (span(0) > 3 * span(1)) pts = pts.map(([x, y]) => [-y, x]);
      const width = span(0), h = span(1);
      const left = Math.min(...pts.map(p => p[0])), top = Math.max(...pts.map(p => p[1]));
      const poly = pts.map(([x, y]) => [x-left+offset, top-y].join(',')).join(' ');
      const cx = offset+width/2;
      offset += width+6;
      height = Math.max(height, h);
      return '<polygon points="' + poly + '" stroke="#36567e" fill="#dce5f2" vector-effect="non-scaling-stroke"/>' +
        '<path d="M' + cx + ' ' + h*.3 + ' V' + h*.87 + '" stroke="#748397" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"/>';
    });
    return '<svg class="lpc-pip-svg" viewBox="-3 -3 ' + offset + ' ' + (height+6) + '">' + shapes.join('') + '</svg>';
  }

  const dist = (a,b) => Math.hypot(a[0]-b[0], a[1]-b[1], a[2]-b[2]);
  function section(row, n, waves, stiffness, side, part) {
    const [y, girth, aspect, x, z, ripple, tilt, drop, gap] = row;
    if (part==='leg' && x===0) {
      const r = girth/(Math.PI*(3*(1+aspect)-Math.sqrt((3+aspect)*(1+3*aspect))));
      return Array.from({length:n+1}, (_,i) => {
        const u=i/n;
        if (u>=.625 && u<=.875) return [0,-y,(u-.75)*8*r*aspect];
        const theta = u<.625 ? (u+.175)*Math.PI/.8 : (u-.875)*Math.PI*1.75;
        return [side*r*Math.sin(theta),-y,r*aspect*Math.cos(theta)];
      });
    }
    const ring = [], tau = 2*Math.PI;
    let arc = 0;
    for (let i=0; i<=n; i++) {
      const t = gap+(tau-2*gap)*i/n;
      const co = Math.cos(t), si = -Math.sin(t);
      const r = 1+ripple*(.8+.2*stiffness)*tau/girth*Math.cos(t*waves);
      ring.push([si*r, co*aspect*r, tilt*si+drop*Math.max(0, co)**3]);
      if (i) arc += Math.hypot(ring[i][0]-ring[i-1][0], ring[i][1]-ring[i-1][1]);
    }
    const scale = girth*(1-gap/Math.PI)/arc;
    return ring.map(([rx,rz,dy]) => [(x+(part==='leg'?-scale:scale)*rx)*side, -y-dy, z+scale*rz]);
  }

  function detail(part, trim, u, v, band) {
    const f = Math.min(u, 1-u);
    if (part === 'body') {
      if (['zip','field','button','denim','double','tailored','quilt','belt'].includes(trim) && f<.019) return 3;
      if (['belt','wrap'].includes(trim) && .34<v && v<.4) return 2;
      if (['field','denim','tailored'].includes(trim) && .058<f && f<.161 &&
          (trim==='denim' ? .32 : .62)<v && v<(trim==='denim' ? .49 : .78)) return 2;
      if (trim==='pouch' && .55<v && v<.83 && f<.123+.14*(v-.55)) return 2;
      if (['double','belt'].includes(trim) && .055<f && f<.087 && v<.68 && v*9%1<.31) return 3;
      if (['wrap','qipao'].includes(trim) && Math.abs(u-(.98-.19*v))<.015) return 3;
      if (trim==='yoke' && .25<v && v<.31) return 1;
      if (trim==='polo' && f<.024 && v<.36) return 3;
    }
    if (part==='leg' && trim==='cargo' && .12<u && u<.26 && .36<v && v<.55) return 2;
    if (part==='leg' && trim==='sport' && .22<u && u<.27) return 3;
    if (part==='skirt' && trim==='wrap' && Math.abs(u-(.96-.11*v))<.018) return 3;
    return band;
  }

  // This grid comes from the actual graded garment surface, never a scale-normalized proxy.
  function probe(mesh, start, first, nu, nv, end, part) {
    const p = (y,x) => mesh.vertices[start+y*(nu+1)+x];
    const steps = len => Math.max(1, Math.ceil(len/.49));
    const left = 1, cols = [], rows = [], removed = new Set();
    let top = Math.max(0,end-5);
    for (let i=left; i<nu/4; i++) {
      let len = 0;
      for (let j=top; j<=end; j++) len = Math.max(len, dist(p(j,i),p(j,i+1)));
      const count = steps(len);
      if (cols.length+count>64) break;
      for (let k=0; k<count; k++) cols.push([i, k/count]);
    }
    const right = cols[cols.length-1][0]+1;
    for (let j=end-1; j>=top; j--) {
      let len = 0;
      for (let i=left; i<=right; i++) len = Math.max(len, dist(p(j,i),p(j+1,i)));
      const count = steps(len);
      if (rows.length+count>64) break;
      for (let k=count-1; k>=0; k--) rows.unshift([j,k/count]);
    }
    top = rows[0][0];
    for (let j=top; j<end; j++) for (let i=left; i<right; i++) removed.add(first+j*nu+i);
    const w = cols.length, h = rows.length, vertices = [], quads = [];
    cols.push([right-1,1]); rows.push([end-1,1]);
    rows.forEach(([j,fy],v) => cols.forEach(([i,fx],u) => {
      const a=p(j,i), b=p(j,i+1), c=p(j+1,i), d=p(j+1,i+1);
      const pos = [0,1,2].map(k => (a[k]*(1-fx)+b[k]*fx)*(1-fy)+(c[k]*(1-fx)+d[k]*fx)*fy);
      vertices.push([...pos,u/w,v/h]);
      if (u<w && v<h) {
        const q = v*(w+1)+u;
        quads.push([q,q+1,q+w+2,q+w+1,u/w,v/h,4]);
      }
    }));
    const lengths = edges(vertices,w+1);
    if (!(Math.min(...lengths)>1e-6)) throw Error('局部网格有重叠点');
    const dtMs = Math.sqrt(Math.min(...lengths)/.49);
    return { part, nu:w, nv:h, vertices, quads, stretch:mesh.stretch, removed, freeEnd:end===nv,
      dtMs, rest:lengths };
  }

  function edges(vertices,row) {
    const lengths = [];
    vertices.forEach((pt,i) => {
      if ((i+1)%row) lengths.push(dist(pt,vertices[i+1]));
      if (i+row<vertices.length) lengths.push(dist(pt,vertices[i+row]));
    });
    return lengths;
  }

  function build(id, value, stretch, dense) {
    const s = styles[id], grade = gradeFor(s,value);
    const vertices = [], quads = [], panels = [];
    const mesh = { vertices, quads, panels, scope:'garment', color:color[s.group], stretch,
      precisionMode: dense ? 'gpu-5mm' : 'quick' };
    for (const [part,waves,trim,control] of s.parts) {
      const rows = control.map(row => row.map(grade));
      const nu = Math.max(['body','skirt','seat'].includes(part) ? 48 : 32,waves*4);
      for (const side of (part==='leg'||part==='sleeve'||part==='strap' ? [1,-1] : [1])) {
        const start = vertices.length, first = quads.length, lines = [];
        let prev, end;
        rows.forEach((row,idx) => {
          const sec = section(row,nu,waves,stretch.stiff,side,part);
          if (!prev) lines.push([sec,0]);
          else {
            const len = Math.max(...sec.map((pt,i) => dist(prev[i],pt)));
            const count = Math.max(1,Math.ceil(len/4));
            for (let j=1; j<=count; j++) {
              lines.push([sec.map((pt,i) => pt.map((x,k) => prev[i][k]+(x-prev[i][k])*j/count)),row[9]]);
            }
          }
          if (part===s.focus[0] && idx===s.focus[1]) end=lines.length-1;
          prev = sec;
        });
        const nv = lines.length-1;
        panels.push({part,side,first:start,nu,nv});
        lines.forEach(([line,band],j) => {
          line.forEach((pt,i) => vertices.push([...pt,i/nu,j/nv]));
          if (j===0) return;
          for (let i=0; i<nu; i++) {
            const a = start+(j-1)*(nu+1)+i, u=(i+.5)/nu, v=(j-.5)/nv;
            quads.push([a,a+1,a+nu+2,a+nu+1,u,v,detail(part,trim,u,v,band)]);
          }
        });
        if (dense && end && side===1) mesh.probe=probe(mesh,start,first,nu,nv,end,part);
      }
    }
    return mesh;
  }

  function insert(mesh, result) {
    if (!result) return null;
    const patch=result.mesh, offset=mesh.vertices.length;
    const lengths=edges(patch.vertices,patch.nu+1);
    const maxStrainPct=100*Math.max(...lengths.map((d,i)=>Math.abs(d/patch.rest[i]-1)));
    if (!Number.isFinite(maxStrainPct)) return null;
    const quads=mesh.quads.filter((q,i) => !patch.removed.has(i));
    for (const [a,b,c,d,u,v,flag] of patch.quads) quads.push([a+offset,b+offset,c+offset,d+offset,u,v,flag]);
    return { mesh: {...mesh, vertices:mesh.vertices.concat(patch.vertices), quads, probe:patch},
      telemetry: {...result.telemetry, scope:'local_patch', part:patch.part, contextVertexCount:offset,
        maxStrainPct:+maxStrainPct.toFixed(2), timeStepMs:+patch.dtMs.toFixed(4),
        maxRestEdgeMm:+(10*Math.max(...patch.rest)).toFixed(3)} };
  }

  // A single depth buffer covers body, paired limbs, trims and the solved patch.
  // Smooth the lighting, never the graded geometry or the simulation output.
  function paint(ctx, points, mesh, fabric, dpr) {
    const {width:w, height:h} = ctx.canvas;
    const image = ctx.getImageData(0,0,w,h), pixels = image.data;
    const depth = new Float32Array(w*h).fill(-Infinity);
    const normals = new Float32Array(points.length*3);
    for (const [i,j,k,l] of mesh.quads) {
      const a=points[i], b=points[j], c=points[k], d=points[l];
      const ux=c[3]-a[3], uy=c[4]-a[4], uz=c[5]-a[5];
      const vx=d[3]-b[3], vy=d[4]-b[4], vz=d[5]-b[5];
      const x=uy*vz-uz*vy, y=uz*vx-ux*vz, z=ux*vy-uy*vx;
      const len=Math.hypot(x,y,z)||1;
      for (const v of [i,j,k,l]) {
        normals[3*v]+=x/len; normals[3*v+1]+=y/len; normals[3*v+2]+=z/len;
      }
    }
    // At a closed centre seam two UV vertices describe the same position.
    // Average only their normals, keeping open collars and slits as cut edges.
    for (const {first,nu,nv} of mesh.panels) {
      for (let row=0; row<=nv; row++) {
        const a=first+row*(nu+1), b=a+nu;
        if (dist(mesh.vertices[a],mesh.vertices[b])>1e-5) continue;
        for (let k=0;k<3;k++) {
          const avg=(normals[3*a+k]+normals[3*b+k])*.5;
          normals[3*a+k]=normals[3*b+k]=avg;
        }
      }
    }
    const light = new Float32Array(points.length);
    for (let i=0;i<points.length;i++) {
      const x=normals[3*i], y=normals[3*i+1], z=normals[3*i+2];
      const len=(Math.hypot(x,y,z)||1)*(z<0?-1:1);
      light[i] = .53 + .55*Math.max(0,(-.52*x+.52*y+.67*z)/len)
        + .13*Math.max(0,(.73*x-.24*y+.49*z)/len) + .09*(1-z/len)**3;
      points[i][0]*=dpr; points[i][1]*=dpr;
    }
    const dyes = [1,.8,.91,.56].map(scale=>fabric.map(x=>x*scale));
    dyes.push([68,178,201]);
    function triangle(i,j,k,dye) {
      const a=points[i], b=points[j], c=points[k];
      const bx=b[0]-a[0], by=b[1]-a[1], cx=c[0]-a[0], cy=c[1]-a[1];
      const det=bx*cy-by*cx;
      if (Math.abs(det)<1e-6) return;
      const x0=Math.max(0,Math.ceil(Math.min(a[0],b[0],c[0])));
      const x1=Math.min(w-1,Math.floor(Math.max(a[0],b[0],c[0])));
      const y0=Math.max(0,Math.ceil(Math.min(a[1],b[1],c[1])));
      const y1=Math.min(h-1,Math.floor(Math.max(a[1],b[1],c[1])));
      for (let y=y0;y<=y1;y++) {
        for (let x=x0;x<=x1;x++) {
          const u=((x-a[0])*cy-(y-a[1])*cx)/det;
          const v=((y-a[1])*bx-(x-a[0])*by)/det;
          const t=1-u-v;
          if (u<-.0001 || v<-.0001 || t<-.0001) continue;
          const idx=y*w+x;
          const z=t*a[2]+u*b[2]+v*c[2];
          if (z<=depth[idx]) continue;
          depth[idx]=z;
          const shade=t*light[i]+u*light[j]+v*light[k];
          const px=idx*4;
          pixels[px]=shade*dye[0]; pixels[px+1]=shade*dye[1]; pixels[px+2]=shade*dye[2];
          pixels[px+3]=255;
        }
      }
    }
    for (const [a,b,c,d,,,flag] of mesh.quads) {
      triangle(a,b,c,dyes[flag]); triangle(a,c,d,dyes[flag]);
    }
    ctx.putImageData(image,0,0);
  }

  const api = { paint, groups, styles, presets, resolve: key => aliases.get(normalize(key)),
    evaluate, block, blueprint, build, insert };
  if (node) module.exports = api;
  else window.__WARDROBE__ = api;
})();
