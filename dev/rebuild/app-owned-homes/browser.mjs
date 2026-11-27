import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {join,resolve,extname} from 'node:path';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../../core/files/package.json',import.meta.url));
const {chromium,expect}=require('@playwright/test');
const base=resolve(new URL('../../../..',import.meta.url).pathname);
const products={cad:'Aether-CAD',map:'Aether-Map',animation:'Aether-Animation/web',io:'Aether-IO',sketch:'Aether-Sketch',vector:'Aether-Vector'};
const requests=[];
const {build}=createRequire(new URL('../../../core/session/package.json',import.meta.url))('esbuild');
const localBundle=(await build({entryPoints:[join(base,'Aether-IO/node_modules/@aether/session/local-documents.ts')],bundle:true,format:'esm',platform:'browser',write:false})).outputFiles[0].text;
const mime={'.html':'text/html','.js':'application/javascript','.css':'text/css','.json':'application/json','.wasm':'application/wasm','.svg':'image/svg+xml','.png':'image/png','.webp':'image/webp'};
const server=createServer(async(req,res)=>{
 try {
  const url=new URL(req.url,'http://test');
  if(url.pathname==='/test/local-storage.js'){res.setHeader('Content-Type','application/javascript');return res.end(localBundle);}
  if(url.pathname.startsWith('/api/')) {
   const buffers=[];for await(const part of req)buffers.push(part);
   const body=buffers.length?JSON.parse(Buffer.concat(buffers).toString()):{};
   requests.push({path:url.pathname,body});
   res.setHeader('Content-Type','application/json');
   if(url.pathname==='/api/status')return res.end(JSON.stringify({name:'Home test',user:{id:'test-user',username:'test-user'},apps:Object.keys(products).map(id=>({id,name:`Aether ${id}`,url:`/${id}/`,enabled:true}))}));
   if(url.pathname==='/api/drive/context')return res.end(JSON.stringify({organizations:[],workspaces:[]}));
   if(url.pathname==='/api/library/list')return res.end(JSON.stringify({files:[]}));
   if(url.pathname==='/api/library/create')return res.end(JSON.stringify({...body,id:'created-document',revision:1,writable:true,modified:0,size:0,owner:'test-user'}));
   res.statusCode=501;return res.end(JSON.stringify({error:'Unexpected API in home test'}));
  }
  if(url.pathname==='/suite/account.js'){res.setHeader('Content-Type','application/javascript');return res.end('');}
  const parts=url.pathname.split('/').filter(Boolean),local=parts[0]==='local';if(local)parts.shift();
  const app=parts.shift(),root=products[app];if(!root){res.statusCode=404;return res.end();}
  const file=parts.join('/')||'index.html',dir=resolve(base,root,'dist'),path=resolve(dir,file);
  if(!path.startsWith(dir+'/'))throw Error('Invalid path');
  let bytes=await readFile(path);
  if(file==='index.html'&&!local)bytes=Buffer.from(bytes.toString().replace('</head>','<script type="module" src="/suite/account.js"></script></head>'));
  res.setHeader('Content-Type',mime[extname(path)]??'application/octet-stream');res.end(bytes);
 }catch{res.statusCode=404;res.end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin=`http://127.0.0.1:${server.address().port}`;
const browser=await chromium.launch({channel:'chrome',headless:true});
const evidence=resolve(new URL('../../../.verification/app-owned-homes',import.meta.url).pathname);await mkdir(evidence,{recursive:true});
const results=[],errors=[];
try {
 for(const mode of ['hosted','local']) {
  for(const app of Object.keys(products)) {
   const context=await browser.newContext({viewport:{width:1440,height:1000}}),page=await context.newPage();
   page.on('pageerror',e=>errors.push({app,mode,message:e.message}));
   console.log('checking',mode,app);
   const start=requests.length;
   await page.addInitScript(()=>{window.showDirectoryPicker=()=>{throw Error('A home must never request folder access automatically');};});
   await page.goto(`${origin}/${mode==='local'?'local/':''}${app}/`);
   try {await expect(page.locator('main')).toBeVisible({timeout:15000});}catch(error){console.error('HOME FAILED',page.url(),await page.locator('body').innerText(),errors);throw error;}
   await expect(page.getByRole('heading',{name:'Get started',exact:true})).toBeVisible();
   if(app!=='vector') {
    await expect(page.getByRole('button',{name:'Choose local folder',exact:true})).toHaveCount(mode==='local'?1:0);
    await expect(page.getByRole('button',{name:'Connect to Studio',exact:true})).toHaveCount(mode==='local'?1:0);
   }
   await page.waitForTimeout(300);
   if(mode==='local')assert.equal(requests.length,start,`${app} local home contacted Studio`);
   if(mode==='hosted'&&app==='map') {
    await expect(page.getByRole('button',{name:/Output device/})).toBeEnabled();
    await expect(page.getByRole('button',{name:'Players',exact:true})).toBeVisible();
   }
   if(app==='cad'||app==='map')await page.screenshot({path:join(evidence,`${mode}-${app}.png`)});
   results.push({mode,app,home:true,implicitFilePrompt:false,apiRequests:requests.length-start});
   await context.close();
  }
 }
 // Explicitly selected directory capability, held in browser fixture storage.
 // This exercises real streams/locks, not the OS folder picker or Tauri.
 const context=await browser.newContext(),page=await context.newPage();
 await page.addInitScript(()=>{window.showDirectoryPicker=async()=>{const root=await navigator.storage.getDirectory();return root.getDirectoryHandle('chosen-documents',{create:true});};});
 await page.goto(`${origin}/local/io/`);
 await page.getByRole('button',{name:'Choose local folder',exact:true}).click();
 await page.getByRole('button',{name:'Circuit Connect components and hardware',exact:true}).click();
 const dialog=page.getByRole('dialog');await expect(dialog).toBeVisible();
 await dialog.getByRole('textbox').first().fill('Local circuit');
 await dialog.getByRole('button',{name:/Create/}).click();
 await expect(page.getByText('Local circuit.aetherio',{exact:true}).first()).toBeVisible();
 const file=await page.evaluate(async()=>{const root=await (await navigator.storage.getDirectory()).getDirectoryHandle('chosen-documents');const file=await(await root.getFileHandle('Local circuit.aetherio')).getFile();return JSON.parse(await file.text());});
 assert.equal(file.name,'Local circuit');
 await page.reload();await expect(page.getByText('Local circuit.aetherio',{exact:true}).first()).toBeVisible();
 const storageChecks=await page.evaluate(async()=>{
   const {localDocumentRequest:request}=await import('/test/local-storage.js');
   const root=await(await navigator.storage.getDirectory()).getDirectoryHandle('chosen-documents');
   const handle=await root.getFileHandle('Local circuit.aetherio');
   const before=await request('io','read',{id:handle.name});
   const external=JSON.stringify({...JSON.parse(await(await handle.getFile()).text()),name:'External edit'});
   const stream=await handle.createWritable();await stream.write(external);await stream.close();
   let conflict=false;try{await request('io','save',{id:handle.name,expected_revision:before.revision,data_base64:btoa('{}')});}catch(e){conflict=e.status===409;}
   const preserved=await(await handle.getFile()).text()===external;
   const fresh=await request('io','read',{id:handle.name});
   await request('io','save',{id:handle.name,expected_revision:fresh.revision,data_base64:btoa(String.fromCharCode(...new TextEncoder().encode(external)))});
   let duplicate=false;try{await request('io','create',{name:handle.name,data_base64:btoa('{}')});}catch(e){duplicate=e.status===409;}
   let traversal=false;try{await request('io','read',{id:'../outside.aetherio'});}catch{traversal=true;}
   return {conflict,preserved,duplicate,traversal};
 });
 assert.deepEqual(storageChecks,{conflict:true,preserved:true,duplicate:true,traversal:true});
 results.push({localFileCreated:true,ordinaryFile:true,reopenedHome:true,storageChecks,fixture:'explicitly selected directory capability'});
 await context.close();
 const hosted=await browser.newContext(),hostedPage=await hosted.newPage();
 await hostedPage.goto(`${origin}/io/?storage=local`);
 await expect(hostedPage.getByRole('button',{name:'Choose local folder',exact:true})).toHaveCount(0);
 const blocked=await hostedPage.evaluate(async()=>{const api=await import('/test/local-storage.js');try{await api.localDocumentRequest('io','list');return false;}catch(e){return e.status===403;}});
 assert.equal(blocked,true,'Hosted mode must not be overridden by a URL flag');await hosted.close();
 assert.deepEqual(errors,[]);
 await writeFile(join(evidence,'browser.json'),JSON.stringify({passed:true,results,errors},null,2));console.log(JSON.stringify({passed:true,checks:results.length}));
}finally{await browser.close();server.close();}
