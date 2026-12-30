/* Every verdict is scoped to the entered readings, never to garment fit. */
(function (root) {
  'use strict';
  const names={
    frontCap:'前袖山',backCap:'后袖山',frontHole:'前袖窿',backHole:'后袖窿',knit:'针织',
    neck:'领圈净长',edge:'领下口',upper:'上口围',bodyNeck:'净颈围',width:'成品宽',rib:'罗纹净长',
    stand:'领座高',fall:'翻领宽',from:'原长',to:'完成长',a:'本片净长',b:'对片净长',ease:'设计吃势',
    target:'目标值',actual:'实测值',tol:'允许偏差',sa:'单侧缝份',diameter:'绳芯直径',cut:'裁条宽',
    folds:'褶数',intake:'单褶用量',ratio:'目标倍率',
  };
  const rules={
    cap:['frontCap frontHole backCap backHole knit','袖山吃势','前后分开量。先扣除设计抽褶量。'],
    stand:['neck edge upper bodyNeck','立领配合','核对装领线。上口围不得小于净颈围。'],
    collar:['neck edge','装领线','沿净缝线量取。先扣除搭门和设计褶量。'],
    rib:['neck rib width','罗纹收口','罗纹净长 ÷ 领圈净长。仅适用于罗纹做法。'],
    cover:['stand fall','翻领盖缝','翻领宽减领座高。按 1 cm 盖缝余量筛查。'],
    join:['a b ease tol','净缝配对','本片净长 − 对片净长 − 设计吃势。'],
    spec:['target actual tol','规格偏差','按本款工艺单的标称值和公差核对。'],
    count:['target actual','数量核对','核对同侧或同一对的数量。'],
    binding:['width sa cut tol','四折展开','裁条宽 = 4 × 成品宽 + 2 × 单侧缝份。'],
    piping:['width sa diameter cut tol','绳芯展开','按四折展开宽与绳芯周长的较大值核对。'],
    ratio:['from to ratio tol','长度倍率','按原长 ÷ 完成长核对目标倍率。偏差按原长计算。'],
    pleat:['from to folds intake tol','褶量守恒','原长 − 完成长 = 褶数 × 单褶耗量。'],
  };
  function fields(row) {
    if(row.inspection)return row.inspection.fields;
    const rule=rules[row.rule];
    if(!rule)return [];
    return rule[0].split(' ').map(k=>({key:k,name:names[k],
      unit:k==='knit'?'bool':k==='ratio'?'×':k==='folds'||row.rule==='count'?'个':'cm'}));
  }
  function evaluate(row,values={}) {
    if(row.inspection)return root.inspectCraft(row,values);
    const data=fields(row);
    const missing=data.filter(f=>values[f.key]==null||values[f.key]==='').map(f=>f.key);
    const results=[];
    for (const k of Object.keys(values)) {
      const f=data.find(f=>f.key===k), v=values[k];
      if(!f)throw Error('未知量项 '+k);
      if(missing.includes(k))continue;
      if(f.unit==='bool'?typeof v!=='boolean':!Number.isFinite(v)||v<0||v>100000||
          (f.unit==='个'&&!Number.isInteger(v))||(!['sa','tol','ease','actual'].includes(k)&&v===0))
        throw Error('请核对'+f.name);
    }
    const add=(label,n,min,max,unit='cm')=>{
      const value=+n.toFixed(6);
      results.push({label,value,min,max,unit,ok:(min==null||value>=min)&&(max==null||value<=max)});
    };
    const delta=(n,t)=>add('偏差',n,-t,t);
    const v=values;
    if(!missing.length) switch(row.rule){
      case 'cap': {
        const a=v.frontCap-v.frontHole,b=v.backCap-v.backHole;
        const [min,max]=row.bounds;
        if(v.knit&&min>1.5)return {status:'UNVERIFIED',fit_verified:false,scope:rules.cap[1],
          hint:rules.cap[2],fields:data,missing,results,reason:'针织上限低于该袖型下限。请核定本款吃势。'};
        add('总吃势',a+b,min,v.knit?Math.min(max,1.5):max);
        add('前吃势',a,0,null);add('后吃势',b,0,null);add('后减前',b-a,0,null);
        break;
      }
      case 'stand':add('上口余量',v.upper-v.bodyNeck,0,null); // also check seam
      case 'collar':delta(v.edge-v.neck,row.tolerance);break;
      case 'rib':add('配比',v.rib/v.neck,0.7,0.95,'×');add('成品宽',v.width,1,4);break;
      case 'cover':add('盖缝',v.fall-v.stand,1,null);break;
      case 'join':delta(v.a-v.b-v.ease,v.tol);break;
      case 'spec':delta(v.actual-v.target,v.tol);break;
      case 'count':add('数量差',v.actual-v.target,0,0,'个');break;
      case 'binding':case 'piping':delta(v.cut-Math.max(4*v.width,Math.PI*(v.diameter||0))-2*v.sa,v.tol);break;
      case 'ratio':delta(v.from-v.to*v.ratio,v.tol);break;
      case 'pleat':delta(v.from-v.to-v.folds*v.intake,v.tol);break;
    }
    return {status:!results.length?'UNVERIFIED':results.every(r=>r.ok)?'PASS':'FAIL',fit_verified:false,
      scope:rules[row.rule]?.[1]||'参考',hint:rules[row.rule]?.[2]||'',fields:data,missing,results};
  }
  root.AtlasRules={fields,evaluate};
})(globalThis);
