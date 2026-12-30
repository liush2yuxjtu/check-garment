/* Offline WASM vs CLI. Run on Boat with a baked HTML path and optional sleeve DXF files. */
const {chromium} = require('playwright');
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  try {
    const page = await browser.newPage({viewport:{width:1160,height:760}});
    page.setDefaultTimeout(7000);
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(pathToFileURL(path.resolve(process.argv[2])).href);
    await page.waitForFunction(()=>window.__LITE_PATTERN_CHECKER__?.getEngineInfo().wasmLoaded);
    const demo = {
      unit:'cm', pieces:[
        {name:'sleeve',points_cm:[[0,0],[25,0],[27,35],[0,35]]},
        {name:'cuff',points_cm:[[0,0],[19,0],[19,9],[0,9]]},
      ]
    };
    const tmp = fs.mkdtempSync(path.join(require('node:os').tmpdir(),'cg-guide-'));
    const json = path.join(tmp,'sample.json');
    fs.writeFileSync(json, JSON.stringify(demo));
    for(const file of [json,...process.argv.slice(3)]) {
      await page.locator('[data-role=file-input]').setInputFiles(file);
      const select = page.locator('[data-role=struct-select]');
      await page.waitForFunction(()=>document.querySelector('[data-role=struct-select]').value.startsWith("custom:"));
      const names = await select.locator('option').allTextContents();
      const sleeve = names.find(v=>/^sleeve/i.test(v)), band = names.find(v=>/^cuff/i.test(v));
      assert.ok(sleeve,names.join(','));
      await select.selectOption({label:sleeve});
      await page.click('[data-stretch=mid_stretch]');
      await page.click('[data-role=guide-btn]');
      await page.fill('.lpc-guide [name=finish]', '250');
      if (band) await page.selectOption('.lpc-guide select',{label:band});
      else await page.fill('.lpc-guide [name=girth]', '229');
      const note = await page.locator('.lpc-guide output').textContent();
      await page.click('.lpc-guide button');
      const result = await page.evaluate(()=>window.__LITE_PATTERN_CHECKER__.buildReceipt().guidance);
      assert.ok(result, note);
      const args = ['-m','check_garment.cli','--input',file,'--piece',sleeve,'--stretch','mid_stretch',
        '--guide-mm','250','--backend','wasm','--json',...(band?['--band-piece',band]:['--arm-mm','229'])];
      const cli = JSON.parse(execFileSync('python3',args,{env:{...process.env,PYTHONPATH:'src'}})).guidance;
      console.log(path.basename(path.dirname(path.dirname(file))),result.observed_mm,cli.observed_mm,note);
      assert.equal(result.reason,cli.reason);
      assert.ok(Math.abs(result.observed_mm-cli.observed_mm)<.25);
      assert.ok(Math.abs(result.delta_mm-cli.delta_mm)<.25);
      if(file!==process.argv.at(-1)) await page.reload();
    }
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
