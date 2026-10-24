// Mouse-only sketch geometry and region selection; disposable host, real OCCT.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {randomUUID} from 'node:crypto';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const {chromium,expect}=createRequire(join(process.cwd(),'core/files/package.json'))('@playwright/test');
const origin=process.env.AETHER_TEST_ORIGIN,evidence=process.env.AETHER_FRONTEND_EVIDENCE;
assert.equal(new URL(origin).hostname,'127.0.0.1');assert.notEqual(new URL(origin).port,'8780');await mkdir(evidence,{recursive:true});
const browser=await chromium.launch(),page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[],steps=[];
let file, firstExtrudeName, lastExtrudeName;
page.on('pageerror',e=>errors.push(e.message));
page.on('response',r=>{if(new URL(r.url()).pathname==='/api/cad/geometry')errors.push('Unexpected server geometry request');});
await page.addInitScript(()=>{window.__partUpdates=0;window.__saves=0;document.addEventListener('aether-save-state',event=>{if(event.detail.phase==='saved'&&event.detail.durable)window.__saves++;});window.addEventListener('aether-part-updated',()=>window.__partUpdates++);window.addEventListener('aether-sketch-surface',event=>{const connect=event.detail.connect;event.detail.connect=bridge=>{window.__sketchSurface=bridge;connect(bridge);};});});
const row=name=>page.getByRole('treeitem',{name}).first();
const svg=()=>page.locator('svg[aria-label="2D sketch canvas"]');
const step=async(name,fn)=>{console.log('Begin '+name);await fn();steps.push(name);console.log('Passed '+name);await page.screenshot({path:join(evidence,`${steps.length}-${name}.png`)});};
const tool=async(name,id)=>{
 const visible=page.getByRole('button',{name,exact:true}).first();if(await visible.isVisible().catch(()=>false)){await visible.click();return;}
 await page.keyboard.press('Meta+k');const input=page.locator('.aui-command-palette input').or(page.getByRole('listbox',{name:'Commands'}).locator('..').getByRole('combobox')).first();await input.fill(name);
 await (id?page.locator(`[role="option"][id$="-${id}"]`):page.getByRole('option',{name:new RegExp('^'+name+'\\b')})).first().click();
};
const noError=async()=>{const text=await page.locator('body').innerText();assert.ok(!/could not be rebuilt|no longer form|rebuild failed/i.test(text),text.slice(-2200));};
const uncovered=async()=>{assert.deepEqual(await page.evaluate(()=>[...document.querySelectorAll('.cad-sketch-workspace *')].filter(e=>{if(e.closest('svg'))return false;const s=getComputedStyle(e),r=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&s.backgroundColor!=='rgba(0, 0, 0, 0)'&&s.backgroundColor!=='transparent'&&r.width*r.height>innerWidth*innerHeight*.15;}).map(e=>e.className)),[]);};
// The CSS3D SVG's CTM omits the perspective transform; use the viewport's
// read-only projection bridge for pixel locations, then send real mouse input.
const screen=async point=>{
 const p=await page.evaluate(point=>window.__sketchSurface.toClient(point),point);
 assert.ok(p&&p[0]>0&&p[0]<1440&&p[1]>0&&p[1]<1000,JSON.stringify(p));return p;
};
const clickPoint=async p=>page.mouse.click(...await screen(p));
const doneTool=async()=>{const done=page.locator('.cad-sketch-tool-window').getByRole('button',{name:'Done'});if(await done.count())await done.click();};
const draw=async(name,points)=>{await tool(name);for(const point of points){const p=await screen(point);await page.mouse.move(...p,{steps:4});await page.mouse.click(...p);await page.waitForTimeout(100);}await page.screenshot({path:join(evidence,'draw-'+name+'.png')});await doneTool();};
const finish=async()=>{await doneTool();await uncovered();await page.locator('.cad-sketch-window [data-feature-action="accept"]').click();await expect(page.locator('.cad-sketch-window')).toHaveCount(0,{timeout:30000});await noError();};
const apply=async()=>{const dialog=page.locator('.cad-feature-dialog');await expect(dialog.locator('[data-feature-action="accept"]')).toBeEnabled({timeout:30000});const before=await page.evaluate(()=>window.__partUpdates);await dialog.locator('[data-feature-action="accept"]').click();await expect(dialog).toHaveCount(0,{timeout:30000});await expect.poll(()=>page.evaluate(()=>window.__partUpdates),{timeout:30000}).toBeGreaterThan(before);await noError();};
const parts=async n=>expect(page.locator('.cad-parts-list').getByRole('treeitem')).toHaveCount(n,{timeout:30000});
const read=async()=>page.evaluate(async id=>{const r=await fetch('/api/library/read',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({app:'cad',id})});if(!r.ok)throw Error(await r.text());return JSON.parse(atob((await r.json()).data_base64));},file.id);
const save=async()=>{const before=await page.evaluate(()=>window.__saves);await tool('Save','save-part');await expect.poll(()=>page.evaluate(()=>window.__saves),{timeout:30000}).toBeGreaterThan(before);return read();};
const extrude=async(operation,depth)=>{await tool('Extrude');const dialog=page.locator('.cad-feature-dialog');await dialog.waitFor();await dialog.getByRole('button',{name:operation,exact:true}).click();await dialog.getByLabel('Distance (mm)',{exact:true}).first().fill(String(depth));await apply();};
const beginOnFace=async(fy=.5)=>{
 await tool('Top View','view-top');await page.waitForTimeout(400);await tool('Fit View','fit-view');await page.waitForTimeout(400);
 const box=await page.locator('canvas').first().boundingBox();const p=[box.x+box.width*.5,box.y+box.height*fy];
 await tool('Sketch');await page.locator('.choosing-plane').waitFor();await page.mouse.click(...p);await expect(page.locator('.cad-sketch-workspace.choosing-plane')).toHaveCount(0,{timeout:10000});
 assert.match(await page.locator('.cad-sketch-window').innerText(),/Face of/);await uncovered();
 return page.evaluate(([x,y])=>window.__sketchSurface.toSketch(x,y),p);
};
try{
 await page.goto(origin+'/cad/');await page.locator('input[name="username"]').fill('editor');await page.locator('input[name="password"]').fill('account-test-password-2026');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page.locator('input[name="password"]')).toHaveCount(0,{timeout:30000});await page.waitForURL(url=>url.pathname.startsWith('/cad/'),{timeout:30000});await page.getByText('A space for your next idea.',{exact:false}).waitFor({timeout:30000});
 const doc={format:'aether-part',formatVersion:21,documentId:randomUUID(),name:'Mouse core loop',units:'millimeter',features:[]};
 file=await page.evaluate(async data=>{const r=await fetch('/api/library/create',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error(await r.text());return r.json();},{app:'cad',kind:'file',scope:'personal',operation_id:randomUUID(),name:doc.name+'.acpart',data_base64:Buffer.from(JSON.stringify(doc)).toString('base64')});
 await page.goto(`${origin}/cad/index.html?document=${file.id}`);await row(/Default geometry/).waitFor({timeout:90000});
 await step('offset-plane',async()=>{await tool('Offset Plane','feature-plane');await row(/Top Plane/).click();await page.locator('.cad-plane-window [aria-label="Offset distance"]').fill('30');await page.locator('.cad-plane-window [data-feature-action="accept"]').click();await expect(page.locator('.cad-plane-window')).toHaveCount(0,{timeout:20000});});
 await step('mouse-overlap-regions',async()=>{
  await tool('Top View','view-top');await page.waitForTimeout(500);await tool('Sketch');await page.locator('.choosing-plane').waitFor();
  const box=await page.locator('canvas').first().boundingBox();await page.mouse.click(box.x+box.width*.5,box.y+box.height*.5);
  await expect(page.locator('.cad-sketch-workspace.choosing-plane')).toHaveCount(0,{timeout:10000});await uncovered();
  await draw('Rectangle',[[-10,-15],[30,15]]);await draw('Circle',[[30,0],[42,0]]);
  await expect(svg().locator('.derived-region')).toHaveCount(3);await clickPoint([24,0]);
  await expect(svg().locator('.derived-region.sketch-region-selected')).toHaveCount(1);
  await finish();
 });
 await step('extrude-exact-lens',async()=>{await extrude('New',15);await parts(1);const saved=await save();firstExtrudeName=saved.features.find(f=>f.type==='extrude').name;const source=saved.features.find(f=>f.type==='profile');assert.equal(source.frame?.originMillimeters[2]??source.offsetMillimeters,30,'Sketch must use the offset plane');assert.equal(saved.features.find(f=>f.type==='extrude').profileSelections.length,1);assert.equal(saved.features.find(f=>f.type==='extrude').profileSelections[0].profileRegion.inside.length,2);await writeFile(join(evidence,'extruded.acpart'),JSON.stringify(saved));});
 await step('face-sketch-cut',async()=>{const [x,y]=await beginOnFace();await draw('Circle',[[x,y],[x+2,y]]);await finish();await extrude('Remove',5);await parts(1);const saved=await save();assert.ok(saved.features.filter(f=>f.type==='profile').at(-1).support.bodyId);assert.equal(saved.features.filter(f=>f.type==='extrude').at(-1).operation,'cut');await writeFile(join(evidence,'cut.acpart'),JSON.stringify(saved));});
 await step('face-sketch-add',async()=>{const [x,y]=await beginOnFace(.4);await draw('Circle',[[x,y],[x+2,y]]);await finish();await extrude('Add',4);await parts(1);const saved=await save();assert.equal(saved.features.filter(f=>f.type==='extrude').at(-1).operation,'add');await writeFile(join(evidence,'added.acpart'),JSON.stringify(saved));});
 await step('upstream-edit-rebuild',async()=>{await row(new RegExp('^'+firstExtrudeName+'\\b')).dblclick();const dialog=page.locator('.cad-feature-dialog');await dialog.waitFor();await dialog.getByLabel('Distance (mm)',{exact:true}).first().fill('20');await apply();await parts(1);const saved=await save();assert.equal(saved.features.find(f=>f.type==='extrude').distanceMillimeters,20);assert.equal(saved.features.filter(f=>f.type==='extrude').length,3);lastExtrudeName=saved.features.filter(f=>f.type==='extrude').at(-1).name;await writeFile(join(evidence,'edited.acpart'),JSON.stringify(saved));});
 await step('reopen',async()=>{await page.reload();await row(new RegExp('^'+lastExtrudeName+'\\b')).waitFor({timeout:60000});await parts(1);await noError();await tool('Isometric View','view-isometric');await page.waitForTimeout(700);await writeFile(join(evidence,'reopened.acpart'),JSON.stringify(await read()));});
 assert.deepEqual(errors,[]);
}catch(error){try{await writeFile(join(evidence,'failure.acpart'),JSON.stringify(await save()));}catch{}await page.screenshot({path:join(evidence,'failure.png')});await writeFile(join(evidence,'failure.txt'),String(error)+'\n'+await page.locator('body').innerText());throw error;}
finally{await writeFile(join(evidence,'results.json'),JSON.stringify({steps,errors},null,2));await browser.close();}
