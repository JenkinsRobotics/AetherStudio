import {act,cleanup,renderHook,waitFor} from '@testing-library/react';
import {afterEach,expect,test,vi} from 'vitest';
import {useLiveEditorAccess} from './LiveEditorAccess';
vi.mock('@aether/ui',()=>({Button:()=>null}));
const transport=vi.hoisted(()=>vi.fn(async(action:string)=>action==='register'?{editor:'e',secret:'private-fixture'}:{}));
vi.mock('./live-editor',async original=>({...await original<any>(),studioEditorTransport:transport}));
afterEach(()=>{cleanup();transport.mockClear();});
const interaction={contextKey:'one',tools:[],execute:vi.fn(async()=>({}))};
test('sharing survives a presentation rerender and ends on document switch and unmount',async()=>{
 const view=renderHook(({doc})=>useLiveEditorAccess({app:'cad',documentID:doc,interaction}),{initialProps:{doc:'one'}});
 await act(async()=>view.result.current.start());await waitFor(()=>expect(view.result.current.state).toBe('shared'));
 view.rerender({doc:'one'});expect(view.result.current.state).toBe('shared');
 view.rerender({doc:'two'});expect(transport).toHaveBeenCalledWith('close',{editor:'e',secret:'private-fixture'});
 await act(async()=>view.result.current.start());view.unmount();expect(transport.mock.calls.filter(c=>c[0]==='close').length).toBe(2);
});
test('unsaved documents cannot register a shared editor',()=>{const view=renderHook(()=>useLiveEditorAccess({app:'cad',documentID:null,interaction}));act(()=>view.result.current.start());expect(view.result.current.available).toBe(false);expect(transport).not.toHaveBeenCalledWith('register',expect.anything());});
