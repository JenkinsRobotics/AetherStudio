// Real Studio consent UI + HTTP MCP + FreeCAD, exclusively on a disposable host.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {createHash, randomUUID} from 'node:crypto';
import {mkdir, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const {chromium} = createRequire(new URL('../../core/files/package.json', import.meta.url))('@playwright/test');
const origin = process.env.AETHER_TEST_ORIGIN, evidence = process.env.AETHER_FRONTEND_EVIDENCE;
assert.equal(new URL(origin).hostname, '127.0.0.1');
let received;
const callback = createServer((req, res) => { received = new URL(req.url, 'http://localhost'); res.end('Aether connected. You can close this window.'); });
await new Promise(resolve => callback.listen(0, '127.0.0.1', resolve));
const redirect = `http://127.0.0.1:${callback.address().port}/callback`;
const browser = await chromium.launch({headless:true});
const page = await browser.newPage({viewport:{width:1280,height:1000}}), errors = [];
page.on('pageerror', e => errors.push(e.message));
const verifier = 'aether-browser-fixture-012345678901234567890123456789';
const json = async response => { const data=await response.json(); assert.equal(response.ok,true,JSON.stringify(data)); return data; };
const post = (path, body, headers={}) => fetch(origin+path,{method:'POST',headers:{'content-type':'application/json',...headers},body:JSON.stringify(body)});
try {
  if(evidence) await mkdir(evidence,{recursive:true});
  const registration=await json(await post('/oauth/register',{client_name:'CAD test assistant',redirect_uris:[redirect],token_endpoint_auth_method:'none'}));
  const parameters=new URLSearchParams({client_id:registration.client_id,redirect_uri:redirect,response_type:'code',resource:origin+'/mcp',state:'browser-state',code_challenge_method:'S256',code_challenge:createHash('sha256').update(verifier).digest('base64url')});
  await page.goto(origin+'/oauth/authorize?'+parameters);
  await page.locator('input[name="username"]').fill('editor');
  await page.locator('input[name="password"]').fill('account-test-password-2026');
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await page.getByRole('heading',{name:'Connect to Aether',exact:true}).waitFor({timeout:45000});
  await page.getByText('CAD test assistant',{exact:true}).waitFor();
  assert.equal(await page.getByRole('button',{name:'Allow connection',exact:true}).isEnabled(),false);
  await page.getByRole('checkbox',{name:'Aether CAD',exact:true}).check();
  await page.getByRole('checkbox',{name:'Aether Map',exact:true}).check();
  await page.getByLabel('Permission',{exact:true}).selectOption('content');
  if(evidence) await page.screenshot({path:join(evidence,'agent-consent.png')});
  await page.getByRole('button',{name:'Allow connection',exact:true}).click();
  await page.waitForURL(redirect+'?**');
  assert.equal(received.searchParams.get('state'),'browser-state');
  const exchanged=await json(await fetch(origin+'/oauth/token',{method:'POST',headers:{'content-type':'application/x-www-form-urlencoded'},body:new URLSearchParams({grant_type:'authorization_code',client_id:registration.client_id,redirect_uri:redirect,resource:origin+'/mcp',code:received.searchParams.get('code'),code_verifier:verifier})}));
  const mcp=async(method,params)=>json(await post('/mcp',{jsonrpc:'2.0',id:randomUUID(),method,params},{authorization:'Bearer '+exchanged.access_token,'mcp-protocol-version':'2025-11-25'}));
  const initialized=await mcp('initialize',{protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'browser-fixture',version:'1'}});
  assert.equal(initialized.result.protocolVersion,'2025-11-25');
  const tools=(await mcp('tools/list',{})).result.tools;
  assert.ok(tools.some(t=>t.name==='cad_part_runprogram'));
  assert.ok(tools.some(t=>t.name.startsWith('map_')));
  await page.goto(origin+'/?account=1');
  const api=(path,data)=>page.evaluate(async({path,data})=>{
    const r=await fetch(path,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(data)}); const result=await r.json(); if(!r.ok)throw Error(JSON.stringify(result));return result;
  },{path,data});
  const doc={format:'aether-part',formatVersion:16,documentId:randomUUID(),name:'MCP plate',units:'millimeter',features:[]};
  const file=await api('/api/library/create',{app:'cad',kind:'file',scope:'personal',operation_id:randomUUID(),name:'MCP plate.acpart',data_base64:Buffer.from(JSON.stringify(doc)).toString('base64')});
  const program={version:1,steps:[
    {id:'outline',tool:'aether_cad_sketch_rectangle',arguments:{plane:'XY',x_mm:0,y_mm:0,width_mm:80,height_mm:50}},
    {id:'plate',tool:'aether_cad_extrude',arguments:{profile_id:{$ref:'outline.feature_id'},depth_mm:10,operation:'new'}},
    {id:'circle',tool:'aether_cad_sketch_circle',arguments:{plane:'XY',offset_mm:10,center_x_mm:40,center_y_mm:25,radius_mm:5}},
    {id:'bore',tool:'aether_cad_extrude',arguments:{profile_id:{$ref:'circle.feature_id'},depth_mm:10,operation:'cut',target_body_id:{$ref:'plate.body_id'}}}
  ]};
  const built=await mcp('tools/call',{name:'cad_part_runprogram',arguments:{app:'cad',id:file.id,expected_revision:1,program_json:JSON.stringify(program)},_meta:{'aether/operationId':'oauth-native-plate'}});
  assert.equal(built.result?.isError,false,JSON.stringify(built));
  const proof=await mcp('tools/call',{name:'cad_part_verify',arguments:{app:'cad',id:file.id,density_kg_m3:7800}});
  assert.equal(proof.result?.isError,false,JSON.stringify(proof));
  const saved=await api('/api/library/read',{app:'cad',id:file.id});
  const document=JSON.parse(Buffer.from(saved.data_base64,'base64').toString());
  assert.equal(document.features.length,4);
  const values=proof.result.structuredContent;
  const bodies=values.result?.measurements;
  assert.ok(bodies,JSON.stringify(values));
  const volume=bodies[0].volume_mm3;
  assert.ok(Math.abs(volume-(40000-Math.PI*25*10))<0.00001);

  assert.ok(tools.some(t=>t.name==='cad_sketch_inspect'));
  const sketchID=document.features[0].id,circleID=document.features[2].id;
  const inspect=await mcp('tools/call',{name:'cad_sketch_inspect',arguments:{app:'cad',id:file.id,feature_id:sketchID}});
  assert.equal(inspect.result?.isError,false,JSON.stringify(inspect));
  assert.deepEqual(inspect.result.structuredContent.result.profile.pointsMillimeters[0],[0,0]);
  const centeredProgram={version:1,steps:[sketchID,circleID].map((feature_id,i)=>({id:'move'+i,tool:'aether_cad_sketch_translate',arguments:{feature_id,dx_mm:-40,dy_mm:-25}}))};
  const moved=await mcp('tools/call',{name:'cad_part_runprogram',arguments:{app:'cad',id:file.id,expected_revision:2,program_json:JSON.stringify(centeredProgram)},_meta:{'aether/operationId':'oauth-center-existing'}});
  assert.equal(moved.result?.isError,false,JSON.stringify(moved));
  const centeredProof=await mcp('tools/call',{name:'cad_part_verify',arguments:{app:'cad',id:file.id}});
  const measurement=centeredProof.result.structuredContent.result.measurements[0];
  assert.ok(Math.abs(measurement.volume_mm3-volume)<1e-6);
  assert.ok(Math.abs(measurement.center_mm[0])<1e-6&&Math.abs(measurement.center_mm[1])<1e-6);
  const reopened=JSON.parse(Buffer.from((await api('/api/library/read',{app:'cad',id:file.id})).data_base64,'base64').toString());
  assert.deepEqual(reopened.features.map(f=>f.id),document.features.map(f=>f.id));
  assert.deepEqual(reopened.features[0].profile.pointsMillimeters[0],[-40,-25]);
  const stale=await mcp('tools/call',{name:'cad_part_runprogram',arguments:{app:'cad',id:file.id,expected_revision:2,program_json:JSON.stringify(centeredProgram)},_meta:{'aether/operationId':'oauth-stale-center'}});
  assert.equal(stale.result?.isError,true);
  const connections=await api('/api/automation/connections/list',{});
  const grant=connections.connections.find(c=>c.label==='CAD test assistant');
  await api('/api/automation/connections/revoke',{id:grant.id});
  assert.equal((await post('/mcp',{jsonrpc:'2.0',id:1,method:'ping'},{authorization:'Bearer '+exchanged.access_token})).status,401);
  assert.deepEqual(errors,[]);
  const report={oauth:true,httpMCP:true,discovery:true,sketchInspection:true,existingSketchesCentered:true,stableFeatureIds:true,savedReopened:true,exactVolumeMm3:measurement.volume_mm3,staleRevisionRejected:true,revocation:true};
  if(evidence)await writeFile(join(evidence,'saved-sketch-mcp.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}catch(error){
  if(evidence){await writeFile(join(evidence,'saved-sketch-error.txt'),String(error));await page.screenshot({path:join(evidence,'saved-sketch-failure.png')});}throw error;
}finally{await browser.close();callback.close();}
