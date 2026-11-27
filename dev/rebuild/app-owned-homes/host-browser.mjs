import {createRequire} from 'node:module';
import {writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const {chromium,expect}=createRequire(new URL('../../../core/files/package.json',import.meta.url))('@playwright/test');
const origin=process.env.AETHER_HOME_TEST_ORIGIN,tokens=JSON.parse(process.env.AETHER_HOME_TEST_SESSIONS);
const browser=await chromium.launch({channel:'chrome',headless:true});
const results=[];
try {
 const context=await browser.newContext({viewport:{width:1440,height:1000}});
 await context.addCookies([{name:'aether_native_session',value:tokens.admin,url:origin}]);
 const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{window.showDirectoryPicker=()=>{throw Error('Hosted page requested a local folder');};});
 for(const app of ['cad','map','animation','io','sketch','vector']) {
  await page.goto(`${origin}/${app}/`);await expect(page.getByRole('heading',{name:'Get started',exact:true})).toBeVisible({timeout:20000});
  await expect(page.getByRole('button',{name:'Choose local folder',exact:true})).toHaveCount(0);
  await expect(page.getByText('Unable to load files',{exact:true})).toHaveCount(0);
  const manifest=await context.request.get(`${origin}/${app}/manifest.webmanifest`);
  assert.equal(manifest.status(),200);const value=await manifest.json();assert.equal(value.start_url,`/${app}/`);assert.match(value.name,/\(Studio\)$/);
  results.push({app,home:true,serverFiles:true,manifest:true});
 }
 await page.goto(`${origin}/map/`);
 await page.getByRole('button',{name:'Players',exact:true}).click();
 await expect(page).toHaveURL(/map\/index.html\?devices/);
 await page.screenshot({path:new URL('../../../.verification/app-owned-homes/host-map-devices.png',import.meta.url).pathname});
 const anonymous=await browser.newContext();const denied=await anonymous.request.get(`${origin}/cad/`,{maxRedirects:0});assert.equal(denied.status(),302);
 assert.equal((await anonymous.request.get(`${origin}/cad/manifest.webmanifest`)).status(),401);
 const publicManifest=await anonymous.request.get(`${origin}/manifest.webmanifest`);assert.equal(publicManifest.status(),200);
 await anonymous.close();
 assert.deepEqual(errors,[]);
 await writeFile(new URL('../../../.verification/app-owned-homes/host-browser.json',import.meta.url),JSON.stringify({passed:true,results,anonymousHomeRedirect:true,anonymousAppManifestDenied:true,mapPlayersOpens:true,errors},null,2));
 console.log(JSON.stringify({passed:true,apps:results.length,mapPlayers:true}));
}finally{await browser.close();}
