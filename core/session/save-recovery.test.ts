import { beforeEach, afterEach, expect, test, vi } from 'vitest';
import { AutosaveSession, SaveError, recoveryKey, sessionOwner } from './autosave';
import { prepareSaveRecovery, SaveRecoveryController } from './save-recovery';
import { listRecoveryBackups, storeRecoveryBackup } from './autosave-recovery';
const key=recoveryKey('cad','owner','file:Main');
const controllers: SaveRecoveryController<number>[]=[];
function setup(verify:()=>Promise<{base:number;text:string}>=async()=>({base:1,text:'saved'})) {
 const save=vi.fn(async(_text:string,base:number)=>base+1);
 const session=new AutosaveSession({key,base:1,text:'saved',persistentRecovery:true,save});
 const controller=new SaveRecoveryController({session,selection:{record:null,candidates:[],adopted:[]},verify,sameBase:(a,b)=>a===b,revision:b=>b,download:vi.fn(),copy:vi.fn()});
 controllers.push(controller);return {session,controller,save};
}
beforeEach(()=>{localStorage.clear();sessionStorage.clear();history.replaceState(null,'','/');vi.useFakeTimers();});
afterEach(()=>{controllers.splice(0).forEach(c=>{c.dispose();c.session.dispose();});vi.restoreAllMocks();vi.unstubAllGlobals();vi.useRealTimers();});
test('clean stale editor cannot advance its base and overwrite another tab',async()=>{
 const {session,controller,save}=setup(async()=>({base:2,text:'new version'}));
 await controller.check();expect(session.base).toBe(1);expect(session.state.status).toBe(409);
 session.write('edit of old geometry');await expect(session.flush()).rejects.toThrow();expect(save).not.toHaveBeenCalled();
});
test('sign-in recovery keeps edits, checks revision, and resumes saving',async()=>{
 const {session,controller,save}=setup();session.write('edits');session.block('Expired',401);
 await controller.retry();expect(save).toHaveBeenCalledWith('edits',1);expect(session.state.phase).toBe('saved');
});
test('wrong account cannot clear guard',async()=>{
 const {session,controller,save}=setup(async()=>{throw new SaveError('Wrong account',401);});
 session.write('private');await controller.retry();expect(session.state.status).toBe(401);expect(save).not.toHaveBeenCalled();
});
test('edits during verification invalidate its result',async()=>{
 let resolve!:(v:{base:number;text:string})=>void;
 const {session,controller}=setup(()=>new Promise(r=>{resolve=r;}));
 const checking=controller.check();session.write('work during read');resolve({base:2,text:'remote'});await checking;
 expect(session.base).toBe(1);expect(session.text).toBe('work during read');
});
test('identical server bytes confirm a lost acknowledgement without writing',async()=>{
 const {session,controller,save}=setup(async()=>({base:2,text:'work'}));
 session.write('work');session.block('Unknown outcome');await controller.retry();expect(session.dirty).toBe(false);expect(save).not.toHaveBeenCalled();
});
test('closed-tab drafts are separate choices, never a timestamp winner',()=>{
 for(const [id,text,updated] of [['a','first',10],['b','second',20]] as const)storeRecoveryBackup({key,id,updated,record:{base:1,text}});
 const prepared=prepareSaveRecovery<number>(key,'saved');expect(prepared.record).toBeNull();expect(prepared.candidates).toHaveLength(2);
 history.replaceState(null,'','/?recovery=a');expect(prepareSaveRecovery<number>(key,'saved').record?.text).toBe('first');
});
test('opening recovery leaves current work intact',()=>{
 const backup={key,id:'a',updated:1,record:{base:1,text:'old draft'}};storeRecoveryBackup(backup);
 const {session,controller}=setup();session.write('current work');const open=vi.spyOn(window,'open').mockReturnValue(null);
 controller.dispose();const c=new SaveRecoveryController({...controller.options,selection:{record:null,candidates:[backup],adopted:[]}});controllers.push(c);
 c.recover('a');expect(open).toHaveBeenCalledWith(expect.stringContaining('recovery=a'),'_blank','noopener');expect(session.text).toBe('current work');
});
test('confirmation retains a backup rewritten by the original writer',async()=>{
 const backup={key,id:'a',updated:1,record:{base:1,text:'work'}};storeRecoveryBackup(backup);
 const {session,controller}=setup();controller.dispose();session.write('work');
 const c=new SaveRecoveryController({...controller.options,selection:{record:backup.record,candidates:[],adopted:[backup]}});controllers.push(c);
 storeRecoveryBackup({...backup,updated:2,record:{base:1,text:'more work'}});await session.flush();expect(listRecoveryBackups(key)[0].record.text).toBe('more work');
});
test('authorization checks never use the offline identity cache',async()=>{
 sessionStorage.setItem('aether.recovery.owner','owner');vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new Error('offline')));
 await expect(sessionOwner(false)).rejects.toThrow('offline');
});
