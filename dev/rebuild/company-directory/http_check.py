"""Check native permission projection on the disposable restored database only."""
import hashlib, json, os, secrets, shutil, socket, subprocess, time, urllib.request, urllib.error
from pathlib import Path
import reconcile as r

class Check:
    def __init__(self, root, clone, state, live):
        self.tokens={u['username']:secrets.token_hex(32) for u in state['users']}
        self.users=state['users'];self.resources=state['resources']
        for u in self.users:
            r.db.sql(clone,"INSERT INTO aether_identity.sessions(tenant,token_hash,user_id,expires) VALUES("+r.quote(u['tenant'])+","+r.quote(hashlib.sha256(self.tokens[u['username']].encode()).hexdigest())+","+r.quote(u['id'])+",clock_timestamp()+interval '1 hour');")
        objects=root/'objects';shutil.copytree(live['environment']['AETHER_NATIVE_OBJECTS'],objects)
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        self.origin=f'http://127.0.0.1:{port}'
        env={k:v for k,v in os.environ.items() if not k.startswith(('AETHER_NATIVE_','PG'))}
        env.update(clone['environment'],AETHER_NATIVE_TENANT=state['organizations'][0]['tenant'],AETHER_NATIVE_OBJECTS=str(objects),AETHER_NATIVE_LISTEN=f'127.0.0.1:{port}')
        candidate=r.ROOT/'.verification/company-directory-2026-10-27/candidate-frontends.json'
        if candidate.exists():env['AETHER_NATIVE_FRONTENDS']=str(candidate)
        self.log=(root/'native.log').open('wb')
        self.process=subprocess.Popen([str(r.ROOT/'target/release/aether-native-host'),'serve'],env=env,stdout=self.log,stderr=self.log)
        for i in range(120):
            if self.process.poll() is not None:raise RuntimeError('Rehearsal host stopped; '+(root/'native.log').read_text()[-700:])
            try:
                urllib.request.urlopen(self.origin+'/healthz',timeout=1);break
            except OSError:time.sleep(.5)
        else:raise RuntimeError('Rehearsal host did not start')
    def post(self,user,path,value):
        request=urllib.request.Request(self.origin+path,data=json.dumps(value).encode(),headers={'Content-Type':'application/json','Origin':self.origin,'Cookie':'aether_native_session='+self.tokens[user]})
        try:
            with urllib.request.urlopen(request,timeout=20) as response:return response.status,json.load(response)
        except urllib.error.HTTPError as e:return e.code,None
    def matrix(self):
        result={}
        for u in self.users:
            for resource in self.resources:
                status,body=self.post(u['username'],'/api/drive/details',{'id':resource['id']})
                assert status in (200,404),(status,u['username'],resource['id'])
                result[(u['id'],resource['id'])]=(status, None if body is None else (body.get('writable'),body.get('manageable')))
        return result
    def after(self):
        for user in self.tokens:
            status,context=self.post(user,'/api/drive/context',{})
            assert status==200 and len(context['organizations'])==1
            expected=5 if user=='jonjenkins31' else 4
            assert len(context['workspaces'])==expected
            assert any(w['id']=='shared' for w in context['workspaces']) == (user=='jonjenkins31')
        assert self.post('devadmin','/api/drive/create',{'operation_id':'hidden-shared-creation','organization':'default','workspace':'shared','kind':'folder','name':'Must not exist'})[0]==404
    def browser(self,root):
        script=r.ROOT/'dev/rebuild/company-directory/browser.mjs'
        if script.exists():
            env=dict(os.environ,AETHER_TEST_ORIGIN=self.origin,AETHER_COMPANY_SESSIONS=json.dumps(self.tokens),AETHER_FRONTEND_EVIDENCE=str(r.ROOT/'.verification/company-directory-2026-10-27/company-browser'))
            subprocess.run(['node',str(script)],env=env,check=True)
    def close(self):
        self.process.terminate();self.process.wait(timeout=20);self.log.close()
