/* One search surface in the standalone checker, Lite Viewer and Atelier Gate. */
(function () {
  'use strict';
  const sections={design:'FreeSewing', 'fs-piece':'FreeSewing 裁片',family:'品类组',category:'女装类目',tag:'结构标签',operation:'制版操作',garment:'成衣',piece:'成衣裁片',part:'部件',sample:'部件样片',sleeve:'袖型',collar:'领型',craft:'工艺',book:'书目',local:'局部试版'};
  const types={default:'默认',optional:'可选',dependency:'辅助',reference:'计算'};
  const status={PASS:'量项符合',FAIL:'量项超限',UNVERIFIED:'未验证'};
  const normalized=s=>s.toLowerCase().replace(/[\s_-]/g,'');
  const make=(tag,cls,text)=>{
    const e=document.createElement(tag);e.className=cls;
    if(text!=null)e.textContent=text;
    return e;
  };
  function button(text,fn,cls=''){
    const el=make('button',cls,text);el.type='button';el.onclick=fn;return el;
  }
  function save(name,data){
    const url=URL.createObjectURL(new Blob([data],{type:'application/octet-stream'}));
    const a=document.createElement('a');a.href=url;a.download=name;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  function figure(part){
    const [x,y,w,h]=part.box, pad=Math.max(w,h)*.05;
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox',[x-pad,y-pad,w+2*pad,h+2*pad].join(' '));
    for(const d of part.paths){
      const p=document.createElementNS(svg.namespaceURI,'path');
      p.setAttribute('d',d);
      p.setAttribute('vector-effect','non-scaling-stroke');
      if(part.guides&&!d.endsWith('Z'))p.setAttribute('stroke-dasharray','5 4');
      p.setAttribute('fill',d.endsWith('Z')?'#c9dfd7':'none');
      svg.append(p);
    }
    return svg;
  }
  function blockParts(row){
    const id=row.parent||row.id, w=window.__WARDROBE__;
    const block=w.block(id,w.styles[id].default);
    return block.pieces.filter(p=>!row.key||p.name===row.key).map(p=>{
      const pts=p.points_cm.map(pair=>pair.map(x=>x*10));
      const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
      const x=Math.min(...xs),y=Math.min(...ys);
      return {key:p.name,box:[x,y,Math.max(...xs)-x,Math.max(...ys)-y],
        paths:['M'+pts.join('L')+'Z'],visible:true,contours:[{points_cm:p.points_cm}],cut:p.cut};
    });
  }
  window.mountPatternAtlas=(shell,{selectStructure,ingestFiles,initial})=>{
    const index=window.__PATTERN_INDEX__;
    const rows=new Map(index.rows.map(r=>[r.id,r]));
    const term=r=>normalized([r.id,r.label,r.group,r.area,r.solver,r.type,...(r.aliases||[])].join(' '));
    const byText=new Map(index.rows.map(r=>[r.id,term(r)]));
    const gate=window.parent!==window && location.origin!=='null' && new URLSearchParams(location.search).get('gate')==='1';
    const dialog=make('dialog','pa');
    dialog.innerHTML='<header><select aria-label="查找范围"></select><input type="search" placeholder="找款式、裁片、工艺或书目" aria-label="搜索图谱"><button type="button" aria-label="关闭图谱">×</button></header>'+
      '<div class="pa-body"><aside><small></small><div class="pa-list"></div></aside><section class="pa-panel" aria-live="polite"></section></div>';
    const openButton=button('图谱',open,'lpc-btn pa-open');
    shell.querySelector('.lpc-actions').prepend(openButton);shell.append(dialog);
    const $=s=>dialog.querySelector(s);
    const filter=$('select'),search=$('input'),list=$('.pa-list'),panel=$('.pa-panel');
    filter.add(new Option('全部',''));
    for(const [k,v] of Object.entries(sections))filter.add(new Option(v+' · '+index.counts[k],k));
    filter.add(new Option('工艺记录 · '+index.rows.filter(r=>r.inspection).length,'inspection'));
    const axes=make('optgroup','');
    axes.label='分类索引';
    for(const [code,count] of Object.entries(index.axes)){
      const group=index.rows.find(r=>r.axis===code).group;
      axes.append(new Option(group+' · '+count,'axis:'+code));
    }
    filter.append(axes);
    let current, readings={}, history=[], filtered=[], limit=0, evaluation, actions, body;
    let config={},lastDraft=null;
    function open(){
      if(!dialog.open)dialog.showModal();
      if(!current){
        const view=location.hash.slice(1);
        if(!gate&&initial&&['sample','inspection'].includes(view)){
          filter.value=view;
          refresh(view==='sample'?'sample:P05-03':'K01-03');
          list.querySelector('[aria-pressed="true"]')?.scrollIntoView({block:'nearest',inline:'nearest'});
        }else refresh('fs:simon');
      }
    }
    $('header button').onclick=()=>dialog.close();
    function title(r){
      return (r.parent ? r.group+' · ' : '')+r.label;
    }
    function subtitle(r){
      if(r.kind==='book')return '第'+r.volume+'册 · p.'+r.page;
      return [sections[r.kind],r.type?types[r.type]:r.group].filter(Boolean).join(' · ');
    }
    function showMore(){
      const batch=filtered.slice(limit,limit+60);limit+=batch.length;
      for(const r of batch){
        const b=button(r.label,()=>{history=[];select(r);},'pa-result');
        b.append(make('small','',subtitle(r)+(r.kind==='fs-piece'?' · '+r.group:'')));
        if(filter.value==='sample'){
          const preview=figure(ComponentSample.draft(r));
          preview.setAttribute('aria-hidden','true');
          b.classList.add('pa-thumbnail');
          b.prepend(preview);
        }
        b.dataset.ref=r.id;
        b.setAttribute('aria-pressed',r===current);list.append(b);
      }
    }
    list.onscroll=()=>{
      if (list.scrollWidth>list.clientWidth ? list.scrollLeft+list.clientWidth+160>=list.scrollWidth
          : list.scrollTop+list.clientHeight+100>=list.scrollHeight) showMore();
    };
    function refresh(preferred){
      const tokens=search.value.trim().split(/\s+/).map(normalized);
      filtered=index.rows.filter(r=>(!filter.value||r.kind===filter.value||(filter.value==='inspection'&&r.inspection)||'axis:'+r.axis===filter.value)&&tokens.every(t=>byText.get(r.id).includes(t)));
      if(!filter.value && !search.value)filtered.sort((a,b)=>Number(b.kind==='design')-Number(a.kind==='design')||Number(b.id==='fs:simon')-Number(a.id==='fs:simon'));
      const exact=normalized(search.value);
      if(exact)filtered.sort((a,b)=>Number([b.id,b.label].some(v=>normalized(v)===exact))-Number([a.id,a.label].some(v=>normalized(v)===exact)));
      $('aside small').textContent=filtered.length+' 项';
      history=[];list.replaceChildren();list.scrollTop=0;list.scrollLeft=0;limit=0;showMore();
      const next=filtered.find(r=>r.id===preferred)||filtered[0];
      if(next)select(next);
      else{current=null;panel.replaceChildren(make('p','pa-empty','没有匹配项。试试「领座」或「Simon」。'));}
    }
    filter.onchange=()=>refresh();
    search.oninput=()=>refresh();
    function visit(id){
      if(!rows.has(id))return;
      const next=rows.get(id);
      history.push({current,readings,config});select(next,{},next.design&&next.design===current.design?config:{});
    }
    function links(ids){
      const nodes=make('div','pa-related');
      for(const id of ids){
        const r=rows.get(id);if(!r)continue;
        const b=button(title(r)+(r.type==='optional'?' · 可选':''),()=>visit(id));
        b.dataset.target=id;nodes.append(b);
      }
      if(nodes.childElementCount)body.append(nodes);
    }
    function action(label,fn,primary=false){
      actions.append(button(label,fn,primary?'pa-primary':''));
    }
    function open3d(block){
      dialog.close();
      ingestFiles([new File([JSON.stringify(block)],'piece.json',{type:'application/json'})]);
    }
    function detail(x){
      if(x.unit==='bool')return x.label+' · '+(x.value?'是':'否');
      const range=x.min===x.max?'= '+x.min:x.max==null?'≥ '+x.min:x.min==null?'≤ '+x.max:x.min+' 至 '+x.max;
      return x.label+' '+x.value+' '+x.unit+'（'+range+'）';
    }
    function editable(r,values){
      const form=make('div','pa-values'), feedback=make('div','pa-feedback');
      const redraw=()=>{
        feedback.replaceChildren();
        delete feedback.dataset.status;
        try{
          if(form.querySelector(':invalid'))throw Error('请核对输入范围和小数位。');
          evaluation=AtlasRules.evaluate(r,values);
          feedback.dataset.status=evaluation.status;
          feedback.append(make('b','',status[evaluation.status]));
          if(r.inspection&&evaluation.missing.length)feedback.append(make('span','','还差 '+evaluation.missing.length+' 项'));
          if(evaluation.reason)feedback.append(make('span','pa-warn',evaluation.reason));
          for(const x of evaluation.results){
            feedback.append(make('span',x.ok?'':'pa-warn',detail(x)));
          }
        }catch(e){evaluation=null;feedback.append(make('b','pa-warn',e.message));}
      };
      const {fields,hint,scope}=AtlasRules.evaluate(r);
      if(!fields.length)return;
      if(scope!==r.label)body.append(make('h3','',scope));
      body.append(make('p','pa-note',hint));
      for(const {name,key,unit,min,max,integer} of fields){
        const label=make('label','',name+(unit==='bool'?'':' · '+unit));
        const input=make(unit==='bool'?'select':'input','');
        if(unit==='bool'){
          const knit=key==='knit';
          input.add(new Option('请选择',''));
          input.add(new Option(knit?'梭织':'否','false'));
          input.add(new Option(knit?'针织':'是','true'));
        }else{
          input.type='number';input.min=min??0;input.max=max??100000;
          input.step=integer||unit==='个'?'1':'any';input.placeholder='—';
        }
        input.name=key;input.value=values[key]??'';
        input.oninput=()=>{
          if(!input.value)delete values[key];
          else values[key]=unit==='bool'?input.value==='true':Number(input.value);
          redraw();
        };
        label.append(input);form.append(label);
      }
      body.append(form,feedback);redraw();
    }
    function controls(r,base){
      const details=make('details','pa-settings');
      details.append(make('summary','',Object.keys(config.measurements||{}).length?'自定尺寸 · mm':'示例尺寸 · mm'));
      const form=make('form','pa-values');
      const names={biceps:'臂围',chest:'胸围',waist:'腰围',hips:'髋围',neck:'颈围',wrist:'腕围',shoulderSlope:'肩斜角 °',seat:'臀围',shoulderToWrist:'肩至腕',inseam:'内长',head:'头围',hpsToWaistBack:'后腰节',waistToFloor:'腰至地面'};
      for(const key of base.required){
        if(!Number.isFinite(base.measurements[key]))continue;
        const label=make('label','',names[key]||key.replace(/[A-Z]/g,x=>' '+x.toLowerCase()));
        const input=make('input','');input.type='number';input.required=true;input.min='0.01';input.max=key==='shoulderSlope'?'90':'5000';input.step='any';input.name=key;
        input.value=base.measurements[key];label.append(input);form.append(label);
      }
      if(!form.childElementCount)return;
      const submit=make('button','pa-primary','重算');submit.type='submit';
      form.append(submit,button('还原',()=>select(r)));
      form.onsubmit=e=>{
        e.preventDefault();const measurements={};
        for(const [key,v] of new FormData(form))measurements[key]=Number(v);
        select(r,{}, {measurements});
      };
      details.append(form);body.append(details);
    }
    function drawSample(r){
      const row=r.sample_id?rows.get(r.sample_id):r;
      const sample=row.sample;
      const board=make('div','pa-board pa-single pa-study'+(r.kind==='sample'?' pa-focus':'')), tile=make('div','pa-tile');
      tile.dataset.piece=row.parent;
      board.append(tile);
      const form=make('div','pa-values pa-size');
      const caption=make('p','pa-note',sample.material+' × '+sample.cut+' · '+sample.grain+' · 示例净样 · 无缝份');
      const note=make('p','pa-note',sample.note);
      body.append(board,caption,form,note);
      let study;
      const inputs={};
      function draft(){
        study=null;
        tile.replaceChildren();
        try{
          if(form.querySelector(':invalid'))throw Error('宽高须在 5 至 5000 毫米之间。');
          const measurements={width:inputs.width.valueAsNumber,height:inputs.height.valueAsNumber};
          study=ComponentSample.draft(row,{measurements});
          config={measurements};
          const svg=figure(study);
          svg.setAttribute('aria-label',sample.name+' · '+measurements.width+' × '+measurements.height+' mm');
          tile.append(svg);
        }catch(error){
          tile.append(make('p','pa-warn',error.message));
        }
        actions.querySelectorAll('button,select').forEach(e=>e.disabled=!study);
      }
      for(const [key,name] of [['width','宽'],['height','高']]){
        const label=make('label','',name+' · mm');
        const input=make('input','');
        Object.assign(input,{type:'number',required:true,name:key,min:'5',max:'5000',step:'any',
          value:config.measurements?.[key]??sample[key],oninput:draft});
        inputs[key]=input;
        label.append(input);form.append(label);
      }
      form.append(button('还原',()=>{
        for(const key of Object.keys(inputs))inputs[key].value=sample[key];
        draft();
      }));
      const download=make('select','pa-export');
      download.setAttribute('aria-label','导出样片');
      for(const [label,type] of [['导出样片',''],['实尺图 · SVG','svg'],['净样 · DXF','dxf'],['单片轮廓','json']])
        download.add(new Option(label,type));
      download.onchange=()=>{
        const fmt=download.value;
        download.value='';
        if(study&&fmt)save(row.parent+'.'+fmt,fmt==='json'?JSON.stringify(study.pattern):ComponentSample[fmt](study));
      };
      actions.append(download);
      action('试单片',()=>{if(study)open3d(study.pattern);},!gate);
      draft();
      if(r.sample_id)editable(r,readings);
    }
    function drawParts(r){
      const fs=!!r.design;
      const parent=rows.get(r.parent)||r;
      const opts={...(r.variant||{}),...config};
      if(r.design==='library')Object.assign(opts,PatternEngine.variants('library')[0]);
      let parts,base;
      if(fs){
        const tag=r.design+JSON.stringify(opts);
        if(lastDraft?.tag!==tag)lastDraft={tag,data:PatternEngine.draft(r.design,opts)};
        base=lastDraft.data;
        parts=base.parts.filter(p=>r.key?p.key===r.key:p.visible);
        if(r.design==='library')body.append(make('p','pa-note','部件库 · 演示输入'));
        if(r.type==='optional')body.append(make('p','pa-note','已启用可选结构'));
        if(base.warnings.length){
          const info=make('details','pa-notice');
          info.append(make('summary','',base.warnings.length+' 条制图提醒'));
          for(const message of base.warnings)info.append(make('p','',String(message)));
          body.append(info);
        }
      }else parts=blockParts(r);
      const board=make('div','pa-board'+(r.key?' pa-single':''));
      for(const part of parts){
        const target=rows.get(parent.id+'/'+part.key) ||
          rows.get('block:'+parent.id+'/'+part.key);
        if(!part.box)continue;
        const tile=r.key?make('div','pa-tile'):button('',()=>{history.push({current,readings,config});select(target,{},config);},'pa-tile');
        tile.dataset.piece=part.key;
        tile.append(figure(part));
        if(!r.key)tile.append(make('span','',target?.label||r.label));
        board.append(tile);
      }
      if(board.childElementCount)body.append(board);
      if(r.key){
        const p=parts[0];
        if(!p?.visible){
          body.append(make('p','pa-note','该结构用于辅助计算。当前配置没有独立裁片。'));return;
        }
        const dims=p.box.slice(2).map(n=>(n/10).toFixed(1)).join(' × ')+' cm';
        const materials={fabric:'面料',lining:'里料',interfacing:'衬',ribbing:'罗纹',canvas:'帆布'};
        const cuts=Object.entries(p.materials||{}).map(([m,items])=>{
          const count=items.reduce((n,c)=>n+(Number(c.cut)||0),0);
          return count?(materials[m]||m)+' × '+count:'';
        });
        const note=[dims,...cuts,p.cut?'裁 '+p.cut+' 片':'',p.onFold?'对折':'',p.contours.length?'':'仅线稿'].filter(Boolean).join(' · ');
        body.append(make('p','pa-note',note));
      }
      const block=()=>fs?PatternEngine.pattern(r.design,parts):{unit:'cm',pieces:parts.map(p=>({name:p.key,...p.contours[0]}))};
      if(parts.some(p=>p.visible&&p.contours.length)){
        action('导出轮廓',()=>save('pattern.json',JSON.stringify(block())));
        if(r.key)action('试单片',()=>open3d(block()),true);
        const excluded=parts.filter(p=>!p.contours.length).length;
        if(excluded)body.append(make('small','',excluded+' 片只保留线稿。轮廓导出不含这些片。'));
      }
      if(parts.some(p=>p.visible))action('实尺图',()=>save((r.key||r.design||r.id)+'.svg',PatternEngine.svg(parts)));
      if(fs){
        controls(r,base);
        if(!r.key)links(parent.links.filter(id=>!parts.some(p=>p.key===rows.get(id).key)));
      }else if(!r.key)action('试成衣',()=>{dialog.close();selectStructure(r.id);},true);
    }
    function select(r,values={},settings={}){
      current=r;readings=values;config=settings;evaluation=null;
      for(const b of list.children)b.setAttribute('aria-pressed',b.dataset.ref===r.id);
      panel.replaceChildren();
      const head=make('div','pa-title');
      if(history.length||r.parent){
        head.append(button('‹ 返回',()=>{
          const h=history.pop();
          if(h)select(h.current,h.readings,h.config);
          else select(rows.get(r.parent),{},config);
        }));
      }
      head.append(make('h2','',title(r)));actions=make('div','pa-actions');
      body=make('div','pa-view');panel.append(head,body,actions);
      try{
        if(['fs-piece','design','garment','piece'].includes(r.kind))drawParts(r);
        else if(r.kind==='sample'||r.sample_id)drawSample(r);
        else if(r.kind==='book'){
          body.append(make('p','pa-note','《世界经典服装设计与纸样》 第'+r.volume+'册 · '+r.group+' · 原书 p.'+r.page+' / PDF '+r.pdf));
          if(r.solver){
            const s=PatternCAD.solveByKey(r.solver);
            const plate=make('div','pa-plate');
            plate.innerHTML=PatternCAD.renderSolvedSVG(s,{forExport:true,showAnnotations:false});
            body.append(plate,make('small','','本章示例 · 160/84A · '+(s.drcPass?'几何自检通过':'待核对')));
            action('实尺图',()=>save(r.solver+'.svg',PatternCAD.renderSolvedSVG(s,{forExport:true})));
            action('DXF',()=>save(r.solver+'.dxf',PatternCAD.exportSolvedDXF(s,{includeSeam:false})));
          }
          links(r.id===r.chapter?index.rows.filter(k=>k.chapter===r.id&&k!==r).map(k=>k.id):r.links);
        }else if(r.kind==='local'){
          action('试局部',()=>{dialog.close();selectStructure(r.id);},true);
        }else{
          if(r.integral)body.append(make('p','pa-note','衣身连裁或开口 · 不另计独立片'));
          if(r.area&&!r.inspection)body.append(make('p','pa-note',r.area+' · '+r.hint));
          if(r.axis||r.kind==='operation')body.append(make('p','pa-note',r.group+' · 相关参考'));
          if(r.kind==='family')body.append(make('p','pa-note',r.aliases.join(' · ')));
          editable(r,readings);
          if(!evaluation&&r.rule==='reference')body.append(make('p','pa-note','参考项 · 未验证'));
          links(r.links||[]);
        }
        if(gate)action('带回款式',()=>{
          if(body.querySelector(':invalid')||AtlasRules.fields(r).length&&!evaluation)return;
          window.parent.postMessage({type:'check-garment.reference.v1',entry:{id:r.id,label:title(r),kind:r.kind,values:readings,
            measurements:config.measurements||{},status:evaluation?.status||'UNVERIFIED',fitVerified:false}},location.origin);
        },true);
        if(gate&&body.querySelector('.pa-size :invalid'))actions.lastChild.disabled=true;
      }catch(e){
        body.append(make('p','pa-warn','无法生成当前纸样。请核对尺寸。'),button('还原',()=>select(r)));
        console.error(e);
      }
    }
    if(gate)window.addEventListener('message',e=>{
      if(e.source!==parent||e.origin!==location.origin||e.data?.type!=='check-garment.open.v1')return;
      const ref=e.data.entry;
      if(!ref||!rows.has(ref.id))return;
      open();filter.value='';search.value=ref.id;refresh(ref.id);
      select(rows.get(ref.id),ref.values||{},{measurements:ref.measurements||{}});
    });
    if(initial)open();
  };
})();
