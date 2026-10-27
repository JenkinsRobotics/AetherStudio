import { act, renderHook, waitFor, cleanup } from '@testing-library/react';
import { useState } from 'react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { useHostedDocument } from './useHostedDocument';
import { decodeDocument, encodeDocument } from './documents';
import { listRecoveryBackups } from './autosave-recovery';
import { recoveryKey } from './autosave';
let authorized=true, current={id:'f',name:'Drawing.aethersketch',revision:1,writable:true,data_base64:encodeDocument('saved')};
let writes:string[]=[];
const fetcher=async(input:RequestInfo|URL,init?:RequestInit)=>{
 const url=String(input);
 if(url==='/api/status')return Response.json({user:authorized?{id:'owner'}:null});
 if(!authorized)return Response.json({error:'Sign in'},{status:401});
 if(url.endsWith('/read'))return Response.json(current);
 if(url.endsWith('/save')){
  const body=JSON.parse(String(init!.body));
  if(body.expected_revision!==current.revision)return Response.json({error:'Conflict'},{status:409});
  writes.push(decodeDocument(body.data_base64));current={...current,revision:current.revision+1,data_base64:body.data_base64};return Response.json(current);
 }
 throw Error(url);
};
function open(){return renderHook(()=>{const [text,setText]=useState('initial');const persistence=useHostedDocument({app:'sketch',identity:'one',name:'Drawing.aethersketch',text,onLoad:setText});return {text,setText,...persistence};});}
beforeEach(()=>{history.replaceState(null,'','/sketch/index.html?document=f');localStorage.clear();sessionStorage.clear();authorized=true;writes=[];current={...current,revision:1,data_base64:encodeDocument('saved')};vi.stubGlobal('fetch',vi.fn(fetcher));});
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
test('hosted hook recovers from expired sign-in and drains latest changes',async()=>{
 const h=open();await waitFor(()=>expect(h.result.current.ready).toBe(true));authorized=false;
 act(()=>h.result.current.setText('first'));await act(async()=>{await expect(h.result.current.flush()).rejects.toThrow();});
 expect(h.result.current.state.status).toBe(401);expect(h.result.current.state.backedUp).toBe(true);
 act(()=>h.result.current.setText('latest'));authorized=true;
 await act(async()=>{await h.result.current.guard!.retry();});expect(writes).toEqual(['latest']);expect(h.result.current.state.phase).toBe('saved');
});
test('hook exposes closed-tab recovery and adopts only explicitly chosen draft',async()=>{
 let h=open();await waitFor(()=>expect(h.result.current.ready).toBe(true));authorized=false;
 act(()=>h.result.current.setText('unsaved drawing'));await act(async()=>{await expect(h.result.current.flush()).rejects.toThrow();});
 h.unmount();sessionStorage.clear();authorized=true;h=open();await waitFor(()=>expect(h.result.current.ready).toBe(true));
 expect(h.result.current.text).toBe('saved');expect(h.result.current.guard!.recoveries).toHaveLength(1);
 const id=h.result.current.guard!.recoveries[0].id;h.unmount();history.replaceState(null,'',`/sketch/index.html?document=f&recovery=${id}`);
 h=open();await waitFor(()=>expect(h.result.current.ready).toBe(true));expect(h.result.current.text).toBe('unsaved drawing');
 await act(async()=>{await h.result.current.flush();});expect(writes).toEqual(['unsaved drawing']);
 expect(listRecoveryBackups(recoveryKey('sketch','owner','f:Main'))).toHaveLength(0);
});
test('fresh read of newer content never authorizes stale editor content',async()=>{
 const h=open();await waitFor(()=>expect(h.result.current.ready).toBe(true));current={...current,revision:2,data_base64:encodeDocument('newer drawing')};
 await act(async()=>{await h.result.current.guard!.check();});act(()=>h.result.current.setText('old-tab change'));
 await act(async()=>{await expect(h.result.current.flush()).rejects.toThrow();});expect(writes).toEqual([]);expect(h.result.current.state.status).toBe(409);
});
