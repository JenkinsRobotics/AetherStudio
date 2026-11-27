// Opt-in real-provider qualification against disposable Studio documents.
import {createRequire} from 'node:module';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {randomUUID} from 'node:crypto';
import assert from 'node:assert/strict';
const {chromium}=createRequire(new URL('../../core/files/package.json',import.meta.url))('@playwright/test');
const origin=process.env.AETHER_TEST_ORIGIN,evidence=process.env.AETHER_FRONTEND_EVIDENCE;
assert.equal(new URL(origin).hostname,'127.0.0.1');await mkdir(evidence,{recursive:true});
const browser=await chromium.launch({headless:true}),page=await browser.newPage({viewport:{width:1600,height:1000}}),receipts=[],jobs=[],errors=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('request',r=>{if(new URL(r.url()).pathname==='/api/agent/tool_result'){const data=r.postDataJSON();receipts.push({...data,result:{...data.result,images:data.result.images?.map(({width,height,mimeType})=>({width,height,mimeType}))}});}});
page.on('response',async r=>{if(new URL(r.url()).pathname==='/api/agent/job'){try{const data=await r.json();if(data.state!=='running')jobs.push(data);}catch{}}});
const call=(path,data)=>page.evaluate(async({path,data})=>{const r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error(path+': '+r.status);return r.json();},{path,data});
const read=async id=>JSON.parse(Buffer.from((await call('library/read',{app:'cad',id})).data_base64,'base64'));
const saved=async(id,predicate)=>{for(let i=0;i<150;i++){const d=await read(id);if(predicate(d))return d;await page.waitForTimeout(100);}throw Error('Expected document was not autosaved');};
async function send(prompt){
 const count=jobs.length;await page.getByRole('textbox',{name:/^Ask /}).fill(prompt);await page.getByRole('button',{name:'Send',exact:true}).click();
 for(let i=0;i<900;i++){if(jobs.length>count){assert.equal(jobs.at(-1).state,'completed',jobs.at(-1).error);await page.getByRole('button',{name:'Stop response',exact:true}).waitFor({state:'hidden'});return;}await page.waitForTimeout(200);}
 throw Error('Real model turn did not finish');
}
try{
 await page.goto(origin+'/cad/');await page.locator('input[name="username"]').fill('editor');await page.locator('input[name="password"]').fill('account-test-password-2026');await page.getByRole('button',{name:'Sign in',exact:true}).click();await page.waitForURL(origin+'/cad/');
 for(const action of ['install','enable'])await call('agent/'+action,{provider:'chatgpt'});
 const login=await call('agent/login',{provider:'chatgpt'});for(let i=0;i<100;i++){const j=await call('agent/job',{id:login.id});if(j.state==='completed')break;await page.waitForTimeout(100);}
 const doc={format:'aether-part',formatVersion:21,documentId:randomUUID(),name:'Existing sketch qualification',units:'millimeter',features:[
 {id:'original-sketch',name:'Sketch 1',type:'profile',plane:'XY',offsetMillimeters:0,suppressed:false,profile:{type:'drawing',contours:[{id:'original-outline',type:'path',start:[10,20],segments:[{id:'bottom',type:'line',end:[50,20]},{id:'right',type:'line',end:[50,40]},{id:'top',type:'line',end:[10,40]},{id:'left',type:'line',end:[10,20]}]}],constraints:[{id:'horizontal',kind:'horizontal',a:{contour:0,kind:'line',index:0}}]}},
 {id:'original-extrusion',name:'Extrude 1',type:'extrude',profileFeatureId:'original-sketch',distanceMillimeters:5,endType:'blind',operation:'new',separateBodies:true,suppressed:false}]};
 const file=await call('library/create',{app:'cad',kind:'file',scope:'personal',operation_id:randomUUID(),name:'Existing sketch qualification.acpart',data_base64:Buffer.from(JSON.stringify(doc)).toString('base64')});
 await page.goto(`${origin}/cad/index.html?document=${file.id}`);await page.locator('.cad-parts-list [role="treeitem"]').first().waitFor({timeout:90000});
 if(!await page.getByRole('textbox',{name:/^Ask /}).isVisible())await page.getByRole('button',{name:'AI advisor',exact:true}).click();await page.getByText('ChatGPT · Connected',{exact:true}).waitFor();
 await send('Please edit the original sketch so the existing rectangle is centered on the origin. Keep its 40 by 20 mm size and 5 mm extrusion. Do not create a new sketch or body. Inspect first, verify exact geometry after the edit, and show a viewport preview.');
 const centered=await saved(file.id,d=>d.features[0].profile.contours[0].start[0]===-20);
 assert.deepEqual(centered.features.map(f=>f.id),['original-sketch','original-extrusion']);
 assert.deepEqual(centered.features[0].profile.contours[0].start,[-20,-10]);
 assert.deepEqual(centered.features[0].profile.contours[0].segments.map(s=>s.end),[[20,-10],[20,10],[-20,10],[-20,-10]]);
 assert.equal(centered.features[1].distanceMillimeters,5);assert.equal(centered.features[1].profileFeatureId,'original-sketch');
 assert.ok(receipts.some(r=>r.result.ok&&JSON.stringify(r.result.value).includes('4000')),'Real model must verify exact volume');
 assert.ok(receipts.some(r=>r.result.images?.length),'Real model must request actual viewport proof');
 await page.screenshot({path:join(evidence,'real-agent-centered.png')});
 await send('Undo that sketch centering edit now.');await saved(file.id,d=>d.features[0].profile.contours[0].start[0]===10);
 await send('Redo the sketch centering edit now.');await saved(file.id,d=>d.features[0].profile.contours[0].start[0]===-20);
 await page.reload();await page.locator('.cad-parts-list [role="treeitem"]').first().waitFor({timeout:90000});assert.deepEqual((await read(file.id)).features,centered.features);
 await page.screenshot({path:join(evidence,'real-agent-reopened.png')});
 assert.deepEqual(errors,[]);console.log(JSON.stringify({real_provider:true,existing_sketch_centered:true,feature_ids_preserved:true,exact_volume_mm3:4000,preview:true,undo:true,redo:true,saved_reopened:true,tool_receipts:receipts.length}));
}catch(error){await writeFile(join(evidence,'error.txt'),String(error));await page.screenshot({path:join(evidence,'failure.png')});await writeFile(join(evidence,'page.txt'),await page.locator('body').innerText());throw error;}
finally{await writeFile(join(evidence,'receipts.json'),JSON.stringify(receipts,null,2));await writeFile(join(evidence,'jobs.json'),JSON.stringify(jobs,null,2));await browser.close();}
