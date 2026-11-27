import {verifyBrowserAgents,verifyBrowserAutomation} from "./frontend_agents.mjs";
import {verifyEditorAgents} from './editor_agents_browser.mjs';
import {verifyBrowserLiveChanges} from "./frontend_live_changes.mjs";
import {verifyBrowserBranches} from "./frontend_branches.mjs";
import { createHash } from "node:crypto";
// Actual built UI + native HTTP, isolated Chromium profile and fixture accounts.
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {mkdtemp, rm, mkdir, writeFile, readFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join, resolve} from "node:path";
const require = createRequire(new URL("../../core/files/package.json", import.meta.url));
const {chromium} = require("@playwright/test");
const sessionRequire = createRequire(new URL("../../core/session/package.json", import.meta.url));
const {build} = sessionRequire("esbuild");
const origin = process.env.AETHER_TEST_ORIGIN;
assert.ok(origin && new URL(origin).hostname === "127.0.0.1", "Private loopback fixture required");
const evidence = process.env.AETHER_FRONTEND_EVIDENCE;
if (evidence) await mkdir(evidence, {recursive: true});
const profile = await mkdtemp(join(tmpdir(), "aether-native-ui-"));
let context, page;
try {
  context = await chromium.launchPersistentContext(profile, {headless: true, viewport:{width:1440,height:1000}});
  page = await context.newPage();
  const crashes = [], failedStatic = [], unsupported = new Set();
  page.on("pageerror", error => crashes.push(error.message));
  page.on("response", response => {
    const url = new URL(response.url());
    if (url.origin !== origin || response.status() < 400) return;
    if (url.pathname.startsWith("/api/")) unsupported.add(`${response.status()} ${url.pathname}`);
    else failedStatic.push(`${response.status()} ${url.pathname}`);
  });
  await page.goto(`${origin}/map/`);
  await page.locator('input[name="username"]').fill("editor");
  await page.locator('input[name="password"]').fill("account-test-password-2026");
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await page.waitForURL(`${origin}/map/`, {timeout:45000});
  await page.locator("#root").waitFor();
  const expectedApps=JSON.parse(await readFile(new URL("../../core/host/application-catalog.json",import.meta.url),"utf8")).map(app=>app.id).sort();
  const appInventory=await page.evaluate(async()=>{
    const status=await fetch("/api/status").then(r=>r.json());
    const entries=await Promise.all(status.apps.map(async app=>({id:app.id,installed:app.installed,status:(await fetch(`/${app.id}/index.html`)).status})));
    return {apps:status.apps,entries};
  });
  assert.deepEqual(appInventory.apps.map(app=>app.id).sort(),expectedApps);
  assert.ok(appInventory.entries.every(app=>app.installed && app.status===200),"Every catalog app needs its actual built entry page");
  assert.ok(appInventory.apps.every(app=>app.runtime_ready && app.runtime_missing.length===0),"Installed application runtimes must be available together");
  assert.equal(appInventory.apps.find(app=>app.id==="ui").admin_only,true);
  const administration=await context.request.get(`${origin}/api/admin/state`);
  assert.equal(administration.status(),200);
  const administrativeApps=(await administration.json()).applications;
  for (const app of appInventory.apps) {
    assert.deepEqual(administrativeApps.find(entry=>entry.id===app.id),app,"Launcher and administration share the same runtime status");
    assert.equal(app.coming_soon,["sketch","vector"].includes(app.id));
  }
  await page.goto(`${origin}/ui/`);
  await page.getByText("The shared components and visual language behind every Aether application.",{exact:true}).waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"aether-ui-gallery.png")});
  // Existing Studio controls now persist account preferences through native Rust.
  await page.goto(`${origin}/?account=1`);
  await page.getByRole("heading",{name:"My account",exact:true}).waitFor();
  await page.locator('input[name="theme_id"]').fill("aether-default");
  let savedPreference=page.waitForResponse(r=>new URL(r.url()).pathname === "/api/preferences" && r.request().method() === "POST");
  await page.getByRole("button",{name:"Save theme",exact:true}).click();
  assert.equal((await savedPreference).status(),200);
  await page.reload();
  await page.waitForFunction(()=>document.querySelector('input[name="theme_id"]')?.value === "aether-default");
  const picture=Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aL1sAAAAASUVORK5CYII=","base64");
  savedPreference=page.waitForResponse(r=>new URL(r.url()).pathname === "/api/preferences" && r.request().method() === "POST");
  await page.locator("#account-picture-input").setInputFiles({name:"fixture.png",mimeType:"image/png",buffer:picture});
  assert.equal((await savedPreference).status(),200);
  await page.reload();
  await page.waitForFunction(()=>document.querySelector('input[name="theme_id"]')?.value === "aether-default");
  await page.waitForFunction(()=>document.querySelector("img.account-picture")?.naturalWidth === 1);
  if (evidence) await page.screenshot({path:join(evidence,"account-preferences.png")});
  savedPreference=page.waitForResponse(r=>new URL(r.url()).pathname === "/api/preferences" && r.request().method() === "POST");
  await page.getByRole("button",{name:"Remove picture",exact:true}).click();
  assert.equal((await savedPreference).status(),200);
  await page.reload();
  await page.getByRole("heading",{name:"My account",exact:true}).waitFor();
  assert.equal(await page.locator("img.account-picture").count(),0);
  const preferences=await page.evaluate(async()=> (await fetch("/api/status").then(r=>r.json())).user);
  assert.equal(preferences.theme_id,"aether-default"); assert.equal(preferences.avatar,"");
  await page.goto(`${origin}/map/`);
  // Exercise the SAME Map serialization and pinned document client used by its UI.
  // This bundling is a test adapter, not a platform dependency on a product engine.
  const mapRoot = resolve("../Aether-Map/src");
  const bundle = await build({stdin:{contents:`import {emptyShow} from ${JSON.stringify(join(mapRoot,"document.ts"))}; import {library} from ${JSON.stringify(join(mapRoot,"api.ts"))}; window.nativeFixture={emptyShow,library};`,resolveDir:process.cwd()},bundle:true,write:false,format:"iife",platform:"browser"});
  await page.addScriptTag({content:bundle.outputFiles[0].text});
  const created = await page.evaluate(async () => {
    const {emptyShow,library}=window.nativeFixture;
    const show=emptyShow();
    const file=await library.create("Native hosting fixture",new TextEncoder().encode(JSON.stringify(show)));
    const first=await library.read(file.id);
    const saved=await library.save(file.id,first.revision,new TextEncoder().encode(JSON.stringify(show)));
    const reopened=await library.read(file.id);
    return {id:file.id,first:first.revision,saved:saved.revision,reopened:reopened.revision};
  });
  assert.equal(created.first,1);assert.equal(created.saved,2);assert.equal(created.reopened,2);
  const navigation=await page.evaluate(async()=>{
    const response=await fetch("/api/drive/context",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
    return {status:response.status,value:await response.json()};
  });
  assert.equal(navigation.status,200);
  assert.equal(navigation.value.user.username,"editor");
  assert.ok(navigation.value.organizations.some(o=>o.id==="default"));
  assert.ok(navigation.value.apps.some(a=>a.id==="map" && a.installed));
  assert.equal(navigation.value.capabilities.workspace_preferences,true);
  await page.reload();
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor({timeout:20000});
  if (evidence) await page.screenshot({path:join(evidence,"map-library.png")});
  await page.getByRole("button",{name:"Create or upload",exact:true}).first().click();
  await page.getByRole("menuitem",{name:"Folder",exact:true}).click();
  const homeFolderDialog=page.getByRole("dialog",{name:"New folder",exact:true});
  await homeFolderDialog.getByRole("textbox",{name:"Name",exact:true}).fill("Map Home folder");
  const homeCreate=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/library/create");
  await homeFolderDialog.getByRole("button",{name:"Create folder",exact:true}).click();
  const homeReply=await homeCreate;assert.equal(homeReply.status(),200);
  assert.ok(homeReply.request().postDataJSON().operation_id);
  const homeFolder=await homeReply.json();assert.equal(homeFolder.app,"map");assert.equal(homeFolder.kind,"folder");
  await homeFolderDialog.waitFor({state:"hidden"});
  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  await page.getByText("Map Home folder",{exact:true}).first().waitFor();
  await page.reload();
  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  await page.getByText("Map Home folder",{exact:true}).first().waitFor();
  await page.getByText("Map Home folder",{exact:true}).first().click({button:"right"});
  await page.getByRole("menuitem",{name:"Rename",exact:true}).click();
  const homeRenameDialog=page.getByRole("dialog",{name:"Rename",exact:true});
  await homeRenameDialog.getByRole("textbox",{name:"Name",exact:true}).fill("Renamed Map Home folder");
  const homeRename=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/library/rename");
  await homeRenameDialog.getByRole("button",{name:"Save name",exact:true}).click();
  const homeRenameReply=await homeRename;assert.equal(homeRenameReply.status(),200);
  assert.ok(homeRenameReply.request().postDataJSON().operation_id);
  assert.equal(homeRenameReply.request().postDataJSON().expected_revision,1);
  await homeRenameDialog.waitFor({state:"hidden"});
  await page.getByText("Renamed Map Home folder",{exact:true}).first().waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"map-home-created-folder.png")});

  await page.goto(`${origin}/map/index.html?document=${encodeURIComponent(created.id)}`);
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor({timeout:30000});
  await page.waitForFunction(() => document.querySelectorAll("svg.map-overlay").length > 0);
  if (evidence) await page.screenshot({path:join(evidence,"map-editor.png")});
  // Use the existing shared document controls against the native version authority.
  // The aux rail no longer has a Create version toggle: open Version control
  // and use the panel's own header button (same create dialog).
  await page.getByLabel("Version control",{exact:true}).first().click();
  await page.getByRole("button",{name:"Create version",exact:true}).first().click();
  const versionDialog = page.getByRole("dialog");
  await versionDialog.getByLabel("Name",{exact:true}).fill("Native checkpoint");
  await versionDialog.getByLabel("Description",{exact:true}).fill("Created through the existing Map interface");
  const createdVersion = page.waitForResponse(r=>new URL(r.url()).pathname === "/api/library/version");
  await versionDialog.getByRole("button",{name:"Create version",exact:true}).click();
  assert.equal((await createdVersion).status(),200);
  await versionDialog.waitFor({state:"hidden"});
  // The Version control panel is already open from the create step above.
  // Shared VersionControl (UI172): rows are "Select <name>" with a separate
  // "Version actions: <name>" menu instead of a right-click row button.
  // Shared VersionControl (UI172): rows are "Select <name>". A row's own menu
  // ("Version actions: <name>") offers changes/compare/restore; rename, remove and
  // release transitions are in "Selected version actions" for the selected row.
  // Those ask through the browser's native prompt in the published UI172 package and
  // through an Aether dialog in newer shared source; answer whichever appears.
  const versionMenu = name => page.getByRole("button",{name:`Version actions: ${name}`,exact:true}).click();
  const selectedVersionMenu = async name => {
    const row = page.getByRole("button",{name:`Select ${name}`,exact:true});
    if (await row.getAttribute("aria-pressed") !== "true") await row.click();
    await page.getByRole("button",{name:"Selected version actions",exact:true}).click();
  };
  const answer = async (click, {title, field, value = "", action}) => {
    let native = false;
    const onNative = dialog => { native = true; void dialog.accept(value); };
    page.once("dialog", onNative);
    await click();
    const inPage = page.getByRole("dialog",{name:title});
    try { await inPage.waitFor({timeout:2000}); } catch { page.off("dialog", onNative); assert.ok(native, `No ${title} prompt or dialog`); return; }
    page.off("dialog", onNative);
    if (field) await inPage.getByLabel(field,{exact:true}).fill(value);
    await inPage.getByRole("button",{name:action,exact:true}).click();
  };
  const checkpoint = page.getByRole("button",{name:"Select Native checkpoint",exact:true});
  await checkpoint.waitFor();
  if (evidence) await page.screenshot({path:join(evidence,"map-native-version.png")});
  await versionMenu("Native checkpoint");
  await page.getByRole("menuitem",{name:"Compare",exact:true}).click();
  await page.getByLabel("Compare with",{exact:true}).selectOption({index:1});
  const comparedRevision=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/library/compare");
  await page.getByRole("button",{name:"Compare entries",exact:true}).click();
  const comparedReply=await comparedRevision;assert.equal(comparedReply.status(),200);
  assert.equal(comparedReply.request().postDataJSON().operation_id,undefined);
  const comparison=await comparedReply.json();
  const comparisonBytes=await page.evaluate(async ({id,from,to})=>{
    const read=revision=>fetch("/api/library/read_revision",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({app:"map",id,revision})}).then(r=>r.json());
    const [a,b]=await Promise.all([read(from),read(to)]);return a.data_base64===b.data_base64;
  },{id:created.id,from:comparison.from,to:comparison.to});
  assert.equal(comparison.same_content,comparisonBytes);
  await page.getByLabel("Entry comparison",{exact:true}).waitFor();
  assert.equal(await page.getByLabel("Entry comparison",{exact:true}).textContent(),comparison.same_content ? "Identical file content." : comparison.content_diff.text);
  if(evidence)await page.screenshot({path:join(evidence,"map-native-compare.png")});
  await page.getByRole("button",{name:"Close action",exact:true}).click();
  await selectedVersionMenu("Native checkpoint");
  const renamedVersion = page.waitForResponse(r=>new URL(r.url()).pathname === "/api/library/version_update");
  await answer(()=>page.getByRole("menuitem",{name:"Rename version",exact:true}).click(), {title:"Rename version", field:"New version name", value:"Renamed checkpoint", action:"Rename"});
  assert.equal((await renamedVersion).status(),200);
  await selectedVersionMenu("Renamed checkpoint");
  const removedVersion = page.waitForResponse(r=>new URL(r.url()).pathname === "/api/library/version_delete");
  await answer(()=>page.getByRole("menuitem",{name:"Remove version label",exact:true}).click(), {title:"Remove version", action:"Remove"});
  assert.equal((await removedVersion).status(),200);
  await page.getByRole("button",{name:"Select Renamed checkpoint",exact:true}).waitFor({state:"hidden"});
  const afterVersions = await page.evaluate(async id=>fetch("/api/library/history",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({app:"map",id})}).then(r=>r.json()),created.id);
  assert.equal(afterVersions.versions.length,0);
  assert.ok(afterVersions.revisions.some(r=>r.revision === 1) && afterVersions.revisions.some(r=>r.revision === 2));
  await page.getByRole("button",{name:"Create version",exact:true}).first().click();
  await page.getByRole("dialog").getByLabel("Name",{exact:true}).fill("Release review");
  const labelCreated=page.waitForResponse(r=>new URL(r.url()).pathname === "/api/library/version");
  await page.getByRole("dialog").getByRole("button",{name:"Create version",exact:true}).click();
  assert.equal((await labelCreated).status(),200);
  await page.getByRole("dialog").waitFor({state:"hidden"});
  for(const [label,status] of [["Create release candidate","candidate"],["Withdraw release candidate","version"],["Create release candidate","candidate"],["Approve release","released"],["Obsolete release","obsolete"]]) {
    await selectedVersionMenu("Release review");
    const transition=page.waitForResponse(r=>new URL(r.url()).pathname === "/api/library/version_status");
    const refreshed=page.waitForResponse(r=>new URL(r.url()).pathname === "/api/library/history" && r.request().method()==="POST" && r.json().then(v=>v.versions?.some(v=>v.name==="Release review" && v.status===status)));
    const choose = ()=>page.getByRole("menuitem",{name:label,exact:true}).click();
    if(status === "obsolete") await answer(choose, {title:"Obsolete release", field:"Reason for obsoleting this document release", value:"Superseded after review", action:"Mark obsolete"});
    else await choose();
    const response=await transition;assert.equal(response.status(),200);
    assert.ok(response.request().postDataJSON().operation_id);
    assert.equal((await response.json()).status,status);
    await refreshed;
  }
  if(evidence)await page.screenshot({path:join(evidence,"map-native-release.png")});

  // Existing collaboration controls, without changing the product UI or its transport.
  const mutation = () => page.waitForResponse(r=>new URL(r.url()).pathname === "/api/library/collaboration_mutate");
  await page.getByRole("button",{name:"Comments",exact:true}).first().click();
  // UI172 review panel: "Write a comment" composer with "Send comment".
  await page.getByRole("form",{name:"Comment composer"}).getByLabel("Write a comment",{exact:true}).fill("Native discussion from the Map interface");
  let changed = mutation();
  await page.getByRole("form",{name:"Comment composer"}).getByRole("button",{name:"Send comment",exact:true}).click();
  assert.equal((await changed).status(),200);
  await page.getByText("Native discussion from the Map interface",{exact:true}).waitFor();
  if (evidence) await page.screenshot({path:join(evidence,"map-native-comments.png")});
  // Notes and reminders no longer have aux-rail buttons; they open from the
  // header command palette ("their own commands" in the standard composition).
  const paletteCommand=async label=>{
    await page.getByRole("button",{name:"Search tools, features, or help"}).click();
    const palette=page.getByRole("dialog",{name:"Search Aether Map"});
    await palette.getByRole("combobox").fill(label);
    await palette.getByRole("option",{name:label}).click();
  };
  await paletteCommand("Open document notes");
  await page.getByRole("button",{name:"Edit document notes",exact:true}).click();
  await page.getByLabel("Document notes text",{exact:true}).fill("Native document notes — retained after reload");
  changed = mutation();
  await page.getByRole("button",{name:"Save notes",exact:true}).click();
  assert.equal((await changed).status(),200);
  await page.getByText("Native document notes — retained after reload",{exact:true}).waitFor();
  // Action items are merged into the comments review panel's Tasks tab.
  await page.getByRole("button",{name:"Comments",exact:true}).first().click();
  await page.getByRole("radio",{name:"Tasks",exact:true}).click();
  // Review panel: Tasks tab with a "Task composer" and per-task completion.
  const taskComposer = page.getByRole("form",{name:"Task composer"});
  await taskComposer.getByLabel("New task",{exact:true}).fill("Verify native playback");
  changed = mutation();
  await taskComposer.getByRole("button",{name:"Add task",exact:true}).click();
  assert.equal((await changed).status(),200);
  changed = mutation();
  await page.getByLabel("Complete Verify native playback",{exact:true}).click();
  assert.equal((await changed).status(),200);
  // Reminders keep their own sidebar panel, opened from the palette.
  await paletteCommand("Open reminders");
  await page.getByLabel("Reminders text",{exact:true}).fill("Review show before release");
  changed = mutation();
  await page.getByRole("button",{name:"Add reminder",exact:true}).click();
  assert.equal((await changed).status(),200);
  await page.getByRole("dialog").waitFor({state:"hidden"});
  if (evidence) await page.screenshot({path:join(evidence,"map-native-action-items.png")});
  await page.reload();
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor({timeout:30000});
  const discussion = await page.evaluate(async id=>fetch("/api/library/collaboration",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({app:"map",id})}).then(r=>r.json()),created.id);
  assert.equal(discussion.revision,5);assert.equal(discussion.comments[0].text,"Native discussion from the Map interface");
  assert.equal(discussion.notes.text,"Native document notes — retained after reload");
  assert.equal(discussion.tasks[0].status,"done");assert.equal(discussion.reminders[0].text,"Review show before release");
  assert.equal(discussion.activity.length,5);
  const unchangedContent=await page.evaluate(async id=>fetch("/api/library/history",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({app:"map",id})}).then(r=>r.json()),created.id);
  assert.equal(unchangedContent.revisions.length,afterVersions.revisions.length);
  const branches=await verifyBrowserBranches(page, origin, evidence, created.id);
  const liveChanges=await verifyBrowserLiveChanges(page, origin, evidence, created.id);
  const agents=await verifyBrowserAgents(page, origin, evidence);
  agents.editorTools=await verifyEditorAgents(page,origin,evidence);
  const automation=await verifyBrowserAutomation(page, origin, evidence);
  await page.goto(`${origin}/cad/`);
  await page.waitForFunction(() => (document.querySelector("#root")?.textContent?.length ?? 0)>100);
  if (evidence) await page.screenshot({path:join(evidence,"cad-library.png")});
  await page.goto(`${origin}/cad/index.html`);
  await page.waitForFunction(() => (document.querySelector("#app")?.textContent?.length ?? 0)>100, null, {timeout:30000});
  if (evidence) await page.screenshot({path:join(evidence,"cad-editor.png")});
  // Existing Drive workspace controls use the pinned preference transport.
  await page.goto(`${origin}/drive/index.html`);
  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor();
  assert.equal(await page.locator(".drive-error").count(),0);
  if(evidence)await page.screenshot({path:join(evidence,"drive-native-files.png"),animations:"disabled"});
  const fileStarred=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/favorite");
  await page.getByRole("button",{name:"Actions for Native hosting fixture",exact:true}).click();
  await page.getByRole("menuitem",{name:"Add to favorites",exact:true}).click();
  const fileStarredReply=await fileStarred;assert.equal(fileStarredReply.status(),200);
  assert.ok(fileStarredReply.request().postDataJSON().operation_id);
  await page.getByRole("button",{name:"Favorites",exact:true}).first().click();
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor();
  await page.reload();
  await page.getByRole("button",{name:"Favorites",exact:true}).first().click();
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"drive-file-favorites.png"),animations:"disabled"});
  const fileUnstarred=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/favorite");
  await page.getByRole("button",{name:"Actions for Native hosting fixture",exact:true}).click();
  await page.getByRole("menuitem",{name:"Remove from favorites",exact:true}).click();
  assert.equal((await fileUnstarred).status(),200);
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor({state:"hidden"});
  const sharedFixture=await page.evaluate(async()=>{
    const response=await fetch("/api/library/create",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({app:"map",operation_id:"browser-shared-fixture",name:"Shared native fixture",kind:"file",organization:"default",workspace:"shared",data_base64:"e30="})});
    return {status:response.status,value:await response.json()};
  });
  assert.equal(sharedFixture.status,200);
  await page.getByRole("button",{name:"Shared",exact:true}).first().click();
  await page.getByRole("tab",{name:"By you",exact:true}).click();
  await page.getByText("Shared native fixture",{exact:true}).first().waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"drive-shared-by.png"),animations:"disabled"});
  await page.getByRole("tab",{name:"With you",exact:true}).click();
  await page.getByText("Shared native fixture",{exact:true}).first().waitFor({state:"hidden"});
  await page.getByRole("tab",{name:"By you",exact:true}).click();
  await page.getByRole("button",{name:"Actions for Shared native fixture",exact:true}).click();
  await page.getByRole("menuitem",{name:"Move to recycle bin",exact:true}).click();
  const recycledResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/trash");
  await page.getByRole("dialog",{name:"Move to recycle bin?"}).getByRole("button",{name:"Move to recycle bin",exact:true}).click();
  const recycledFixture=await recycledResponse;
  assert.equal(recycledFixture.status(),200);
  const recycleBody=recycledFixture.request().postDataJSON();
  assert.equal(recycleBody.expected_structure_revision,1);
  assert.ok(recycleBody.operation_id);
  await page.getByRole("dialog",{name:"Move to recycle bin?"}).waitFor({state:"hidden"});
  await page.getByRole("button",{name:"Recycle bin",exact:true}).first().click();
  await page.getByText("Shared native fixture",{exact:true}).first().waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"drive-recycle.png"),animations:"disabled"});
  const restoredResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/restore");
  await page.getByRole("button",{name:"Restore Shared native fixture",exact:true}).click();
  const restoredFixture=await restoredResponse;
  assert.equal(restoredFixture.status(),200);
  assert.equal(restoredFixture.request().postDataJSON().expected_structure_revision,2);
  await page.getByText("Shared native fixture",{exact:true}).first().waitFor({state:"hidden"});
  await page.reload();
  await page.getByRole("button",{name:"Recycle bin",exact:true}).first().click();
  await page.getByText("Shared native fixture",{exact:true}).first().waitFor({state:"hidden"});
  await page.getByRole("button",{name:"Shared",exact:true}).first().click();
  await page.getByRole("tab",{name:"By you",exact:true}).click();
  await page.getByRole("button",{name:"Actions for Shared native fixture",exact:true}).click();
  await page.getByRole("menuitem",{name:"Rename",exact:true}).click();
  const renameDialog=page.getByRole("dialog",{name:"Rename file",exact:true});
  await renameDialog.getByRole("textbox",{name:"Name",exact:true}).fill("Renamed native fixture");
  const renameResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/rename");
  await renameDialog.getByRole("button",{name:"Save",exact:true}).click();
  const renamed=await renameResponse;assert.equal(renamed.status(),200);
  assert.equal(renamed.request().postDataJSON().expected_revision,1);
  assert.equal(renamed.request().postDataJSON().kind,"file");
  const renamedFile=await renamed.json();assert.equal(renamedFile.revision,2);
  assert.equal(renamedFile.structure_revision,3);
  await renameDialog.waitFor({state:"hidden"});
  await page.getByRole("button",{name:"Actions for Renamed native fixture",exact:true}).click();
  await page.getByRole("menuitem",{name:"Move to",exact:true}).click();
  const moveDialog=page.getByRole("dialog",{name:"Move to",exact:true});
  await moveDialog.getByRole("combobox",{name:"Destination organization",exact:true}).selectOption("default");
  await moveDialog.getByRole("combobox",{name:"Destination library",exact:true}).selectOption("");
  const moveResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/move");
  await moveDialog.getByRole("button",{name:"Move here",exact:true}).click();
  const moved=await moveResponse;assert.equal(moved.status(),200);
  assert.equal(moved.request().postDataJSON().expected_structure_revision,3);
  assert.equal((await moved.json()).resource.location.workspace,null);
  await moveDialog.waitFor({state:"hidden"});
  const movedFile=await page.evaluate(async id=>{
    const response=await fetch("/api/drive/read",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})});return {status:response.status,value:await response.json()};
  },sharedFixture.value.id);
  assert.equal(movedFile.status,200);assert.equal(movedFile.value.revision,2);
  assert.equal(movedFile.value.data_base64,"e30=");
  if(evidence)await page.screenshot({path:join(evidence,"drive-renamed-moved.png"),animations:"disabled"});
  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  await page.getByRole("button",{name:"Create or upload",exact:true}).click();
  await page.getByRole("menuitem",{name:"Folder",exact:true}).click();
  const folderDialog=page.getByRole("dialog",{name:"New folder",exact:true});
  await folderDialog.getByRole("textbox",{name:"Name",exact:true}).fill("Native created folder");
  const folderResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/create");
  await folderDialog.getByRole("button",{name:"Create",exact:true}).click();
  const folderReply=await folderResponse;assert.equal(folderReply.status(),200);
  assert.ok(folderReply.request().postDataJSON().operation_id);
  const createdFolder=await folderReply.json();assert.equal(createdFolder.kind,"folder");
  await folderDialog.waitFor({state:"hidden"});
  await page.getByRole("button",{name:"Actions for Native created folder",exact:true}).click();
  await page.getByRole("menuitem",{name:"Open folder",exact:true}).click();
  await page.getByRole("button",{name:"Create or upload",exact:true}).click();
  await page.getByRole("menuitem",{name:"Text document",exact:true}).click();
  const textDialog=page.getByRole("dialog",{name:"New text document",exact:true});
  await textDialog.getByRole("textbox",{name:"Name",exact:true}).fill("Created note.txt");
  await textDialog.getByRole("textbox",{name:"Text contents",exact:true}).fill("Created through the native Drive UI.");
  const textResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/create");
  await textDialog.getByRole("button",{name:"Create",exact:true}).click();
  const textReply=await textResponse;assert.equal(textReply.status(),200);
  assert.equal(textReply.request().postDataJSON().parent,createdFolder.id);
  const createdText=await textReply.json();assert.equal(createdText.revision,1);
  await textDialog.waitFor({state:"hidden"});
  await page.getByText("Created note.txt",{exact:true}).first().waitFor();
  const textRead=await page.evaluate(async id=>{
    const response=await fetch("/api/drive/read",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})});return {status:response.status,value:await response.json()};
  },createdText.id);
  assert.equal(textRead.status,200);
  assert.equal(Buffer.from(textRead.value.data_base64,"base64").toString(),"Created through the native Drive UI.");
  if(evidence)await page.screenshot({path:join(evidence,"drive-created-folder-and-file.png"),animations:"disabled"});
  const uploadContent=Buffer.alloc(1024*1024+17,83);
  const uploadResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/upload_finish");
  await page.getByLabel("Upload files",{exact:true}).setInputFiles({name:"Native uploaded.bin",mimeType:"application/octet-stream",buffer:uploadContent});
  const uploadReply=await uploadResponse;assert.equal(uploadReply.status(),200);
  const uploaded=await uploadReply.json();assert.equal(uploaded.size,uploadContent.length);assert.equal(uploaded.parent,createdFolder.id);
  await page.getByText("Native uploaded.bin",{exact:true}).first().waitFor();
  const uploadRead=await context.request.get(`${origin}/api/drive/download?id=${uploaded.id}`);
  assert.equal(uploadRead.status(),200);assert.deepEqual(await uploadRead.body(),uploadContent);
  const uploadRange=await context.request.get(`${origin}/api/drive/download?id=${uploaded.id}`,{headers:{Range:"bytes=1048574-1048580"}});
  assert.equal(uploadRange.status(),206);assert.deepEqual(await uploadRange.body(),uploadContent.subarray(1048574,1048581));
  await page.reload();
  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  await page.getByRole("button",{name:"Actions for Native created folder",exact:true}).click();
  await page.getByRole("menuitem",{name:"Open folder",exact:true}).click();
  await page.getByText("Native uploaded.bin",{exact:true}).first().waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"drive-uploaded-file.png"),animations:"disabled"});

  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  await page.getByRole("button",{name:"Actions for Native created folder",exact:true}).click();
  await page.getByRole("menuitem",{name:"Copy to",exact:true}).click();
  const copyDialog=page.getByRole("dialog",{name:"Copy to",exact:true});
  await copyDialog.waitFor();
  const copyResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/copy");
  await copyDialog.getByRole("button",{name:"Copy here",exact:true}).click();
  const copyReply=await copyResponse;assert.equal(copyReply.status(),200);
  assert.ok(copyReply.request().postDataJSON().operation_id);
  assert.equal(copyReply.request().postDataJSON().expected_revision,1);
  assert.equal(copyReply.request().postDataJSON().expected_structure_revision,1);
  const copiedFolder=await copyReply.json();assert.notEqual(copiedFolder.id,createdFolder.id);
  await copyDialog.waitFor({state:"hidden"});
  await page.getByRole("button",{name:"Actions for Copy of Native created folder",exact:true}).click();
  await page.getByRole("menuitem",{name:"Open folder",exact:true}).click();
  await page.getByText("Created note.txt",{exact:true}).first().waitFor();
  const copiedContent=await page.evaluate(async parent=>{
    const post=(action,body)=>fetch("/api/drive/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}).then(r=>r.json());
    const listing=await post("list",{view:"personal",organization:"default",parent});
    if(listing.files.length!==2)throw new Error("The copied folder must contain both source files");
    const note=listing.files.find(file=>file.name==="Created note.txt");
    const upload=listing.files.find(file=>file.name==="Native uploaded.bin");
    if(!note || !upload || upload.size!==1048593)throw new Error("Both copied files must retain metadata");
    const uploaded=await post("read",{id:upload.id});
    if(atob(uploaded.data_base64)!=="S".repeat(1048593))throw new Error("Copied upload content mismatch");
    return post("read",{id:note.id});
  },copiedFolder.id);
  assert.equal(copiedContent.revision,1);assert.notEqual(copiedContent.id,createdText.id);
  assert.equal(copiedContent.data_base64,textRead.value.data_base64);
  if(evidence)await page.screenshot({path:join(evidence,"drive-copied-folder.png"),animations:"disabled"});
  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  const activityResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/activity" && r.request().postDataJSON().file===sharedFixture.value.id);
  await page.getByRole("button",{name:"Actions for Renamed native fixture",exact:true}).click();
  await page.getByRole("menuitem",{name:"File details",exact:true}).click();
  const activityReply=await activityResponse;
  assert.equal(activityReply.status(),200);
  const activityEvents=(await activityReply.json()).events;
  assert.ok(activityEvents.some(e=>e.file_id===sharedFixture.value.id && e.action==="trash"));
  assert.ok(activityEvents.some(e=>e.file_id===sharedFixture.value.id && e.action==="restore"));
  await page.locator(".aui-file-details-activity li").first().waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"drive-activity.png"),animations:"disabled"});
  await page.getByRole("button",{name:"Workspaces",exact:true}).first().click();
  const directory=page.getByRole("region",{name:"Organization workspaces"});
  await directory.waitFor();
  // Standard app regions (Jonathan, 2026-10-16): the header spans the full width;
  // the left sidebar spans the body below it, down to the footer.
  const layout=await page.evaluate(()=>{
    const root=document.querySelector(".drive-root");
    const header=root.querySelector(".aui-application-home-header").getBoundingClientRect();
    const sidebar=root.querySelector(".aui-sidebar").getBoundingClientRect();
    const main=root.querySelector(".drive-main").getBoundingClientRect();
    return {headerBottom:header.bottom,headerLeft:header.left,headerRight:header.right,sidebarLeft:sidebar.left,mainRight:main.right,sidebarTop:sidebar.top,sidebarBottom:sidebar.bottom,
      sidebarRight:sidebar.right,mainLeft:main.left,mainWidth:main.width,width:innerWidth,
      height:innerHeight,
      current:document.querySelector('nav[aria-label="Drive locations"] [aria-current="page"]')?.getAttribute("aria-label")};
  });
  assert.ok(layout.headerLeft<=layout.sidebarLeft+1 && layout.headerRight>=layout.mainRight-1,"Drive header spans the full width above both columns: "+JSON.stringify(layout));
  // Body ends above the status footer plus the shared card gap (about 47px at 1440x1000).
  assert.ok(layout.sidebarTop>=layout.headerBottom-1 && layout.sidebarBottom>=layout.height-60,"Drive sidebar spans the body below the header: "+JSON.stringify(layout));
  assert.equal(layout.current,"Workspaces","Drive sidebar highlights the open view");
  assert.ok(layout.mainLeft>=layout.sidebarRight-1 && layout.mainWidth>100,"Drive sidebar and content do not overlap");
  const favorite=directory.getByRole("button",{name:/^Favorite workspace /}).first();
  const favoriteName=await favorite.getAttribute("aria-label");
  const workspaceName=favoriteName.replace("Favorite workspace ","");
  const starred=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/workspace_favorite");
  await favorite.click();
  const starredReply=await starred;assert.equal(starredReply.status(),200);assert.ok(starredReply.request().postDataJSON().operation_id);
  await directory.getByRole("button",{name:`Unfavorite workspace ${workspaceName}`,exact:true}).waitFor();
  await page.reload();
  await page.getByRole("button",{name:"Workspaces",exact:true}).first().click();
  await directory.getByRole("button",{name:`Unfavorite workspace ${workspaceName}`,exact:true}).waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"drive-native-workspaces.png"),animations:"disabled"});
  const opened=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/workspace_open");
  await directory.getByRole("button",{name:`Open workspace ${workspaceName}`,exact:true}).click();
  const openedReply=await opened;assert.equal(openedReply.status(),200);assert.ok(openedReply.request().postDataJSON().operation_id);
  const openedWorkspace=(await openedReply.json()).workspaces.find(w=>w.name===workspaceName);
  assert.ok(openedWorkspace.opened>0);assert.equal(openedWorkspace.favorite,true);

  // Drive navigation must enter the same saved Map document without a rewrite.
  await page.getByRole("button",{name:"My files",exact:true}).first().click();
  await page.getByRole("button",{name:"Actions for Native hosting fixture",exact:true}).click();
  const membersLoaded=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/members");
  await page.getByRole("menuitem",{name:"Share / manage access",exact:true}).click();
  assert.equal((await membersLoaded).status(),200);
  const shareDialog=page.getByRole("dialog",{name:"Share Native hosting fixture",exact:true});
  await shareDialog.waitFor();
  // The list fills after Drive reads the members reply; wait for it rather than racing it.
  await shareDialog.getByRole("combobox",{name:"Share with",exact:true}).locator("option").nth(1).waitFor({state:"attached"});
  {
  await shareDialog.getByRole("combobox",{name:"Share with",exact:true}).selectOption("recipient");
  const granted=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/grant");
  await shareDialog.getByRole("button",{name:"Share",exact:true}).click();
  const grantReply=await granted;assert.equal(grantReply.status(),200);
  assert.equal(grantReply.request().postDataJSON().expected_role,null);
  assert.ok(grantReply.request().postDataJSON().operation_id);
  await shareDialog.getByText("Sharing Recipient · viewer",{exact:true}).waitFor();
  await shareDialog.getByRole("combobox",{name:"Sharing permission",exact:true}).selectOption("editor");
  const changed=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/grant");
  await shareDialog.getByRole("button",{name:"Share",exact:true}).click();
  const changeReply=await changed;assert.equal(changeReply.status(),200);
  assert.equal(changeReply.request().postDataJSON().expected_role,"viewer");
  await shareDialog.getByText("Sharing Recipient · editor",{exact:true}).waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"drive-granted-access.png"),animations:"disabled"});
  const revoked=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/grant");
  await shareDialog.getByRole("button",{name:"Remove access",exact:true}).click();
  const revokeReply=await revoked;assert.equal(revokeReply.status(),200);
  assert.equal(revokeReply.request().postDataJSON().expected_role,"editor");
  assert.equal((await revokeReply.json()).role,null);
  await shareDialog.getByText("Sharing Recipient · editor",{exact:true}).waitFor({state:"hidden"});
  }
  // A reply lost AFTER publication must retry one capability, not create two.
  await page.route("**/api/drive/link_create", async route => {
    const reply = await route.fetch();
    assert.equal(reply.status(),200);
    await route.abort("failed");
    await page.unroute("**/api/drive/link_create");
  });
  await shareDialog.getByRole("button",{name:"Create sharing link",exact:true}).click();
  await shareDialog.getByRole("alert").waitFor();
  const retriedLink=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/link_create");
  await shareDialog.getByRole("button",{name:"Retry sharing link",exact:true}).click();
  const linkReply=await retriedLink;assert.equal(linkReply.status(),200);
  const linkValue=await linkReply.json();assert.equal(linkValue.replayed,true);
  const linkField=shareDialog.getByRole("textbox",{name:"Sharing link",exact:true});
  await linkField.waitFor();
  const sharingURL=await linkField.inputValue();
  const recipientContext=await context.browser().newContext();
  const recipient=await recipientContext.newPage();
  try {
    await recipient.goto(sharingURL);
    await recipient.locator('input[name="username"]').fill("recipient");
    await recipient.locator('input[name="password"]').fill("account-test-password-2026");
    const redeemed=recipient.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/redeem");
    await recipient.getByRole("button",{name:"Sign in",exact:true}).click();
    assert.equal((await redeemed).status(),200);
    await recipient.getByText("Access granted to Native hosting fixture",{exact:true}).waitFor();
    const revocation=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/link_revoke");
    await shareDialog.getByRole("button",{name:"Revoke link",exact:true}).click();
    assert.equal((await revocation).status(),200);
    const denied=await recipient.evaluate(async id=>(await fetch("/api/drive/details",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})})).status,created.id);
    assert.equal(denied,404);
  } finally {await recipientContext.close();}
  if(evidence)await page.screenshot({path:join(evidence,"drive-sharing-details.png"),animations:"disabled"});
  await shareDialog.getByRole("button",{name:"Done",exact:true}).click();
  const beforeDriveOpen=await page.evaluate(async id=>fetch("/api/drive/details",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})}).then(async r=>({status:r.status,value:await r.json()})),created.id);
  assert.equal(beforeDriveOpen.status,200);
  const sharingDetails=await page.evaluate(async id=>{
    const response=await fetch("/api/drive/sharing",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})});
    return {status:response.status,value:await response.json()};
  },created.id);
  assert.equal(sharingDetails.status,200);
  assert.deepEqual(sharingDetails.value.grants,[]);
  assert.equal(sharingDetails.value.links.length,1);
  assert.equal(sharingDetails.value.links[0].revoked,true);

  const driveRead=await page.evaluate(async id=>{
    const response=await fetch("/api/drive/read",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})});
    return {status:response.status,value:await response.json()};
  },created.id);
  assert.equal(driveRead.status,200);
  assert.equal(driveRead.value.revision,beforeDriveOpen.value.revision);
  const readBytes=Buffer.from(driveRead.value.data_base64,"base64");
  assert.equal(readBytes.length,driveRead.value.size);
  assert.equal(createHash("sha256").update(readBytes).digest("hex"),driveRead.value.sha256);
  assert.deepEqual(JSON.parse(readBytes.toString()),JSON.parse(Buffer.from((await page.evaluate(async id=>fetch("/api/library/read",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({app:"map",id})}).then(r=>r.json()),created.id)).data_base64,"base64").toString()));

  const fileOpened=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/open");
  await page.getByRole("button",{name:"Actions for Native hosting fixture",exact:true}).click();
  await page.getByRole("menuitem",{name:"Open",exact:true}).click();
  const fileOpenedReply=await fileOpened;
  assert.equal(fileOpenedReply.status(),200);
  assert.equal(fileOpenedReply.request().postDataJSON().id,created.id);
  await page.waitForURL(url=>url.pathname==="/map/index.html" && url.searchParams.get("document")===created.id,{timeout:30000});
  await page.getByText("Native hosting fixture",{exact:true}).first().waitFor({timeout:30000});
  await page.waitForFunction(()=>document.querySelectorAll("svg.map-overlay").length>0);
  if(evidence)await page.screenshot({path:join(evidence,"drive-open-map.png"),animations:"disabled"});
  const driveDetails=await page.evaluate(async id=>fetch("/api/drive/details",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})}).then(async r=>({status:r.status,value:await r.json()})),created.id);
  assert.equal(driveDetails.status,200);assert.equal(driveDetails.value.revision,beforeDriveOpen.value.revision);
  assert.equal(driveDetails.value.sha256,beforeDriveOpen.value.sha256);
  // The organization page owns its directory requests; it does not need the
  // unrelated server/network administration state to provision a company.
  await page.goto(`${origin}/?workspace=admin&section=organizations`);
  await page.getByRole("heading",{name:"Organizations & workspaces",exact:true}).waitFor();
  await page.getByRole("button",{name:"New organization",exact:true}).click();
  const organizationDialog=page.getByRole("dialog",{name:"New organization",exact:true});
  await organizationDialog.getByRole("textbox",{name:"Name",exact:true}).fill("Native Company");
  const organizationCreated=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/organization_create");
  await organizationDialog.getByRole("button",{name:"Create",exact:true}).click();
  const organizationReply=await organizationCreated;assert.equal(organizationReply.status(),200);
  assert.ok(organizationReply.request().postDataJSON().operation_id);
  const company=await organizationReply.json();
  await organizationDialog.waitFor({state:"hidden"});
  await page.getByRole("combobox",{name:"Organization",exact:true}).selectOption(company.id);
  await page.getByRole("button",{name:"Create workspace",exact:true}).click();
  const workspaceDialog=page.getByRole("dialog",{name:"New workspace",exact:true});
  await workspaceDialog.getByRole("textbox",{name:"Name",exact:true}).fill("Native Design Team");
  const workspaceCreated=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/workspace_create");
  await workspaceDialog.getByRole("button",{name:"Create",exact:true}).click();
  const workspaceReply=await workspaceCreated;assert.equal(workspaceReply.status(),200);
  assert.equal(workspaceReply.request().postDataJSON().organization,company.id);
  assert.ok(workspaceReply.request().postDataJSON().operation_id);
  await workspaceDialog.waitFor({state:"hidden"});
  await page.getByRole("table",{name:"Managed workspaces",exact:true}).getByText("Native Design Team",{exact:true}).waitFor();
  await page.reload();
  await page.getByRole("combobox",{name:"Organization",exact:true}).selectOption(company.id);
  await page.getByRole("table",{name:"Managed workspaces",exact:true}).getByText("Native Design Team",{exact:true}).waitFor();
  await page.getByRole("button",{name:"Organization members",exact:true}).click();
  const companyMembers=page.getByRole("dialog",{name:"Organization members",exact:true});
  await companyMembers.getByRole("textbox",{name:"Username",exact:true}).fill("recipient");
  let memberReply=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/member_update");
  await companyMembers.getByRole("button",{name:"Apply access",exact:true}).click();
  let memberResponse=await memberReply;assert.equal(memberResponse.status(),200);
  assert.equal(memberResponse.request().postDataJSON().expected_role,null);
  assert.ok(memberResponse.request().postDataJSON().operation_id);
  await companyMembers.getByText("Sharing Recipient · member",{exact:true}).waitFor();
  await companyMembers.getByRole("button",{name:"Done",exact:true}).click();
  await page.getByRole("button",{name:"Manage members of Native Design Team",exact:true}).click();
  const teamMembers=page.getByRole("dialog",{name:"Workspace members",exact:true});
  await teamMembers.getByRole("combobox",{name:"Member",exact:true}).selectOption("recipient");
  memberReply=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/member_update");
  await teamMembers.getByRole("button",{name:"Apply access",exact:true}).click();
  memberResponse=await memberReply;assert.equal(memberResponse.status(),200);
  assert.equal(memberResponse.request().postDataJSON().expected_role,null);
  await teamMembers.getByText("Sharing Recipient · editor",{exact:true}).waitFor();
  await teamMembers.getByRole("button",{name:"Done",exact:true}).click();
  await page.reload();
  await page.getByRole("combobox",{name:"Organization",exact:true}).selectOption(company.id);
  await page.getByRole("button",{name:"Manage members of Native Design Team",exact:true}).click();
  await teamMembers.getByText("Sharing Recipient · editor",{exact:true}).waitFor();
  await teamMembers.getByRole("combobox",{name:"Member",exact:true}).selectOption("recipient");
  await teamMembers.getByRole("combobox",{name:"Member role",exact:true}).selectOption("remove");
  memberReply=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/drive/member_update");
  await teamMembers.getByRole("button",{name:"Apply access",exact:true}).click();
  memberResponse=await memberReply;assert.equal(memberResponse.status(),200);
  assert.equal(memberResponse.request().postDataJSON().expected_role,"editor");
  await teamMembers.getByText("Sharing Recipient · No workspace access",{exact:true}).waitFor();
  if(evidence)await page.screenshot({path:join(evidence,"studio-native-membership.png")});
  await teamMembers.getByRole("button",{name:"Done",exact:true}).click();
  if(evidence)await page.screenshot({path:join(evidence,"studio-native-company.png")});
  assert.ok(![...unsupported].some(v=>v.endsWith(" /api/admin/state")),"Organization management is independent of full server settings");
  const result=await page.evaluate(async () => {
    const status=await fetch("/api/status").then(r=>r.json());
    const logout=await fetch("/api/logout",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
    const denied=await fetch("/map/index.html",{redirect:"manual"});
    const after=await fetch("/api/status").then(r=>r.json());
    return {status,logout:logout.status,denied:denied.type,user:after.user};
  });
  assert.equal(result.status.applications_ready,true);
  assert.equal(result.status.capabilities.frontend_hosting,true);
  assert.equal(result.logout,200);assert.equal(result.denied,"opaqueredirect");assert.equal(result.user,null);
  assert.deepEqual(failedStatic,[]);assert.deepEqual(crashes,[]);
  assert.ok(![...unsupported].some(v=>v.endsWith(" /api/drive/list")),"Migrated Drive list must succeed");
  assert.ok(![...unsupported].some(v=>v.endsWith(" /api/drive/open")||v.endsWith(" /api/drive/details")||v.endsWith(" /api/drive/favorite")),"Drive navigation must succeed");
  assert.deepEqual([...unsupported].filter(value=>value.startsWith("429 ")),[],"Normal panel startup must fit the bounded document queue");
  assert.ok(![...unsupported].some(v=>v.endsWith(" /api/agent/catalog")),"Native agent catalog must load");
  const memberLogin=await context.request.post(`${origin}/api/login`,{headers:{Origin:origin},data:{username:"recipient",password:"account-test-password-2026"}});
  assert.equal(memberLogin.status(),200);
  const memberStatus=await context.request.get(`${origin}/api/status`).then(r=>r.json());
  assert.ok(!memberStatus.apps.some(app=>app.id==="ui"),"Aether UI remains administrator-only");
  assert.equal((await context.request.get(`${origin}/ui/index.html`)).status(),404);
  const expectedResponses=new Set(["409 /api/library/merge", "409 /api/library/collaboration_mutate", "401 /api/automation/commands/list"]);
  const remainingApiFailures=[...unsupported].filter(value=>!expectedResponses.has(value));
  assert.deepEqual(remainingApiFailures,[],"Combined installed app workflows must not leave unsupported APIs");
  const report={verified:true,branches,liveChanges,agents,automation,appInventory:appInventory.entries,uiGallery:true,uiAdminOnly:true,accountPreferences:true,namedVersionControls:true,releaseLifecycleControls:true,driveContext:true,workspacePreferences:true,driveListing:true,driveOpenAndDetails:true,driveRead:true,driveShared:true,driveSharingDetails:true,driveMembers:true,driveRecycleView:true,driveRecycleControls:true,driveActivity:true,driveRenameAndMove:true,driveCreate:true,driveSharingLinks:true,driveUpload:true,driveGrantControls:true,driveCopy:true,libraryHomeCreate:true,revisionComparison:true,companyProvisioning:true,companyMembership:true,fileFavorites:true,collaborationControls:true,created,staticFailures:failedStatic,pageCrashes:crashes,remainingApiFailures,expectedApiResponses:[...expectedResponses],applicationsReady:true,scope:"Built Studio login and account preference save/upload/remove/reload, Map/CAD library and editor loading, real Map client create/save/reopen, UI checkpoint create/right-click rename/remove and guarded release lifecycle, stable-ID branch create/rename/open, exact lost-reply retry, guarded conflict resolution and retained deletion history, comments/notes/tasks/reminders persist across reload without changing file history, Drive favorites persist after reload and workspace opens carry stable operation IDs; live CAD sketch/extrusion and Sketch drawing with undo/redo/save/reopen; logout; no device or external-provider qualification."};
  if (evidence) await writeFile(join(evidence,"browser-report.json"),JSON.stringify(report,null,2)+"\n");
  console.log(JSON.stringify(report));
} catch (error) {
  if (evidence && page) {
    await page.screenshot({path:join(evidence,"failure.png")}).catch(()=>{});
    await writeFile(join(evidence,"failure.txt"), `${page.url()}\n${await page.locator("body").innerText()}\n${error}`).catch(()=>{});
    await writeFile(join(evidence,"failure-accessibility.txt"), await page.locator("body").ariaSnapshot()).catch(()=>{});
  }
  throw error;
} finally {
  await context?.close();
  await rm(profile,{recursive:true,force:true});
}
