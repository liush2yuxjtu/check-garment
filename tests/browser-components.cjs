// Offline component and inspection acceptance. Run on a Chromium worker.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const cases=require('./inspection-cases.json');
(async()=>{
  const browser=await chromium.launch();
  const out=process.argv[3]||'proof';
  fs.mkdirSync(out,{recursive:true});
  const page=await browser.newPage({viewport:{width:1280,height:820}});
  const errors=[],requests=[];
  page.setDefaultTimeout(7000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,120));});
  page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
  const search=page.locator('.pa input[type=search]');
  try{
    await page.goto(pathToFileURL(path.resolve(process.argv[2]||'atlas.html')).href);
    await search.waitFor();
    for(const [filter,count] of [['sample',80],['inspection',47]]){
      await page.selectOption('.pa header select',filter);
      assert.equal(await page.locator('.pa aside>small').innerText(),count+' 项');
      if(filter==='sample')assert(await page.locator('.pa-thumbnail svg').count()>0);
    }
    await page.selectOption('.pa header select','');
    const report=await page.evaluate(cases=>{
      const $=s=>document.querySelector('.pa '+s);
      const input=(e,v)=>{e.value=String(v);e.dispatchEvent(new Event('input',{bubbles:true}));};
      const samples=[], inspections=[];
      for(const row of window.__PATTERN_INDEX__.rows) {
        const {id,sample}=row;
        function check(ok,msg){if(!ok)throw Error(id+' '+msg);}
        if(sample){
          for(const key of [row.parent,id]){
            input($('header input'),key);
            check($('.pa-title').textContent.includes(sample.name),'title');
            check($('.pa-study [data-piece]').dataset.piece===row.parent,'wrong sample');
            const p=()=>$('.pa-study path').getAttribute('d');
            const d=p();
            check(d.endsWith('Z')&&$('.pa-study [stroke-dasharray]'),'closed outline and guides');
            input($('.pa-size [name=width]'),sample.width+20);
            check(p()!==d,'resize');
            input($('.pa-size [name=height]'),0);
            check(!$('.pa-study svg')&&$('.pa-export').disabled,'invalid size');
            $('.pa-size button').click();
            check(p()===d&&!$('.pa-export').disabled,'reset');
          }
          samples.push(id);
        }else if(row.inspection){
          input($('header input'),id);
          const status=()=>$('.pa-feedback').dataset.status;
          check(status()==='UNVERIFIED','empty');
          const set=kv=>Object.entries(kv).forEach(([k,v])=>input($('.pa-values [name="'+k+'"]'),v));
          const {passValues,failChange}=cases[id];
          set(passValues);check(status()==='PASS','positive reading');
          set(failChange);check(status()==='FAIL','negative reading');
          check(!/bool|Infinity|undefined/.test($('.pa-feedback').innerText),'raw feedback');
          const field=$('.pa-values input');
          field && input(field,'');
          check(status()==='UNVERIFIED','cleared');
          inspections.push(id);
        }
      }
      return {samples,inspections};
    },cases);
    assert.equal(report.samples.length,80);
    assert.equal(report.inspections.length,47);
    await search.fill('P01-10');
    await page.fill('.pa-size [name=width]','120');
    await page.fill('.pa-size [name=height]','100');
    const paths=[];
    for (const ext of ['svg','json','dxf']){
      const done=page.waitForEvent('download');
      await page.selectOption('.pa-export',ext);
      const file=await done;
      const target=path.join(out,'chest.'+ext);
      await file.saveAs(target);
      assert.equal(file.suggestedFilename(),'P01-10.'+ext);
      paths.push(target);
    }
    await page.getByText('试单片',{exact:true}).click();
    await page.waitForFunction(()=>window.__LITE_PATTERN_CHECKER__.getState().structure.includes('P01-10'));
    for(const file of paths){
      const old=await page.evaluate(()=>window.__LITE_PATTERN_CHECKER__.getState().structure);
      await page.locator('[data-role=file-input]').setInputFiles(file);
      await page.waitForFunction(old=>window.__LITE_PATTERN_CHECKER__.getState().structure!==old,old);
      assert((await page.locator('body').innerText()).includes('已导入 1 片裁片'),file);
      assert(JSON.stringify(await page.evaluate(()=>window.__LITE_PATTERN_CHECKER__.evaluate())).includes('12×10cm'),file);
    }
    await page.click('.pa-open');
    await page.setViewportSize({width:375,height:780});
    for(const id of ['sample:P05-03','K11-10']){
      await search.fill(id);
      await page.screenshot({path:path.join(out,id.split(':').at(-1)+'-mobile.png')});
      assert(await page.evaluate(()=>['.pa','.pa-view','.pa-panel'].every(s=>{
        const e=document.querySelector(s);return e.scrollWidth<=e.clientWidth+1;
      })));
    }
    for(const [hash,label] of [['sample','贴袋'],['inspection','对花']]){
      await page.goto('about:blank');
      await page.goto(pathToFileURL(path.resolve(process.argv[2]||'atlas.html')).href+'#'+hash);
      assert((await page.locator('.pa-title').innerText()).includes(label));
      assert.equal(await page.locator('.pa header select').inputValue(),hash);
    }
    assert.deepEqual(errors,[]);
    assert.deepEqual(requests,[]);
    console.log(JSON.stringify({...report,exports:['svg','json','dxf'],errors,requests}));
  }catch(e){
    await page.screenshot({path:path.join(out,'failure.png')});
    throw e;
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
