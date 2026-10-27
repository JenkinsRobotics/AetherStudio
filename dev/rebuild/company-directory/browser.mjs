import {createRequire} from 'node:module';
import {mkdir,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../../core/files/package.json',import.meta.url));
const {chromium,expect}=require('@playwright/test');
const origin=process.env.AETHER_TEST_ORIGIN;
assert.equal(new URL(origin).hostname,'127.0.0.1');
const sessions=JSON.parse(process.env.AETHER_COMPANY_SESSIONS);
const evidence=process.env.AETHER_FRONTEND_EVIDENCE;
await mkdir(evidence,{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true});
const errors=[],checks=[];
try {
 for(const user of Object.keys(sessions)) {
  const context=await browser.newContext({viewport:{width:1450,height:1000}});
  await context.addCookies([{name:'aether_native_session',value:sessions[user],url:origin,httpOnly:true,sameSite:'Strict'}]);
  const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
  for(const app of ['drive','map','cad','animation','sketch','io']) {
   await page.goto(origin+(['sketch','io'].includes(app)?`/?home=${app}`:`/${app}/`));
   const nav=page.getByRole('complementary',{name:`Aether ${app==='io'?'IO':app==='cad'?'CAD':app[0].toUpperCase()+app.slice(1)} sidebar`,exact:true});
   const company=nav.getByRole('navigation',{name:'Jenkins Robotics',exact:true});
   await expect(company).toBeVisible();
   await expect(nav.getByRole('navigation',{name:'Jenkins Robotics',exact:true})).toHaveCount(1);
   await expect(company.getByRole('button',{name:'Company files',exact:true})).toHaveCount(user==='jonjenkins31'?1:0);
   await company.getByRole('button',{name:'Workspaces',exact:true}).click();
   await expect(page.getByRole('heading',{name:'Jenkins Robotics',exact:true})).toBeVisible();
   await expect(nav.getByRole('button',{name:'Create or upload',exact:true})).toBeDisabled();
   const main=page.locator('main').last();
   await expect(main.getByText('Engineering',{exact:true}).first()).toBeVisible();
   if(app==='drive') await main.getByRole('button',{name:'Open workspace Engineering',exact:true}).click();
   else await main.getByRole('row').filter({hasText:'Engineering'}).dblclick();
   await expect(page.getByRole('heading',{name:'Engineering',exact:true})).toBeVisible();
   await page.getByRole('navigation',{name:app==='drive'?'Folder path':'Breadcrumbs'}).getByRole('button',{name:'Jenkins Robotics',exact:true}).click();
   await expect(page.getByRole('heading',{name:'Jenkins Robotics',exact:true})).toBeVisible();
   if(user==='jonjenkins31') {
    await company.getByRole('button',{name:'Company files',exact:true}).click();
    await expect(main.getByText('Train Cart',{exact:true}).first()).toBeVisible();
    await expect(main.getByText('Engineering',{exact:true})).toHaveCount(0);
    if(app==='drive') await main.getByRole('row').filter({hasText:'Train Cart'}).dblclick();
    else await main.getByRole('row').filter({hasText:'Train Cart'}).dblclick();
    const crumbs=page.getByRole('navigation',{name:app==='drive'?'Folder path':'Breadcrumbs'});
    await expect(crumbs).toContainText('Jenkins Robotics');await expect(crumbs).toContainText('Company files');await expect(crumbs).toContainText('Train Cart');
    await crumbs.getByRole('button',{name:'Company files',exact:true}).click();
    await expect(main.getByText('Train Cart',{exact:true}).first()).toBeVisible();
   }
   checks.push(`${user}/${app}: company, accessible workspaces, creation target and breadcrumbs`);
   if(app==='map' || app==='drive')await page.screenshot({path:`${evidence}/${user}-${app}.png`});
  }
  await context.close();
 }
 assert.deepEqual(errors,[]);
 await writeFile(`${evidence}/result.json`,JSON.stringify({passed:true,checks,errors},null,2));
 console.log(JSON.stringify({passed:true,checks:checks.length}));
}finally{await browser.close();}
