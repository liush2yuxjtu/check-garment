// BEGIN atlas inspection evaluator
function inspectCraft(row,values) {
  'use strict';
  values=values??{};
  const {fields,checks}=row.inspection;
  const missing=fields.filter(f=>values[f.key]==null||values[f.key]==='').map(f=>f.key);
  const results=[];
  for (const [key,v] of Object.entries(values)) {
    const f=fields.find(f=>f.key===key);
    if (!f)throw Error('未知量项 '+key);
    if (missing.includes(key))continue;
    if (f.unit==='bool' ? typeof v!=='boolean' :
        !Number.isFinite(v)||v<f.min||v>f.max||(f.integer&&!Number.isInteger(v))) {
      throw Error('请核对'+f.name);
    }
  }
  // Do not infer a missing observation or a factory tolerance from the sample.
  if (!missing.length)for (const {op,label,args} of checks) {
    const [a,b,c,d,e,f]=args.map(key=>typeof key==='number'?key:values[key]);
    const unit=fields.find(field=>field.key===args[0]).unit;
    const add=(value,min,max,u=unit)=>{
      if (![value,min,max].every(n=>n===null||Number.isFinite(n)))throw Error('请核对量项范围');
      const rounded=+value.toFixed(9);
      results.push({label,value:rounded,min,max,unit:u,
        ok:(min===null||rounded>=min)&&(max===null||rounded<=max)});
    };
    const deviation=(n,t)=>add(n,-t,t);
    switch (op) {
      case 'yes':add(Number(a),1,1,'bool');break;
      case 'eq':deviation(a-b,0);break;
      case 'zero':add(a,0,0);break;
      case 'positive':add(a,fields.find(x=>x.key===args[0]).min,null);break;
      case 'tol':deviation(a-b,c);break;
      case 'max':add(a,0,b);break;
      case 'min':add(a,b,null);break;
      case 'order':if(a>b)throw Error('最小值不能超过最大值');break;
      case 'range':
        if(b>c)throw Error(label+'下限不能超过上限');
        add(a,b,c);break;
      case 'radial':add(Math.hypot(a,b),0,c);break;
      case 'sum':deviation(a-b-c-d,e);break;
      case 'balance':deviation(a-b-c,d);break;
      case 'grade':deviation(a-b-(e?1:-1)*c*d,f);break;
      case 'reshape':deviation(a-b-(d?1:-1)*c,e);break;
      case 'change':add(Math.abs(b-a)*100/a,0,c,'%');break;
      case 'packing':deviation(b*c+d-a,0);break;
      default:throw Error('未知检查条件');
    }
  }
  return {status:missing.length||!results.length?'UNVERIFIED':results.every(r=>r.ok)?'PASS':'FAIL',
    scope:row.label,hint:row.hint,fit_verified:false,fields,missing,results};
}
// END atlas inspection evaluator
globalThis.inspectCraft=inspectCraft;
