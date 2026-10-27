import {createRequire} from 'node:module';
import {mkdir,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../../core/files/package.json', import.meta.url));
const {chromium,expect}=require('@playwright/test');
const origin=process.env.AETHER_TEST_ORIGIN;
assert.equal(new URL(origin).hostname,'127.0.0.1');
const dir=process.env.AETHER_FRONTEND_EVIDENCE;await mkdir(dir,{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true});const checks=[],errors=[];
try{
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(origin+'/map/');await page.locator('input[name="username"]').fill('editor');await page.locator('input[name="password"]').fill('account-test-password-2026');await page.getByRole('button',{name:'Sign in',exact:true}).click();await page.waitForURL(origin+'/map/');
 for(const [path,app] of [['/','Studio'],['/drive/','Drive'],['/cad/','CAD'],['/map/','Map'],['/animation/','Animation'],['/?home=sketch','Sketch'],['/?home=io','IO'],['/vector/','Vector']]){
  await page.goto(origin+path);
  const nav=page.getByRole('complementary',{name:`Aether ${app} sidebar`});await expect(nav).toBeVisible();
  await expect(nav).toHaveClass(/--captioned/);
  await expect(page.locator('.aui-application-home > .aui-application-home-header')).toHaveCount(0);
  await expect(nav.getByRole('searchbox')).toHaveCount(0);await expect(nav.getByRole('button',{name:'Plugins',exact:true})).toHaveCount(0);
  const launcher=nav.getByRole('button',{name:'Aether Studio applications',exact:true});await launcher.click();await expect(page.getByRole('menuitem',{name:/Aether Map/})).toBeVisible();await page.keyboard.press('Escape');
  if(['Drive','CAD','Map','Animation','Sketch','IO'].includes(app))await expect(nav.getByRole('button',{name:/Hide Workspaces/}).first()).toBeVisible();
  const headings=nav.locator('.aui-application-sidebar-disclosure');const first= headings.first();let label;
  if(await first.count()){label=await first.getAttribute('aria-label');await first.click();}
  await nav.getByRole('button',{name:`Collapse Aether ${app} sidebar`}).click();await expect(nav).toHaveCSS('width','80px');
  await expect(nav.locator('.aui-application-sidebar-caption:visible')).toHaveCount(0);await expect(launcher).toBeVisible();
  const geometry=await nav.evaluate(el=>({top:el.getBoundingClientRect().top,bottom:el.getBoundingClientRect().bottom,height:document.body.getBoundingClientRect().height}));assert.ok(geometry.top<2&&geometry.bottom>=geometry.height-2,`${app}: full-height rail ${JSON.stringify(geometry)}`);
  await nav.getByRole('button',{name:`Expand Aether ${app} sidebar`}).click();
  if(label){await expect(first).toHaveAttribute('aria-expanded','false');await first.click();}
  if(app==='Map'){
   await nav.getByRole('button',{name:'My files',exact:true}).click();await expect(nav.getByRole('button',{name:'My files',exact:true})).toHaveAttribute('aria-current','page');
   await nav.getByRole('button',{name:'Home',exact:true}).click();
   await nav.getByRole('button',{name:'Create or upload',exact:true}).click();await expect(page.getByRole('menu')).toBeVisible();await page.keyboard.press('Escape');
   await nav.getByRole('button',{name:'Settings',exact:true}).click();await expect(page.getByRole('dialog')).toBeVisible();await page.keyboard.press('Escape');
  }
  await page.screenshot({animations:"disabled",path:`${dir}/${app.toLowerCase()}.png`});checks.push(`${app}: header-free workspace, full-height sidebar, Apps, preserved section state`);
 }
 await page.goto(origin+'/ui/#tab=windows&section=showcase-navigation-sidebars-in-use-and-the-reference-configurations');
 const nav=page.locator('.gallery-application > aside');await expect(nav.getByRole('button',{name:'Overlays',exact:true})).toHaveAttribute('aria-current','page');
 await expect(page.locator('.gallery-application-main > .aui-document-bar')).toHaveCount(0);
 await nav.getByRole('button',{name:'Aether Studio applications',exact:true}).click();await expect(page.getByRole('menuitem',{name:/Aether Map/})).toBeVisible();await page.keyboard.press('Escape');
 const row=page.getByRole('region',{name:'Sidebar configurations',exact:true});await row.scrollIntoViewIfNeeded();
 await expect(row.locator('figure')).toHaveCount(6);
 for(const card of await row.locator('aside').all()){
  await expect(card.getByRole('button',{name:'Aether Studio applications',exact:true})).toBeVisible();
  const collapse=card.getByRole('button',{name:/^Collapse .* sidebar$/});if(await collapse.count())await collapse.click();await expect(card).toHaveCSS('width','80px');
  await expect(card.locator('.aui-application-sidebar-caption:visible')).toHaveCount(0);
  const lines=await card.locator('.aui-application-sidebar-section + .aui-application-sidebar-section').evaluateAll(els=>els.map(e=>getComputedStyle(e).borderTopWidth));assert.ok(lines.every(n=>n==='1px'));
 }
 await row.evaluate(el=>el.scrollLeft=0);await page.screenshot({animations:"disabled",path:`${dir}/ui-rails.png`});
 await nav.getByRole('button',{name:'Elements',exact:true}).click();await expect(page).toHaveURL(/tab=elements/);await page.goBack();await expect(row).toBeVisible();
 checks.push('UI: Browse replaces header tabs; all six Apps launchers; icon-only rails with dividers; history');
 for(const theme of ['light','dark']){
  await page.evaluate(theme=>localStorage.setItem('aether-appearance',theme),theme);await page.goto(origin+'/map/');await expect(page.getByRole('button',{name:'Collapse Aether Map sidebar'})).toBeVisible();await expect(page.locator('html')).toHaveAttribute('data-appearance',theme);await expect(page.getByText('Loading files...', {exact:true})).toHaveCount(0);await page.screenshot({animations:"disabled",path:`${dir}/map-${theme}.png`});
 }
 await page.setViewportSize({width:600,height:850});const map=page.getByRole('complementary',{name:'Aether Map sidebar'});await map.getByRole('button',{name:'Collapse Aether Map sidebar'}).click();await expect(map.getByRole('button',{name:'Aether Studio applications'})).toBeVisible();await page.screenshot({animations:"disabled",path:`${dir}/map-narrow.png`});
 assert.deepEqual(errors,[]);await writeFile(`${dir}/result.json`,JSON.stringify({passed:true,checks,errors},null,2));console.log(JSON.stringify({passed:true,checks,errors}));
}finally{await browser.close()}
