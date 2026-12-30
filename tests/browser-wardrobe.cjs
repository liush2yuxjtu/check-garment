/* Optional runtime check. Use Playwright on Boat. No browser server or external assets. */
const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const path = require('node:path');

(async () => {
  const html = path.resolve(process.argv[2] || 'wardrobe.html');
  const out = path.resolve(process.argv[3] || 'results');
  fs.mkdirSync(out, {recursive: true});
  const browser = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome',
    args: process.env.WEBGPU ? ['--enable-unsafe-webgpu','--use-angle=swiftshader','--enable-features=Vulkan'] : []});
  try {
    const page = await browser.newPage({viewport:{width:1024,height:768},acceptDownloads:true});
    const errors=[];
    page.on('pageerror', err => errors.push(err.message));
    page.on('console', msg => { if (msg.type()==='error' || /validation error|invalid bind|not valid/i.test(msg.text())) errors.push(msg.text()); });
    await page.goto(pathToFileURL(html).href);
    await page.waitForFunction(() => window.__LITE_PATTERN_CHECKER__?.getEngineInfo().wasmLoaded);
    const tiles = page.locator('.lpc-tiles [data-design]');
    await page.waitForSelector('.lpc-tiles [data-design="t-shirt"]');
    assert.equal(await tiles.count(),8);
    await page.locator('[aria-label="下一页"]').click();
    assert.equal(await tiles.count(),8);
    assert.equal(await page.locator('[data-design="t-shirt"]').count(),0);
    await page.fill('.lpc-search','jeans');
    assert.ok(await page.locator('[data-design="jeans"]').isVisible());
    await page.fill('.lpc-search','阔腿裤');
    await page.click('[data-design="wide-leg-pants"]');
    assert.equal(await page.evaluate(() => window.__LITE_PATTERN_CHECKER__.buildReceipt().structure),'wide-leg-pants');
    await page.selectOption('[data-role=group-seg]','pants');
    await page.selectOption('[data-role=struct-select]','wide-leg-pants');
    await page.click('[data-mode=sweep]');
    await page.waitForSelector('.lpc-sweep-card');
    await page.waitForFunction(() => Array.from(document.querySelectorAll('.lpc-sweep-card canvas')).every(c => c.height>160));
    await page.screenshot({path:out+'/sweep.png'});
    await page.locator('.lpc-sweep-card').last().click();
    assert.equal(await page.evaluate(() => window.__LITE_PATTERN_CHECKER__.buildReceipt().value),109);
    await page.locator('[data-role=param-slider]').press('ArrowLeft');
    const [dl] = await Promise.all([page.waitForEvent('download'),page.click('[data-role=export-btn]')]);
    await dl.saveAs(out+'/block.json');
    const block=JSON.parse(fs.readFileSync(out+'/block.json','utf-8'));
    assert.equal(block.measurements_cm.leg,108.5);
    assert.equal(block.pieces.length,3);
    assert.equal(block.fit_verified,false);
    await page.setInputFiles('[data-role=file-input]',out+'/block.json');
    await page.waitForFunction(() => document.querySelector('[data-role=group-seg]').value === 'custom');
    assert.equal(await page.locator('[data-role=struct-select] option').count(),3);
    await page.selectOption('[data-role=group-seg]','dresses');
    await page.selectOption('[data-role=struct-select]','puff-dress');
    await page.click('[data-prec=gpu-5mm]');
    await page.waitForFunction(() => window.__LITE_PATTERN_CHECKER__.getState().telemetry?.scope === 'local_patch');
    await page.waitForTimeout(300);
    await page.screenshot({path:out+'/local.png'});
    const local=await page.evaluate(() => window.__LITE_PATTERN_CHECKER__.buildReceipt());
    assert.equal(local.part,'sleeve');
    assert.ok(local.max_rest_edge_mm <= 4.91 && local.time_step_ms>0);
    assert.ok(local.max_strain_pct > 0 && local.max_strain_pct < 10);
    assert.ok(local.vertex_count>30 && local.particle_distance_mm>0 && local.particle_distance_mm<=5);
    await page.click('[data-prec=quick]');
    await page.click('[data-cam=back]');
    await page.setViewportSize({width:390,height:760});
    await page.screenshot({path:out+'/phone.png'});
    await page.click('[data-role=pip]');
    assert.ok(await page.locator('.lpc-pattern-pip.is-expanded').isVisible());
    await page.click('[data-role=pip]');
    assert.equal(await page.evaluate(()=> document.documentElement.scrollWidth),390);
    await page.setViewportSize({width:728,height:820});
    const report = await page.evaluate(async (webgpu) => {
      const app=window.__LITE_PATTERN_CHECKER__;
      const styles = window.__GARMENT_BLOCKS__.styles;
      const canvas = document.querySelector('[data-role=hero-canvas]');
      const ctx = canvas.getContext('2d');
      const sheet = document.createElement('canvas'), g=sheet.getContext('2d');
      const keys = Object.keys(styles);
      sheet.width = 8*195; sheet.height=Math.ceil(keys.length/8)*218;
      g.fillStyle='#f4f5f9';g.fillRect(0,0,sheet.width,sheet.height);
      g.textAlign='center';g.font='14px sans-serif';
      const metrics=[];
      const sample = () => {
        const d=ctx.getImageData(0,0,canvas.width,canvas.height).data;
        let solid=0;
        for (let i=3;i<d.length;i+=100) if (d[i]>220) solid++;
        return solid;
      };
      for (let i=0;i<keys.length;i++) {
        const slug=keys[i], s=styles[slug];
        app.setStructure(slug,s.default);
        const r=app.buildReceipt();
        const x=(i%8)*195,y=Math.floor(i/8)*218;
        g.drawImage(canvas,x,y,195,195);
        g.fillStyle='#142434';g.fillText(slug,x+97,y+194);
        metrics.push({slug,solid:sample(),size:r.measurements_cm[s.measure],pieces:r.pieces.length});
        if (r.structure!==slug || r.measurements_cm[s.measure]!==s.default || r.fit_verified!==false)
          throw Error(slug+' receipt mismatch');
      }
      {
        app.setPrecision('gpu-5mm');
        for (const entry of metrics) {
          app.setStructure(entry.slug);
          const start=performance.now();
          while (!app.getState().telemetry && performance.now()-start<6000) {
            await new Promise(resolve=>requestAnimationFrame(resolve));
          }
          const r=app.buildReceipt();
          if (r.active_backend !== (webgpu?'webgpu-5mm':'wasm-5mm')) throw Error(entry.slug+' unexpected backend '+r.active_backend);
          entry.backend=r.active_backend;
          entry.mm=r.particle_distance_mm;
          entry.rest_mm=r.max_rest_edge_mm;
          entry.max_strain_pct=r.max_strain_pct;
          if (!(entry.rest_mm>0 && entry.rest_mm<=4.91 && entry.max_strain_pct>=0 && entry.max_strain_pct<10)) throw Error(entry.slug+' strain readback failed');
          entry.patch=r.part;
          if (r.physics_scope!=='local_patch'|| !(entry.mm>0 && entry.mm<=5) || r.part!==styles[entry.slug].focus[0] ||
              r.structure!==entry.slug || sample()<100) throw Error(entry.slug+' patch failed');
        }
      }
      return {sheet:sheet.toDataURL(), metrics};
    }, !!process.env.WEBGPU);
    fs.writeFileSync(out+'/sheet.png', Buffer.from(report.sheet.split(',')[1],'base64'));
    fs.writeFileSync(out+'/browser.json',JSON.stringify({metrics:report.metrics,errors,local},null,2));
    assert.ok(report.metrics.every(r=>r.solid>100 && r.pieces>=2));
    assert.equal(report.metrics.length,68);
    await page.evaluate(() => {
      const app=window.__LITE_PATTERN_CHECKER__;
      app.setPrecision('quick');
      app.setStructure('elastic-cuff',2);
    });
    await page.waitForFunction(() => window.__LITE_PATTERN_CHECKER__.getState().structure === 'elastic-cuff');
    assert.equal(await page.evaluate(() => window.__LITE_PATTERN_CHECKER__.buildReceipt().structure), 'elastic-cuff');
    assert.equal(await page.evaluate(() => window.__LITE_PATTERN_CHECKER__.evaluate().verdict),'ESCALATE_5MM_PHYSICS');
    if (process.env.WEBGPU) assert.match(local.active_backend,/webgpu/);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({garments:report.metrics.length,patches:report.metrics.filter(r=>r.mm).length,backend:local.active_backend,errors}));
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
