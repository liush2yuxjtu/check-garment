import { build } from 'esbuild'
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'
import { collection, designs, about } from '@freesewing/collection'

const assets = fileURLToPath(new URL('../../src/check_garment/assets/', import.meta.url))
const read = path => readFileSync(path,'utf8')
const deps = JSON.parse(read('node_modules/@freesewing/collection/package.json')).dependencies
const helpers = ['core','core-plugins','snapseries','plugin-bust','plugin-flip']
assert.deepEqual([...collection].sort(), Object.keys(designs).sort())
assert.deepEqual([...collection].sort(), Object.keys(deps).map(k=>k.split('/')[1]).filter(k=>!helpers.includes(k)).sort())
const license = read('../../LICENSE').split('\n').slice(4).join('\n')
const credits = [...new Set(Object.values(about).flatMap(d=>[d.design,d.code]).flat().filter(Boolean))].sort().join(', ')
const notice = `FreeSewing 4.11.0 · https://codeberg.org/freesewing/freesewing
Copyright (c) Joost De Cock and FreeSewing contributors
Design and code credits: ${credits}
bezier-js · Copyright (c) Pomax (Mike Kamermans)
MIT License
${license}
Lodash (get, set, unset, cloneDeep)
${read('node_modules/lodash.get/LICENSE')}`
const result=await build({
  stdin:{contents:`import { designs, about, collection } from '@freesewing/collection'
    import * as models from '@freesewing/models'
    globalThis.FreeSewingAtlas={ designs, about, collection, models }`, resolveDir:process.cwd()},
  banner:{js:'/*! '+ notice.replaceAll('*/','* /')+' */'}, minify:true, bundle:true, format:'iife',
  target:'es2020',metafile:true,outfile:assets+'freesewing.min.js',
})
for(const path of Object.keys(result.metafile.inputs)) {
  assert(!path.startsWith('node_modules/') || /^node_modules\/(?:@freesewing|bezier-js|lodash\.(?:get|set|unset|clonedeep))\//.test(path), path)
}
// Upstream descriptions contain spaces before newlines inside template literals.
const bundle = assets+'freesewing.min.js'
writeFileSync(bundle, read(bundle).replace(/[ \t]+$/gm,''))
await import(bundle)
await import(assets+'pattern_engine.js')
const engine=globalThis.PatternEngine
const catalog=[]
for (const id of collection) {
  const model=engine.modelFor(id)
  const cfg=new designs[id]().getConfig()
  const parts=Object.keys(cfg.parts)
  const base=engine.draft(id,{})
  assert.deepEqual(parts.sort(),base.parts.map(p=>p.key).sort())
  const found=new Map(base.parts.filter(p=>p.visible).map(p=>[p.key,{}]))
  const variants=[{expand:false},{expand:true}]
  for(const [key,def] of Object.entries(cfg.options)){
    if(typeof def?.bool==='boolean') variants.push({options:{[key]:!def.bool}})
    if(Array.isArray(def?.list)) for(const value of def.list)
      if(value!==def.dflt) variants.push({options:{[key]:value}})
  }
  variants.unshift(...engine.variants(id))
  for(const variant of variants){
    if(parts.every(k=>found.has(k)||cfg.partHide[k]))break
    const result=engine.draft(id,variant)
    for(const p of result.parts) if(p.visible&&!found.has(p.key)) found.set(p.key,variant)
  }
  const {name,techniques,tags,design,code,version}=about[id]
  assert.equal(version,'4.11.0')
  const rows=base.parts.map(({key})=>{
    const variant=found.get(key)
    const type=variant ? (Object.keys(variant).length?'optional':'default') : (cfg.partHide[key]?'dependency':'reference')
    return {key,type,...(type==='optional'?{variant}:{})}
  })
  catalog.push({id,name,techniques,tags,design,code,model,parts:rows})
  console.log(id,base.parts.filter(p=>p.visible).length,found.size,rows.filter(p=>p.type==='reference').map(p=>p.key).join())
}
writeFileSync(assets+'freesewing.json',JSON.stringify({version:'4.11.0',designs:catalog},null,1)+'\n')
